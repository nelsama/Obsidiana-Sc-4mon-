; Enemigos del mundo 2: el módulo se ejecuta en la ventana de la PSRAM ($E000,
; segmento OVL2). Va dentro del .BIN y carga_fondo (carga.s) lo copia allí al
; entrar a un nivel del templo; actors.s sólo lo llama en el mundo 2 (con los
; tipos T_W2 en adelante). Sus variables están en la BSS normal.
;
; Los cuadros (W2.ENE, tools/w2ene.py) están en la PSRAM. Cada cuadro tiene un
; registro (n, y por sprite dx, dy, FLAGS y dónde está su patrón); al cambiar de
; cuadro sus patrones se copian al búfer de sprites que no se está viendo
; (doble búfer, como el de Yara), como mucho LOTE por frame: mientras tanto se
; sigue viendo el cuadro anterior. Los registros se leen de la PSRAM. Hay dos
; canales (dos búferes dobles): caben a la vez dos entre escolta y bestias.
.include "hardware.s"
.include "w2ene.inc"
.include "nivel.inc"
.import vid_spat_i, prop, snd_play, jug_dano, y_agacha
.import mide, mira, mueve_x, mueve_y, anda, tope, px_act
.import a_tipo, a_est, a_xl, a_xh, a_xf, a_y, a_yf, a_vx, a_vy, a_t, a_ori, a_izq, a_dist, a_anim
.import x5, spr_x8, sl_fin, niv_mt, cambia
.importzp o_col, o_fil
.import w2e_ps
.importzp y_suelo, i, dist, dyab, yizq, k0, k1, k2, sx, sy, sl, px, py, cam_x, cam_cols, y_wx, y_wy, frames
.export w2_init, w2_piensa, w2_dibuja, w2_trampas

MAX_ACT = 8
A_PATRULLA = 0
A_ATACA    = 2              ; (el arquero: acaba de soltar la cuerda)
A_HERIDO   = 3
A_SACA     = 4              ; (el portador: coge otra antorcha)
A_APUNTA   = 5
; búferes de sprite de los dos canales, 18 patrones cada uno (en el mundo 2 no
; hay soldados ni perros)
BUF0A = 18
BUF0B = 87
BUF1A = 108
BUF1B = 131
LOTE = 6                    ; patrones por frame (17 de golpe: medio frame de CPU)
AGUA = 176                  ; línea del agua (Y del mundo)

.bss
c_tipo:   .res 2            ; de quién es el canal (0 = libre)
c_dueno:  .res 2            ; y en qué casilla está
c_visto:  .res 2            ; último frame en que se usó
c_cuadro: .res 2            ; cuadro que se ve ($FF = ninguno)
c_pend:   .res 2            ; el que se está copiando ($FF = ninguno)
c_kc:     .res 2            ; patrones ya copiados de ese
c_base:   .res 2            ; búfer visible
c_otro:   .res 2            ; y el que se llena
cc:       .res 1            ; canal en curso
e_n:      .res 1            ; sprites del pendiente
e_k:      .res 1
e_lote:   .res 1
e_copia:  .res 1            ; frame en que ya se copió un lote
t_bx:     .res 2            ; antorcha y fuego: X en pantalla de su esquina
t_i:      .res 1            ; y por dónde va su registro
t_n:      .res 1            ; y los sprites que le quedan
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
tr_l:     .res 1            ; el metatile que le toca a la celda de arriba (izq.)

.code
; Nivel nuevo (o vuelta a empezar): nada cargado. En RAM normal: se llama
; antes de que el módulo esté copiado.
.proc w2_init
    lda #0
    sta c_tipo
    sta c_tipo+1
    sta e_copia
    sta tr_ck
    ldx #3
@z: sta dt_st,x
    sta dt_t,x
    dex
    bpl @z
    lda #BUF0A
    sta c_base
    lda #BUF0B
    sta c_otro
    lda #BUF1A
    sta c_base+1
    lda #BUF1B
    sta c_otro+1
    rts
.endproc

.segment "OVL2"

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
.proc w2_trampas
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
    bne @boca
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

; ¿Está Yara de pie sobre la losa (tr_pc, tr_pf)? A = 1 sí, 0 no.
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
    cmp tr_pc
    bne @no
    lda y_wy                ; los pies (y_wy + 32) a ras de la losa, 2 px arriba o abajo
    clc
    adc #32
    sta k1
    lda tr_pf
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
@v: jsr pisa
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
@m: asl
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


; La casilla X (= i), de tipo >= T_W2.
.proc w2_piensa
    lda a_tipo,x
    cmp #T_ARQUERO2
    bne @a
    jmp arquero
@a: cmp #T_MURCIELAGO
    bne @b1
    jmp murcielago
@b1:cmp #T_PIRANA
    bne @b2
    jmp pirana
@b2:cmp #T_CULEBRA
    bne @b3
    jmp culebra
@b3:cmp #T_CARCELERO
    bne @c
    jmp carcelero
@c: cmp #T_PORTADOR
    bne @p
    jmp portador
@p: cmp #T_TEA
    bne @f
    jmp tea
@f: cmp #T_FUEGO
    bne @fl
    inc a_anim,x
    dec a_t,x               ; el fuego se apaga solo
    bne @r
    lda #0
    sta a_tipo,x
@r: rts
@fl:jmp flecha
.endproc

; Portador de antorcha: se acerca andando (sin salirse de su repisa) y, a
; media distancia, la prepara, la lanza en arco y saca otra. No lanza mientras
; la anterior vuele o arda.
.proc portador
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #20
    sta a_t,x
@r: rts
@sano:
    jsr mide
    lda a_est,x
    cmp #A_APUNTA
    bne @no_ap
    dec a_t,x
    bne @r
    lda #A_ATACA
    sta a_est,x
    lda #16
    sta a_t,x
    jmp lanza
@no_ap:
    cmp #A_ATACA
    bne @no_at
    dec a_t,x
    bne @r
    lda #A_SACA
    sta a_est,x
    lda #36
    sta a_t,x
    rts
@no_at:
    cmp #A_SACA
    bne @anda
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #40
    sta a_t,x
    rts
@anda:
    lda a_t,x
    beq @listo
    dec a_t,x
@listo:
    lda dist                ; sólo si está cerca y más o menos a su altura
    cmp #170
    bcs @r
    lda dyab
    cmp #56
    bcs @r
    jsr mira
    lda a_t,x
    bne @acerca
    lda dist
    cmp #24
    bcc @acerca
    cmp #111
    bcs @acerca
    ldy #MAX_ACT-1          ; ¿hay una antorcha suya en el aire o ardiendo?
@h: lda a_tipo,y
    cmp #T_TEA
    beq @acerca
    cmp #T_FUEGO
    beq @acerca
    dey
    bpl @h
    lda #A_APUNTA
    sta a_est,x
    lda #24
    sta a_t,x
    rts
@acerca:
    lda dist
    cmp #72
    bcc @q
    lda #8                  ; medio píxel por frame
    jsr anda
    jsr tope                ; pared o borde: se queda
    bcs @q
    jsr mueve_x
    inc a_anim,x
@q: rts
.endproc

; El portador X lanza su antorcha hacia donde está Yara (dist): sube a 2,5
; px/frame, cae con 1/8 y vuelve a su altura en 40 frames.
.proc lanza
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #T_TEA
    sta a_tipo,y
    lda #$FF
    sta a_ori,y
    lda #0
    sta a_xf,y
    sta a_yf,y
    sta a_t,y
    sta a_anim,y
    sta a_est,y
    lda a_izq,x
    sta a_izq,y
    lda a_y,x
    sec
    sbc #4                  ; sale de la mano, en alto
    sta a_y,y
    lda #<-40
    sta a_vy,y
    lda dist                ; vx (4.4) = dist * 16 / 40, casi 3/8 de dist
    lsr
    lsr
    sta k0
    lsr
    clc
    adc k0
    sta k0
    lda #8
    sta k1
    lda a_izq,x
    beq @v
    lda #0
    sec
    sbc k0
    sta k0
    lda #<-8
    sta k1
@v: lda k0
    sta a_vx,y
    lda a_xl,x
    clc
    adc k1
    sta a_xl,y
    lda k1
    and #$80
    beq @m
    lda #$FF
@m: adc a_xh,x
    sta a_xh,y
    lda #FX_FLECHA
    jsr snd_play
    ldx i
    rts
.endproc

; La antorcha en el aire: al tocar suelo se queda ardiendo; en el agua se
; apaga.
.proc tea
    inc a_anim,x
    jsr mueve_x
    lda a_vy,x
    bmi @g
    cmp #48                 ; como mucho 3 px/frame
    bcs @m
@g: clc
    adc #2
    sta a_vy,x
@m: jsr mueve_y
    lda a_y,x
    cmp #161                ; su base (a_y + 15) ya en el agua
    bcc @alto
    cmp #224
    bcc @apaga
@alto:
    lda a_vy,x
    bmi @pared              ; subiendo no se posa
    lda #8
    jsr px_act
    lda a_y,x
    clc
    adc #15
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO|P_ARRIBA
    beq @pared
    lda py                  ; posada: la base en lo alto de la celda
    and #$F0
    sec
    sbc #15
    sta a_y,x
    lda #T_FUEGO
    sta a_tipo,x
    lda #150
    sta a_t,x
    lda #0
    sta a_vx,x
    rts
@pared:
    lda #8
    jsr px_act
    lda a_y,x
    clc
    adc #8
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO
    beq @r
    lda #0                  ; contra un muro: cae pegada a él
    sta a_vx,x
@r: rts
@apaga:
    lda #0
    sta a_tipo,x
    rts
.endproc

; Carcelero: se acerca andando (sin salirse de su repisa) hasta el alcance del
; látigo; lo prepara (30 frames de aviso), lo chasquea (18) y lo recoge (16).
; El látigo llega 40 px por delante de su caja y va a la altura del pecho:
; se esquiva agachada, saltando o rodando.
.proc carcelero
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #20
    sta a_t,x
@r: rts
@sano:
    jsr mide
    lda a_est,x
    cmp #A_APUNTA
    bne @no_ap
    dec a_t,x
    bne @r
    lda #A_ATACA
    sta a_est,x
    lda #18
    sta a_t,x
    rts
@no_ap:
    cmp #A_ATACA
    bne @no_at
    dec a_t,x
    beq @recoge
    lda a_t,x               ; da cuando ya se ve extendido (el dibujo va unos
    cmp #12                 ; frames por detrás: se copia por lotes)
    bcs @r
    cmp #11
    bne @latigo
    lda #FX_LANZAR          ; el chasquido
    jsr snd_play
    ldx i
@latigo:
    jmp latigazo
@recoge:
    lda #A_SACA
    sta a_est,x
    lda #16
    sta a_t,x
    rts
@no_at:
    cmp #A_SACA
    bne @anda
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #50
    sta a_t,x
    rts
@anda:
    lda a_t,x
    beq @listo
    dec a_t,x
@listo:
    lda dist
    cmp #170
    bcs @q
    lda dyab
    cmp #56
    bcs @q
    jsr mira
    lda dist
    cmp #45
    bcs @acerca
    lda dyab
    cmp #24
    bcs @acerca
    lda a_t,x               ; a tiro: espera al descanso sin arrimarse más
    bne @q
    lda #A_APUNTA
    sta a_est,x
    lda #30
    sta a_t,x
    rts
@acerca:
    lda dist
    cmp #20
    bcc @q
    lda #8                  ; medio píxel por frame
    jsr anda
    jsr tope                ; pared o borde: se queda
    bcs @q
    jsr mueve_x
    inc a_anim,x
@q: rts
.endproc

; El látigo extendido: da si Yara está delante, entre 4 y 52 px, y su cuerpo
; cruza las filas 6-9 de la caja del carcelero (agachada empieza 8 px más abajo).
.proc latigazo
    lda yizq
    cmp a_izq,x
    bne @r
    lda dist
    cmp #4
    bcc @r
    cmp #53
    bcs @r
    ldy #33                 ; de pie: dy de -25 a 7
    lda y_agacha
    cmp #4                  ; AG_ABAJO (player.s)
    bcc @p
    ldy #25                 ; agachada: dy de -25 a -1
@p: sty k0
    lda y_wy
    sec
    sbc a_y,x
    clc
    adc #25
    cmp k0
    bcs @r
    lda yizq
    jsr jug_dano
    ldx i
@r: rts
.endproc

; Murciélago: cuelga hasta que Yara pasa cerca; se suelta, vuela tras ella en
; onda y, cuando la tiene debajo, pica y vuelve a subir.
.proc murcielago
    inc a_anim,x
    jsr mide
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    dec a_t,x
    bne @r
    lda #A_SACA
    sta a_est,x
@r: rts
@sano:
    cmp #A_PATRULLA         ; colgado
    bne @suelta
    lda dist
    cmp #88
    bcs @r
    lda dyab
    cmp #100
    bcs @r
    lda #A_APUNTA
    sta a_est,x
    lda #24
    sta a_t,x
    rts
@suelta:
    cmp #A_APUNTA
    bne @vuela
    dec a_t,x
    bne @r
    jsr mira
    lda #A_SACA
    sta a_est,x
    lda #40
    sta a_t,x
    rts
@vuela:
    cmp #A_ATACA
    beq @pica
    lda a_t,x
    beq @listo
    dec a_t,x
@listo:
    lda dist                ; de lejos, hacia ella; de cerca, sigue de largo
    cmp #56
    bcc @x
    jsr mira
@x: lda #12                 ; 3/4 de px por frame
    jsr anda
    jsr mueve_x
    lda a_anim,x            ; en onda, hacia 8 px por encima de ella
    and #1
    bne @w
    lda y_wy
    sec
    sbc #8
    sta k0
    lda a_anim,x
    and #32
    beq @o
    lda k0
    sec
    sbc #16
    sta k0
@o: lda a_y,x
    cmp k0
    beq @w
    bcs @sube
    inc a_y,x
    bne @w
@sube:
    dec a_y,x
@w: lda a_t,x
    bne @r2
    lda dist
    cmp #40
    bcs @r2
    lda y_wy                ; sólo si está por encima
    cmp a_y,x
    bcc @r2
    lda #A_ATACA
    sta a_est,x
    lda #20
    sta a_t,x
@r2:rts
@pica:
    jsr mueve_x
    lda a_y,x
    cmp y_wy                ; hasta su altura
    bcs @fin
    adc #2
    sta a_y,x
    dec a_t,x
    bne @r2
@fin:
    lda #A_SACA
    sta a_est,x
    lda #90
    sta a_t,x
    rts
.endproc

; Piraña: escondida bajo el agua; cuando Yara se acerca, chapotea (el aviso),
; salta en arco y vuelve a caer.
.proc pirana
    inc a_anim,x
    jsr mide
    lda a_est,x
    cmp #A_APUNTA
    beq @aviso
    cmp #A_ATACA
    beq @salto
    cmp #A_SACA
    beq @cae
    lda #AGUA               ; escondida (al aparecer, aún en su fila)
    sta a_y,x
    lda a_t,x
    beq @mira
    dec a_t,x
    rts
@mira:
    lda dist
    cmp #80
    bcs @r
    jsr mira
    lda #A_APUNTA
    sta a_est,x
    lda #24
    sta a_t,x
    lda #AGUA-24
    sta a_y,x
@r: rts
@aviso:
    dec a_t,x
    bne @r
    lda #A_ATACA
    sta a_est,x
    lda #AGUA-16
    sta a_y,x
    lda #<-60
    sta a_vy,x
    lda #0
    sta a_yf,x
    rts
@salto:
    inc a_vy,x
    inc a_vy,x
    jsr mueve_y
    lda a_vy,x
    bmi @r
    lda a_y,x
    cmp #AGUA-16
    bcc @r
    lda #AGUA-24            ; al agua: chapoteo
    sta a_y,x
    lda #A_SACA
    sta a_est,x
    lda #14
    sta a_t,x
    rts
@cae:
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #50
    sta a_t,x
    lda #AGUA
    sta a_y,x
    rts
.endproc

; Culebra de agua: nada de un lado a otro; cuando Yara se acerca se alza en S
; y lanza la cabeza fuera del agua.
.proc culebra
    jsr mide
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    dec a_t,x
    bne @r
    jmp @vuelve
@sano:
    cmp #A_APUNTA
    beq @alza
    cmp #A_ATACA
    bne @agua
    jmp @lanza
@agua:
    lda #AGUA-24
    sta a_y,x
    lda a_t,x
    beq @listo
    dec a_t,x
    bne @nada
@listo:
    lda dist
    cmp #48
    bcs @nada
    jsr mira
    lda #A_APUNTA
    sta a_est,x
    lda #30
    sta a_t,x
@r: rts
@nada:
    inc a_anim,x            ; media vuelta cada 128 frames
    lda a_anim,x
    and #127
    bne @n
    lda a_izq,x
    eor #1
    sta a_izq,x
@n: lda a_izq,x             ; ¿piedra delante de la cabeza o de la cola?: media
    bne @izq                ; vuelta
    ldy #0
    lda #32
    bne @mira
@izq:
    ldy #$FF
    lda #<-16
@mira:
    clc
    adc a_xl,x
    sta px
    tya
    adc a_xh,x
    sta px+1
    lda #AGUA+8
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO
    beq @libre
    lda a_izq,x
    eor #1
    sta a_izq,x
    rts
@libre:
    lda #8
    jsr anda
    jmp mueve_x
@alza:
    dec a_t,x
    bne @r
    lda #A_ATACA
    sta a_est,x
    lda #20
    sta a_t,x
    lda #AGUA-60            ; salta con la cabeza por delante
    sta a_y,x
    rts
@lanza:
    dec a_t,x
    beq @vuelve
    lda a_t,x               ; los primeros 12 frames, hacia delante (24 px)
    cmp #8
    bcc @muerde
    lda #32
    jsr anda
    jsr mueve_x
@muerde:                    ; la cabeza tarda 8 frames en hacer daño: es
    lda a_t,x               ; cuando se la puede parar con la estocada
    cmp #13
    bcs @r3
    jmp mordisco
@r3:
    rts
@vuelve:
    lda #AGUA-24
    sta a_y,x
    lda #A_PATRULLA
    sta a_est,x
    lda #60
    sta a_t,x
    rts
.endproc

; La culebra con la cabeza fuera: le da si está delante, entre 4 y 40 px, y
; sus pies a la altura del golpe.
.proc mordisco
    lda yizq
    cmp a_izq,x
    bne @r
    lda dist
    cmp #4
    bcc @r
    cmp #41
    bcs @r
    lda y_wy
    clc
    adc #31                 ; los pies de Yara
    sec
    sbc a_y,x
    cmp #6
    bcc @r
    cmp #52
    bcs @r
    lda yizq
    jsr jug_dano
    ldx i
@r: rts
.endproc

; Arquero de las cornisas: no se mueve. Apunta en horizontal, o en diagonal
; hacia abajo si Yara está más baja, y entre tiro y tiro descansa.
.proc arquero
    inc a_anim,x
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #30
    sta a_t,x
@r: rts
@sano:
    jsr mide
    lda a_est,x
    cmp #A_APUNTA
    bne @no_ap
    dec a_t,x
    bne @r
    lda #A_ATACA
    sta a_est,x
    lda #16
    sta a_t,x
    jmp dispara
@no_ap:
    cmp #A_ATACA
    bne @quieto
    dec a_t,x
    bne @r
    lda #A_PATRULLA
    sta a_est,x
    lda #80
    sta a_t,x
    rts
@quieto:
    lda a_t,x
    beq @mira
    dec a_t,x
    rts
@mira:
    lda dist
    cmp #170
    bcs @r
    ; La flecha recta sale 7 px bajo lo alto de su caja: la alcanza si Yara
    ; está entre 24 px más arriba y 5 más abajo. Más abajo, en diagonal de 45
    ; grados, que llega con la distancia entre dy - 6 y dy + 31.
    ldy #0                  ; Y = 1: tiro en diagonal
    lda y_wy
    sec
    sbc a_y,x
    bcs @baja
    cmp #<-24               ; más arriba
    bcs @apunta
    rts
@baja:
    cmp #6
    bcc @apunta
    sta k0                  ; dy
    lda dist
    sec
    sbc k0
    bcs @mas
    cmp #<-6                ; dist - dy, un poco negativo
    bcc @r
    bcs @si
@mas:
    cmp #32
    bcs @r
@si:iny
@apunta:
    tya
    sta a_dist,x
    jsr mira
    lda #A_APUNTA
    sta a_est,x
    lda #36
    sta a_t,x
    rts
.endproc

; El arquero X suelta su flecha (recta o diagonal) en una casilla libre.
.proc dispara
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda a_dist,x            ; 0 recta, 1 diagonal
    sta k0
    clc
    adc #T_FLECHA2
    sta a_tipo,y
    lda #$FF
    sta a_ori,y
    lda #0
    sta a_xf,y
    sta a_t,y
    sta a_est,y
    lda a_izq,x
    sta a_izq,y
    asl                     ; k1 = 0/2 según hacia dónde, + 1 si diagonal
    ora k0
    sta k1
    sty k2
    tay
    lda a_y,x
    clc
    adc sale_y,y
    pha
    lda sale_x,y            ; con signo
    sta k0
    ldy k2
    pla
    sta a_y,y
    lda a_xl,x
    clc
    adc k0
    sta a_xl,y
    lda k0
    and #$80
    beq @m
    lda #$FF
@m: adc a_xh,x
    sta a_xh,y
    ldx k1
    lda vel_x,x
    sta a_vx,y
    lda #FX_FLECHA
    jsr snd_play
    ldx i
    rts
.endproc

; Flechas: vuelan (la diagonal baja 2 px por frame) hasta lo sólido, el borde
; de abajo o 80 frames.
.proc flecha
    jsr mueve_x
    lda a_tipo,x
    cmp #T_FLECHA2D
    bne @h
    lda a_y,x
    clc
    adc #2
    sta a_y,x
@h: inc a_t,x
    lda a_t,x
    cmp #80
    bcs @fin
    lda a_y,x
    cmp #148                ; llega al agua (la punta va en a_y + 28)
    bcs @bajo
@punta:
    lda #0                  ; la punta: a la izquierda, x + 0; a la derecha,
    ldy a_izq,x             ; x + el ancho
    bne @p
    lda #15
    ldy a_tipo,x
    cpy #T_FLECHA2D
    bne @p
    lda #7
@p: jsr px_act
    lda a_y,x
    clc
    adc #28
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO
    bne @fin
    rts
@bajo:
    cmp #240                ; (a_y negativa, por arriba, sigue)
    bcs @punta
@fin:
    lda #0
    sta a_tipo,x
    rts
.endproc

; --- Dibujo -------------------------------------------------------------

; Dibuja la casilla X (= i). Escribe sprites desde sl hasta sl_fin.
.proc w2_dibuja
    lda a_xl,x              ; X en pantalla (con signo): de -32 a 335
    sec
    sbc cam_x
    sta sx
    lda a_xh,x
    sbc cam_x+1
    sta sx+1
    beq @ve
    cmp #$FF
    bne @d
    lda sx
    cmp #<-32
    bcs @ve
    rts
@d: cmp #1
    bne @no
    lda sx
    cmp #<336
    bcc @ve
@no:rts
@ve:
    lda a_tipo,x
    cmp #T_ARQUERO2
    beq @e
    cmp #T_PORTADOR
    beq @e
    cmp #T_CARCELERO
    bcs @e
    cmp #T_TEA
    bcs @t
    jmp dibuja_flecha
@t: jmp dibuja_tea
@e: jmp con_cuadros
.endproc

; X = canal para el actor i: el suyo, o uno libre (sin usar desde hace 2
; frames). C = 1: no hay.
.proc canal
    lda a_tipo,x
    sta k0
    ldy #1
@a: lda c_tipo,y
    cmp k0
    bne @as
    lda c_dueno,y
    cmp i
    beq @ya
@as:dey
    bpl @a
    ldy #1
@b: lda c_tipo,y
    beq @nuevo
    lda frames
    sec
    sbc c_visto,y
    cmp #2
    bcs @nuevo
    dey
    bpl @b
    sec
    rts
@nuevo:
    lda k0
    sta c_tipo,y
    lda i
    sta c_dueno,y
    lda #$FF
    sta c_cuadro,y
    sta c_pend,y
@ya:
    lda frames
    sta c_visto,y
    tya
    tax
    clc
    rts
.endproc

; La escolta y las bestias: su cuadro, copiado por lotes al canal.
.proc con_cuadros
    lda a_tipo,x            ; la piraña escondida no se ve
    cmp #T_PIRANA
    bne @v
    lda a_y,x
    cmp #AGUA-8
    bcc @v
    rts
@v: jsr canal
    bcc @hay
    rts
@hay:
    stx cc
    ldx i
    lda a_est,x             ; herido: parpadea
    cmp #A_HERIDO
    bne @s
    lda a_t,x
    and #2
    beq @s
    rts
@s: ldy cam_cols            ; copiar patrones es caro: si en este frame se han
    bne @dib                ; pintado columnas, en el siguiente
    lda frames              ; y un solo canal por frame
    cmp e_copia
    beq @dib
    ldy cc
    lda c_pend,y
    cmp #$FF
    bne @sigue
    jsr cuadro_de
    ldy cc
    cmp c_cuadro,y
    beq @dib
    sta c_pend,y
    lda #0
    sta c_kc,y
@sigue:
    lda frames
    sta e_copia
    jsr copia_lote
@dib:
    ldx cc
    lda c_cuadro,x
    cmp #$FF                ; aún no hay ninguno entero
    bne @listo
    rts
@listo:
    jsr registro            ; puerto en su registro
    lda PS_DATA
    sta k2                  ; sprites que quedan
    ldx cc
    lda c_base,x
    sta e_k                 ; patrón del primero
    ldx i
    lda a_izq,x
    sta k1                  ; 1 = mira a la izquierda
@bucle:
    lda sl
    cmp sl_fin
    bcs @nada
    lda PS_DATA             ; dx (con signo); mirando a la izquierda, 8 - dx
    ldx k1
    beq @der
    eor #$FF
    clc
    adc #9
@der:
    ldx #0                  ; X = extensión del signo
    cmp #$80
    bcc @pos
    dex
@pos:
    clc
    adc sx
    sta k0
    txa
    adc sx+1
    sta t_n                 ; parte alta de la X
    lda PS_DATA             ; dy
    ldx i
    clc
    adc a_y,x
    sta sy
    lda #0
    rol
    sta t_i                 ; 1 = por debajo de la pantalla
    ldy PS_DATA             ; FLAGS
    lda PS_DATA             ; (dónde está su patrón: ya está copiado)
    lda PS_DATA
    lda t_i
    bne @salta
    lda t_n
    beq @x                  ; 0..255
    cmp #1
    bne @salta              ; fuera por la izquierda o muy a la derecha
    lda k0
    cmp #<320
    bcs @salta
    tya
    ora #$04                ; bit 8 de X, en FLAGS
    tay
@x: tya
    ldy k1
    beq @nf
    ora #FLIP_X
@nf:ldx sl
    ldy x5,x
    sta OAM_F,y
    lda k0
    sta OAM_X,y
    lda sy
    sta OAM_Y,y
    lda e_k
    sta OAM_T,y
    inc sl
@salta:
    inc e_k
    dec k2
    bne @bucle
@nada:
    rts
.endproc

; A = cuadro que le toca al actor i.
.proc cuadro_de
    ldx i
    lda a_tipo,x
    cmp #T_PORTADOR
    bne @a
    jmp cuadro_portador
@a: cmp #T_CARCELERO
    bne @b
    jmp cuadro_carcelero
@b: cmp #T_MURCIELAGO
    bne @c
    jmp cuadro_murcielago
@c: cmp #T_PIRANA
    bne @d
    jmp cuadro_pirana
@d: cmp #T_CULEBRA
    bne @e
    jmp cuadro_culebra
@e: jmp cuadro_arquero
.endproc

; Puerto = el registro del cuadro A.
.proc registro
    asl
    tay
    lda registros,y
    clc
    adc w2e_ps
    sta PS_PTR0
    lda registros+1,y
    adc w2e_ps+1
    sta PS_PTR1
    lda w2e_ps+2
    adc #0
    sta PS_PTR2
    rts
.endproc

; Copia hasta LOTE patrones del cuadro pendiente del canal cc al búfer que no
; se ve; con el último, ese pasa a ser el visible.
.proc copia_lote
    lda #LOTE
    sta e_lote
@p: ldx cc
    lda c_pend,x
    jsr registro
    lda PS_DATA
    sta e_n
    ldx cc                  ; su patrón: registro + 4 + k * 5 (el puntero del
    lda c_pend,x            ; puerto no se lee: se vuelve a calcular)
    asl
    tay
    lda c_kc,x
    asl
    asl
    adc c_kc,x
    adc #4                  ; (como mucho 16 * 5 + 4: sin acarreo)
    adc registros,y
    sta k0
    lda registros+1,y
    adc #0
    sta k1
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
    lda PS_DATA
    sta k0
    lda PS_DATA
    sta k1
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
    lda c_otro,x
    clc
    adc c_kc,x
    jsr vid_spat_i
    ldx cc
    inc c_kc,x
    lda c_kc,x
    cmp e_n
    beq @listo
    dec e_lote
    beq @r
    jmp @p
@r: rts
@listo:
    lda c_pend,x
    sta c_cuadro,x
    lda #$FF
    sta c_pend,x
    lda c_base,x
    ldy c_otro,x
    sta c_otro,x
    tya
    sta c_base,x
    rts
.endproc

; A = cuadro del murciélago.
.proc cuadro_murcielago
    lda a_est,x
    cmp #A_HERIDO
    bne @a
    lda #MUR_HERIDO
    rts
@a: cmp #A_PATRULLA
    bne @s
    lda a_anim,x
    and #32
    cmp #1                  ; (C = 1: el 2.º)
    lda #MUR_CUELGA
    adc #0
    rts
@s: cmp #A_APUNTA
    bne @p
    lda a_t,x
    cmp #13
    lda #MUR_SUELTA
    bcs @r
    lda #MUR_SUELTA+1
@r: rts
@p: cmp #A_ATACA
    bne @v
    lda a_t,x
    cmp #14
    lda #MUR_PICA
    bcs @r
    lda #MUR_PICA+1
    rts
@v: lda a_anim,x            ; 8 dibujos, uno cada 4 frames
    lsr
    lsr
    and #7
    clc
    adc #MUR_VUELA
    rts
.endproc

; A = cuadro de la piraña.
.proc cuadro_pirana
    lda a_est,x
    cmp #A_ATACA
    bne @agua
    lda a_vy,x              ; el giro del salto, por la velocidad (-60..60)
    clc
    adc #64
    lsr
    lsr
    lsr
    lsr
    cmp #8
    bcc @s
    lda #7
@s: clc
    adc #PIR_SALTA
    rts
@agua:
    lda a_anim,x            ; chapoteo: 3 dibujos, uno cada 4 frames
    lsr
    lsr
    and #3
    cmp #3
    bcc @c
    lda #2
@c: clc
    adc #PIR_CHAPOTEO
    rts
.endproc

; A = cuadro de la culebra.
.proc cuadro_culebra
    lda a_est,x
    cmp #A_HERIDO
    bne @a
    lda #CUL_HERIDA
    rts
@a: cmp #A_APUNTA
    bne @l
    lda a_t,x
    cmp #16
    lda #CUL_ATACA
    bcs @r
    lda #CUL_ATACA+1
@r: rts
@l: cmp #A_ATACA
    bne @n
    lda a_t,x
    cmp #8
    lda #CUL_ATACA+2
    bcs @r
    lda #CUL_ATACA+3
    rts
@n: jsr paso6               ; 6 dibujos, uno cada 8 frames
    clc
    adc #CUL_NADA
    rts
.endproc

; A = cuadro del portador (índice de W2E_REGISTROS).
.proc cuadro_portador
    lda a_est,x
    cmp #A_HERIDO
    bne @a
    lda #POR_HERIDO
    rts
@a: cmp #A_APUNTA
    bne @l
    lda a_t,x               ; 24 frames: 2 dibujos
    cmp #13
    lda #POR_PREPARA
    bcs @r
    lda #POR_PREPARA+1
@r: rts
@l: cmp #A_ATACA
    bne @s
    lda a_t,x
    cmp #9
    lda #POR_LANZA
    bcs @r
    lda #POR_LANZA+1
    rts
@s: cmp #A_SACA
    bne @q
    lda a_t,x               ; 36 frames: 3 dibujos
    ldy #POR_SACA
    cmp #25
    bcs @sy
    iny
    cmp #13
    bcs @sy
    iny
@sy:tya
    rts
@q: jsr paso6
    clc
    adc #POR_ANDA
    rts
.endproc

; A = dibujo de la marcha (0-5), uno cada 8 frames de paso.
.proc paso6
    lda a_anim,x
    lsr
    lsr
    lsr
@m: cmp #6
    bcc @r
    sbc #6
    bcs @m
@r: rts
.endproc

; A = cuadro del carcelero.
.proc cuadro_carcelero
    lda a_est,x
    cmp #A_HERIDO
    bne @a
    lda #CAR_HERIDO
    rts
@a: cmp #A_APUNTA
    bne @l
    lda a_t,x               ; 30 frames: 2 dibujos
    cmp #16
    lda #CAR_PREPARA
    bcs @r
    lda #CAR_PREPARA+1
@r: rts
@l: cmp #A_ATACA
    bne @s
    lda a_t,x               ; la onda: 4, 6 y 8 frames
    ldy #CAR_CHASQUIDO
    cmp #15
    bcs @y
    iny
    cmp #9
    bcs @y
    iny
@y: tya
    rts
@s: cmp #A_SACA
    bne @q
    lda a_t,x
    cmp #9
    lda #CAR_RECOGE
    bcs @r
    lda #CAR_RECOGE+1
    rts
@q: jsr paso6
    clc
    adc #CAR_ANDA
    rts
.endproc

; La antorcha girando o el fuego: sus sprites son fijos (W2S.CHR) y sus
; cuadros están en tea_reg.
.proc dibuja_tea
    lda sx
    sta t_bx
    lda sx+1
    sta t_bx+1
    lda a_izq,x
    sta k1
    lda a_tipo,x
    cmp #T_FUEGO
    beq @fuego
    lda a_anim,x            ; gira un cuarto cada 4 frames
    lsr
    lsr
    and #3
    jmp @c
@fuego:
    lda #0                  ; las llamas: no se voltean
    sta k1
    lda a_anim,x            ; 3 dibujos, uno cada 4 frames
    lsr
    lsr
@m3:cmp #3
    bcc @i3
    sbc #3
    bcs @m3
@i3:clc
    adc #4
@c: tay
    lda tea_pos,y
    tay
    lda tea_reg,y
    sta t_n                 ; sprites que quedan
    iny
@s: sty t_i
    lda tea_reg,y           ; dx (volteada: 8 - dx)
    ldx k1
    beq @der
    eor #$FF
    clc
    adc #9
@der:
    ldx #0                  ; X = extensión del signo
    cmp #$80
    bcc @pos
    dex
@pos:
    clc
    adc t_bx
    sta sx
    txa
    adc t_bx+1
    sta sx+1
    ldx i
    lda a_y,x
    clc
    adc tea_reg+1,y         ; dy
    bcs @salta              ; por debajo de la pantalla
    sta sy
    ldx tea_reg+3,y         ; patrón
    lda tea_reg+2,y         ; FLAGS
    tay
    txa
    jsr sprite
@salta:
    lda t_i
    clc
    adc #4
    tay
    dec t_n
    bne @s
    rts
.endproc

; A = cuadro que toca (índice de W2E_REGISTROS).
.proc cuadro_arquero
    lda a_est,x
    cmp #A_HERIDO
    bne @a
    lda #ARQ_HERIDO
    rts
@a: cmp #A_APUNTA
    bne @s
    lda #2                  ; tensa el arco en 3 pasos de 12 frames
    ldy a_t,x
    cpy #13
    bcc @k
    lda #1
    cpy #25
    bcc @k
    lda #0
@k: ldy a_dist,x
    bne @ab
    clc
    adc #ARQ_APUNTA
    rts
@ab:clc
    adc #ARQ_APUNTA_ABAJO
    rts
@s: cmp #A_ATACA
    bne @q
    lda a_dist,x
    bne @sa
    lda a_t,x               ; la cuerda vibra: 2 dibujos
    cmp #9
    lda #ARQ_SUELTA
    bcs @r
    lda #ARQ_SUELTA+1
@r: rts
@sa:lda #ARQ_SUELTA_ABAJO
    rts
@q: lda a_anim,x            ; respira
    and #$20
    beq @q0
    lda #ARQ_QUIETO+1
    rts
@q0:lda #ARQ_QUIETO
    rts
.endproc

; Flecha recta (2 sprites) o diagonal (1).
.proc dibuja_flecha
    lda a_y,x
    clc
    adc #48                 ; el asta (fila 4 del sprite) en a_y + 28
    bcs @r
    sta sy
    lda a_izq,x
    sta k1
    lda a_tipo,x
    cmp #T_FLECHA2D
    beq @diag
    lda k1                  ; recta: cola y punta (al revés mirando atrás)
    bne @izq
    lda #P_FLECHA2
    ldy #FL_COLA
    jsr sprite
    jsr a_la_derecha
    lda #P_FLECHA2+1
    ldy #FL_PUNTA
    jmp sprite
@izq:
    lda #P_FLECHA2+1
    ldy #FL_PUNTA
    jsr sprite
    jsr a_la_derecha
    lda #P_FLECHA2
    ldy #FL_COLA
    jmp sprite
@diag:
    lda #P_FLECHA2+2
    ldy #FL_DIAG
    jmp sprite
@r: rts
.endproc

.proc a_la_derecha          ; sx += 8
    lda sx
    clc
    adc #8
    sta sx
    bcc @r
    inc sx+1
@r: rts
.endproc

; Un sprite en (sx, sy) con el patrón A y las FLAGS Y (k1 = 1: volteado).
.proc sprite
    sta k0
    sty k2
    lda sl
    cmp sl_fin
    bcs @r
    lda #0
    ldy sx+1
    beq @x
    cpy #1
    bne @r
    ldy sx
    cpy #<320
    bcs @r
    lda #$04
@x: ora k2
    ldy k1
    beq @nf
    ora #FLIP_X
@nf:ldx sl
    ldy x5,x
    sta OAM_F,y
    lda sx
    sta OAM_X,y
    lda sy
    sta OAM_Y,y
    lda k0
    sta OAM_T,y
    inc sl
@r: rts
.endproc

; Por (hacia dónde * 2 + diagonal): de dónde sale la flecha respecto al
; arquero y su velocidad (4.4).
sale_x: .byte 8, 14, <-8, <-6
sale_y: .byte <-21, <-12, <-21, <-12
vel_x:  .byte 48, 32, <-48, <-32
registros:
    W2E_REGISTROS
tea_pos:
    W2E_TEA_POS
tea_reg:
    W2E_TEA_REG
