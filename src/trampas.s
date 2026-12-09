; Trampas del mundo 2 (colmillos de piedra, losa de presión y boca de dardos).
; Segundo módulo de la ventana de la PSRAM ($E000): su código (segmento OVL3)
; va en el banco BANCO_TRA y se ve sólo mientras w2_trampas (en la RAM) lo
; llama, cada frame desde act_frame; el de los enemigos (mundo2.s) es el
; banco BANCO_OVL, que es el que queda visto el resto del tiempo.
.include "hardware.s"
.include "nivel.inc"
.import niv_mt, cambia, snd_play, jug_dano
.import a_tipo, a_ori, a_xf, a_t, a_est, a_izq, a_vx, a_y, a_xl, a_xh, a_yf, a_vy
.importzp o_col, o_fil, y_suelo, y_wx, y_wy, k0, k1, k2
.export w2_trampas, tr_init

MAX_ACT = 8

.bss
tr_ck:    .res 1            ; reloj de las trampas (0-153)
tr_n:     .res 1            ; trampas de la lista que quedan por ver
tr_y:     .res 1            ; y por dónde va
tr_c:     .res 1            ; la trampa en curso: columna y fila (del suelo)
tr_f:     .res 1
tr_s:     .res 1            ; su estado (0 ocultos, 1 puntas, 2 medio, 3 fuera)
tr_g:     .res 1            ; hacia dónde empuja a Yara (1: a la izquierda)
tr_tipo:  .res 1            ; la trampa en curso: tipo
tr_k:     .res 1            ; boca de dardos por la que va (0-3)
tr_cupo:  .res 1            ; cambios de metatile que quedan este frame
tr_mt:    .res 1
tr_pc:    .res 1            ; la última losa de presión: columna y fila
tr_pf:    .res 1
tr_p:     .res 1            ; ¿la pisa Yara?
tr_b:     .res 1            ; metatile de la boca (esquina de arriba a la izquierda)
tr_i:     .res 1
dt_st:    .res 4            ; por boca: estado y tiempo
dt_t:     .res 4
tr_h:     .res 1            ; losa que se hunde por la que va (0-3)
tr_e:     .res 1            ; estalactita por la que va (0-3)
es_st:    .res 4            ; por estalactita: 0 colgada, 1 tiembla, 2 caída
es_t:     .res 4
ls_st:    .res 4            ; por losa: estado y tiempo
ls_t:     .res 4
tr_xc:    .res 1            ; lo que pisa se mira (pisa): columna, fila y ancho - 1
tr_xf:    .res 1
tr_xw:    .res 1
tr_l:     .res 1            ; el metatile que le toca a la celda de arriba (izq.)

.code
; Nivel nuevo o vuelta a empezar: el reloj a cero y todas las bocas en espera.
.proc tr_init
    lda #0
    sta tr_ck
    ldx #3
@z: sta dt_st,x
    sta dt_t,x
    sta ls_st,x
    sta ls_t,x
    sta es_st,x
    sta es_t,x
    dex
    bpl @z
    rts
.endproc

; Cada frame, desde act_frame (sólo en el mundo 2): pone el banco de las
; trampas en la ventana, las lleva y devuelve el de los enemigos.
.proc w2_trampas
    lda #BANCO_TRA
    sta BK_WIN_LO
    jsr tr_frame
    lda #BANCO_OVL
    sta BK_WIN_LO
    rts
.endproc

.segment "OVL3"

; Las trampas de la lista del nivel (tipo T_TRAMPA y siguientes: columna y fila),
; cada frame. Su estado se lee del mapa (el metatile), no se guarda, salvo el
; de las bocas de dardos.
;  - Colmillos de piedra (T_TRAMPA): dos sillares con ranuras (WW) de los que
;    salen colmillos en la celda de arriba. Ciclo fijo de 154 frames (cada par
;    con su desfase): ocultos 90, puntas 20 (aviso), fuera 44. Fuera hieren al
;    que pisa esas celdas.
;  - Losa de presión (T_TRAMPA_PLACA) y su boca (T_TRAMPA_BOCA, que va después
;    en la lista; cada boca con la última losa): al pisar la losa, la boca avisa
;    (el ojo en el oro, 30 frames), abre la mandíbula y suelta un dardo (una
;    flecha de las del arquero) a la altura del pecho: se esquiva agachada. La
;    losa no vuelve a disparar hasta que Yara sale de ella.
; Los cambios de metatile cuestan 8 celdas de VRAM cada uno: como mucho CUPO
; por frame (los que falten se hacen en los siguientes).
CICLO = 154
CUPO = 6
.proc tr_frame
    inc tr_ck
    lda tr_ck
    cmp #CICLO
    bcc @ok
    lda #0
    sta tr_ck
@ok:
    lda #CUPO
    sta tr_cupo
    lda #0
    sta tr_k
    sta tr_h
    sta tr_e
    lda ACT_LISTA
    beq @fin
    sta tr_n
    ldy #1
@e: lda ACT_LISTA,y
    cmp #T_TRAMPA
    bcc @sig
    sta tr_tipo
    lda ACT_LISTA+1,y
    sta tr_c
    lda ACT_LISTA+2,y
    sta tr_f
    sty tr_y
    lda tr_tipo
    cmp #T_TRAMPA_PLACA
    bcc @col
    beq @placa
    cmp #T_TRAMPA_HUNDE
    bcc @boca
    bne @est
    jsr hunde
    inc tr_h
    jmp @vuelve
@est:
    jsr estalactita
    inc tr_e
    jmp @vuelve
@placa:
    lda tr_c                ; la losa: se recuerda para su boca
    sta tr_pc
    lda tr_f
    sta tr_pf
    jmp @vuelve
@boca:
    jsr dardos
    inc tr_k
    jmp @vuelve
@col:
    jsr colmillos
@vuelve:
    ldy tr_y
@sig:
    iny
    iny
    iny
    dec tr_n
    bne @e
@fin:
    rts
.endproc

; Pone el metatile A en (X = columna, Y = fila) si no está ya, mientras quede
; cupo de celdas por frame.
.proc tr_pon
    sta tr_mt
    stx o_col
    sty o_fil
    jsr niv_mt
    cmp tr_mt
    beq @r
    lda tr_cupo
    beq @r
    dec tr_cupo
    lda tr_mt
    jmp cambia
@r: rts
.endproc

.proc colmillos
    lda tr_c                ; desfase: columna * 5 (mod 128)
    asl
    asl
    clc
    adc tr_c
    and #127
    clc
    adc tr_ck
    cmp #CICLO
    bcc @t
    sbc #CICLO
@t: ldx #0                  ; estado según el momento del ciclo
    cmp #90
    bcc @s
    inx
    cmp #110
    bcc @s
    inx
@s: stx tr_s
    txa                     ; ALTO4_I, ALTO16_I: de dos en dos (0 = aire)
    beq @l
    asl
    clc
    adc #MT_COLM
@l: sta tr_l
    ldx tr_c                ; la celda de arriba a la izquierda
    ldy tr_f
    dey
    jsr tr_pon
    lda tr_l                ; ...y a la derecha (el metatile siguiente)
    beq @r
    clc
    adc #1
@r: ldx tr_c
    inx
    ldy tr_f
    dey
    jsr tr_pon
@dano:
    lda tr_s                ; (puntas: sólo avisan)
    cmp #2
    bcc @fin
    lda tr_c                ; colx = columna * 16
    sta k0
    lda #0
    sta k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    lda y_wx                ; dx = Yara - colx: de -10 a 26 pisa los colmillos
    sec
    sbc k0
    sta k2
    lda y_wx+1
    sbc k1
    beq @pos
    cmp #$FF
    bne @fin
    lda k2
    cmp #246
    bcc @fin
    lda #1                  ; está a la izquierda: la empuja hacia allí
    bne @g
@pos:
    lda k2
    cmp #27
    bcs @fin
    cmp #8                  ; (su centro, dx + 8, antes del centro del par)
    lda #0
    bcs @g
    lda #1
@g: sta tr_g
@alt:
    lda tr_f                ; los pies de Yara (y_wy + 31) entre la punta de los
    asl                     ; colmillos (suelo - alto) y el suelo + 3
    asl
    asl
    asl
    sta k0                  ; y del suelo
    lda y_wy
    clc
    adc #31
    tay
    lda #16
    sta k1
    lda k0
    sec
    sbc k1                  ; punta
    sta k1
    cpy k1
    bcc @fin                ; por encima de las puntas
    lda k0
    clc
    adc #4
    sta k0
    cpy k0
    bcs @fin                ; ya por debajo del suelo
    lda tr_g
    jsr jug_dano
@fin:
    rts
.endproc

; ¿Está Yara de pie sobre la losa (tr_xc, tr_xf, de tr_xw + 1 columnas)? A = 1 sí, 0 no.
.proc pisa
    lda y_suelo
    beq @no
    lda y_wx                ; columna del centro de Yara
    clc
    adc #8
    sta k0
    lda y_wx+1
    adc #0
    sta k1
    ldx #4
@d: lsr k1
    ror k0
    dex
    bne @d
    lda k0
    sec
    sbc tr_xc
    cmp tr_xw
    beq @col
    bcs @no
@col:
    lda y_wy                ; los pies (y_wy + 32) a ras de la losa, 2 px arriba o abajo
    clc
    adc #32
    sta k1
    lda tr_xf
    asl
    asl
    asl
    asl
    sec
    sbc k1
    clc
    adc #2
    cmp #5
    bcs @no
    lda #1
    rts
@no:lda #0
    rts
.endproc

; La boca (tr_c, tr_f) de la pareja tr_k: sus tiempos, la losa y los 4 metatiles.
; Estados: 0 espera, 1 avisa (30), 2 dispara (14), 3 hecho (hasta que Yara baje).
.proc dardos
    ldx tr_k
    cpx #4
    bcc @v
    rts
@v: lda tr_pc
    sta tr_xc
    lda tr_pf
    sta tr_xf
    lda #0
    sta tr_xw
    jsr pisa
    sta tr_p
    ldx tr_k
    lda dt_st,x
    bne @1
    lda tr_p
    beq @sync
    lda #1
    sta dt_st,x
    lda #30
    sta dt_t,x
    bne @sync
@1: cmp #1
    bne @2
    dec dt_t,x
    bne @sync
    lda #2
    sta dt_st,x
    lda #14
    sta dt_t,x
    jsr dardo
    jmp @sync
@2: cmp #2
    bne @3
    dec dt_t,x
    bne @sync
    lda #3
    sta dt_st,x
    bne @sync
@3: lda tr_p
    bne @sync
    lda #0
    sta dt_st,x
@sync:
    ldx tr_k                ; la losa: arriba (espera) o pisada
    lda dt_st,x
    beq @pu
    lda #1
@pu:clc
    adc #MT_PLACA
    ldx tr_pc
    ldy tr_pf
    jsr tr_pon
    ldx tr_k                ; la boca: reposo, aviso o abierta
    lda dt_st,x
    cmp #3
    bcc @m
    lda #0
@m: cmp #2                  ; (disparando se sigue viendo como avisando)
    bcc @n
    lda #1
@n: asl
    asl
    clc
    adc #MT_BOCA
    sta tr_b
    lda #0
    sta tr_i
@c: lda tr_i
    and #1
    clc
    adc tr_c
    tax
    lda tr_i
    lsr
    clc
    adc tr_f
    tay
    lda tr_b
    clc
    adc tr_i
    jsr tr_pon
    inc tr_i
    lda tr_i
    cmp #4
    bne @c
    rts
.endproc

; La losa que se hunde (tr_c, tr_f; 2 columnas) de la tr_h. Estados: 0 entera;
; 1 agrietada (40 frames y hasta que Yara se baja de ella); 2 desaparecida
; (150 frames, y hasta que Yara no esté sobre ella): Yara cae al agua.
.proc hunde
    ldx tr_h
    cpx #4
    bcc @v
    rts
@v: lda tr_c
    sta tr_xc
    lda tr_f
    sta tr_xf
    lda #1
    sta tr_xw
    jsr pisa
    sta tr_p
    ldx tr_h
    lda ls_st,x
    bne @1
    lda tr_p                ; entera: se agrieta al pisarla
    beq @sync
    lda #1
    sta ls_st,x
    lda #40
    sta ls_t,x
    bne @sync
@1: cmp #1
    bne @2
    lda ls_t,x
    beq @ya
    dec ls_t,x
    jmp @sync
@ya:lda tr_p                ; agrietada del todo: se hunde cuando Yara se baja
    bne @sync
    lda #2
    sta ls_st,x
    lda #150
    sta ls_t,x
    bne @sync
@2: dec ls_t,x              ; hundida: vuelve a subir si no hay nadie encima
    bne @sync
    jsr encima              ; (A = 0: sigue sobre ella)
    bne @vuelve
    inc ls_t,x              ; (se queda a la espera)
    bne @sync
@vuelve:
    lda #0
    sta ls_st,x
@sync:
    ldx tr_h                ; los dos metatiles: entera, agrietada o nada
    lda ls_st,x
    beq @e
    cmp #1
    beq @a
    lda #0
    beq @s
@a: lda #MT_HUNDE+2
    bne @s
@e: lda #MT_HUNDE
@s: sta tr_l
    ldx tr_c
    ldy tr_f
    jsr tr_pon
    lda tr_l
    beq @d
    clc
    adc #1
@d: ldx tr_c
    inx
    ldy tr_f
    jsr tr_pon
    rts
.endproc

; ¿Está el centro de Yara sobre las dos columnas de la losa (tr_c)? A = 0 sí, 1 no.
.proc encima
    lda y_wx
    clc
    adc #8
    sta k0
    lda y_wx+1
    adc #0
    sta k1
    ldx #4
@d: lsr k1
    ror k0
    dex
    bne @d
    lda k0
    sec
    sbc tr_c
    cmp #2
    bcs @no
    lda #0
    rts
@no:lda #1
    rts
.endproc

; La estalactita (tr_c, tr_f = su metatile; un solo metatile de 16x16 que
; cuelga de una cornisa): cuelga hasta que Yara pasa por debajo, tiembla 24
; frames (parpadea en verde) y se suelta: deja el muñón y cae un clavo (un actor).
.proc estalactita
    ldx tr_e
    cpx #4
    bcc @v
    rts
@v: lda es_st,x
    cmp #2
    bcs @r                  ; ya caída
    cmp #1
    beq @tiembla
    jsr debajo
    bne @r
    ldx tr_e
    lda #1
    sta es_st,x
    lda #24
    sta es_t,x
@r: rts
@tiembla:
    dec es_t,x
    beq @suelta
    lda es_t,x
    and #2
    beq @n
    lda #MT_EST+1
    bne @p
@n: lda #MT_EST
@p: ldx tr_c
    ldy tr_f
    jmp tr_pon
@suelta:
    lda #2
    sta es_st,x
    lda #MT_EST+2
    ldx tr_c
    ldy tr_f
    jsr tr_pon
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #T_ESTAL
    sta a_tipo,y
    lda #$FF
    sta a_ori,y
    lda #0
    sta a_xf,y
    sta a_yf,y
    sta a_t,y
    sta a_est,y
    sta a_vy,y
    sta a_vx,y
    sta a_izq,y
    lda tr_f                ; arriba del clavo: 6 px bajo la cornisa (fila * 16 + 6)
    asl
    asl
    asl
    asl
    clc
    adc #6
    sta a_y,y
    lda tr_c                ; X = columna * 16
    sta k0
    lda #0
    sta k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    lda k0
    sta a_xl,y
    lda k1
    sta a_xh,y
    rts
.endproc

; ¿Pasa Yara bajo la estalactita (tr_c, tr_f)? A = 0 sí, 1 no: su centro a menos
; de 20 px del de ella y los pies por debajo de la punta.
.proc debajo
    lda tr_c
    sta k0
    lda #0
    sta k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    lda y_wx
    sec
    sbc k0
    sta k0
    lda y_wx+1
    sbc k1
    beq @p                  ; a su derecha: 0..19
    cmp #$FF
    bne @no
    lda k0                  ; a su izquierda: -20..-1
    cmp #<-20
    bcc @no
    bcs @y
@p: lda k0
    cmp #20
    bcs @no
@y: lda tr_f                ; los pies (y_wy + 32) por debajo de la punta (fila * 16 + 16)
    asl
    asl
    asl
    asl
    clc
    adc #16
    sta k1
    lda y_wy
    clc
    adc #32
    bcs @si
    cmp k1
    bcc @no
    beq @no
@si:lda #0
    rts
@no:lda #1
    rts
.endproc

; Suelta el dardo: una flecha recta hacia la izquierda desde la boca (tr_c, tr_f).
.proc dardo
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #T_FLECHA2
    sta a_tipo,y
    lda #$FF
    sta a_ori,y
    lda #0
    sta a_xf,y
    sta a_t,y
    sta a_est,y
    lda #1
    sta a_izq,y
    lda #<-48
    sta a_vx,y
    lda tr_f                ; la punta (a_y + 28) en la línea de la boca: fila * 16 + 20
    asl
    asl
    asl
    asl
    sec
    sbc #8
    sta a_y,y
    lda tr_c                ; X = columna * 16 - 8
    sta k0
    lda #0
    sta k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    asl k0
    rol k1
    lda k0
    sec
    sbc #8
    sta a_xl,y
    lda k1
    sbc #0
    sta a_xh,y
    lda #FX_FLECHA
    jmp snd_play
.endproc
