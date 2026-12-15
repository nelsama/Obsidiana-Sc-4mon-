; Enemigos y proyectiles (fase 5).
;
; La lista del nivel (ACT_LISTA: tipo, columna, fila) dice dónde está cada
; enemigo. Cuando la cámara se acerca, el enemigo pasa a una de las MAX_ACT
; casillas activas; al alejarse vuelve a la lista (y reaparece al volver).
; Los muertos no vuelven hasta que se acaba la partida.
;
; Coordenadas como las de Yara: X en píxeles del mundo, Y = arriba de una caja
; de 32 px (los pies en Y+32). Velocidades en 4.4 con signo (1/16 px).
; Cada tipo tiene su rutina de "pensar"; el estado decide qué hace y qué
; frame se dibuja.
.include "hardware.s"
.include "gfx.inc"
.include "enemigos.inc"
.include "cazador.inc"      ; el jefe del mundo 1 (tools/cazador.py)
.include "efectos.inc"      ; destellos de golpe y chispas (tools/efectos.py)
.include "nivel.inc"        ; (MT_RAMPA)
.import prop, punta, jug_dano, snd_play, tab_inicia, vid_fade, y_mpack
.import x5, spr_so, spr_x8
.importzp px, py, cam_x, y_wx, y_wy, y_est, y_frame, y_izq, l_est, l_x, l_y, l_izq, y_oculta
.import w2_init, w2_piensa, w2_dibuja, w2_trampas, mundo, y_agacha, pq_put
.importzp niv_num, frames
.export act_init, act_reinicia, act_frame, act_dibuja, act_jefe
.import celda_rampa         ; (player.s)
; para el módulo del mundo 2 (mundo2.s)
.export mide, mira, mueve_x, mueve_y, anda, tope, px_act, sl_fin
.exportzp sl
.export a_tipo, a_est, a_xl, a_xh, a_xf, a_y, a_yf, a_vx, a_vy, a_t, a_ori, a_izq, a_dist, a_anim, l_flag
.export w2_clase, a_vida, dibuja_w1
.exportzp i, dist, dyab, yizq, k0, k1, k2, sx, sy, sl
.exportzp act_n, j_vida

MAX_ACT = 8
N_BR = 8                    ; brasas de la aldea (sprites SPR_BR..SPR_BR+7)
SPR_BR = 24
BR_VIDA = 110
T_SOLDADO = 1
T_PERRO   = 2
T_ARQUERO = 3
T_FLECHA  = 4
T_HUMO    = 5
T_JEFE    = 6               ; el Cazador (jefe del mundo 1)
T_CHISPA  = 7               ; efecto de golpe (a_est: 0 herida, 1 bloqueo)
T_CHISPA_DUR = 9            ; frames: 3 dibujos de 3 frames
; (los del mundo 2, desde T_W2, en hardware.s; sus clases, en w2_clase)
C_ESCOLTA   = 1
C_SIN_GOLPE = 2
C_ROMPE     = 4
; estados
A_PATRULLA = 0
A_PERSIGUE = 1
A_ATACA    = 2
A_HERIDO   = 3
A_SALTA    = 4
A_APUNTA   = 5
A_CAE      = 6              ; soldado o perro sin suelo: cae y desaparece
J_EMBISTE  = 7              ; el Cazador: embestida, mareado y silbido
J_MAREADO  = 8
J_SILBA    = 9
J_DISPARO  = 10             ; tras soltar el virote: la ballesta vacía, un momento
; Yara (player.s)
E_GOLPE = 2
SLOT0   = 11                ; sprites 11-31 para enemigos (8-10: la lanza)
SLOT0_MUERE = 13            ; mientras Yara muere, 11 y 12 son suyos
SLOT_FIN = 32

.zeropage
act_n:  .res 1              ; casillas en uso (para las pruebas)
i:      .res 1              ; casilla que se está tratando
dx:     .res 2              ; Yara - enemigo
dist:   .res 1              ; |dx| (saturado a 255)
dyab:   .res 1              ; |dy|
yizq:   .res 1              ; 1 = Yara está a la izquierda
k0:     .res 1
k1:     .res 1
k2:     .res 1
fp:     .res 2              ; frame en en_frames
sl:     .res 1              ; siguiente sprite libre
sx:     .res 2
sy:     .res 1
pk:     .res 1              ; dibujo del jefe: paletas de sus 4 filas
j_vida: .res 1              ; vida del jefe si Yara perdió una vida (0 = entera)
pidx:   .res 1              ; dibujo: índice en el frame, fila, columna, espejo
fil:    .res 1
col:    .res 1
fl:     .res 1
.bss
tb:     .res 1              ; dibujo: 0 = en_frames, 2 = en_frames2 (el jefe)
a_tipo: .res MAX_ACT        ; 0 = libre
a_est:  .res MAX_ACT
a_xl:   .res MAX_ACT
a_xh:   .res MAX_ACT
a_xf:   .res MAX_ACT
a_y:    .res MAX_ACT
a_yf:   .res MAX_ACT
a_vx:   .res MAX_ACT        ; 4.4 con signo
a_vy:   .res MAX_ACT
a_t:    .res MAX_ACT
a_vida: .res MAX_ACT
a_izq:  .res MAX_ACT
a_suelo: .res MAX_ACT       ; Y del suelo (perros)
a_ori:  .res MAX_ACT        ; índice en la lista ($FF = no viene de la lista)
a_anim: .res MAX_ACT
a_dist: .res MAX_ACT        ; recorrido de la flecha
sl_fin: .res 1              ; primer sprite que no es de los enemigos
br_act: .res 1              ; 1-1, la aldea a la vista: las brasas (sprites 24-31) y el brillo
br_n:   .res 1              ; siguiente punto de salida de la tabla
br_pal: .res 1              ; 1 = el color de las llamas (paleta 2) está tocado
br_t:   .res N_BR           ; edad de cada brasa (frames)
br_s:   .res N_BR           ; su punto de salida
chispas: .res 1             ; act_dibuja: chispas que quedan para el final
de_y:   .res 1
l_flag: .res 32             ; por enemigo de la lista: 0 dormido, 1 activo, 2 muerto
a_ini:  .res 1              ; 1 = nivel recién empezado: aparecen también los que están a la vista
.code

; ---------------------------------------------------------------------------
.proc act_init
    lda #1                  ; partida nueva: todos vivos
.endproc                    ; (sigue)

; A = 1: fin de partida (revive a todos); 0: perdió una vida (los muertos
; siguen muertos). Vacía las casillas.
.proc act_reinicia
    sta k0
    ldy #SLOT_FIN           ; en el templo, los sprites 30 y 31 son el sol
    lda mundo
    cmp #2
    bne @sl
    ldy #30
@sl:sty sl_fin
    jsr br_init
    jsr w2_init
    lda k0
    sta a_ini               ; nivel nuevo: los de la pantalla salen con el fundido;
                            ; tras perder una vida, sólo por los lados
    tay                     ; nivel nuevo o fin de partida: el jefe, entero
    beq @k
    lda #0
    sta j_vida
@k:
    ldx #MAX_ACT-1
    lda #0
@c: sta a_tipo,x
    dex
    bpl @c
    ldx #31
@l: lda l_flag,x
    cmp #2
    bne @dormir
    lda k0
    beq @sig
@dormir:
    lda #0
    sta l_flag,x
@sig:
    dex
    bpl @l
    rts
.endproc

; ---------------------------------------------------------------------------
.proc act_frame
.ifdef SIN_ENEMIGOS
    rts                     ; variante de prueba: nivel vacío
.endif
    jsr aparece
    lda #0
    sta a_ini               ; (sólo el primer fotograma del nivel)
    lda mundo
    cmp #2
    bne @sin_tr
    jsr w2_trampas          ; (colmillos: no son actores)
@sin_tr:
    lda #0
    sta act_n
    ldx #0
@b: stx i
    lda a_tipo,x
    beq @sig
    inc act_n
    jsr sin_suelo
    ldx i
    jsr piensa
    ldx i
    lda a_tipo,x
    beq @sig
    jsr lejos
    ldx i
    lda a_tipo,x
    beq @sig
    jsr choques
@sig:
    ldx i
    inx
    cpx #MAX_ACT
    bne @b
    rts
.endproc

.proc piensa
    lda a_tipo,x
    cmp #T_W2
    bcc @w1
    jmp w2_piensa
@w1:
    cmp #T_ARQUERO          ; soldado o perro cayendo
    bcs @tipos
    lda a_est,x
    cmp #A_CAE
    bne @tipos
    jmp cae
@tipos:
    lda a_tipo,x
    cmp #T_SOLDADO
    bne @p
    jmp soldado
@p: cmp #T_PERRO
    bne @a
    jmp perro
@a: cmp #T_ARQUERO
    bne @f
    jmp arquero
@f: cmp #T_FLECHA
    bne @h
    jmp flecha
@h: cmp #T_JEFE
    bne @c
    jmp jefe
@c: cmp #T_CHISPA
    bne @u
    dec a_t,x               ; la chispa: se apaga sola
    bne @r
    lda #0
    sta a_tipo,x
@r: rts
@u: jmp humo
.endproc

; Despierta a los enemigos de la lista que entran cerca de la pantalla:
; X de la columna entre cam_x - 32 y cam_x + 352, pero sólo en las franjas que no se
; ven (x - cam_x < -16 o >= 320): entran por los lados, no salen de la nada.
.proc aparece
    lda ACT_LISTA
    beq @fin
    sta k2                  ; cuántos quedan
    ldy #1
    ldx #0                  ; índice en l_flag
@e: lda l_flag,x
    bne @sig
    lda ACT_LISTA,y         ; las trampas no despiertan: las lleva w2_trampas
    cmp #T_TRAMPA
    bcs @sig
    lda ACT_LISTA+1,y       ; columna * 16 - (cam_x - 32)
    sta sx
    lda #0
    sta sx+1
    asl sx
    rol sx+1
    asl sx
    rol sx+1
    asl sx
    rol sx+1
    asl sx
    rol sx+1
    lda sx
    sec
    sbc cam_x
    sta k0
    lda sx+1
    sbc cam_x+1
    sta k1
    lda k0
    clc
    adc #32
    sta k0
    lda k1
    adc #0
    cmp #>(384)             ; < 384 ?
    bcc @dentro
    bne @sig
    lda k0
    cmp #<(384)
    bcs @sig
@dentro:
    sta k1                  ; (A = byte alto de la posición en la ventana)
    lda a_ini
    bne @nace               ; recién empezado el nivel: todos los de la ventana
    lda k1                  ; si no, sólo en las franjas fuera de la pantalla:
    bne @der                ; a la izquierda (< 16: ya no se ve) o a la derecha
    lda k0                  ; (>= 352 - 32 + 32 = 320 de pantalla)
    cmp #16
    bcs @sig                ; sobre la pantalla: no aparece (ya entrará o no)
    bcc @nace
@der:
    lda k0
    cmp #96                 ; 256 + 96 = 352 (pantalla 320)
    bcc @sig
@nace:
    jsr nuevo               ; X = índice, Y = posición en la lista
@sig:
    iny
    iny
    iny
    inx
    dec k2
    bne @e
@fin:
    rts
.endproc

; Pone en una casilla libre el enemigo X de la lista (Y = su posición).
; Conserva X e Y.
.proc nuevo
    stx k0
    sty k1
    lda ACT_LISTA,y         ; de la escolta del templo, de uno en uno (hay un
    jsr de_escolta          ; búfer de patrones y sprites para uno)
    bcc @uno
    ldx #MAX_ACT-1
@otro:
    lda a_tipo,x
    jsr de_escolta
    bcs @ya
    dex
    bpl @otro
    bmi @uno
@ya:ldx k0
    rts
@uno:
    ldx #MAX_ACT-1
@l: lda a_tipo,x
    beq @si
    dex
    bpl @l
    ldx k0                  ; no hay sitio: ya aparecerá
    rts
@si:
    lda ACT_LISTA,y         ; tipo
    sta a_tipo,x
    lda k0
    sta a_ori,x
    lda sx
    sta a_xl,x
    lda sx+1
    sta a_xh,x
    lda ACT_LISTA+2,y       ; fila -> Y = 16 * fila - 16
    asl
    asl
    asl
    asl
    sec
    sbc #16
    sta a_y,x
    sta a_suelo,x
    lda #0
    sta a_est,x
    sta a_xf,x
    sta a_yf,x
    sta a_vx,x
    sta a_vy,x
    sta a_t,x
    sta a_anim,x
    sta a_dist,x            ; (el jefe guarda ahí sus marcas)
    lda #1
    sta a_izq,x             ; mira a la izquierda (hacia donde viene Yara)
    ldy a_tipo,x
    lda vidas_tab,y
    cpy #T_JEFE             ; el jefe guarda el daño aunque Yara pierda una vida
    bne @v
    ldy j_vida
    beq @v
    tya
@v: sta a_vida,x
    ldx k0
    lda #1
    sta l_flag,x
    ldy k1
    rts
.endproc

; C = 1 si el tipo A es de la escolta del templo. Conserva X e Y.
.proc de_escolta
    cmp #T_W2
    bcc @no
    sty de_y                ; (k2 es la cuenta de aparece: no tocarla)
    tay
    lda w2_clase-T_W2,y
    ldy de_y
    lsr                     ; (C = bit 0: C_ESCOLTA)
    rts
@no:clc
    rts
.endproc

; Si está muy lejos de la pantalla (fuera de cam_x - 96 .. cam_x + 416),
; vuelve a la lista (o desaparece, si es una flecha o humo).
.proc lejos
    lda a_xl,x
    sec
    sbc cam_x
    sta k0
    lda a_xh,x
    sbc cam_x+1
    sta k1
    lda k0
    clc
    adc #96
    lda k1
    adc #0
    cmp #2                  ; >= 512: fuera
    bcc @fin
    lda a_ori,x
    cmp #$FF
    beq @libre
    tay
    lda l_flag,y
    cmp #2
    beq @libre
    lda #0
    sta l_flag,y
@libre:
    lda #0
    sta a_tipo,x
@fin:
    rts
.endproc

; dx = Yara - enemigo; dist = |dx| (máx. 255); dyab = |dy|; yizq.
.proc mide
    lda y_wx
    sec
    sbc a_xl,x
    sta dx
    lda y_wx+1
    sbc a_xh,x
    sta dx+1
    ldy #0
    lda dx+1
    bpl @p
    ldy #1                  ; Yara a la izquierda: dist = -dx
    lda #0
    sec
    sbc dx
    sta dist
    lda #0
    sbc dx+1
    beq @y
    bne @sat
@p: lda dx
    sta dist
    lda dx+1
    beq @y
@sat:
    lda #255
    sta dist
@y: sty yizq
    lda y_wy
    sec
    sbc a_y,x
    bcs @d
    eor #$FF
    adc #1
@d: sta dyab
    rts
.endproc

; X += vx (4.4 con signo).
.proc mueve_x
    lda a_vx,x
    asl
    asl
    asl
    asl
    clc
    adc a_xf,x
    sta a_xf,x
    lda a_vx,x
    php
    lsr
    lsr
    lsr
    lsr
    plp
    bpl @p
    ora #$F0
@p: adc a_xl,x              ; (con el acarreo de la fracción)
    sta a_xl,x
    lda a_vx,x
    bmi @n
    lda a_xh,x
    adc #0
    sta a_xh,x
    rts
@n: lda a_xh,x
    adc #$FF
    sta a_xh,x
    rts
.endproc

; px = X del enemigo + A.
.proc px_act
    clc
    adc a_xl,x
    sta px
    lda a_xh,x
    adc #0
    sta px+1
    rts
.endproc

; ¿Hay pared hacia donde se mueve (signo de vx), a la altura del pecho?
; C = 1: sí. Conserva X. (Sin esto el perro saltaba a través de los pilares
; y el herido retrocedía dentro de los muros.)
.proc pared
    lda a_vx,x
    bpl @d
    jsr px_neg
    jmp @p
@d: lda a_tipo,x            ; (el jefe mide 24 de ancho; los demás, 16)
    cmp #T_JEFE
    bne @n
    lda #24
    bne @a
@n: lda #16
@a: jsr px_act
@p: lda a_y,x
    clc
    adc #16
    sta py
    jsr prop                ; (deja en X el metatile)
    and #P_SOLIDO
    bne @si
    cpx #MT_RAMPA           ; las rampas, pared para los enemigos (se metían
    bcc @si                 ; debajo), salvo el perro andando: sube y baja
    ldx i
    lda a_tipo,x
    cmp #T_PERRO
    bne @muro
    lda a_est,x
    cmp #A_SALTA
    beq @muro
    lda #0
    beq @si
@muro:
    lda #P_SOLIDO
@si:
    ldx i
    cmp #1
    rts
.endproc

; ¿Puede seguir andando hacia donde mira? C = 1: hay pared o borde.
; (Llamar después de anda: la pared se mira según vx.) Conserva X.
.proc tope
    jsr pared
    bcs @si
    lda a_izq,x             ; borde: suelo delante de los pies
    beq @d2
    lda #<-1
    jsr px_neg
    jmp @suelo
@d2:
    lda #16
    jsr px_act
@suelo:
    lda a_y,x
    clc
    adc #33
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO|P_ARRIBA  ; (también una viga o una cornisa: con sólo el
    beq @si                 ; macizo se giraban en cada cuadro y se veían dobles)
    clc
    rts
@si:
    sec
    rts
.endproc

; px = X del enemigo - 1 (A no se usa).
.proc px_neg
    lda a_xl,x
    sec
    sbc #1
    sta px
    lda a_xh,x
    sbc #0
    sta px+1
    rts
.endproc

; vx = A hacia donde mira.
.proc anda
    ldy a_izq,x
    beq @p
    eor #$FF
    clc
    adc #1
@p: sta a_vx,x
    rts
.endproc

; Mira hacia Yara.
.proc mira
    lda yizq
    sta a_izq,x
    rts
.endproc

; ---------------------------------------------------------------------------
; Soldado: patrulla, persigue y ataca de cerca.
.proc soldado
    lda a_est,x
    cmp #A_HERIDO
    bne @no_her
    jmp herido
@no_her:
    jsr mide
    lda a_est,x
    cmp #A_ATACA
    beq @ataca
    cmp #A_PERSIGUE
    beq @persigue
    ; patrulla: medio píxel por frame, se da la vuelta en paredes y bordes
    lda dist
    cmp #72
    bcs @pat
    lda dyab
    cmp #24
    bcs @pat
    lda #A_PERSIGUE
    sta a_est,x
@pat:
    lda #8
    jsr anda
    jsr tope
    bcc @mueve
    lda a_izq,x
    eor #1
    sta a_izq,x
    rts
@persigue:
    jsr mira
    lda dist
    cmp #110
    bcc @cerca
    lda #A_PATRULLA
    sta a_est,x
    rts
@cerca:
    cmp #18                 ; a 18 px se planta y ataca
    bcs @va
    lda a_t,x               ; descanso entre ataques
    bne @espera
    lda #FX_ESPADA
    jsr snd_play
    lda #A_ATACA
    sta a_est,x
    lda #28
    sta a_t,x
    rts
@espera:
    dec a_t,x
    rts
@va:
    lda #14
    jsr anda
    jsr tope
    bcs @fin                ; se para en el borde
@mueve:
    jsr mueve_x
    inc a_anim,x
@fin:
    rts
@ataca:
    dec a_t,x
    bne @fin
    lda #A_PERSIGUE
    sta a_est,x
    lda #30
    sta a_t,x
    rts
.endproc

; Perro: patrulla rápido, corre hacia Yara y salta cuando está cerca.
; C = 0 si Yara está a una altura que el perro persigue (en el mundo 3 más:
; las rampas suben 48 px).
.proc cerca_y
    lda mundo
    cmp #3
    bne @l
    lda dyab
    cmp #64
    rts
@l: lda dyab
    cmp #40
    rts
.endproc

.segment "OVL4"            ; (con el mundo 3: en CODE no cabían)
; Un paso (a_vx) del perro por suelo o rampa. C = 1: no puede (pared o borde).
.proc paso_rampa
    jsr pared
    bcs @fin
    lda a_xl,x
    pha
    lda a_xh,x
    pha
    lda a_xf,x
    pha
    jsr mueve_x
    jsr apoya
    bcc @no
    pla
    pla
    pla
    clc
    rts
@no:
    pla
    sta a_xf,x
    pla
    sta a_xh,x
    pla
    sta a_xl,x
    sec
@fin:
    rts
.endproc

; Pone los pies del perro en lo que hay bajo su centro: rampa (mirando de 8 px
; por encima a 8 por debajo) o suelo llano. C = 0: no hay nada (a_y sin tocar).
.proc apoya
    lda #8
    jsr px_act
    lda a_y,x
    clc
    adc #24
    sta py
    lda #3
    sta k2
@r: jsr celda_rampa
    bcs @pone               ; A = Y de la superficie
    lda py
    clc
    adc #8
    sta py
    dec k2
    bne @r
    ldx i
    lda a_y,x               ; suelo llano: su cara de arriba, a 4 px como mucho
    clc
    adc #36
    and #$F0
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO
    beq @no
    lda py
    and #$F0
@pone:
    ldx i
    sec
    sbc #32
    sta a_y,x
    sta a_suelo,x
    sec
    rts
@no:
    ldx i
    clc
    rts
.endproc

.code

.proc perro
    lda a_est,x
    cmp #A_HERIDO
    bne @no_her
    jmp herido
@no_her:
    cmp #A_SALTA
    bne @no_salta
    jmp @salta
@no_salta:
    jsr mide
    lda a_t,x
    beq @t
    dec a_t,x
@t: lda dist
    cmp #96
    bcs @pat
    jsr cerca_y
    bcs @pat
    lda dist
    cmp #4                  ; casi encima de ella no se da la vuelta (cambiaba de
    bcc @m                  ; lado cada frame y se veía doble)
    jsr mira
@m: lda dist
    cmp #44
    bcs @corre
    lda a_t,x
    bne @espera
    lda mundo               ; mundo 3: en una rampa no salta, le corre encima
    cmp #3
    bne @salto
    lda a_y,x
    and #15
    bne @espera
@salto:
    lda #FX_PERRO
    jsr snd_play
    lda #A_SALTA            ; salto hacia ella
    sta a_est,x
    lda #<-52
    sta a_vy,x
    lda #36
    jsr anda
    rts
@espera:
    lda dist                ; esperando para volver a saltar: junto a ella se planta,
    cmp #24                 ; mirándola (si seguía corriendo, la atravesaba y se daba
    bcs @corre              ; la vuelta cada pocos frames)
    rts
@corre:
    lda #30
    bne @ve
@pat:
    lda #16
@ve:
    jsr anda
    lda mundo               ; mundo 3: anda también por las rampas
    cmp #3
    bne @llano
    jsr paso_rampa
    bcs @cortado
    bcc @anim
@llano:
    jsr tope
    bcs @vuelta
    jsr mueve_x
@anim:
    inc a_anim,x
    inc a_anim,x
    rts
@cortado:                   ; no puede seguir y la tiene cerca: se planta
    lda dist                ; mirándola (no le da la espalda)
    cmp #96
    bcs @vuelta
    jsr cerca_y
    bcs @vuelta
    rts
@vuelta:
    lda a_izq,x
    eor #1
    sta a_izq,x
    rts
@salta:
    lda a_y,x               ; en el aire avanza sólo por donde podría ir andando
    pha                     ; (ni paredes, ni rampas, ni bordes): si no, caía
    lda a_suelo,x           ; dentro del caballete de una rampa y no salía
    sta a_y,x
    jsr tope
    pla
    sta a_y,x
    bcs @quieto
    jsr mueve_x
@quieto:
    lda a_vy,x              ; gravedad 4/16
    clc
    adc #4
    sta a_vy,x
    jsr mueve_y
    lda a_vy,x
    bmi @fin
    lda a_y,x
    cmp a_suelo,x
    bcc @fin
    lda a_suelo,x           ; aterriza (en el suelo de donde salió)
    sta a_y,x
    lda #A_PERSIGUE
    sta a_est,x
    lda #50
    sta a_t,x
@fin:
    rts
.endproc

; Y += vy (4.4 con signo).
.proc mueve_y
    lda a_vy,x
    asl
    asl
    asl
    asl
    clc
    adc a_yf,x
    sta a_yf,x
    lda a_vy,x
    php
    lsr
    lsr
    lsr
    lsr
    plp
    bpl @p
    ora #$F0
@p: adc a_y,x
    sta a_y,x
    rts
.endproc

; Un soldado o un perro sin suelo bajo el centro (lo empujó un golpe más
; allá del borde, o el perro saltó hacia Yara por encima de un pozo) pasa a
; caer. Conserva X.
.proc sin_suelo
    lda a_tipo,x
    cmp #T_ARQUERO
    bcs @fin                ; sólo soldados (1) y perros (2)
    lda a_est,x
    cmp #A_SALTA
    bcs @fin                ; en el aire (salto) o ya cayendo
    lda #8
    jsr px_act
    lda a_y,x
    clc
    adc #32
    sta py
    jsr prop
    cpx #MT_RAMPA           ; en una rampa (celdas sin propiedad) hay suelo
    ldx i
    bcs @fin
    and #P_SOLIDO|P_ARRIBA
    bne @fin
    lda #A_CAE
    sta a_est,x
    lda #0
    sta a_vy,x
@fin:
    rts
.endproc

; Cayendo (4 px/frame como mucho): al salir por abajo del nivel muere y no
; vuelve (como si lo hubieran matado).
.proc cae
    lda a_vy,x
    clc
    adc #4
    cmp #64
    bcc @v
    lda #64
@v: sta a_vy,x
    jsr mueve_y
    lda a_y,x
    cmp #208
    bcc @fin
    lda a_ori,x
    cmp #$FF
    beq @l
    tay
    lda #2
    sta l_flag,y
@l: lda #0
    sta a_tipo,x
@fin:
    rts
.endproc

; ---------------------------------------------------------------------------
; El Cazador (jefe del mundo 1, en su campamento). Guarda la distancia con
; Yara (se acerca si está lejos, retrocede mirándola si está cerca) y ataca
; según dónde esté: de lejos apunta la ballesta (quieto: es el aviso) y
; dispara un virote (dos seguidos con poca vida); de cerca embiste con el
; machete hasta estrellarse contra la empalizada y se queda mareado (el
; momento de golpearlo). Sólo se le hiere mareado o silbando (hiere): lo
; demás (andando, apuntando, embistiendo) lo para con el machete. A media vida, una vez, silba y llegan dos
; perros, de uno en uno (no caben los dos con él: son 32 sprites).
; a_dist: bit 7 = ya silbó, bit 6 = falta el 2.º virote, bit 5 = falta el 2.º perro.
VIDA_JEFE = 8
J_LEJOS   = 120             ; más lejos que esto se acerca a Yara
J_CERCA   = 80              ; más cerca, retrocede (la ballesta es de lejos)
J_TIRO    = 90              ; al atacar: desde aquí dispara; más cerca, embiste
.proc jefe
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    jmp herido
@sano:
    jsr segundo_perro
    jsr mide
    lda a_vida,x            ; a media vida, una vez: silba
    cmp #VIDA_JEFE / 2 + 1
    bcs @est
    lda a_dist,x
    bmi @est
    ora #$80
    sta a_dist,x
    lda #FX_SILBIDO         ; el silbido de llamar a los perros
    jsr snd_play
    lda #J_SILBA
    ldy #50
    jmp j_pon
@est:
    lda a_est,x
    cmp #A_APUNTA
    beq j_apunta
    cmp #J_EMBISTE
    bne @q
    jmp j_embiste
@q: cmp #J_MAREADO          ; (mareado, silbando o tras disparar: 8-10)
    bcc @anda
    jmp j_quieto
@anda:
    jsr mira                ; guarda la distancia, mirándola: lejos se acerca,
    lda dist                ; cerca retrocede, en medio espera
    cmp #J_LEJOS
    lda #12
    bcs @camina
    lda dist
    cmp #J_CERCA
    bcs @espera
    lda #<-12
@camina:
    jsr anda
    jsr pared
    bcs @t
    jsr mueve_x
    inc a_anim,x
    bne @t
@espera:
    lda #0
    sta a_vx,x
@t: dec a_t,x
    bne j_fin
    lda dist                ; ataca: de lejos dispara; cerca, embiste
    cmp #J_TIRO
    bcc @emb
    lda #A_APUNTA
    ldy #40
    bne j_pon
@emb:
    lda #FX_ESPADA
    jsr snd_play
    lda #J_EMBISTE
    ldy #0
    ; (sigue)
.endproc
; Pone el estado A, con a_t = Y, y quieto.
.proc j_pon
    sta a_est,x
    tya
    sta a_t,x
    lda #0
    sta a_vx,x
.endproc
j_fin:
    rts

; Apuntando: al acabar dispara (con poca vida, dos veces seguidas).
.proc j_apunta
    lda #0
    sta a_vx,x
    dec a_t,x
    bne j_fin
    jsr dispara
    tya                     ; el virote sale de la punta de la ballesta: a la
    bmi @suelta             ; altura de la culata (fila 17) y 24 px por
    lda a_y,y               ; delante (dispara lo pone en X + 4)
    clc
    adc #7
    sta a_y,y
    lda #20
    sta k0
    lda #0
    sta k1
    lda a_izq,x
    beq @s
    lda #<-12               ; (mirando a la izquierda: X - 8)
    sta k0
    lda #$FF
    sta k1
@s: lda a_xl,y
    clc
    adc k0
    sta a_xl,y
    lda a_xh,y
    adc k1
    sta a_xh,y
@suelta:
    lda #J_DISPARO          ; la ballesta disparada, un momento
    ldy #12
    jmp j_pon
.endproc

; Vuelve a caminar (un rato, hasta el próximo ataque).
.proc j_anda
    lda #A_PATRULLA
    ldy #70
    bne j_pon
.endproc

; Embiste hacia donde mira (más rápido con poca vida) hasta la empalizada.
.proc j_embiste
    lda a_vida,x
    cmp #VIDA_JEFE / 2
    lda #40
    bcs @v
    lda #56
@v: jsr anda
    jsr pared
    bcs @choca
    jsr mueve_x
    inc a_anim,x
    rts
@choca:
    lda #FX_GOLPE           ; se estrella: un golpe seco
    jsr snd_play
    lda #J_MAREADO          ; (~2,7 s: embiste de cerca y, si Yara lo salta,
    ldy #160                ; se estrella al otro lado: tiempo para cruzar)
    bne j_pon
.endproc

; Mareado, silbando o con la ballesta disparada: quieto; al acabar, a caminar
; (tras silbar, con perros; tras disparar con poca vida, otro virote).
.proc j_quieto
    lda #0
    sta a_vx,x
    dec a_t,x
    bne j_fin
    lda a_est,x
    cmp #J_SILBA
    beq @perros
    cmp #J_DISPARO
    bne j_anda
    lda a_vida,x            ; tras disparar, con poca vida: un 2.º virote
    cmp #VIDA_JEFE / 2
    bcs j_anda
    lda a_dist,x
    eor #$40
    sta a_dist,x
    and #$40
    beq j_anda
    lda #A_APUNTA
    ldy #16
    jmp j_pon
@perros:
    lda a_dist,x            ; llega el primero; el segundo, cuando caiga
    ora #$20
    sta a_dist,x
    jsr j_perro
    jmp j_anda
.endproc

; El segundo perro, cuando del primero no queda ni el humo. Conserva X.
.proc segundo_perro
    lda a_dist,x
    and #$20
    beq @r
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    cmp #T_PERRO
    beq @r
    cmp #T_HUMO
    beq @r
    dey
    bpl @l
    lda a_dist,x
    and #$DF
    sta a_dist,x
    lda #FX_PERRO
    jsr snd_play
    ldx i
    jsr j_perro
@r: rts
.endproc

; Un perro por el lado más lejos de Yara, al nivel del jefe. Conserva X.
.proc j_perro
    ldy #0                  ; Yara a la derecha: por la izquierda, mirándola
    sty k1
    lda #40
    sta k0
    lda y_wx+1
    bne @lado
    lda y_wx
    cmp #144
    bcs @lado
    inc k1                  ; Yara a la izquierda: por la derecha
    lda #248
    sta k0
@lado:
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #T_PERRO
    sta a_tipo,y
    lda k0
    sta a_xl,y
    lda k1
    sta a_izq,y
    lda a_y,x
    sta a_y,y
    sta a_suelo,y
    lda #$FF
    sta a_ori,y
    lda #1
    sta a_vida,y
    lda #0
    sta a_xh,y
    sta a_est,y
    sta a_xf,y
    sta a_yf,y
    sta a_vx,y
    sta a_vy,y
    sta a_t,y
    sta a_anim,y
    rts
.endproc

; A = vida del jefe en juego (0 = no hay): la barra del HUD.
.proc act_jefe
    ldx #MAX_ACT-1
@l: lda a_tipo,x
    cmp #T_JEFE
    beq @si
    cmp #T_SERP             ; (la Serpiente: tipo del mundo 2)
    beq @si
    dex
    bpl @l
    lda #0
    rts
@si:
    lda a_vida,x
    rts
.endproc

; Frame del jefe según el estado; andando, alterna los pasos.
.proc frame_jefe
    ldy a_est,x
    lda jefe_tab,y
    cmp #EF_CAZ_QUIETO
    bne @r
    ldy a_vx,x
    beq @r
    lda a_anim,x
    and #8
    beq @q
    lda #EF_CAZ_CAMINA
    rts
@q: lda #EF_CAZ_QUIETO
@r: rts
.endproc

; Arquero: quieto; mira a Yara y, si está a tiro, apunta y dispara.
.proc arquero
    lda a_est,x
    cmp #A_HERIDO
    bne @no_her
    jmp herido
@no_her:
    jsr mide
    lda a_t,x
    beq @listo
    dec a_t,x
    bne @fin2
    lda a_est,x             ; terminó de apuntar: dispara
    cmp #A_APUNTA
    bne @fin2
    lda #A_PATRULLA
    sta a_est,x
    lda #100
    sta a_t,x
    jmp dispara
@fin2:
    rts
@listo:
    lda dist
    cmp #170
    bcs @fin2
    lda dyab
    cmp #48
    bcs @fin2
    jsr mira
    lda #A_APUNTA
    sta a_est,x
    lda #30
    sta a_t,x
    rts
.endproc

; El arquero X suelta una flecha hacia donde mira.
.proc dispara
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #FX_FLECHA
    jsr snd_play
    lda #T_FLECHA
    sta a_tipo,y
    lda #$FF
    sta a_ori,y
    lda #0
    sta a_xf,y
    sta a_dist,y
    sta a_est,y
    lda a_izq,x
    sta a_izq,y
    lda a_y,x               ; asta (fila 28 de su caja) a la altura del arco (Y+10)
    sec
    sbc #18
    sta a_y,y
    lda a_xl,x
    clc
    adc #4
    sta a_xl,y
    lda a_xh,x
    adc #0
    sta a_xh,y
    lda #48                 ; 3 px/frame
    ldx a_izq,y
    beq @v
    lda #<-48
@v: sta a_vx,y
    ldx i
    rts
.endproc

; Flecha: vuela recta; se rompe contra lo sólido o a los 200 px.
.proc flecha
    jsr mueve_x
    lda a_dist,x
    clc
    adc #3
    sta a_dist,x
    cmp #200
    bcs @fin
    lda a_izq,x             ; punta
    beq @d
    lda #0
    beq @p
@d: lda #7
@p: jsr px_act
    lda a_y,x
    clc
    adc #28
    sta py
    jsr prop
    ldx i
    and #P_SOLIDO
    beq @sigue
@fin:
    lda #0
    sta a_tipo,x
@sigue:
    rts
.endproc

; Humo de un enemigo muerto: dura a_t frames.
.proc humo
    dec a_t,x
    bne @fin
    lda #0
    sta a_tipo,x
@fin:
    rts
.endproc

; Herido: retrocede parpadeando y vuelve a perseguir.
.proc herido
    lda mundo               ; (el perro en el mundo 3, siguiendo la rampa)
    cmp #3
    bne @llano
    lda a_tipo,x
    cmp #T_PERRO
    bne @llano
    jsr paso_rampa
    jmp @t
@llano:
    jsr pared               ; retrocede, pero no dentro de un muro
    bcs @t
    jsr mueve_x
@t: dec a_t,x
    bne @fin
    lda #A_PERSIGUE
    sta a_est,x
    lda #0
    sta a_vx,x
    lda #20
    sta a_t,x
@fin:
    rts
.endproc

; ---------------------------------------------------------------------------
; Choques de la casilla X con Yara y con su lanza.
.proc choques
    lda a_tipo,x
    cmp #T_HUMO
    beq @fin
    cmp #T_CHISPA
    beq @fin
    cmp #T_ESTAL2           ; los trozos de la estalactita: sólo se ven
    beq @fin
    jsr caja                ; k0..k1 = X izq./der. de la caja (8 bits relativos
    lda a_est,x             ; a la pantalla), sy/k2 = Y arriba/abajo
    cmp #A_HERIDO
    bne @sano
    jsr golpe_lanza         ; herido: la estocada no le vuelve a dar (sería el
    jmp @vivo               ; mismo golpe), pero la lanza en vuelo sí
@sano:
    lda a_tipo,x
    cmp #T_FLECHA
    beq @toca
    cmp #T_W2
    bcc @golpe
    tay                     ; mundo 2: a lo que vuela o arde no se le golpea
    lda w2_clase-T_W2,y
    and #C_SIN_GOLPE
    bne @toca
@golpe:
    jsr golpe_yara
@vivo:
    ldx i
    lda a_tipo,x
    cmp #T_HUMO
    beq @fin
@toca:
    ; ¿toca a Yara? caja de Yara: x+3..x+12, y+2..y+31
    jsr solapa_yara
    bcc @fin
    ldx i
    lda a_tipo,x            ; la flecha recta del templo va alta: agachada
    cmp #T_FLECHA2          ; del todo (el cuerpo baja 8 px) le pasa por encima
    bne @da
    lda y_agacha
    cmp #4                  ; AG_ABAJO (player.s)
    bcs @fin
@da:
    lda a_tipo,x            ; la Serpiente aturdida, retirándose o muriendo no daña
    cmp #T_SERP
    bne @dn
    lda a_est,x
    cmp #S_CLAVADA
    bcs @fin
@dn:
    lda yizq                ; 1: Yara a la izquierda, el golpe viene de la derecha
    jsr jug_dano
    ldx i
    lda a_tipo,x            ; la flecha se rompe al dar
    cmp #T_FLECHA
    beq @rompe
    cmp #T_W2
    bcc @fin
    tay
    lda w2_clase-T_W2,y
    and #C_ROMPE            ; las flechas y la antorcha se deshacen; el fuego no
    beq @fin
@rompe:
    lda #0
    sta a_tipo,x
@fin:
    rts
.endproc

; Caja del enemigo X en coordenadas del mundo: sx (16 bits) = izquierda,
; k1 = ancho, sy = arriba, k2 = abajo.
.proc caja
    ldy a_tipo,x
    lda a_xl,x
    clc
    adc caja_x,y
    sta sx
    lda a_xh,x
    adc #0
    sta sx+1
    lda caja_w,y
    sta k1
    lda a_y,x
    clc
    adc caja_y0,y
    sta sy
    lda a_y,x
    clc
    adc caja_y1,y
    sta k2
    lda a_est,x             ; al atacar la caja se alarga hacia delante: la
    cmp #A_ATACA            ; cabeza de la culebra hasta su punta, la espada del
    bne @mide               ; soldado 12
    cpy #T_CULEBRA          ; (la cabeza llega 29 px a la derecha del ancla y 15 a la izquierda)
    bne @sol
    lda a_izq,x
    beq @der
    lda #16
    bne @alarga
@der:
    lda #5
    bne @alarga
@sol:
    cpy #T_SOLDADO
    bne @mide
    lda a_t,x
    cmp #20
    bcs @mide
    lda #12
@alarga:
    pha
    clc
    adc k1
    sta k1
    pla
    ldy a_izq,x
    beq @mide
    eor #$FF                ; sx - A
    sec
    adc sx
    sta sx
    bcs @mide
    dec sx+1
@mide:
    jmp mide                ; (para yizq)
.endproc

; C = 1 si la caja (sx, k1, sy, k2) toca la de Yara.
.proc solapa_yara
    ; Y: y_wy+2 <= k2 y y_wy+31 >= sy
    lda y_wy
    clc
    adc #2
    cmp k2
    beq @y2
    bcs @no
@y2:
    lda y_wy
    clc
    adc #31
    bcs @y3                 ; (pasó de 255: abajo del todo)
    cmp sy
    bcc @no
@y3:
    ; X: y_wx+3 <= sx+k1 y y_wx+12 >= sx  (con 16 bits)
    lda sx
    clc
    adc k1
    sta px
    lda sx+1
    adc #0
    sta px+1
    lda y_wx
    clc
    adc #3
    tax
    lda y_wx+1
    adc #0
    cmp px+1
    bcc @x2
    bne @no
    cpx px
    beq @x2
    bcs @no
@x2:
    lda y_wx
    clc
    adc #12
    tax
    lda y_wx+1
    adc #0
    cmp sx+1
    bcc @no
    bne @si
    cpx sx
    bcc @no
@si:
    sec
    rts
@no:
    clc
    rts
.endproc

; ¿Le da la lanza en vuelo (su punta)? Si sí, lo hiere, la lanza vuelve a la
; mano y C = 1.
.proc golpe_lanza
    lda l_est
    cmp #1
    bne @no
    jsr punta               ; px, py
    jsr dentro
    bcc @no
    lda #0
    sta l_est
    jsr hiere
    sec
    rts
@no:
    ldx i
    clc
    rts
.endproc

; ¿Le da la estocada de Yara o la lanza en vuelo? Si sí, lo hiere.
.proc golpe_yara
    jsr golpe_lanza
    bcs @fin
@estocada:
    lda y_est
    cmp #E_GOLPE
    bne @no
    lda y_frame
    ldx #11                 ; a la altura del pecho
    cmp #F_GOLPE2
    beq @alto
    ldx #22                 ; agachada: a la de un perro
    cmp #F_BAJO2
    bne @no
@alto:
    txa
    clc
    adc y_wy
    sta py
    ; punta: 26 px por delante con la lanza, 18 con el cuchillo
    lda #26
    ldx l_est
    beq @larga
    lda #18
@larga:
    ldx y_izq
    beq @der
    sec                     ; a la izquierda: px = x + 16 - alcance
    sbc #16
    sta k0
    lda y_wx
    sec
    sbc k0
    sta px
    lda y_wx+1
    sbc #0
    sta px+1
    jmp @mira
@der:
    clc
    adc y_wx
    sta px
    lda y_wx+1
    adc #0
    sta px+1
@mira:
    ldx i
    jsr dentro
    bcs hiere
    ; también la mitad del recorrido (que no atraviese a uno pegado)
    lda y_wx
    clc
    adc #8
    sta px
    lda y_wx+1
    adc #0
    sta px+1
    jsr dentro
    bcs hiere
@no:
@fin:
    ldx i
    rts
.endproc

; C = 1 si (px, py) cae dentro de la caja sx, k1, sy, k2.
.proc dentro
    lda py
    cmp sy
    bcc @no
    cmp k2
    beq @y
    bcs @no
@y: lda px                  ; px - sx en 0..k1
    sec
    sbc sx
    tay
    lda px+1
    sbc sx+1
    bne @no
    cpy k1
    beq @si
    bcs @no
@si:
    sec
    rts
@no:
    clc
    rts
.endproc

; Hiere a la casilla i: retrocede, o muere (humo) si no le queda vida.
.proc hiere
    ldx i
    lda a_tipo,x
    cmp #T_SERP             ; la Serpiente sólo pierde vida aturdida (clavada)
    beq @sserp
    jmp @nserp
@sserp:
    lda a_est,x
    cmp #S_CLAVADA
    beq @sclava
    bcc @scuenta            ; acechando, echándose atrás o embistiendo
    cmp #S_RETIRA
    beq @scuenta
    jmp @para               ; (surgiendo, cayendo o muriendo: nada)
@scuenta:
    lda a_vy,x              ; un golpe cada ~20 frames (la estocada dura varios)
    bne @sp
    lda #20
    sta a_vy,x
    inc a_vx,x              ; cuenta golpes: al tercero cae la cabeza al suelo
    lda #1
    jsr chispa              ; (chispas de metal)
    lda #FX_GOLPE
    jsr snd_play
    ldx i
    lda a_vx,x
    cmp #3
    bcc @sretro
    lda #0
    sta a_vx,x
    lda #S_ATURDE
    sta a_est,x
    lda #26                 ; se tambalea y cae (trampas.s, @aturde)
    sta a_t,x
    rts
@sretro:
    lda #S_RETIRA           ; el golpe la echa atrás
    sta a_est,x
    lda #14
    sta a_t,x
    rts
@sp: jmp @para
@sclava:
    lda a_vy,x              ; (recién caída: aún no se la hiere)
    bne @sp
    lda #0
    jsr chispa
    ldx i
    lda #30                 ; (sin contar el mismo golpe otra vez al retirarse)
    sta a_vy,x
    dec a_vida,x
    lda a_vida,x
    sta j_vida              ; (por si Yara pierde una vida)
    beq @smuere
    lda #FX_GOLPE           ; (la piedra recibe un golpe pesado)
    jsr snd_play
    ldx i
    lda #S_RETIRA
    sta a_est,x
    lda #24
    sta a_t,x
    rts
@smuere:
    lda #FX_EN_MUERE
    jsr snd_play
    ldx i
    lda #S_MUERE
    sta a_est,x
    lda #90
    sta a_t,x
    rts
@nserp:
    lda a_tipo,x            ; (mundo 3: el escudo del Escudero, en el módulo)
    cmp #T_SOLDADO
    bne @ns
    ldy mundo
    cpy #3
    bne @ns
    jsr W3_ESCUDO
    ldx i
    bcs @para
@ns:lda a_tipo,x            ; el Cazador sólo se deja herir mareado o silbando
    cmp #T_JEFE             ; (8-9): lo demás lo para con el machete (si no, se
    bne @dano               ; le mataba a lanzazos mientras apuntaba)
    lda a_est,x
    cmp #J_MAREADO
    bcc @para
    cmp #J_DISPARO
    bcc @dano
@para:
    lda #FX_ESPADA
    jsr snd_play
    lda #1                  ; chispas de metal
    jmp chispa
@dano:
    lda #0                  ; el destello de la herida
    jsr chispa
    ldx i
    dec a_vida,x
    php
    lda a_vida,x            ; (el jefe: su vida, por si Yara pierde una)
    ldy a_tipo,x
    cpy #T_JEFE
    bne @nj
    sta j_vida
@nj: plp
    beq @muere
    lda #FX_EN_HERIDO
    ldy a_tipo,x
    cpy #T_JEFE
    bne @se
    lda #FX_GOLPE           ; al Cazador le llega un golpe, no un chillido
@se:jsr snd_play
    lda #A_HERIDO
    sta a_est,x
    lda #16
    sta a_t,x
    lda #20                 ; hacia atrás, lejos de Yara
    ldy yizq
    bne @v
    lda #<-20
@v: sta a_vx,x
    rts
@muere:
    lda a_tipo,x            ; el Cazador vencido suelta la tablilla (salida.s):
    cmp #T_JEFE             ; el nivel acaba cuando Yara la recoge
    bne @m
    ldy a_y,x
    lda a_xl,x
    pha
    lda a_xh,x
    tax
    pla
    jsr tab_inicia
    lda #$1F                ; destello blanco: sube a todo blanco y vuelve
    ldx #1
    ldy #1
    jsr vid_fade
    ldx i
@m: lda #FX_EN_MUERE
    jsr snd_play
    lda a_ori,x
    cmp #$FF
    beq @h
    tay
    lda #2
    sta l_flag,y
@h: lda #T_HUMO
    sta a_tipo,x
    lda #$FF
    sta a_ori,x
    lda #24
    sta a_t,x
    rts
.endproc

; Chispa del tipo A (0 herida, 1 bloqueo) donde la casilla i recibe el
; golpe: en su lado que da a Yara, en el centro de su caja de golpe. Las del bloqueo
; saltan hacia ella (dibujadas mirando a la derecha: Yara a la izquierda).
.proc chispa
    sta k0
    ldx i
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts                     ; sin sitio: sin chispa
@si:
    lda #T_CHISPA
    sta a_tipo,y
    lda k0
    sta a_est,y
    lda #T_CHISPA_DUR
    sta a_t,y
    lda #$FF
    sta a_ori,y
    lda yizq                ; Yara a la izquierda: en su borde izquierdo
    eor #1
    sta a_izq,y
    beq @izq
    lda #8                  ; a la derecha: en el borde derecho
    bne @x
@izq:
    lda #<-8
@x: sta k1
    clc
    adc a_xl,x
    sta a_xl,y
    lda k1                  ; (con signo)
    and #$80
    beq @p
    lda #$FF
@p: adc a_xh,x
    sta a_xh,y
    sty k1                  ; Y: el centro de su caja de golpe (pecho del
    ldy a_tipo,x            ; soldado o del jefe, cuerpo del perro); como se
    lda caja_y0,y           ; dibuja de 16 de alto, abajo en la caja de 32
    clc                     ; (dibuja_uno), su Y es ese centro - 24
    adc caja_y1,y
    lsr
    sec
    sbc #24
    clc
    adc a_y,x
    ldy k1
    sta a_y,y
    rts
.endproc

; ---------------------------------------------------------------------------
; Sprites 11-31: los enemigos que se ven. Si no caben todos se queda fuera lo
; último: primero se dibuja el jefe, después los demás por orden de casilla y
; al final las chispas de los golpes. (Después de jug_dibuja: con y_mpack, Yara
; ya ha escrito los sprites 11 y 12.)
.proc act_dibuja
    jsr br_modo
    lda #SLOT0
    ldy y_mpack
    beq @s
    lda #SLOT0_MUERE
@s: sta sl
    lda #30                 ; (30 y 31: el sol, o el polvo del 2-5)
    ldy y_mpack             ; con Yara muerta sólo quedan 17 sprites: en el 2-5 la
    beq @f                  ; Serpiente (19) usa también el 30 y el 31 (sin polvo)
    ldy mundo
    cpy #2
    bne @f
    ldy niv_num
    cpy #5
    bne @f
    lda #32
@f: ldy mundo               ; (mundo 3: del 40 en adelante, las brasas; los tiros
    cpy #3                  ; y los carros se ponen detrás de los enemigos)
    bne @g
    lda #40
@g: sta sl_fin
    ldx #MAX_ACT-1          ; el jefe, antes que nada
@j: lda a_tipo,x
    cmp #T_JEFE
    beq @jefe
    dex
    bpl @j
    bmi @resto
@jefe:
    stx i
    jsr dibuja_uno
@resto:
    lda #0
    sta chispas
    ldx #0
@b: stx i
    lda a_tipo,x
    beq @sig
    cmp #T_JEFE
    beq @sig
    cmp #T_CHISPA
    bne @d
    inc chispas             ; (para el final)
    bne @sig
@d: jsr dibuja_uno
@sig:
    ldx i
    inx
    cpx #MAX_ACT
    bne @b
    lda chispas
    beq @sin
    ldx #0
@c: stx i
    lda a_tipo,x
    cmp #T_CHISPA
    bne @sig2
    jsr dibuja_uno
@sig2:
    ldx i
    inx
    cpx #MAX_ACT
    bne @c
@sin:
    ldx sl                  ; apaga los que sobran
@off:
    cpx sl_fin
    bcs @fin
    ldy x5,x
    lda #SPR_OFF
    sta OAM_Y,y
    inx
    bne @off
@fin:
    jmp brasas
.endproc

; ---------------------------------------------------------------------------
; La aldea ardiendo (1-1): brasas que suben de los techos y el brillo del
; incendio (el color de las brasas parpadea). Sólo mientras la aldea está a la
; vista (cámara en las primeras columnas); entonces los sprites 24-31 son
; suyos (sl_fin = 24) y después vuelven a ser de los enemigos.
.proc br_init
    lda #0
    sta br_act
    sta br_n
    sta br_pal
    ldx #N_BR-1
@i: txa
    sta br_s,x
    asl                     ; (escalonadas: no salen todas a la vez)
    asl
    sta k1
    txa
    asl
    asl
    asl
    clc
    adc k1
    sta br_t,x
    dex
    bpl @i
    rts
.endproc

.proc br_modo
    lda mundo
    cmp #1
    bne @no
    lda niv_num
    cmp #1
    bne @no
    lda cam_x+1
    beq @si
    cmp #1
    bne @no
    lda cam_x
    cmp #144                ; (hasta la columna 25)
    bcs @no
@si:
    lda #SPR_BR
    sta sl_fin
    lda #1
    sta br_act
    rts
@no:
    lda br_act
    beq @r
    lda #0
    sta br_act
    lda #SLOT_FIN           ; los sprites vuelven a los enemigos y el color, a su sitio
    sta sl_fin
    lda #0
    sta br_pal
    ldy #10                 ; (las llamas, a su color)
    ldx #<$0A43
    lda #>$0A43
    jsr pq_put
    ldy #58
    ldx #<$0FC3
    lda #>$0FC3
    jmp pq_put
@r: rts
.endproc

.proc brasas
    lda br_act
    bne @on
    rts
@on:
    lda frames              ; el brillo: cada 4 frames, otro tono de la llama
    and #3
    bne @b
    lda frames
    lsr
    lsr
    sta k0
    lsr
    lsr
    lsr
    eor k0
    and #7
    sta k0
    tax
    lda br_tono_l,x
    sta k2
    lda br_tono_h,x
    ldx k2
    ldy #58                 ; las brasas (paleta 6, sólo suya)
    jsr pq_put
    lda cam_x+1             ; y las llamas (paleta 2: la comparten las ruinas, y su
    bne @nof                ; bloque, en la columna 35, no se ve hasta que la cámara pasa de 240)
    lda cam_x
    cmp #240
    bcs @nof
    ldx k0
    lda br_llama_l,x
    sta k2
    lda br_llama_h,x
    ldx k2
    ldy #10
    jsr pq_put
    lda #1
    sta br_pal
    bne @b
@nof:
    lda br_pal
    beq @b
    lda #0
    sta br_pal
    ldy #10
    ldx #<$0A43
    lda #>$0A43
    jsr pq_put
@b:
    ldx #N_BR-1
@e: stx k1
    inc br_t,x
    lda br_t,x
    cmp #BR_VIDA
    bcc @vive
    lda #0
    sta br_t,x
    ldy br_n                ; sale de otro punto de los techos
    iny
    cpy #12
    bcc @n
    ldy #0
@n: sty br_n
    tya
    sta br_s,x
@vive:
    ldy br_s,x
    lda br_xl,y             ; X: salida + deriva con el viento + vaivén
    sta sx
    lda br_xh,y
    sta sx+1
    lda br_t,x
    lsr
    lsr
    lsr
    clc
    adc sx
    sta sx
    bcc @sw
    inc sx+1
@sw:lda br_t,x
    lsr
    lsr
    sta k0
    txa
    asl
    clc
    adc k0
    and #7
    tay
    lda br_vaiven,y
    clc
    adc sx
    sta sx
    bcc @px
    inc sx+1
@px:lda sx                  ; a pantalla
    sec
    sbc cam_x
    sta sx
    lda sx+1
    sbc cam_x+1
    sta sx+1
    beq @xok
    cmp #1
    bne @fuera
    lda sx
    cmp #<320
    bcs @fuera
@xok:
    ldy br_s,x              ; Y: sube más deprisa unas que otras
    lda br_t,x
    lsr
    sta k2
    txa
    and #1
    beq @y
    lda br_t,x
    lsr
    lsr
    clc
    adc k2
    sta k2
@y: lda br_y,y
    sec
    sbc k2
    bcc @fuera
    cmp #28
    bcc @fuera
    sta sy
    lda br_t,x              ; el dibujo según la edad (se apaga parpadeando)
    cmp #95
    bcc @pat
    and #1
    bne @fuera
    lda br_t,x
@pat:
    cmp #75
    bcs @p3
    cmp #40
    bcs @p2
    txa
    and #1
    clc
    adc #73
    bne @pon                ; (73 o 74: tres chispitas)
@p2:lda #75
    bne @pon
@p3:lda #76
@pon:
    sta k2
    ldx k1
    lda x5+SPR_BR,x
    tay
    lda sx
    sta OAM_X,y
    lda sy
    sta OAM_Y,y
    lda k2
    sta OAM_T,y
    lda sx+1
    and #1
    asl
    asl
    ora #$1A                ; paleta de sprite 6, al doble de tamaño
    sta OAM_F,y
    jmp @sig
@fuera:
    ldx k1
    lda x5+SPR_BR,x
    tay
    lda #SPR_OFF
    sta OAM_Y,y
@sig:
    ldx k1
    dex
    bmi @rf
    jmp @e
@rf:
    rts
.endproc

.rodata
; Puntos de salida de las brasas (X del mundo menos 2, Y en pantalla): los techos
; de las dos chozas.
br_xl:    .byte 68, 80, 90, 98, 74, 86, 42, 54, 64, 48, 72, 58
br_xh:    .byte 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1
br_y:     .byte 108, 116, 124, 130, 136, 120, 126, 134, 122, 138, 130, 118
br_vaiven: .byte 0, 1, 3, 4, 4, 3, 1, 0
; Tonos del color 2 de la paleta 2 (las llamas), RGB444 (A43 es el normal).
br_llama_l: .byte $43, $54, $65, $32, $43, $76, $54, $43
br_llama_h: .byte $0A, $0B, $0C, $09, $0A, $0D, $0B, $08
; Tonos del color 2 de la paleta de sprite 6 (las brasas), RGB444 (FC3 es el normal).
br_tono_l: .byte $C3, $D4, $B2, $A2, $C3, $E6, $D4, $C3
br_tono_h: .byte $0F, $0F, $0F, $0E, $0F, $0F, $0F, $0F
.code

; Elige el frame de la casilla i según su tipo y estado.
.proc frame_de
    lda a_tipo,x
    cmp #T_CHISPA
    bne @j
    lda a_t,x               ; la chispa: 3 dibujos, del 1.º al 3.º
    ldy #2
    cmp #4
    bcc @k
    dey
    cmp #7
    bcc @k
    dey
@k: lda a_est,x             ; (bloqueo: los 3 siguientes)
    beq @g
    iny
    iny
    iny
@g: lda chispa_tab,y
    rts
@j: cmp #T_JEFE
    bne @s
    jmp frame_jefe
@s: cmp #T_SOLDADO
    bne @perro
    lda a_est,x
    cmp #A_HERIDO
    bne @at
    lda #EF_SOLDADO_HERIDO
    rts
@at:
    cmp #A_ATACA            ; el ataque (28 frames): guardia, golpe, recupera
    bne @anda
    lda a_t,x
    cmp #20
    lda #EF_SOLDADO_GUARDIA
    bcs @r
    lda a_t,x
    cmp #8
    lda #EF_SOLDADO_GOLPE
    bcs @r
    lda #EF_SOLDADO_RECUPERA
@r: rts
@anda:
    lda a_anim,x            ; 6 frames, uno cada 8 pasos
    lsr
    lsr
    lsr
@m6:
    cmp #6
    bcc @i6
    sbc #6
    bcs @m6
@i6:
    tay
    lda soldado_tab,y
    rts
@perro:
    cmp #T_PERRO
    bne @arq
    lda a_est,x
    cmp #A_SALTA
    bne @galope
    lda #EF_PERRO5          ; en el aire, con las fauces abiertas
    rts
@galope:
    lda a_anim,x            ; galope de 4, uno cada 4 pasos
    lsr
    lsr
    and #3
    tay
    lda perro_tab,y
    rts
@arq:
    cmp #T_ARQUERO
    bne @fle
    lda a_est,x
    cmp #A_APUNTA
    bne @a1
    lda #EF_ARQUERO2
    rts
@a1:
    lda a_t,x               ; recién disparado (espera de 100): suelta la cuerda
    cmp #88
    lda #EF_ARQUERO1
    bcc @a2
    lda #EF_ARQUERO3
@a2:
    rts
@fle:
    cmp #T_FLECHA
    bne @humo
    lda #EF_FLECHA
    rts
@humo:
    lda #EF_HUMO
    rts
.endproc

.proc dibuja_uno
    lda a_tipo,x
    cmp #T_W2
    bcc @w1
    jmp w2_dibuja
@w1:
    ldy mundo               ; mundo 3: el arquero de las murallas y su flecha
    cpy #3                  ; (en el mundo 3 el módulo dibuja a soldados,
    bne @n3                 ; perros y arqueros: los suyos, o dibuja_w1)
    cmp #T_FLECHA
    bcc @arq
    bne @n3
    jmp W3_FLECHA
@arq:
    jmp W3_ARQ
@n3:
.endproc
.proc dibuja_w1
    lda a_est,x             ; herido: parpadea
    cmp #A_HERIDO
    bne @v
    lda a_tipo,x
    cmp #T_FLECHA
    bcs @v
    lda a_t,x
    and #2
    beq @v
    rts
@v: lda a_xl,x              ; X en pantalla: 0..319 (los que asoman por la
    sec                     ; izquierda no se dibujan)
    sbc cam_x
    sta sx
    lda a_xh,x
    sbc cam_x+1
    sta sx+1
    beq @xok
    cmp #1
    bne @fuera
    lda sx
    cmp #<320
    bcc @xok
@fuera:
    rts
@xok:
    lda a_izq,x
    sta fl
    lda a_y,x
    sta sy
    jsr frame_de
    ldy a_tipo,x            ; el jefe y las chispas, en la 2.ª tabla
    cpy #T_JEFE
    ldy #0
    bcc @t1
    ldy #2
@t1:
    sty tb
    clc
    adc tablas_fr,y
    sta fp
    lda tablas_fr+1,y
    adc #0
    sta fp+1
    ldy #0
    lda (fp),y
    sta k0                  ; ancho en tiles
    iny
    lda (fp),y
    sta k1                  ; alto en tiles
    iny
    lda (fp),y
    sta pk                  ; (el jefe: las paletas de sus 4 filas)
    ldx fl
    beq @f
    ora #FLIP_X
    ldy k0                  ; el jefe apuntando a la izquierda: la ballesta
    cpy #4                  ; asoma por la izquierda, el cuerpo no se mueve
    bne @f
    pha
    lda sx
    sec
    sbc #8
    sta sx
    bcs @p
    dec sx+1
@p: pla
@f: sta k2                  ; paleta y espejo
    lda k0                  ; el perro (24 px): centrado en su caja de 16
    cmp #3
    bne @no3
    lda tb
    bne @no3
    lda sx
    sec
    sbc #4
    sta sx
    bcs @no3
    dec sx+1
@no3:
    lda #4                  ; Y en pantalla de la fila 0: Y + 24 + (4 - alto) * 8
    sec
    sbc k1
    asl
    asl
    asl
    clc
    adc sy
    clc
    adc #24
    sta sy
    lda #3
    sta pidx
    lda #0
    sta fil
@fila:
    lda #0
    sta col
@col:
    ldy pidx
    lda (fp),y
    cmp #$FF
    beq @salta              ; tile vacío
    ldx sl
    cpx sl_fin
    bcs @fin                ; sin sprites libres
    ldy x5,x
    sty spr_so
    sta OAM_T,y
    lda col                 ; columna en pantalla (con espejo, al revés)
    ldy fl
    beq @c
    lda k0
    clc
    sbc col                 ; ancho - 1 - col
@c: asl
    asl
    asl
    clc
    adc sx
    ldy spr_so
    sta OAM_X,y
    lda sx+1
    adc #0
    and #1
    asl                     ; bit 8 de X, en FLAGS
    asl
    sta spr_x8
    lda fil
    asl
    asl
    asl
    clc
    adc sy
    ldy spr_so
    sta OAM_Y,y
    lda k2
    ldy k0
    cpy #3
    bcc @pf
    ldy tb                  ; (sólo el jefe, en la 2.ª tabla: el perro también
    beq @pf                 ; mide 3 de ancho)
    lda pk                  ; el jefe: la paleta de la fila fil
    ldy fil
    beq @p0
@sh: lsr
    lsr
    dey
    bne @sh
@p0: and #3
    ldy fl
    beq @pf
    ora #FLIP_X
@pf: ora spr_x8
    ldy spr_so
    sta OAM_F,y
    inc sl
@salta:
    inc pidx
    inc col
    lda col
    cmp k0
    bne @col
    inc fil
    lda fil
    cmp k1
    beq @fin
    jmp @fila
@fin:
    ldx i
    lda a_tipo,x            ; el jefe mareado: sus estrellitas
    cmp #T_JEFE
    bne @r
    lda a_est,x
    cmp #J_MAREADO
    beq estrellas
@r: rts
.endproc

; Las 3 estrellitas del mareo, girando sobre la cabeza del jefe (sx, sy: su
; esquina en la pantalla, de dibuja_uno). La vuelta (16 posiciones) sigue al
; contador del mareo; titilan alternando grande y pequeña.
.proc estrellas
    lda a_t,x
    lsr
    lsr
    sta k0                  ; fase de la vuelta
    lda #0
    sta k1                  ; estrella 0-2
@e: ldy k1
    lda k0
    clc
    adc fase_estrella,y
    and #15
    tay
    ldx sl
    cpx sl_fin
    bcs @fin                ; sin sprites libres
    lda x5,x
    sta spr_so
    lda estrella_dy,y       ; X (con signo) e Y respecto al jefe
    pha
    lda estrella_dx,y
    pha
    clc
    adc sx
    ldy spr_so
    sta OAM_X,y
    pla
    and #$80
    beq @h
    lda #$FF
@h: adc sx+1
    and #1
    asl                     ; bit 8 de X, en FLAGS
    asl
    sta spr_x8
    pla
    clc
    adc sy
    sta OAM_Y,y
    lda k0
    lsr
    clc
    adc k1
    and #1
    ora #T_ESTRELLA         ; (126 grande, 127 pequeña)
    sta OAM_T,y
    lda #1                  ; paleta s1 (oro)
    ora spr_x8
    sta OAM_F,y
    inc sl
    inc k1
    lda k1
    cmp #3
    bne @e
@fin:
    ldx i
    rts
.endproc

.rodata
; Frames: los enemigos (en_frames) y, aparte, el jefe y los efectos de golpe
; (en_frames2): juntos pasaban de 256 bytes (el desplazamiento es de 8 bits).
tablas_fr:  .word en_frames, en_frames2
en_frames:  EN_FRAMES
en_frames2: CAZ_FRAMES      ; (el jefe: EF_CAZ_*)
    EFECTOS_FRAMES          ; (y los efectos de golpe: EF_GOLPE*, EF_BLOQUEO*)
chispa_tab: .byte EF_GOLPE1, EF_GOLPE2, EF_GOLPE3, EF_BLOQUEO1, EF_BLOQUEO2, EF_BLOQUEO3
soldado_tab: .byte EF_SOLDADO1, EF_SOLDADO2, EF_SOLDADO3, EF_SOLDADO4, EF_SOLDADO5, EF_SOLDADO6
perro_tab:   .byte EF_PERRO1, EF_PERRO2, EF_PERRO3, EF_PERRO4
; por tipo (0 nada, soldado, perro, arquero, flecha, humo, jefe)
vidas_tab: .byte 0, 2, 1, 1, 1, 1, VIDA_JEFE, 0, 2, 1, 1, 2, 1, 1, 3, 1, 1, 2, 1, 1, VIDA_SERP    ; (la chispa no viene de la lista)
caja_x:    .byte 0, 3, 1, 3, 0, 0, 5, 0, 3, 0, 0, 3, 3, 2, 3, 2, 1, 0, 4, 0, 0
caja_w:    .byte 0, 9, 14, 9, 7, 0, 14, 0, 9, 15, 7, 9, 9, 11, 10, 11, 13, 24, 8, 0, 31
caja_y0:   .byte 0, 2, 20, 2, 27, 0, 2, 0, 8, 27, 27, 2, 3, 4, 2, 8, 10, 16, 0, 0, 0
caja_y1:   .byte 0, 31, 31, 31, 29, 0, 31, 0, 31, 29, 29, 31, 13, 15, 31, 20, 22, 28, 15, 0, 23
; mundo 2, por tipo desde T_W2: 1 de la escolta, 2 no se golpea, 4 se rompe al dar
w2_clase:  .byte C_ESCOLTA, C_SIN_GOLPE|C_ROMPE, C_SIN_GOLPE|C_ROMPE
           .byte C_ESCOLTA, C_SIN_GOLPE|C_ROMPE, C_SIN_GOLPE
           .byte C_ESCOLTA, 0, 0, 0
           .byte C_SIN_GOLPE|C_ROMPE, C_SIN_GOLPE   ; la estalactita y sus trozos
           .byte 0                                  ; la Serpiente de piedra
; frame del jefe por estado (0-10); andando alterna con CAZ_CAMINA
fase_estrella: .byte 0, 5, 11  ; (las 3 repartidas en la vuelta)
    ESTRELLAS_VUELTA
jefe_tab:  .byte EF_CAZ_QUIETO, EF_CAZ_QUIETO, EF_CAZ_QUIETO, EF_CAZ_QUIETO
           .byte EF_CAZ_QUIETO, EF_CAZ_APUNTA, EF_CAZ_QUIETO, EF_CAZ_EMBISTE
           .byte EF_CAZ_MAREADO, EF_CAZ_SILBA, EF_CAZ_DISPARA
