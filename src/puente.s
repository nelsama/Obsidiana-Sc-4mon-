; Las rutinas del puente del 3-3 que no caben en el módulo de las murallas
; (murallas.s, OVL6, lleno): viven en el programa residente y usan las variables
; del módulo por su dirección (sólo las llama el 3-3).
.include "hardware.s"
.include "nivel.inc"
.import niv_mt, vq_put, cambia
.importzp o_col, o_fil, v_lo, v_hi, cam_mt
.import sg_yt, sg_s, sg_yc, sg_yh, sg_bl, sg_br, sg_on, sg_fl, sg_wx, sg_hondo, sg_var, sg_barre, sg_mc_, sg_r_, sg_par, sg_fila, sg_quiere, sg_i, sg_d, fu_tmp
.export pies, sin_fuego, fuente, rehace, ennegrece, barre, base_puente, es_puente, tope_, pon_tile, plano, mira_mt

N_VACIAS = 6                ; (como en murallas.s: casillas "de fondo")

.segment "CODE"

; A = lo que baja por la comba la mitad sg_par de la casilla (sg_mc_, sg_r_)
; del puente (0 si ahí no hay). Casilla = MT_MU_PUENTE + hondura izq | e << 3
; (hondura der = izq + e - 1).
.proc base_puente
    ldx sg_mc_
    ldy sg_r_
    jsr niv_mt
    tax
    and #$E0
    cmp #MT_MU_PUENTE
    bne @no
    txa
    and #7
    ldy sg_par
    beq @r
    sta fu_tmp
    txa
    lsr
    lsr
    lsr
    and #3
    clc
    adc fu_tmp
    sbc #0                  ; (C = 0: resta 1)
    rts
@no:lda #0
@r: rts
.endproc

; X = casilla en la fila sg_fila. Z = 1: hay puente. Conserva X.
.proc es_puente
    stx fu_tmp
    ldy sg_fila
    jsr niv_mt
    ldx fu_tmp
    and #$E0                ; (la familia: las comba, de 128 a 159)
    cmp #MT_MU_PUENTE
    rts
.endproc

; sg_quiere = min(sg_quiere, A).
.proc tope_
    cmp sg_quiere
    bcs @r
    sta sg_quiere
@r: rts
.endproc

; El tile A en la fila de tile X, columna sg_i.
.proc pon_tile
    pha
    txa
    lsr
    lsr
    sta v_hi
    txa
    and #3
    lsr
    ror
    ror
    ora sg_i
    sta v_lo
    pla
    jmp vq_put
.endproc

; ------------------------------------------------------------ el puente cede
; Bajo Yara los tablones se hunden y la soga los sigue a medias; ella baja con
; ellos (y_hunde). Se escriben los tiles directamente en el mapa de la
; pantalla, columna a columna (8 px), y sólo las que cambian: 6 por frame como
; mucho. sg_d es lo dibujado en cada una de las 64 del tilemap, sg_mc y sg_r, a
; qué casilla del nivel corresponde.
.proc plano
    ldx #63
    lda #0
@c: sta sg_d,x
    dex
    bpl @c
    rts
.endproc

.proc mira_mt
    ldx o_col
    ldy o_fil
    jmp niv_mt
.endproc


; A = la y de unos pies -> sg_fila = su fila (la de debajo de ellos).
.proc pies
    lsr
    lsr
    lsr
    lsr
    clc
    adc #2
    sta sg_fila
    rts
.endproc

; X = la fuente, A = su casilla, sg_fila = su fila, sg_wx = su x: si está en un
; puente, apunta sus extremos y lo que cede.
.proc fuente
    stx sg_s
    sta sg_yc,x
    tax
    jsr es_puente
    bne @r
    ldy sg_s
    lda #1
    sta sg_on,y
    lda sg_fila
    sta sg_fl,y
    ldx sg_yc,y             ; hasta dónde llega el puente a cada lado
@i: dex
    jsr es_puente
    beq @i
    inx
    ldy sg_s
    txa
    sta sg_bl,y
    ldx sg_yc,y
@d: inx
    jsr es_puente
    beq @d
    dex
    ldy sg_s
    txa
    sta sg_br,y
    lda sg_wx               ; en qué mitad de su casilla va
    clc
    adc #8
    and #8
    beq @h
    lda #1
@h: sta sg_yh,y
    lda sg_yc,y
    asl
    ora sg_yh,y
    and #63
    sta sg_yt,y
    lda #4                  ; CEDE (murallas.s)
    sta sg_hondo,y
@r: rts
.endproc

; A = lo que baja la columna (sg_mc_, sg_r_): 0 si encima arde el fuego, que se
; dibuja a ras del tablón recto.
.proc sin_fuego
    pha
    ldx sg_mc_
    ldy sg_r_
    dey
    jsr niv_mt
    cmp #MT_MU_FUEGO
    bne @n
    pla
    lda #0
    rts
@n: pla
    rts
.endproc

; Cada frame, una columna de la pantalla: si tiene un puente al que le falta el
; poste o la soga porque se recogió un jade (la casilla quedó vacía), los pone.
; Sólo hay puentes en las filas 9 y 10.
.proc barre
    ldx sg_barre
    inx
    cpx #21
    bcc @s
    ldx #0
@s: stx sg_barre
    txa
    clc
    adc cam_mt
    sta o_col
    lda #10
    jsr fila
    lda #9
.endproc
.proc fila
    sta o_fil
    jsr mira_mt
    and #$E0
    cmp #MT_MU_PUENTE
    bne @r
    ldx #0
    jmp rehace
@r: rts
.endproc

; A = la casilla del piso (comba, o su caída) -> A = la variante de su soga
; (de ROPE_VAR: 0-6, de los pares de bajada izq/der de la soga).
.proc var_soga
    and #$1F
    tax
    lda tabla,x
    rts
tabla:
    ROPE_VAR
.endproc

; C = 1 si la casilla A se puede (re)poner: está vacía y, con fu_tmp <> 0, también
; si es el fuego o el poste o la soga ennegrecidos (bit 3).
.proc cabe
    cmp #N_VACIAS
    bcc @si
    ldx fu_tmp
    beq @no
    cmp #MT_MU_FUEGO
    beq @si
    cmp #MT_MU_POSTEV
    bcc @no
    cmp #MT_MU_SOGAV+16
    bcs @no
    and #8
    beq @no
@si: sec
    rts
@no: clc
    rts
.endproc

; Pone el poste y la soga de encima del puente (o_col, o_fil = su fila) donde
; faltan; X <> 0: también sobre el fuego y las quemaduras (se repone el puente).
.proc rehace
    stx fu_tmp
    jsr mira_mt
    jsr var_soga
    sta sg_var
    dec o_fil
    jsr mira_mt
    jsr cabe
    bcc @a
    lda #MT_MU_POSTEV
    clc
    adc sg_var
    jsr cambia
@a: dec o_fil
    jsr mira_mt
    jsr cabe
    bcc @r
    lda #MT_MU_SOGAV
    clc
    adc sg_var
    jmp cambia
@r: rts
.endproc

; (o_col, o_fil = fila del piso, ya caído): el poste y la soga de encima, a negro.
.proc ennegrece
    jsr mira_mt
    jsr var_soga
    sta sg_var
    dec o_fil
    jsr mira_mt
    cmp #MT_MU_FUEGO
    beq @f
    tay
    and #$F8
    cmp #MT_MU_POSTEV
    bne @s
    tya
    ora #8
    bne @c
@f: lda #MT_MU_POSTEV+8
    clc
    adc sg_var
@c: jsr cambia
@s: dec o_fil
    jsr mira_mt
    tay
    and #$F8
    cmp #MT_MU_SOGAV
    bne @r
    tya
    ora #8
    jmp cambia
@r: rts
.endproc
