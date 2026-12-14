; Mundo 3, el volcán: módulo OVL4 (W3.OVL en el almacén), que carga.s copia a la
; ventana de la PSRAM al entrar en un nivel. El arte, en tools/volcan.py.
;
;   w3_entra  el fondo (W3.SKY, filas 3-16), el nivel desde la fila 17, la
;             tabla de scroll por línea, las brasas y la IRQ del cielo. En el
;             3-2 (las forjas, tools/forjas.py): W3B.SKY, el nivel desde la
;             fila 13, bóvedas y hornos, y sin brasas.
;   w3_hud    el nombre del mundo en el HUD (tras hud_init).
;   w3_juego  en cada frame, tras la cámara: las losas que se derrumban y los
;             carros de mineral.
;   w3_frame  en cada volcado (vid_flush): las franjas del parallax, la onda
;             de la lava y las brasas.
; vid_init apaga la IRQ y los sprites 32-47: hasta entonces la ventana no se
; puede cambiar de banco.
.include "hardware.s"
.include "volcan.inc"
.include "forjas.inc"
.include "nivel.inc"
.import niv_mt, cambia, snd_play, jug_dano
.importzp o_col, o_fil, o_sellos, y_vidas, y_suelo, y_wx, y_wy
.importzp sl
.import vc_lo, vc_hi, vc_x, v_w3, onda, franja, vid_celda, abre, pon_celda
.importzp niv_num
.importzp cam_x, v_lo, v_hi, c_fila, c_col, c_pal
.export w3_entra, w3_hud, w3_frame, w3_juego, w3_arq, w3_flecha
.import a_est, a_xl, a_xh, a_y, a_t, a_izq, y_mpack

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_BRASAS  = 8               ; sprites 40-47 (se prestan a la losa que cae)
OAM_BRASA = OAM_SHADOW + 40 * 5
S_FIN     = 40              ; los tiros y los carros, tras los enemigos, hasta aquí
OAM_CAE   = OAM_SHADOW + 40 * 5
N_CARROS  = 3
CARRO_REP = 40              ; frames entre un carro y el siguiente
TIRO_ALTO = 80              ; su borde de arriba, sobre el suelo de la plataforma
CAIDA     = 48              ; y de dónde sale el carro (la boca)
A_HERIDO  = 3               ; (actors.s)
A_APUNTA  = 5
Y_HUNDE   = 200             ; (y del mundo: la lava)
N_LOSAS   = 8
TIEMBLA   = 30              ; frames desde que se pisa hasta que cae
VUELVE    = 150             ; y los que tarda en volver
SALPICA   = 16              ; frames de la salpicadura en la lava
Y_LAVA    = 208             ; (línea de su borde de arriba al tocar la lava)
N_FONDO   = 14 * 64         ; celdas del fondo (filas 3-16)

.segment "OVL4"
.proc w3_entra
    ldx #0                  ; 0: el 3-1; 1: el 3-2
    lda niv_num
    cmp #2
    bne @cual
    inx
@cual:
    stx w3_forja
    lda niv_sky_l,x
    pha
    lda niv_sky_h,x
    tax
    pla
    jsr abre
    lda #0                  ; los tiles del fondo...
    jsr area
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area
    ldx w3_forja            ; el nivel, desde la fila 17 (col_t desde la 14:
    lda niv_vlo,x           ; la fila 7 de metatiles, línea 136); el 3-2, desde
    sta vc_lo               ; la 13 (la fila 5, línea 104)
    lda niv_vhi,x
    sta vc_hi
    lda niv_vx,x
    sta vc_x
    lda niv_ini,x           ; su trozo de la tabla del cielo
    sta w3_ini
    sta w3_i
    lda niv_fin,x
    sta w3_fin
    lda #0                  ; la tabla X, las 240 líneas a 0
    sta LS_LINE
    ldx #240
    stx LS_COUNT
    sta LS_LO
    sta LS_HI
    ldx #1
    stx LS_COUNT
    stx LS_CTRL
    sta w3_t
    sta w3_nub
    sta w3_nub+1
    sta ca_e
    sta cu_dada
    ldx #N_CARROS-1
@cr:sta cr_st,x
    lda cr_ini,x            ; (desacompasados)
    sta cr_t,x
    lda #0
    dex
    bpl @cr
    ldx #N_LOSAS-1
@l: sta ls_st,x
    sta ls_t,x
    dex
    bpl @l
    ldx #N_BRASAS-1
@b: lda br_ini,x
    sta br_y,x
    dex
    bpl @b
    sei
    lda #<irq_cielo
    sta IRQ_VEC
    lda #>irq_cielo
    sta IRQ_VEC+1
    lda #15                 ; el HUD, sobre negro
    sta VID_PAL_PTR
    lda #0
    sta VID_PAL_LO
    sta VID_PAL_HI
    ldx w3_ini
    lda cielo_l,x
    sta IRQ_LINEA
    lda #$03                ; fuera lo pendiente
    sta IRQ_STAT
    lda #IRQ_DE_LINEA
    sta IRQ_CTRL
    lda #$80
    sta v_w3
    cli
    rts
.endproc

; N_FONDO bytes del puerto desde la fila 3 (A = 0: tiles; AREA_ATTR: atributos).
.proc area
    sta v_hi
    lda #<(3 * 64)
    sta v_lo
    ldy #<N_FONDO
    ldx #>N_FONDO + 1
@c: lda PS_DATA
    jsr vid_celda
    inc v_lo
    bne @s
    inc v_hi
@s: dey
    bne @c
    dex
    bne @c
    rts
.endproc

.proc w3_hud
    lda #F_HUD2
    sta c_fila
    lda #1
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
    ldx #0
@t: lda txt_volcan,x
    beq @r
    jsr pon_celda           ; (conserva X)
    inc c_col
    inx
    bne @t
@r: rts
.endproc

; El color de fondo (el cielo), en la línea que toca. Sólo toca las paletas
; y los registros de la IRQ: el programa principal escribe las paletas
; únicamente en el VBLANK, donde no hay IRQ de línea.
.proc irq_cielo
    pha
    txa
    pha
    lda #15
    sta VID_PAL_PTR
    ldx w3_i
    lda cielo_lo,x
    sta VID_PAL_LO
    lda cielo_hi,x
    sta VID_PAL_HI
    inx
    cpx w3_fin
    bcc @n
    ldx w3_ini
@n: stx w3_i
    lda cielo_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; La tabla X: 24-47 las nubes (cam/8 y deriva), 48-103 el volcán (cam/4),
; 104-135 las murallas (cam/2), 136-223 el juego (cam) y 224-231 la lava, que
; tiembla (cam + onda). Va por delante del haz.
.proc w3_frame
    inc w3_t
    lda w3_t
    and #7
    bne @s
    inc w3_nub
    bne @s
    inc w3_nub+1
@s: lda cam_x+1
    lsr
    sta w3_m2+1
    lda cam_x
    ror
    sta w3_m2
    lda w3_m2+1
    lsr
    sta w3_m4+1
    lda w3_m2
    ror
    sta w3_m4
    lda #24
    sta LS_LINE
    lda w3_forja
    beq @volcan
    ldx w3_m4               ; el 3-2: bóvedas (cam/4), hornos (cam/2) y juego
    ldy w3_m4+1
    lda #32/8
    jsr franja
    ldx w3_m2
    ldy w3_m2+1
    lda #48/8
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #128/8
    jmp franja
@volcan:
    lda w3_m4+1
    lsr
    tay
    lda w3_m4
    ror                     ; cam / 8 + deriva
    clc
    adc w3_nub
    tax
    tya
    adc w3_nub+1
    and #$07
    tay
    lda #24/8
    jsr franja
    ldx w3_m4
    ldy w3_m4+1
    lda #56/8
    jsr franja
    ldx w3_m2
    ldy w3_m2+1
    lda #32/8
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #88/8
    jsr franja
    lda w3_t                ; la onda de calor: líneas 224-231
    lsr
    lsr
    and #31
    tax
    ldy #8
@w: lda onda,x
    bmi @neg
    clc
    adc cam_x
    sta LS_LO
    lda cam_x+1
    adc #0
    jmp @hi
@neg:
    clc
    adc cam_x
    sta LS_LO
    lda cam_x+1
    adc #$FF
    bpl @hi
    lda #0                  ; (en el borde izquierdo no se pasa de 0)
    sta LS_LO
@hi:and #$07
    sta LS_HI
    inx
    txa
    and #31
    tax
    dey
    bne @w
    ; las brasas suben (una línea o dos por frame) y se mecen
    lda ca_e                ; (sus sprites son de la losa que cae)
    beq @q
    rts
@q: ldx #N_BRASAS-1
@e: ldy br_oam,x
    txa
    and #1
    eor #$FF                ; A = -1 o -2
    clc
    adc br_y,x
    cmp #24
    bcs @ok
    lda #229
@ok:sta br_y,x
    sta OAM_BRASA + 1,y
    lsr
    lsr
    lsr
    stx w3_m4               ; (libre hasta el próximo frame)
    clc
    adc w3_m4
    and #31
    tax
    lda onda,x
    ldx w3_m4
    clc
    adc br_x,x
    sta OAM_BRASA,y
    lda #T_BRASA
    sta OAM_BRASA + 2,y
    lda #$0A                ; paleta s6 (brasas)
    sta OAM_BRASA + 3,y
    lda #0
    sta OAM_BRASA + 4,y
    dex
    bpl @e
    rts
.endproc

; Las losas de la lista del nivel (T_TRAMPA_DERRUMBE: columna y fila de la
; mitad izquierda). Al pisarla tiembla TIEMBLA frames (esté Yara encima o no),
; se quita del mapa y cae a la lava; a los VUELVE frames reaparece, si no hay
; nadie en su hueco.
.proc w3_juego
    lda sl                  ; (en el primer frame aún no se ha puesto)
    cmp #11
    bcs @s
    lda #11
    sta sl
@s: lda o_sellos            ; las 3 cuentas del nivel: una vida (una vez)
    cmp #7
    bne @c
    lda cu_dada
    bne @c
    inc cu_dada
    lda y_vidas
    cmp #9
    bcs @c
    inc y_vidas
    lda #FX_VIDA
    jsr snd_play
@c: lda #0
    sta l_k
    sta co_k
    lda ACT_LISTA
    beq @fin
    sta l_n
    ldy #1
@e: lda ACT_LISTA,y
    cmp #T_TRAMPA_DERRUMBE
    beq @losa
    cmp #T_TRAMPA_CARRO_I
    bcc @sig
    sta cr_tipo
    lda ACT_LISTA+1,y
    sta l_c
    lda ACT_LISTA+2,y
    sta l_f
    sty l_y
    jsr carro
    inc co_k
    ldy l_y
    jmp @sig
@losa:
    lda ACT_LISTA+1,y
    sta l_c
    lda ACT_LISTA+2,y
    sta l_f
    sty l_y
    jsr losa
    inc l_k
    ldy l_y
@sig:
    iny
    iny
    iny
    dec l_n
    bne @e
@fin:
    jmp caida
.endproc

.proc losa
    ldx l_k
    cpx #N_LOSAS
    bcs @r
    lda ls_st,x
    beq @entera
    cmp #1
    beq @tiembla
    dec ls_t,x              ; caída: a la espera
    bne @r
    jsr encima
    ldx l_k
    bcc @vuelve
    inc ls_t,x
@r: rts
@vuelve:
    lda #0
    sta ls_st,x
    lda #MT_W3_LOSA
    jmp pon
@entera:
    lda y_suelo             ; ¿de pie justo encima?
    beq @r
    lda l_f
    asl
    asl
    asl
    asl
    sec
    sbc #32
    cmp y_wy
    bne @r
    jsr encima
    bcc @r
    ldx l_k
    lda #1
    sta ls_st,x
    lda #TIEMBLA
    sta ls_t,x
    lda #FX_CLAVA
    jmp snd_play
@tiembla:
    dec ls_t,x
    beq @cae
    lda ls_t,x
    and #2
    beq @q
    lda #MT_W3_LOSA+2
    jmp pon
@q: lda #MT_W3_LOSA
    jmp pon
@cae:
    lda #2
    sta ls_st,x
    lda #VUELVE
    sta ls_t,x
    lda #1                  ; la caída, en sprites
    sta ca_e
    lda #0
    sta ca_t
    sta ca_x+1
    lda l_c
    ldx #4
@x: asl
    rol ca_x+1
    dex
    bne @x
    sta ca_x
    lda l_f
    asl
    asl
    asl
    asl
    clc
    adc #24
    sta ca_y
    lda #FX_PUERTA
    jsr snd_play
    lda #0                  ; y fuera del mapa
    ; (sigue)
.endproc

; Pone la losa (l_c, l_f): A = su metatile izquierdo (0 = nada).
.proc pon
    sta l_mt
    ldx l_c
    ldy l_f
    jsr niv_mt
    cmp l_mt
    beq @r
    lda l_c
    sta o_col
    lda l_f
    sta o_fil
    lda l_mt
    jsr cambia
    inc o_col
    lda l_mt
    beq @d
    clc
    adc #1
@d: jsr cambia
@r: rts
.endproc

; C = 1: el centro de Yara está sobre las dos columnas de la losa (con 3 px de
; margen a cada lado).
.proc encima
    lda l_c
    lsr
    lsr
    lsr
    lsr
    sta l_mt                ; (l_mt: la columna * 16, alto)
    lda y_wx
    clc
    adc #8+3
    tax
    lda y_wx+1
    adc #0
    tay
    lda l_c
    asl
    asl
    asl
    asl
    sta ca_sx               ; (libre hasta caida)
    txa
    sec
    sbc ca_sx
    tax
    tya
    sbc l_mt
    bne @no
    cpx #32+6
    bcs @no
    sec
    rts
@no:clc
    rts
.endproc

; Los 8 sprites de la losa que cae (o de su salpicadura).
.proc caida
    lda ca_e
    bne @hay
    rts
@hay:
    lda ca_x
    sec
    sbc cam_x
    sta ca_sx
    lda ca_x+1
    sbc cam_x+1
    sta ca_sx+1
    lda ca_e
    cmp #1
    bne @salpica
    inc ca_t                ; cae cada vez más deprisa
    lda ca_t
    lsr
    lsr
    clc
    adc ca_y
    sta ca_y
    cmp #Y_LAVA
    bcc @dibuja
    lda #2
    sta ca_e
    lda #SALPICA
    sta ca_t
    bne @dibuja
@salpica:
    dec ca_t
    bne @dibuja
    lda #0                  ; fin: fuera los sprites
    sta ca_e
    ldx #7*5
@o: lda #SPR_OFF
    sta OAM_CAE+1,x
    txa
    sec
    sbc #5
    tax
    bcs @o
@r: rts
@dibuja:
    ldx #7
@s: stx l_k
    ldy br_oam,x
    lda ca_e
    cmp #2
    beq @gota
    txa                     ; 4 x 2 sprites de 8 x 8
    and #3
    asl
    asl
    asl
    sta l_mt
    lda #$01                ; paleta s1 (bronce)
    sta OAM_CAE+3,y
    txa
    clc
    adc #T_LOSA_S
    sta OAM_CAE+2,y
    txa
    and #4
    asl
    clc
    adc ca_y
    jmp @pos
@gota:
    txa
    asl
    asl
    sta l_mt
    lda #$0A                ; brasas
    sta OAM_CAE+3,y
    lda #T_BRASA
    sta OAM_CAE+2,y
    txa                     ; suben y vuelven a caer
    and #3
    clc
    adc ca_t
    tax
    lda #Y_LAVA+8
    sec
    sbc salto,x
    ldx l_k
@pos:
    sta OAM_CAE+1,y
    lda ca_sx
    clc
    adc l_mt
    sta OAM_CAE,y
    lda ca_sx+1
    adc #0
    beq @dentro
    cmp #1
    bne @fuera
    lda OAM_CAE,y
    cmp #64
    bcs @fuera
    lda OAM_CAE+3,y
    ora #SPR_X8
    sta OAM_CAE+3,y
    bne @dentro
@fuera:
    lda #SPR_OFF
    sta OAM_CAE+1,y
@dentro:
    lda #0
    sta OAM_CAE+4,y
    ldx l_k
    dex
    bmi @fin
    jmp @s
@fin:
    rts
.endproc

;
; Los carros de mineral (columna y fila del suelo sobre el que caen). Encima de
; cada sitio cuelga un tiro, y por él sale un carro tras otro, pase lo que
; pase: cae a la plataforma, rueda hacia su lado (más deprisa cuesta abajo;
; Yara corre a 1,75) y, sin suelo, a la lava; contra una subida, se rompe.
; Tocarlo cuesta un corazón (se salta, o se rueda). Estados: 0 entre uno y
; otro, 1 rueda, 2 cae a la lava, 3 se rompe, 4 sale del tiro.
.proc carro
    ldx co_k
    cpx #N_CARROS
    bcc @v
    rts
@v: jsr tiro
    ldx co_k
    lda cr_st,x
    beq @espera
    cmp #1
    beq @rueda
    cmp #2
    bne @no2
    jmp caer
@no2:
    cmp #3
    bne @sale_del_tiro
    dec cr_t,x
    beq @fin
    jmp pedazos
@fin:
    jmp acaba
@sale_del_tiro:
    jmp baja
@espera:
    lda cr_t,x
    beq @listo
    dec cr_t,x
    rts
@listo:
    lda l_c                 ; x = columna * 16 + 8 (el centro)
    lsr
    lsr
    lsr
    lsr
    sta cr_xh,x
    lda l_c
    asl
    asl
    asl
    asl
    ora #8
    sta cr_xl,x
    lda l_f                 ; y = en la boca del tiro
    asl
    asl
    asl
    asl
    sec
    sbc #CAIDA
    sta cr_y,x
    lda #4
    sta cr_st,x
    rts
@rueda:
    jsr avanza
    jsr suelo
    ldx co_k
    bcc @cae
    sec                     ; A = cuánto baja el suelo
    sbc cr_y,x
    bcc @choca              ; sube: contra la subida
    cmp #9
    bcs @cae                ; un escalón: al aire
    tay
    clc
    adc cr_y,x
    sta cr_y,x
    lda #2
    cpy #0
    beq @v2
    lda #3                  ; cuesta abajo
@v2:sta cr_v,x
    jsr golpea
    jmp dibuja_carro
@cae:
    lda #2
    sta cr_st,x
    lda #0
    sta cr_t,x
    lda #1                  ; (al aire casi no avanza: que no salte el pozo)
    sta cr_v,x
    jmp dibuja_carro
@choca:
    lda #3
    sta cr_st,x
    lda #16
    sta cr_t,x
    lda #FX_CLAVA
    jsr snd_play
    jmp pedazos
.endproc

; Del tiro a la plataforma.
.proc baja
    inc cr_t,x
    lda cr_t,x
    lsr
    lsr
    clc
    adc cr_y,x
    sta cr_y,x
    lda l_f
    asl
    asl
    asl
    asl
    cmp cr_y,x
    beq @toca
    bcs @aire
@toca:
    sta cr_y,x
    lda #1
    sta cr_st,x
    lda #2
    sta cr_v,x
    jsr sitio               ; (suena si se ve)
    bcc @aire
    lda #FX_RUEDA
    jsr snd_play
@aire:
    ldx co_k
    jsr golpea
    jmp dibuja_carro
.endproc

; El tiro de este carro: 4 sprites al doble (los de los carros 0 y 2, los mismos).
.proc tiro
    lda l_c                 ; x = columna * 16 - 8
    sta ca_sx
    lda #0
    ldx #4
@x: asl ca_sx
    rol
    dex
    bne @x
    tax
    lda ca_sx
    sec
    sbc #8
    sta ca_sx
    txa
    sbc #0
    tax
    lda ca_sx
    sec
    sbc cam_x
    sta ca_sx
    txa
    sbc cam_x+1
    sta ca_sx+1
    jsr se_ve
    bcc @no
    lda l_f
    asl
    asl
    asl
    asl
    sec
    sbc #TIRO_ALTO - 24     ; (+24: en la pantalla)
    sta cr_py
    ldx #0
@s: stx cr_i
    jsr toma
    bcc @no
    lda cr_i
    lsr
    clc
    adc #T_TIRO
    sta OAM_SHADOW+2,y
    ldx cr_i
    txa
    txa
    and #2
    asl
    asl
    asl
    clc
    adc cr_py
    sta OAM_SHADOW+1,y
    lda #0
    sta OAM_SHADOW+4,y
    txa
    and #1
    asl
    asl
    asl
    asl
    ldx #$01 | SCALE2X      ; paleta s1, al doble
    pha
    lda cr_i
    lsr
    pla
    bcc @f
    ldx #$01 | SCALE2X | FLIP_X
@f: jsr pon_x
    ldx cr_i
    inx
    cpx #4
    bne @s
@no:rts
.endproc

; C = 1: con ca_sx (X en pantalla) se ve algo en 32 px de ancho.
.proc se_ve
    lda ca_sx+1
    beq @si
    cmp #1
    bne @izq
    lda ca_sx
    cmp #64
    bcc @si
@no:clc
    rts
@izq:
    cmp #$FF
    bne @no
    lda ca_sx
    cmp #<(-31)
    bcc @no
@si:sec
    rts
.endproc

.proc caer
    jsr avanza
    inc cr_t,x
    lda cr_t,x
    lsr
    lsr
    clc
    adc cr_y,x
    sta cr_y,x
    cmp #Y_HUNDE
    bcs acaba
    jsr golpea
    jmp dibuja_carro
.endproc

; El carro X se acabó: otro dentro de un rato.
.proc acaba
    ldx co_k
    lda #0
    sta cr_st,x
    lda #CARRO_REP
    sta cr_t,x
    rts
.endproc

; x += o -= cr_v.
.proc avanza
    ldx co_k
    lda cr_tipo
    cmp #T_TRAMPA_CARRO_D
    beq @d
    lda cr_xl,x
    sec
    sbc cr_v,x
    sta cr_xl,x
    bcs @r
    dec cr_xh,x
    rts
@d: lda cr_xl,x
    clc
    adc cr_v,x
    sta cr_xl,x
    bcc @r
    inc cr_xh,x
@r: rts
.endproc

; El suelo bajo el centro del carro co_k: C = 1 y A = su Y; C = 0, no hay.
.proc suelo
    ldx co_k
    lda cr_xl,x             ; columna = x / 16
    sta su_x
    lda cr_xh,x
    sta su_c
    lda cr_xl,x
    ldy #4
@c: lsr su_c
    ror
    dey
    bne @c
    sta su_c
    lda cr_y,x              ; desde la fila de 12 px por encima
    sec
    sbc #12
    lsr
    lsr
    lsr
    lsr
    sta su_f
    lda #3
    sta su_n
@f: ldx su_c
    ldy su_f
    cpy #FILAS_MT
    bcs @no
    jsr niv_mt
    cmp #MT_RAMPA
    bcs @rampa
    tax
    lda MTT_PROP,x
    and #P_SOLIDO|P_ARRIBA
    beq @sig
    lda #0
    beq @y
@rampa:
    sbc #MT_RAMPA           ; (C = 1) k: 0 16-h, 1 8-h, 2 h, 3 8+h
    tay
    lda su_x
    and #$0F
    lsr
    cpy #2
    bcs @baja
    eor #$FF                ; 16-h u 8-h
    sec
    adc ramp_b,y
    jmp @y
@baja:
    clc
    adc ramp_b,y
@y: sta su_x                ; (ya no hace falta)
    lda su_f
    asl
    asl
    asl
    asl
    clc
    adc su_x
    sec
    rts
@sig:
    inc su_f
    dec su_n
    bne @f
@no:clc
    rts
ramp_b: .byte 16, 8, 0, 8
.endproc

; ¿Toca a Yara? (a menos de 14 px de su centro y con los pies bajo su borde).
.proc golpea
    ldx co_k
    lda cr_xl,x             ; (x del carro - x de Yara) + 6, de 0 a 27:
    clc                     ; a menos de 14 px de su centro
    adc #6
    tay
    lda cr_xh,x
    adc #0
    sta su_c
    tya
    sec
    sbc y_wx
    tay
    lda su_c
    sbc y_wx+1
    bne @r
    cpy #28
    bcc @x
    rts
@x: lda cr_y,x
    sec
    sbc #41
    cmp y_wy
    bcs @r                  ; pies por encima de la carga: la salta
    lda cr_y,x
    sec
    sbc #5
    cmp y_wy
    bcc @r                  ; Yara por debajo
    lda cr_tipo
    cmp #T_TRAMPA_CARRO_I
    beq @i
    lda #0                  ; la empuja hacia donde va
    jsr jug_dano
    ldx co_k
    rts
@i: lda #1
    jsr jug_dano
    ldx co_k
@r: rts
.endproc

; ca_sx = X en pantalla de la esquina del carro, ca_y = su Y; Y = OAM del primero.
.proc sitio
    ldx co_k
    lda cr_xl,x
    sec
    sbc #12
    sta ca_sx
    lda cr_xh,x
    sbc #0
    sta ca_sx+1
    lda ca_sx
    sec
    sbc cam_x
    sta ca_sx
    lda ca_sx+1
    sbc cam_x+1
    sta ca_sx+1
    jsr se_ve               ; fuera de la pantalla no toca los sprites
    bcs @ve                 ; (los carros 0 y 2 los comparten)
    rts
@ve:
    lda cr_y,x
    clc
    adc #8                  ; (+24 de la pantalla, -16 de alto)
    sta cr_py
    lda cr_xl,x             ; las ruedas
    and #8
    sta cr_rueda
    ldx #0
    sec
    rts
.endproc

.proc dibuja_carro
    jsr sitio
    bcc @no
@s: stx cr_i
    jsr toma
    bcc @no
    ldx cr_i
    cpx #3
    bcc @carga
    lda #$01                ; la caja: paleta s1
    sta cr_fl
    lda cr_rueda
    beq @t                  ; (patrones 3-5 o 6-8)
    txa
    clc
    adc #3
    tax
@t: txa
    clc
    adc #T_CARRO
    sta OAM_SHADOW+2,y
    lda cr_py
    clc
    adc #8
    bne @p
@carga:
    lda #$0A                ; la carga: la de las brasas
    sta cr_fl
    txa
    clc
    adc #T_CARRO
    sta OAM_SHADOW+2,y
    lda cr_py
@p: sta OAM_SHADOW+1,y
    lda #0
    sta OAM_SHADOW+4,y
    ldx cr_i
    lda por3,x
    ldx cr_fl
    jsr pon_x
    ldx cr_i
    inx
    cpx #6
    bne @s
@no:rts
.endproc

; Roto: los 6 sprites, en ascuas que saltan.
.proc pedazos
    jsr sitio
    bcc @no
@s: stx cr_i
    stx cr_fl
    jsr toma
    bcc @no
    ldx co_k
    lda cr_t,x              ; 16..1
    sta cr_rueda
    lda cr_i
    and #3
    clc
    adc cr_rueda
    tax
    lda cr_py
    clc
    adc #12
    sec
    sbc salto,x
    sta OAM_SHADOW+1,y
    lda #T_BRASA
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    lda #16                 ; se abren según pasan los frames
    sec
    sbc cr_rueda
    ldx cr_i
    cpx #3
    bcs @der
    eor #$FF
@der:
    clc
    adc por3,x
    clc
    adc #4
    ldx #$0A
    jsr pon_x
    ldx cr_i
    inx
    cpx #6
    bne @s
@no:rts
.endproc

; ---------------------------------------------------------------------------
; El Arquero de las murallas (actor X): el comportamiento es el del arquero de
; siempre (actors.s); aquí, su dibujo, sprite a sprite y cada uno con su paleta.
.proc w3_arq
    lda a_est,x
    cmp #A_HERIDO           ; parpadea
    bne @v
    lda a_t,x
    and #2
    beq @v
    rts
@v: ldy #AQ_ESPERA
    lda y_mpack             ; muriendo Yara: sus otros cuadros están pisados
    bne @f
    lda a_est,x
    cmp #A_APUNTA
    bne @a
    ldy #AQ_TENSA
    bne @f
@a: lda a_t,x               ; recién disparado (la espera, de 100)
    cmp #88
    bcc @f
    ldy #AQ_SUELTA
@f: sty ar_o
    jsr actor_en_x
    lda arq_t,y
    sta ar_n
    iny
    sty ar_o
@s: jsr toma
    bcc @fin
    ldx ar_o
    lda arq_t+1,x
    clc
    adc cr_py
    sta OAM_SHADOW+1,y
    lda arq_t+2,x
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    lda arq_t+3,x
    sta ar_fl
    lda arq_t,x
    ldx ar_izq
    beq @d
    sta ar_dx               ; en espejo: 8 - dx
    lda ar_fl
    eor #FLIP_X
    sta ar_fl
    lda #8
    sec
    sbc ar_dx
@d: jsr pon_sx
    lda ar_o
    clc
    adc #4
    sta ar_o
    dec ar_n
    bne @s
@fin:
    rts
.endproc

; Su flecha: el asta de siempre y una llama en la punta.
.proc w3_flecha
    jsr actor_en_x
    lda cr_py
    clc
    adc #24                 ; (la celda del asta, la 4.ª de su caja)
    sta cr_py
    lda #3                  ; el asta
    ldx ar_izq
    beq @d
    ora #FLIP_X
@d: sta ar_fl
    lda #48
    ldx #0
    jsr @uno
    lda #$0A                ; la llama (la brasa): en la punta
    sta ar_fl
    ldx #5
    lda ar_izq
    beq @p
    ldx #<-5
@p: lda #T_BRASA
    jsr @uno
    ldx #2                  ; y otra que titila detrás
    lda w3_t
    and #2
    beq @q
    dec cr_py
    ldx #<-1
@q: lda #T_BRASA
@uno:
    sta ar_n                ; (ar_n: el tile; X: dx)
    stx ar_dx
    jsr toma
    bcc @r
    lda cr_py
    sta OAM_SHADOW+1,y
    lda ar_n
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    lda ar_dx
    jmp pon_sx
@r: rts
.endproc

; El actor X: ca_sx = su X en pantalla, cr_py = su Y + 24, ar_izq.
.proc actor_en_x
    lda a_xl,x
    sec
    sbc cam_x
    sta ca_sx
    lda a_xh,x
    sbc cam_x+1
    sta ca_sx+1
    lda a_y,x
    clc
    adc #24
    sta cr_py
    lda a_izq,x
    sta ar_izq
    ldy ar_o
    rts
.endproc

; Sprite Y: X = ca_sx + A (con signo), FLAGS = ar_fl; fuera de la pantalla, apagado.
.proc pon_sx
    ldx #0
    cmp #$80
    bcc @p
    dex
@p: clc
    adc ca_sx
    sta OAM_SHADOW,y
    txa
    adc ca_sx+1
    beq @dentro
    cmp #1
    bne @fuera
    lda OAM_SHADOW,y
    cmp #64
    bcs @fuera
    lda ar_fl
    ora #SPR_X8
    sta OAM_SHADOW+3,y
    rts
@dentro:
    lda ar_fl
    sta OAM_SHADOW+3,y
    rts
@fuera:
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    rts
.endproc

arq_t: ARQ_CUADROS

; C = 1: Y = 5 * el siguiente sprite libre (tras los enemigos).
.proc toma
    lda sl
    cmp #S_FIN
    bcs @no
    inc sl
    sta su_n                ; (su_n: libre aquí)
    asl
    asl
    adc su_n
    tay
    sec
    rts
@no:clc
    rts
.endproc

; A = desplazamiento en X (sin signo) desde ca_sx, X = FLAGS, Y = 5 * sprite:
; pone X y FLAGS, o lo apaga si cae fuera.
.proc pon_x
    clc
    adc ca_sx
    sta OAM_SHADOW,y
    lda ca_sx+1
    adc #0
    beq @dentro
    cmp #1
    bne @fuera
    lda OAM_SHADOW,y
    cmp #64
    bcs @fuera
    txa
    ora #SPR_X8
    sta OAM_SHADOW+3,y
    rts
@dentro:
    txa
    sta OAM_SHADOW+3,y
    rts
@fuera:
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    rts
.endproc

por3:  .byte 0, 8, 16, 0, 8, 16
cr_ini: .byte 20, 1, 70
salto: .byte 0, 4, 8, 11, 14, 16, 18, 19, 20, 20, 19, 18, 16, 14, 11, 8, 4, 2, 0

cielo_l:  CIELO_LINEAS
          CIELO2_LINEAS
cielo_lo: CIELO_LO
          CIELO2_LO
cielo_hi: CIELO_HI
          CIELO2_HI
niv_ini:  .byte 0, N_CIELO              ; por nivel (3-1, 3-2)
niv_fin:  .byte N_CIELO, N_CIELO + N_CIELO2
niv_vlo:  .byte <(17 * 64), <(13 * 64)
niv_vhi:  .byte >(17 * 64), >(13 * 64)
niv_vx:   .byte 14, 10
niv_sky_l: .byte <n_sky, <n_sky2
niv_sky_h: .byte >n_sky, >n_sky2
br_x:   .byte 14, 250, 66, 180, 112, 34, 220, 146
br_ini: .byte 200, 60, 130, 220, 96, 170, 40, 150
br_oam: .repeat N_BRASAS, i
        .byte i * 5
        .endrepeat
n_sky:      .byte "W3.SKY", 0
n_sky2:     .byte "W3B.SKY", 0
txt_volcan: .byte " VOLCAN 3- ", 0  ; (el último, para la paleta del dígito)

; Las variables, también en la ventana (en la RAM no quedan): w3_entra las
; pone a cero o las escribe antes de usarlas.
w3_i:    .res 1             ; (IRQ) el próximo cambio del cielo
w3_ini:  .res 1             ; y el primero y el que sigue al último del nivel
w3_fin:  .res 1
w3_forja: .res 1            ; 1: el 3-2
w3_t:    .res 1             ; frames
w3_nub:  .res 2             ; deriva de las nubes
w3_m2:   .res 2             ; cam / 2
w3_m4:   .res 2             ; cam / 4
br_y:    .res N_BRASAS
ls_st:   .res N_LOSAS       ; por losa: 0 entera, 1 tiembla, 2 caída
ls_t:    .res N_LOSAS       ; y los frames que le quedan
l_k:     .res 1             ; la losa en curso: número, columna y fila
l_c:     .res 1
l_f:     .res 1
l_n:     .res 1             ; entradas de la lista que quedan, y por cuál va
l_y:     .res 1
l_mt:    .res 1
ca_e:    .res 1             ; la que cae: 0 ninguna, 1 cae, 2 salpica
ca_t:    .res 1
ca_x:    .res 2             ; X en el mundo, Y en pantalla
ca_y:    .res 1
ca_sx:   .res 2
co_k:    .res 1             ; el carro en curso
cr_tipo: .res 1
cr_st:   .res N_CARROS      ; por carro: estado, tiempo, X, Y y velocidad
cr_t:    .res N_CARROS
cr_xl:   .res N_CARROS
cr_xh:   .res N_CARROS
cr_y:    .res N_CARROS
cr_v:    .res N_CARROS
cr_py:   .res 1
cr_rueda: .res 1
cr_i:    .res 1
cr_fl:   .res 1
su_x:    .res 1
su_c:    .res 1
su_f:    .res 1
su_n:    .res 1
cu_dada: .res 1             ; la vida de las 3 cuentas, ya dada
ar_o:    .res 1             ; el arquero: por dónde va su cuadro
ar_n:    .res 1
ar_izq:  .res 1
ar_fl:   .res 1
ar_dx:   .res 1
