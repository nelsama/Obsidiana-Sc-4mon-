; Trampas del mundo 2 (colmillos de piedra, losa de presión y boca de dardos).
; Segundo módulo de la ventana de la PSRAM ($E000): su código (segmento OVL3)
; va en el banco BANCO_TRA y se ve sólo mientras w2_trampas (en la RAM) lo
; llama, cada frame desde act_frame; el de los enemigos (mundo2.s) es el
; banco BANCO_OVL, que es el que queda visto el resto del tiempo.
.include "hardware.s"
.include "nivel.inc"
.include "w2ene.inc"
.import vid_tiembla, niv_mt, cambia, snd_play, jug_dano, vid_spat_i, sal_inicia
.import a_tipo, a_ori, a_xf, a_t, a_est, a_izq, a_vx, a_y, a_xl, a_xh, a_yf, a_vy, a_vida, a_anim
.import w2e_ps, x5, sl_fin, cine_on, cine_joy, snd_pista
.importzp y_izq, y_resp_c, o_col, o_fil, y_suelo, y_wx, y_wy, k0, k1, k2, sl, sx, i, j_vida
.export w2_trampas, tr_init, w2_serp_piensa, w2_serp_dibuja
.export s_muerta, s_dx, s_dy, s_fl, s_n, s_base

MAX_ACT = 8
BUF_A = 18                  ; búferes de patrones de la cabeza (los del canal 0)
BUF_B = 87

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
tr_p2:    .res 1            ; ¿y la segunda?
tr_p1o2:  .res 1            ; ¿alguna de las dos?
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
s_muerta: .res 1            ; la Serpiente ya está vencida
s_cuadro: .res 1            ; cuadro de su cabeza que se ve ($FF = ninguno)
s_base:   .res 1            ; búfer de patrones visible
s_otro:   .res 1            ; y el que se llena
s_n:      .res 1            ; sprites de ese cuadro
s_dx:     .res 12           ; los sprites del cuadro que se ve
s_dy:     .res 12
s_fl:     .res 12
s_tx:     .res 1            ; adónde va la cabeza (X, Y de la esquina)
s_ty:     .res 1
s_sh:     .res 1            ; lo deprisa que va (se acerca 1/2^sh de lo que falta)
s_ax:     .res 2            ; cuerpo: acumulador y base
s_ay:     .res 2
s_k:      .res 1
s_w:      .res 1
s_by:     .res 1            ; Y de la base del cuerpo (más honda mientras sale del agua)
s_polvo:  .res 1            ; el polvo del impacto: frames que le quedan
s_px:     .res 1            ; y la X de la cabeza al caer
s_nx:     .res 1            ; el cuello
s_ny:     .res 1
s_ro:     .res 2            ; registro del cuadro (desplazamiento)
emb_x:    .res 1            ; X de la embestida

.code
; Nivel nuevo o vuelta a empezar: el reloj a cero y todas las bocas en espera.
.proc tr_init
    lda #0
    sta tr_ck
    sta s_muerta
    sta s_polvo
    sta cine_on
    lda #CUERPO_Y
    sta s_by
    lda #$FF
    sta s_cuadro
    lda #BUF_A
    sta s_base
    lda #BUF_B
    sta s_otro
    lda #0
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
;    en la lista; cada boca con la última losa): al pisar la losa (o su
;    gemela, a una baldosa a la derecha: la pone tools/nivel.py), la boca avisa
;    (el ojo en el oro, BOCA_AVISO frames), abre la mandíbula y suelta un dardo (una
;    flecha de las del arquero) a la altura del pecho: se esquiva agachada. La
;    losa no vuelve a disparar hasta que Yara sale de ella.
; Los cambios de metatile cuestan 8 celdas de VRAM cada uno: como mucho CUPO
; por frame (los que falten se hacen en los siguientes).
CICLO = 154
CUPO = 6
BOCA_AVISO = 16             ; frames con los ojos rojos antes del dardo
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
    cmp #T_TRAMPA_SERP
    bne @es
    jsr serp_nace
    jmp @vuelve
@es:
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
; Estados: 0 espera, 1 avisa (BOCA_AVISO), 2 dispara (14), 3 hecho (hasta que Yara baje).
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
    lda tr_pc               ; la segunda losa, a una baldosa de la primera
    clc
    adc #2
    sta tr_xc
    jsr pisa
    sta tr_p2
    ora tr_p
    sta tr_p1o2
    ldx tr_k
    lda dt_st,x
    bne @1
    lda tr_p1o2
    beq @sync
    lda #1
    sta dt_st,x
    lda #BOCA_AVISO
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
@3: lda tr_p1o2
    bne @sync
    lda #0
    sta dt_st,x
@sync:
    lda tr_p                ; las dos losas: arriba o pisada (cada una la suya)
    clc
    adc #MT_PLACA
    ldx tr_pc
    ldy tr_pf
    jsr tr_pon
    lda tr_p2
    clc
    adc #MT_PLACA
    ldx tr_pc
    inx
    inx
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
; 1 agrietada (40 frames desde que se pisa, esté Yara encima o no: hay que saltar
; deprisa; los últimos 20 parpadea, roja y de piedra, cada 2 frames); 2 desmoronándose
; (12 frames, en dos pasos, sin suelo: quien esté encima cae); 3 desaparecida (150
; frames, y hasta que Yara no esté sobre ella): el agua.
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
@ya:lda #2                  ; agrietada del todo: se desmorona, esté Yara encima o no
    sta ls_st,x
    lda #12
    sta ls_t,x
    bne @sync
@2: cmp #2
    bne @3
    dec ls_t,x
    bne @sync
    lda #3                  ; desmoronada: bajo el agua
    sta ls_st,x
    lda #150
    sta ls_t,x
    bne @sync
@3: dec ls_t,x              ; hundida: vuelve a subir si no hay nadie encima
    bne @sync
    jsr encima              ; (A = 0: sigue sobre ella)
    bne @vuelve
    inc ls_t,x              ; (se queda a la espera)
    bne @sync
@vuelve:
    lda #0
    sta ls_st,x
@sync:
    ldx tr_h                ; los dos metatiles: entera, agrietada (vibrando), en trozos o nada
    lda ls_st,x
    beq @e
    cmp #1
    beq @a
    cmp #2
    beq @c
    lda #0
    beq @s
@c: lda ls_t,x              ; 12..7: primer paso; 6..1: el segundo
    cmp #7
    lda #MT_HUNDE+4
    bcs @s
    lda #MT_HUNDE+6
    bne @s
@a: lda ls_t,x              ; parpadea los últimos 20 frames: alterna cada 2
    cmp #21
    lda #MT_HUNDE+2
    bcs @s
    lda ls_t,x
    and #2
    beq @s0
    lda #MT_HUNDE           ; (parpadea: roja y de piedra)
    bne @s
@s0:lda #MT_HUNDE+2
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

; ---------------------------------------------------------------------------
; La Serpiente de piedra (jefe del mundo 2): un actor T_SERP (a_xl = X de la
; esquina de la cabeza, a_y = su Y, a_est = S_*, a_t = tiempo, a_vida). La
; cabeza son 12 sprites de 8x8 (9 cuadros en W2.ENE: reposo, ataque y aturdida
; por 3 fases de daño); el cuerpo, 7 sprites de 16x16 (el mismo patrón al doble)
; en cadena desde la poza hasta el cuello. La arena es de una pantalla: la X del
; mundo es la de pantalla y cabe en un byte.
; Ciclo: acecha (sigue a Yara por arriba) -> atrás (abre la boca) -> embiste (cae
; sobre donde estaba Yara) -> clavada (aturdida: sólo ahora se la hiere) -> se
; retira. Sin vida: parpadea 90 frames y acaba el nivel.
AT_MAX   = 126                ; X más a la derecha donde aterriza aturdida (la poza empieza en 160)
SERP_MIN = 6                ; X más a la izquierda de la cabeza: llega a Yara pegada a la pared
SERP_X0  = 104              ; reposo
SERP_Y0  = 88
SERP_SUELO = 136            ; Y de la cabeza clavada en el suelo (160 - 24)
CUERPO_X = 176              ; base del cuerpo en la poza (esquina del primer segmento)
CUERPO_Y = 168
SURGE_X  = 154              ; erguida: el cuello (X + 22) cae sobre la base del cuerpo
SURGE_Y0 = 216              ; empieza bajo la pantalla, en la poza
SURGE_TOP = 40              ; y sube hasta aquí (la cabeza, alta)
PARED_COL = 0               ; la pared que cierra el regreso: columna, fila de abajo y altura
PARED_FIL = 9
PARED_ALTO = 6              ; hasta arriba del todo: ni con la lanza clavada de escalón se llega
PRES_X   = 64               ; X a la que llega Yara caminando
HUECO_X  = 80               ; X desde la que se acerca al hueco (la poza empieza en 160)

; (Cada frame, desde la lista del nivel: si no hay Serpiente ni está vencida,
; la crea.)
.proc serp_nace
    ldx #MAX_ACT-1
@v: lda a_tipo,x
    cmp #T_SERP
    beq @r
    dex
    bpl @v
    lda s_muerta
    bne @r
    ldx #MAX_ACT-1
@l: lda a_tipo,x
    beq @si
    dex
    bpl @l
@r: rts
@si:
    lda #T_SERP
    sta a_tipo,x
    lda #$FF
    sta a_ori,x
    lda #0
    sta a_xh,x
    sta a_xf,x
    sta a_yf,x
    sta a_vx,x
    sta a_vy,x
    sta a_anim,x
    lda #S_ACECHA
    sta a_est,x
    lda #1
    sta a_izq,x
    lda #SERP_X0
    sta a_xl,x
    lda #SERP_Y0
    sta a_y,x
    lda #80
    sta a_t,x
    lda j_vida              ; el daño se conserva si Yara pierde una vida
    beq @entera
    pha                     ; (herida: sigue la música del combate)
    txa
    pha
    lda #PISTA_SERPIENTE
    jsr snd_pista
    pla
    tax
    pla
    jmp @v2
@entera:
    jsr surge_ini           ; (con la vida entera, aparece de la poza)
    lda y_resp_c            ; 0: el nivel acaba de empezar y hay presentación
    bne @sin_pres           ; (si no, la pared ya está y Yara reaparece tras ella)
    lda #S_DORMIDA
    sta a_est,x
    lda #VIDA_SERP
    bne @v2
@sin_pres:
    txa                     ; (reaparece: otra vez la espera hasta que sube)
    pha
    lda #PISTA_SUSPENSO
    jsr snd_pista
    pla
    tax
    lda #1                  ; mientras sube, Yara quieta
    sta cine_on
    lda #0
    sta cine_joy
    sta y_izq               ; (reaparece mirando a la poza)
    lda #VIDA_SERP
@v2:sta a_vida,x
    lda #$FF
    sta s_cuadro
    rts
.endproc

; La Serpiente empieza a salir de la poza: quieta y oculta bajo el agua un rato.
.proc surge_ini
    lda #S_SURGE
    sta a_est,x
    lda #CUERPO_Y+48        ; (el cuerpo arranca bajo el agua)
    sta s_by
    lda #SURGE_X
    sta a_xl,x
    lda #SURGE_Y0
    sta a_y,x
    lda #60                 ; un rato quieta antes de que se oiga el temblor
    sta a_t,x
    lda #0
    sta a_vx,x
    sta a_vy,x
    sta a_yf,x
    lda #$FF
    sta s_cuadro
    rts
.endproc

; A = (destino A - actual k0) >> s_sh, con signo (aritmético).
.proc delta
    sec
    sbc k0
    sta k1
    lda #0
    sbc #0
    sta k2
    ldy s_sh
@l: lda k2
    cmp #$80
    ror k2
    ror k1
    dey
    bne @l
    lda k1
    rts
.endproc

; La cabeza (casilla X) un paso hacia (s_tx, s_ty).
.proc acerca
    lda a_xl,x
    sta k0
    lda s_tx
    jsr delta
    clc
    adc a_xl,x
    sta a_xl,x
    lda a_y,x
    sta k0
    lda s_ty
    jsr delta
    clc
    adc a_y,x
    sta a_y,x
    rts
.endproc

; s_tx = la X de la cabeza para quedar sobre Yara (SERP_MIN..130).
.proc sobre_yara
    lda y_wx+1
    bne @tope
    lda y_wx
    sec
    sbc #8
    bcc @min
    cmp #SERP_MIN
    bcs @a
@min:
    lda #SERP_MIN
@a: cmp #130
    bcc @s
@tope:
    lda #130
@s: sta s_tx
    rts
.endproc

; La fase de daño (0-2) según la vida (6-5, 4-3, 2-1).
.proc fase
    lda a_vida,x
    ldy #0
    cmp #5
    bcs @r
    iny
    cmp #3
    bcs @r
    iny
@r: tya
    rts
.endproc

.code
.proc w2_serp_piensa
    lda #BANCO_TRA
    sta BK_WIN_LO
    jsr serp_piensa
    lda #BANCO_OVL
    sta BK_WIN_LO
    rts
.endproc

.proc w2_serp_dibuja
    lda #BANCO_TRA
    sta BK_WIN_LO
    jsr serp_dibuja
    lda #BANCO_OVL
    sta BK_WIN_LO
    rts
.endproc

; El final de la Serpiente, en su banco (serpfin.s): desde las trampas.
.proc sf_piensa
    lda #BANCO_FIN
    sta BK_WIN_LO
    jsr SF_PIENSA
    lda #BANCO_TRA
    sta BK_WIN_LO
    rts
.endproc

.proc sf_dibuja
    lda #BANCO_FIN
    sta BK_WIN_LO
    jsr SF_DIBUJA
    lda #BANCO_TRA
    sta BK_WIN_LO
    rts
.endproc

.segment "OVL3"

.proc serp_piensa
    inc a_anim,x
    lda a_vy,x              ; (espera para contar otro golpe)
    beq @sv
    dec a_vy,x
@sv:lda a_est,x
    cmp #S_ATRAS
    bcc @acecha
    beq @atras
    cmp #S_CLAVADA
    bcs @ge
    jmp @embiste
@ge:bne @c2
    jmp @clavada
@c2:cmp #S_RETIRA
    bne @fin_p
    jmp @retira
@fin_p:
    cmp #S_SURGE
    bne @mu
    jmp @surge
@mu:cmp #S_ATURDE
    bne @mu2
    jmp @aturde
@mu2:cmp #S_DORMIDA
    bne @mu3
    jmp @dormida
@mu3:jmp sf_piensa           ; vencida: su final
@acecha:
    jsr sobre_yara
    lda a_anim,x            ; sube y baja: 8 alturas, una cada 8 frames
    lsr
    lsr
    lsr
    and #7
    tay
    lda bob,y
    clc
    adc #SERP_Y0
    sta s_ty
    lda #4
    sta s_sh
    jsr acerca
    dec a_t,x
    bne @r
    lda #S_ATRAS
    sta a_est,x
    jsr fase                ; más herida: más embestidas seguidas y avisa menos
    sta a_yf,x              ; (las que le quedan tras la primera: 0, 1 o 2)
    asl
    asl
    sta k0
    lda #22
    sec
    sbc k0
    sta a_t,x
@r: rts
@atras:
    lda #130
    sta s_tx
    lda #72
    sta s_ty
    lda #2
    sta s_sh
    jsr acerca
    dec a_t,x
    bne @r
    jsr sobre_yara          ; la embestida cae donde está Yara ahora
    lda #S_EMBISTE
    sta a_est,x
    lda #16
    sta a_t,x
    lda s_tx
    sta emb_x
    rts
@embiste:
    lda emb_x
    sta s_tx
    lda #SERP_SUELO
    sta s_ty
    lda #1
    sta s_sh
    jsr acerca
    dec a_t,x
    beq @falla
    lda a_y,x
    cmp #SERP_SUELO-3
    bcc @r
@falla:                     ; la embestida da en el suelo: no la clava
    lda #SERP_SUELO
    sta a_y,x
    lda #FX_GOLPE           ; (sin polvo: sólo sale cuando cae aturdida y tiembla el suelo)
    jsr snd_play
    ldx i
    lda a_yf,x
    beq @sale
    dec a_yf,x              ; otra embestida seguida: apunta de nuevo enseguida
    lda #S_ATRAS
    sta a_est,x
    lda #9
    sta a_t,x
    rts
@sale:
    lda #S_RETIRA
    sta a_est,x
    lda #20
    sta a_t,x
    rts
@aturde:                    ; se tambalea hacia arriba (a_t 26..14) y cae delante de Yara
    lda a_t,x
    cmp #26
    bne @a1
    lda y_wx+1              ; aterriza un poco más adelante que Yara (su cara, 16 px);
    bne @a0                 ; si está en la orilla del agua, a su lado: no flota sobre la poza
    lda y_wx
    clc
    adc #16
    bcs @a0
    cmp #AT_MAX
    bcc @a2
@a0:lda #AT_MAX
@a2:sta emb_x
@a1:lda emb_x
    sta s_tx
    lda a_t,x
    cmp #14
    bcc @cae
    lda #SERP_SUELO-30
    sta s_ty
    lda #2
    sta s_sh
    jsr acerca
    dec a_t,x
    rts
@cae:
    lda #SERP_SUELO
    sta s_ty
    lda #1
    sta s_sh
    jsr acerca
    dec a_t,x
    beq @clava
    lda a_y,x
    cmp #SERP_SUELO-3
    bcc @q
@clava:
    lda #SERP_SUELO
    sta a_y,x
    lda #S_CLAVADA
    sta a_est,x
    lda #100
    sta a_t,x
    lda #24                 ; no se la hiere hasta que se vea el golpe y el polvo
    sta a_vy,x
    lda #14                 ; el polvo del golpe, a los lados de la cabeza
    sta s_polvo
    lda a_xl,x
    sta s_px
    lda #22                 ; tiembla el suelo
    jsr vid_tiembla
    lda #FX_IMPACTO         ; y suena grave y pesado
    jmp snd_play
@q: rts
@clavada:
    dec a_t,x
    bne @q
    lda #S_RETIRA
    sta a_est,x
    lda #24
    sta a_t,x
    rts
@retira:
    lda #SERP_X0
    sta s_tx
    lda #SERP_Y0
    sta s_ty
    lda #3
    sta s_sh
    jsr acerca
    dec a_t,x
    bne @q
    lda #S_ACECHA
    sta a_est,x
    jsr fase
    tay
    lda t_acecha,y
    sta a_t,x               ; acecha menos cuanto más herida
    rts
@surge:
    lda a_y,x
    cmp #SURGE_TOP
    beq @arriba
    lda a_t,x
    beq @sube
    dec a_t,x
    bne @q2
    lda #FX_IMPACTO         ; empieza el temblor sordo
    jmp snd_play
@sube:
    lda a_vx,x              ; la cabeza asoma sobre el agua: Yara se queda quieta mirándola
    beq @sbv
    lda a_y,x
    cmp #SURGE_Y0-18
    bcs @sbv
    lda #1
    sta cine_on
    lda #0
    sta cine_joy
    sta y_izq
    sta a_vx,x
@sbv:dec a_y,x
    lda a_y,x               ; la base del cuerpo sigue al cuello a 112 px, entre
    cmp #96                 ; la poza honda (216) y su sitio (168)
    bcs @honda
    clc
    adc #120
    cmp #CUERPO_Y
    bcs @bz
    lda #CUERPO_Y
    bne @bz
@honda:
    lda #CUERPO_Y+48
@bz:sta s_by
    lda a_y,x
    cmp #SURGE_TOP
    beq @tope
    lda a_anim,x            ; mientras sube, el suelo retumba
    and #7
    bne @q2
    lda #8
    jmp vid_tiembla
@tope:
    lda #90                 ; erguida, quieta, un momento
    sta a_t,x
    lda #22
    jsr vid_tiembla
    lda #FX_IMPACTO
    jmp snd_play
@arriba:
    dec a_t,x
    bne @q2
    lda #S_ACECHA           ; y ataca
    sta a_est,x
    lda #30
    sta a_t,x
    lda #0                  ; y Yara vuelve a ser de quien juega
    sta cine_on
    lda #PISTA_SERPIENTE    ; y empieza la música del combate
    jsr snd_pista
    ldx i
@q2:rts
@dormida:                   ; la presentación (a_vx = el paso)
    lda a_vx,x
    bne @d1
    lda #1                  ; 0: espera a que acabe el fundido y entra caminando
    sta cine_on
    lda #0
    sta cine_joy
    lda a_t,x
    beq @camina
    dec a_t,x
    rts
@camina:
    lda #J_RIGHT
    sta cine_joy
    lda y_wx
    cmp #PRES_X
    bcc @e0
    lda #0
    sta cine_joy
    lda #24
    sta a_t,x
    inc a_vx,x
    rts
@e0: rts
@d1:cmp #1
    bne @d2
    dec a_t,x               ; 1: se detiene un momento...
    bne @e1
    lda #1                  ; ...y detrás, de golpe, sale la pared: se vuelve a mirarla
    sta y_izq
    sta a_t,x
    lda #0
    sta a_yf,x
    inc a_vx,x
    rts
@e1: rts
@d2:cmp #2
    bne @d3
    dec a_t,x               ; 2: la pared sube, un sillar cada 14 frames
    bne @e2
    lda #PARED_FIL
    sec
    sbc a_yf,x
    sta o_fil
    lda #PARED_COL
    sta o_col
    lda #MT_SILLAR_TOPE
    jsr cambia
    ldx i
    lda a_yf,x
    beq @sin_ab
    lda #PARED_FIL+1
    sec
    sbc a_yf,x
    sta o_fil
    lda #PARED_COL
    sta o_col
    lda #MT_SILLAR
    jsr cambia
    ldx i
@sin_ab:
    lda #10
    jsr vid_tiembla
    lda #FX_GOLPE
    jsr snd_play
    ldx i
    inc a_yf,x
    lda a_yf,x
    cmp #PARED_ALTO
    bcs @d2f
    lda #8
    sta a_t,x
    rts
@d2f:
    lda #40
    sta a_t,x
    inc a_vx,x
    rts
@e2: rts
@d3:cmp #3
    bne @d4
    dec a_t,x               ; 3: acaba de subir y Yara ya puede moverse
    bne @e3
    lda #PARED_COL+2        ; si pierde una vida, reaparece de este lado
    sta y_resp_c
    lda #0
    sta cine_on
    inc a_vx,x
    rts
@e3: rts
@d4:cmp #4
    bne @e4
    lda y_wx                ; 4: espera a que se acerque al hueco
    cmp #HUECO_X
    bcc @e4
    jsr surge_ini           ; la Serpiente empieza a salir ya, y Yara aún es de quien
    lda #0                  ; juega: la CPU la frena cuando asoma la cabeza
    sta a_t,x
    lda #1
    sta a_vx,x              ; (en SURGE, a_vx = 1: Yara todavía se mueve)
    lda #16
    jsr vid_tiembla         ; el agua retumba
    lda #FX_IMPACTO
    jsr snd_play
    ldx i
    rts
@e4: rts
.endproc

bob: .byte 0, 2, 4, 6, 6, 4, 2, 0
t_acecha: .byte 40, 30, 20          ; frames que acecha antes de atacar, por fase
pose_est: .byte 0, 1, 1, 0, 2, 0, 2, 0, 1, 0       ; cuadro de la cabeza (pose) por estado (8: cae; 9: dormida)
serp_reg: W2E_SERP_REG

; Dibuja la Serpiente (X = i, sx = su X en pantalla).
.proc serp_dibuja
    lda a_est,x
    cmp #S_MUERE
    bne @ok
    jmp sf_dibuja
@ok:
    jsr polvo
    ldx i
    ldy a_est,x             ; cuadro: pose * 3 + fase
    lda pose_est,y
    sta k0
    asl
    clc
    adc k0
    sta k0
    jsr fase
    clc
    adc k0
    cmp s_cuadro
    beq @d
    jsr pon_cuadro
    ldx i
@d: ; --- la cabeza: 12 sprites
    lda #0
    sta s_k
@h: lda sl
    cmp sl_fin
    bcs @cuerpo
    ldy s_k
    lda s_dx,y
    clc
    adc sx
    sta k0
    lda s_dy,y
    clc
    adc a_y,x
    bcs @yoff               ; (bajo la pantalla: no envolver hacia arriba)
    cmp #225                ; ni en la franja sin agua que tapa (232-239)
    bcc @yok
@yoff:
    lda #SPR_OFF
@yok:
    sta k1
    lda s_fl,y
    sta k2
    tya
    clc
    adc s_base
    sta s_ro
    ldx sl
    ldy x5,x
    lda k0
    sta OAM_X,y
    lda k1
    sta OAM_Y,y
    lda k2
    sta OAM_F,y
    lda s_ro
    sta OAM_T,y
    inc sl
    inc s_k
    ldx i
    lda s_k
    cmp s_n
    bcc @h
@cuerpo:
    ; --- el cuerpo: del pie (CUERPO_X, CUERPO_Y) al cuello (X + 20, Y + 8)
    lda a_anim,x            ; (la ola del cuerpo: un paso cada 4 frames)
    lsr
    lsr
    sta s_w
    lda a_xl,x
    clc
    adc #22
    sta s_nx
    lda a_y,x
    clc
    adc #8
    sta s_ny
    lda #0
    sta s_k
@s: inc s_k
    lda s_k
    cmp #8
    bcs @sal
    lda sl
    cmp sl_fin
    bcc @pon
@sal:
    jmp @fin
@pon:
    ; X = base + (cuello - base) * k / 8 (con signo, 16 bits)
    lda s_nx
    sec
    sbc #CUERPO_X
    sta k0
    lda #0
    sbc #0
    sta k1
    lda #0
    sta s_ax
    sta s_ax+1
    ldy s_k
@mx:clc
    lda s_ax
    adc k0
    sta s_ax
    lda s_ax+1
    adc k1
    sta s_ax+1
    dey
    bne @mx
    ldy #3
@sx:lda s_ax+1
    cmp #$80
    ror s_ax+1
    ror s_ax
    dey
    bne @sx
    lda s_ax
    clc
    adc #CUERPO_X
    sta k0                  ; X del segmento
    ; Y = base + (cuello - base) * subida[k] / 8
    lda s_ny
    sec
    sbc s_by
    sta k1
    lda #0
    sbc #0
    sta k2
    lda #0
    sta s_ay
    sta s_ay+1
    ldy s_k
    ldx subida-1,y
@my:clc
    lda s_ay
    adc k1
    sta s_ay
    lda s_ay+1
    adc k2
    sta s_ay+1
    dex
    bne @my
    ldy #3
@sy:lda s_ay+1
    cmp #$80
    ror s_ay+1
    ror s_ay
    dey
    bne @sy
    lda s_k                 ; ondula: +-3 px, desfasada por segmento
    asl
    clc
    adc s_k
    clc
    adc s_w
    and #15
    tay
    lda ola,y
    clc
    adc s_ay
    clc
    adc s_by
    clc
    adc #24                 ; (más las 24 líneas del HUD)
    sta k1
    cmp #217                ; (16 de alto: que no asome bajo el agua que tapa)
    bcs @abajo
    ldx sl
    ldy x5,x
    lda k0
    sta OAM_X,y
    lda k1
    sta OAM_Y,y
    lda s_k                 ; la punta de la cola (la 1.ª), y anillos alternos
    cmp #1
    bne @an
    lda #P_SERPC+2
    bne @pt
@an:lda s_k
    and #1
    clc
    adc #P_SERPC
@pt:sta OAM_T,y
    lda s_k
    and #1
    bne @fi
    lda #FL_SERPC
    bne @fl
@fi:lda #FL_SERPC2
@fl:sta OAM_F,y
    inc sl
    jmp @s
@abajo:
    jmp @s
@fin:
    ldx i
    rts
.endproc

ola: .byte 0, 1, 2, 3, 3, 3, 2, 1, 0, <-1, <-2, <-3, <-3, <-3, <-2, <-1
; El polvo del impacto: dos nubes (sprites 30 y 31, los del sol, que en esta
; arena no se usa) que se abren y suben; apagadas, fuera de la pantalla.
.proc polvo
    lda s_polvo
    beq @off
    dec s_polvo
    lda #14
    sec
    sbc s_polvo             ; edad 1..14
    sta k0
    lda s_px                ; izquierda: X de la cabeza - 4 - edad
    sec
    sbc #4
    sec
    sbc k0
    sta OAM_X + 30 * 5
    lda s_px                ; derecha: cabeza + 30 + edad
    clc
    adc #30
    clc
    adc k0
    sta OAM_X + 31 * 5
    lda k0
    lsr
    sta k1
    lda #168
    sec
    sbc k1
    sta OAM_Y + 30 * 5
    sta OAM_Y + 31 * 5
    lda k0
    cmp #8
    lda #P_POLVO
    bcc @p
    lda #P_POLVO+1
@p: sta OAM_T + 30 * 5
    sta OAM_T + 31 * 5
    lda #FL_POLVO
    sta OAM_F + 30 * 5
    sta OAM_F + 31 * 5
    rts
@off:
    lda #SPR_OFF
    sta OAM_Y + 30 * 5
    sta OAM_Y + 31 * 5
    rts
.endproc

subida: .byte 2, 3, 4, 5, 6, 7, 8      ; cuánto del camino en Y lleva el segmento k (de 8)

; Copia el cuadro A (0-8) de la cabeza al búfer que no se ve y lo hace visible.
.proc pon_cuadro
    sta s_cuadro
    asl
    tay
    lda serp_reg,y
    clc
    adc w2e_ps
    sta s_ro
    lda serp_reg+1,y
    adc w2e_ps+1
    sta s_ro+1
    lda w2e_ps+2
    adc #0
    sta s_ax                ; (3.er byte)
    lda s_ro
    sta PS_PTR0
    lda s_ro+1
    sta PS_PTR1
    lda s_ax
    sta PS_PTR2
    lda PS_DATA
    sta s_n
    ldx #0
@k: ; sprite X: dx, dy, FLAGS y su patrón (2 B), desde registro + 1 + 5 * X
    lda PS_DATA
    sta s_dx,x
    lda PS_DATA
    sta s_dy,x
    lda PS_DATA
    sta s_fl,x
    lda PS_DATA
    sta k0
    lda PS_DATA
    sta k1
    ; el patrón: w2e_ps + desplazamiento
    lda k0
    clc
    adc w2e_ps
    sta PS_PTR0
    lda k1
    adc w2e_ps+1
    sta PS_PTR1
    lda w2e_ps+2
    adc #0
    sta PS_PTR2
    txa
    clc
    adc s_otro
    stx s_k
    jsr vid_spat_i
    ldx s_k
    inx
    stx s_k
    cpx s_n
    bcs @fin
    ; el puerto, en el siguiente sprite: registro + 1 + 5 * X
    txa
    asl
    asl
    clc
    adc s_k                 ; (5 * X = 4 * X + X; X < 12: sin acarreo)
    adc #1
    clc
    adc s_ro
    sta PS_PTR0
    lda s_ro+1
    adc #0
    sta PS_PTR1
    lda s_ax
    adc #0
    sta PS_PTR2
    jmp @k
@fin:
    lda s_base
    ldx s_otro
    sta s_otro
    stx s_base
    rts
.endproc
