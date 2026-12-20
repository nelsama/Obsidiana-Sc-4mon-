; Yara: física, colisión con los metatiles, estados y lanza.
;
; Coordenadas del mundo: X en píxeles (0 .. niv_px-16) con 8 bits de
; fracción; Y en píxeles desde la fila 0 de metatiles (pantalla = Y + 24).
; Velocidades en 8.8 con signo. Caja de colisión: x+3 .. x+12, y+2 .. y+31
; (rodando, desde y+16). Los pies están en y+32.
;
; Controles (2026-12-01, con el botón 2 del joystick): izq./der. = correr,
; botón 2 = saltar, ARRIBA = agarrarse a una liana y trepar, ABAJO =
; agacharse, FIRE = golpe (agachada: estocada baja), ARRIBA + FIRE = lanzar o
; recuperar la lanza, ABAJO + botón 2 o pulsador A = rodar.
.include "hardware.s"
.include "nivel.inc"
.include "gfx.inc"
.include "yara_lanza.inc"
.import niv_mt, anim_pon, anim_dir, anim_res, snd_play
.import vid_spat_ps, x5, spr_so, spr_x8, anim_init, muerte_ps, carga_spr_tras_morir, mundo, g_f
.ifdef DEPURA
.importzp no_cuenta
.endif
.include "muerte.inc"
.importzp niv_num, niv_px, niv_ancho, niv_ini_c, niv_ini_r, cam_x, joy, joy_new, anim_base, fr_p, anim_act
.export agarra, prop_xy, es_obs, lanza_ia
.export jug_init, jug_nivel, jug_frame, jug_dibuja, jug_partida, jug_dano, prop, punta, pierde_vida
.exportzp y_wx, y_wy, y_vx, y_vy, y_est, y_suelo, y_izq, y_frame, l_est, l_x, l_y, l_izq
.exportzp y_vida, y_vidas, y_inv, y_reaparece, y_oculta, px, py, y_resp_c, y_resp_r
.exportzp y_prio, y_hunde
.export y_agacha, y_mpack

; --- Estados ---
E_NORMAL = 0                ; de pie, corriendo, saltando o cayendo
E_TREPA  = 1
E_GOLPE  = 2
E_LANZA  = 3
E_RUEDA  = 4
E_MUERE  = 5
AG_ABAJO = 4                ; y_agacha: desde aquí, agachada del todo
AG_MAX   = 6
VIDA_MAX = 4                ; corazones
VIDAS_INI = 3
T_INVULNERABLE = 90         ; frames tras un golpe
T_MUERTE = 110             ; frames: tambaleo, de rodillas y en el suelo
T_HERIDA = 24              ; frames con el dibujo de herida tras un golpe
; --- Física (8.8) ---
ACC     = $0030             ; aceleración al correr
FRENO   = $0040             ; frenada sin pulsar
VMAX    = $01C0             ; 1,75 px/frame
GRAV    = $004C             ; 0,3 px/frame²
VCAIDA  = $0400             ; 4 px/frame
VSALTO  = $0580             ; 5,5 px/frame: unos 50 px de altura
VCORTE  = $0180             ; al soltar el botón 2 subiendo, no más de esto
VRUEDA  = $0300
VBORDE  = $0140             ; al salirse de un borde: 1,25 px/frame de entrada
COYOTE  = 6                 ; frames para saltar después de dejar el suelo
BUF_SALTO = 6               ; frames que se recuerda el botón 2 antes de tocar suelo
PREP_SALTO = 2              ; frames agachada para tomar impulso antes de despegar (SJ1)
AIRE_SJ2 = 3                ; hasta este frame en el aire, el empuje (SJ2)
AIRE_ATERRIZA = 4           ; con tantos frames en el aire, al tocar suelo amortigua
T_ATERRIZA = 4              ; frames de aterrizaje: SJ6 los 2 primeros, SJ7 el último
DUR_GOLPE = 14                ; 5 de impulso + 9 de estocada
DUR_LANZA = 12
DUR_RUEDA = 24
VLANZA  = 5                 ; px/frame
L_ALCANCE = 220             ; px antes de volver sola
L_CLAVADA = 480             ; frames clavada (8 s)
FONDO   = 208               ; Y del final del nivel (13 metatiles)

.zeropage
y_wx:     .res 2
y_wxf:    .res 1
y_wy:     .res 1
y_wyf:    .res 1
y_vx:     .res 2            ; fracción, entero (con signo)
y_vy:     .res 2
y_suelo:  .res 1
y_coyote: .res 1
y_buf:    .res 1
y_est:    .res 1
y_t:      .res 1
y_izq:    .res 1
y_frame:  .res 1
y_anim:   .res 1
y_paso:   .res 1            ; píxeles trepados (el frame de trepar)
l_est:    .res 1            ; lanza: 0 en la mano, 1 volando, 2 clavada
l_x:      .res 2
l_y:      .res 1
l_izq:    .res 1
l_dist:   .res 1
l_t:      .res 2
y_vida:   .res 1            ; corazones
y_vidas:  .res 1
y_inv:    .res 1            ; frames de invulnerabilidad (parpadea)
y_herida: .res 1            ; frames con el dibujo de herida tras un golpe
y_oculta: .res 1            ; 1 = entró en el pórtico: no se dibuja
y_prio:   .res 1            ; SPR_PRIO: detrás del fondo (barandilla, agua)
y_hunde:  .res 1            ; px que se dibuja más abajo (tronco hundido)
                            ; (los dos los pone objetos.s, en el río)
y_reaparece: .res 1         ; 1 = perdió una vida; 2 = fin de partida (main lo atiende)
y_resp_c: .res 1            ; punto de reaparición (columna y fila de metatile):
y_resp_r: .res 1            ; el inicio del nivel o el último altar
px:       .res 2            ; punto que se consulta
py:       .res 1
pie0:     .res 1            ; pies antes de mover
k0:       .res 1
k1:       .res 1
k2:       .res 1
k3:       .res 1
k4:       .res 1
.bss
y_rampa:  .res 1            ; 1 = de pie en una rampa
y_antes:  .res 2            ; mover_y: y_suelo e y_rampa del frame anterior
y_agacha: .res 1            ; 0 de pie; 1..AG_MAX agachándose / agachada
y_pelo:   .res 1            ; baldosas de pelo del frame a la vista (bit k: sprite k)
y_prep:   .res 1            ; saltando: frames que lleva agachándose para tomar impulso
y_aire:   .res 1            ; frames seguidos en el aire (hasta 255)
y_aterr:  .res 1            ; frames que quedan amortiguando el aterrizaje
y_mpack:  .res 1            ; 1 = MUERTE.ANI está en ANI (la caché de Yara, borrada)
y_mvar:   .res 1            ; muerte: 0 = cae hacia delante (A), 1 = se apoya en la lanza (C)
m_ult:    .res 1            ; muerte: último frame que se copió a la VRAM
m_base:   .res 1            ; muerte: patrón de sprite del primer sprite (0 o 232: doble búfer)
m_xor:    .res 1            ; el otro búfer: 232 (en el 2-5, 131: ahí 232-244 son el cuerpo de la Serpiente)
m_n:      .res 1            ; sprites del frame
m_i:      .res 1
m_o:      .res 1            ; posición en su registro
m_dx:     .res 1
m_py:     .res 1
.code

; ---------------------------------------------------------------------------
; Partida nueva: vidas a tope y Yara al principio.
.proc jug_partida
    lda #VIDAS_INI
    sta y_vidas
    lda #0
    sta y_reaparece
    lda niv_ini_c
    sta y_resp_c
    lda niv_ini_r
    sta y_resp_r
.endproc                    ; (sigue en jug_init)

; Nivel nuevo (o el mismo otra vez): Yara en su inicio, sin tocar vidas.
.proc jug_nivel
    lda niv_ini_c
    sta y_resp_c
    lda niv_ini_r
    sta y_resp_r
    jmp jug_init
.endproc

; Yara en el punto de reaparición, con todos los corazones.
.proc jug_init
    lda y_resp_c            ; X = columna * 16
    sta y_wx
    lda #0
    sta y_wx+1
    ldx #4
@x: asl y_wx
    rol y_wx+1
    dex
    bne @x
    lda y_resp_r            ; pies al final de la fila: Y = 16r - 16
    asl
    asl
    asl
    asl
    sec
    sbc #16
    sta y_wy
    lda #0
    sta y_wxf
    sta y_wyf
    sta y_vx
    sta y_vx+1
    sta y_vy
    sta y_vy+1
    sta y_suelo
    sta y_rampa
    sta y_coyote
    sta y_buf
    sta y_est
    sta y_oculta
    sta y_t
    sta y_izq
    sta y_anim
    sta y_paso
    sta l_est
    sta y_agacha
    sta y_prep
    sta y_aire
    sta y_aterr
    sta y_mpack
    lda #T_INVULNERABLE     ; al aparecer, un rato invulnerable (parpadea)
    sta y_inv
    lda #0
    sta y_herida
    lda #VIDA_MAX
    sta y_vida
    lda #F_QUIETA1
    sta y_frame
    rts
.endproc

; La golpean. A = 1 si el golpe viene de la derecha (sale hacia la izquierda).
.proc jug_dano
    ldx y_inv
    bne @fin
    ldx y_est
    cpx #E_MUERE
    beq @fin
    cpx #E_RUEDA            ; rodando es invulnerable: la esquiva (PLAN.md §1)
    beq @fin
    pha
    lda #FX_HERIDA
    jsr snd_play
    lda #T_INVULNERABLE
    sta y_inv
    lda #T_HERIDA
    sta y_herida
    lda #E_NORMAL           ; suelta la liana, corta el golpe
    sta y_est
    lda #<-$0280            ; un saltito hacia atrás
    sta y_vy
    lda #>-$0280
    sta y_vy+1
    lda #0
    sta y_suelo
    sta y_coyote
    pla
    beq @a_der
    lda #<-$0180
    sta y_vx
    lda #>-$0180
    sta y_vx+1
    bne @resta
@a_der:
    lda #<$0180
    sta y_vx
    lda #>$0180
    sta y_vx+1
@resta:
.if .defined(FANTASMA) .or .defined(INMORTAL)
    lda y_vida              ; variante de prueba: no baja de 1 corazón
    cmp #1
    beq @fin
.endif
    dec y_vida
    bne @fin
    lda #FX_MUERE
    jsr snd_play
    lda #E_MUERE            ; sin corazones: cae y pierde una vida
    sta y_est
    lda #T_MUERTE
    sta y_t
    lda #1                  ; le quedan vidas: se apoya en la lanza y se
    ldx y_vidas             ; arrodilla; era la última: cae tendida
    cpx #2
    bcs @var
    lda #0
@var:
    sta y_mvar
@fin:
    rts
.endproc

; Pierde una vida: reaparece al principio, o fin de partida.
.proc pierde_vida
    jsr muerte_fin
    lda #1
    dec y_vidas
    bne @r
    lda #2
@r: sta y_reaparece
    jmp jug_init
.endproc

; ---------------------------------------------------------------------------
; La muerte (2026-12-05): tras el dibujo de herida se ve MUERTE.ANI (tools/muerte.py;
; desde la fase PSRAM P3 sus patrones están en la PSRAM, en muerte_ps, y sus
; tablas en MANI, copiadas al arrancar). Cada frame son hasta 13
; sprites sueltos (0-12; mientras dura, los enemigos empiezan en el 13). Dos
; secuencias: C (se apoya en la lanza y se arrodilla) si le quedan vidas; A (cae
; hacia delante y queda tendida) al perder la última.
; Los patrones se copian al búfer que no se ve (patrones 0-12 o 232-244) y el
; OAM cambia de tile en el VBLANK, como en anim_pon.
.proc leer                  ; A = siguiente byte del registro del frame
    ldy m_o
    lda (fr_p),y
    inc m_o
    rts
.endproc

.proc muerte_dibuja
    lda y_mpack
    bne @cargado
    lda #1
    sta y_mpack
    lda #$FF
    sta m_ult
    lda #232                ; el otro búfer: 232-244...
    ldx mundo
    cpx #2
    bne @xb
    ldx niv_num
    cpx #5
    bne @xb
    lda #131                ; ...salvo en el 2-5, donde son los segmentos de la Serpiente
@xb:sta m_xor
    sta m_base              ; (el primer frame irá al búfer de 0)
@cargado:
    lda #<M_SEQ0            ; la secuencia de su variante
    ldx #>M_SEQ0
    ldy y_mvar
    beq @a
    lda #<M_SEQ1
    ldx #>M_SEQ1
@a: sta fr_p
    stx fr_p+1
    lda #T_MUERTE-20        ; frames desde el comienzo del paquete
    sec
    sbc y_t
    sta k0
    ldy #0
@sec:
    lda (fr_p),y            ; fin de este tramo (> k0: es el que toca)
    cmp k0
    beq @sig
    bcs @hay
@sig:
    iny
    iny
    bne @sec
@hay:
    iny
    lda (fr_p),y
    sta k1                  ; frame
    asl                     ; su registro: la dirección de la tabla
    tay
    lda M_TAB,y
    sta fr_p
    lda M_TAB+1,y
    sta fr_p+1
    ldy #0
    lda (fr_p),y
    sta m_n
    lda k1
    cmp m_ult
    beq @pos
    sta m_ult               ; frame nuevo: sus patrones al búfer oculto
    lda m_base
    eor m_xor               ; 0 <-> 232 (o 131)
    sta m_base
    lda #0
    sta m_i
@pat:
    lda m_i
    cmp m_n
    bcs @pos
    asl
    asl
    adc m_i                 ; (5 bytes por sprite; C = 0 hasta 51 sprites)
    adc #3                  ; dirección del patrón: tras dx, dy
    tay
    lda (fr_p),y            ; muerte_ps + desplazamiento -> puerto
    clc
    adc muerte_ps
    sta PS_PTR0
    iny
    lda (fr_p),y
    adc muerte_ps+1
    sta PS_PTR1
    lda muerte_ps+2
    adc #0
    sta PS_PTR2
    lda m_base
    clc
    adc m_i
    jsr vid_spat_ps
    inc m_i
    jmp @pat
@pos:                       ; posición de la caja de 16x32: px, m_py
    lda y_wx
    sec
    sbc cam_x
    sta px
    lda y_wx+1
    sbc cam_x+1
    sta px+1
    lda y_wy
    clc
    adc #24
    clc
    adc y_hunde
    sta m_py
    lda #0
    sta m_i
    lda #1
    sta m_o
@s: ldx m_i
    cpx #13
    bne @c
    rts
@c: lda x5,x
    sta spr_so
    cpx m_n
    bcc @dib
    lda #SPR_OFF            ; sobra: apagado
    ldy spr_so
    sta OAM_Y,y
    inc m_i
    jmp @s
@dib:
    jsr leer                ; dx (con signo; mirando a la izquierda, 8 - dx)
    ldx y_izq
    beq @d
    eor #$FF
    clc
    adc #9
@d: sta m_dx
    clc
    adc px
    ldy spr_so
    sta OAM_X,y
    lda m_dx
    and #$80
    beq @p
    lda #$FF
@p: adc px+1
    and #1
    asl                     ; bit 8 de X, en FLAGS
    asl
    sta spr_x8
    jsr leer                ; dy (con signo)
    pha
    clc
    adc m_py
    sta k2
    pla
    and #$80
    beq @q
    lda #$FF
@q: adc #0                  ; parte alta: 0 = dentro de 0-255
    beq @y
    lda #SPR_OFF
    sta k2
@y: lda k2
    cmp #240
    bcc @y2
    lda #SPR_OFF
@y2:
    ldy spr_so
    sta OAM_Y,y
    lda m_o                 ; (el patrón, 2 bytes: el sprite i usa m_base + i)
    clc
    adc #2
    sta m_o
    jsr leer                ; FLAGS: paleta
    ldx y_izq
    beq @f
    ora #FLIP_X
@f: ora y_prio
    ora spr_x8
    ldy spr_so
    sta OAM_F,y
    lda m_base
    clc
    adc m_i
    sta OAM_T,y
    inc m_i
    jmp @s
.endproc

; Al reaparecer (o acabar la partida) tras morir: los patrones de Yara otra vez.
.proc muerte_fin
    lda y_mpack
    beq @f
    lda #0
    sta y_mpack
    jsr anim_init           ; (anim_act = $FF: el primer frame recopia sus patrones)
    jsr carga_spr_tras_morir ; (y los patrones fijos del templo que pisó la muerte)
    lda #SPR_OFF            ; los sprites 11 y 12 sólo los usa la muerte: apagados
    sta OAM_Y + 5 * 11
    sta OAM_Y + 5 * 12
@f: rts
.endproc

; ---------------------------------------------------------------------------
; Propiedades del metatile en (px, py). Fuera por los lados = sólido; por
; debajo del nivel = vacío.
.proc prop
    lda py
    cmp #FONDO
    bcs @vacio
    lsr
    lsr
    lsr
    lsr
    tay                     ; fila
    lda px+1
    cmp #$10
    bcs @solido
    asl
    asl
    asl
    asl
    sta k0
    lda px
    lsr
    lsr
    lsr
    lsr
    ora k0
    cmp niv_ancho
    bcs @solido
    tax                     ; columna
    jsr niv_mt
    tax
    lda MTT_PROP,x
    rts
@vacio:
    lda #0
    rts
@solido:
    lda #P_SOLIDO
    rts
.endproc

; px = y_wx + A (A sin signo).
.proc px_de
    clc
    adc y_wx
    sta px
    lda y_wx+1
    adc #0
    sta px+1
    rts
.endproc

; Propiedades en (y_wx + X, y_wy + A).
.proc prop_xy
    clc
    adc y_wy
    sta py
    txa
    jsr px_de
    jmp prop
.endproc

; ---------------------------------------------------------------------------
.proc jug_frame
    lda y_inv
    beq @v
    dec y_inv
@v: lda y_herida
    beq @e0
    dec y_herida
@e0:
    lda y_est
    cmp #E_MUERE
    bne @vivo
    jmp muere
@vivo:
    jsr lanza_frame
    lda y_buf               ; el recuerdo del botón 2 caduca
    beq @b
    dec y_buf
@b: lda joy_new
    and #J_FIRE2
    beq @e
    lda joy                 ; ABAJO + botón 2 es rodar
    and #J_DOWN
    bne @e
    lda #BUF_SALTO
    sta y_buf
@e: jsr agacha
.ifdef FANTASMA
    jsr control_x           ; variante de prueba: sin paredes ni gravedad
    jmp mover_x
.endif
    lda y_est
    cmp #E_TREPA
    bne @no_trepa
    jmp trepa
@no_trepa:
    cmp #E_RUEDA
    bne @acciones
    jmp rueda
@acciones:
    cmp #E_NORMAL
    bne @timer
    jsr acciones            ; golpe, lanza, rodar, liana
    lda y_est
    cmp #E_TREPA
    bne @r
    rts
@r: cmp #E_RUEDA
    bne @timer
    jmp rueda
@timer:
    lda y_est               ; golpe y lanza duran y_t frames
    cmp #E_GOLPE
    bcc @mueve
    dec y_t
    bne @lanzar
    lda #E_NORMAL
    sta y_est
    beq @mueve
@lanzar:
    cmp #E_LANZA
    bne @mueve
    lda y_t
    cmp #DUR_LANZA-4          ; la suelta en el 4.º frame
    bne @mueve
    jsr suelta_lanza
@mueve:
    lda y_est               ; golpeando o lanzando en el suelo no corre
    bne @no_corre
    lda y_agacha            ; agachada tampoco, pero puede volverse
    beq @corre
    jsr mira_lado
    jmp @frena
@no_corre:
    lda y_suelo
    bne @frena
@corre:
    jsr control_x
    jmp @salto
@frena:
    jsr frena
@salto:
    jsr salto
    jsr mover_x
    jsr mover_y
    jmp despues
.endproc

; Tras mover: coyote, muerte por caída o en el agua (la cabeza en una
; celda mortal: hasta ahí se ha ido hundiendo, por detrás del agua).
.proc despues
    lda y_suelo
    beq @aire
    lda #COYOTE
    sta y_coyote
    bne @caida
@aire:
    lda y_coyote
    beq @caida
    cmp #COYOTE
    bne @dc
    lda y_vy+1              ; primer frame en el aire sin haber saltado (se salió del borde):
    bne @dc                 ; cae ya con algo de velocidad, no se queda un rato flotando
    lda #<VBORDE
    sta y_vy
    lda #>VBORDE
    sta y_vy+1
@dc:
    dec y_coyote
@caida:
    ldx #8
    lda #4
    jsr prop_xy
    and #P_MORTAL
    bne @muere
    lda y_wy
    cmp #FONDO
    bcc @fin
@muere:
    lda #FX_MUERE
    jsr snd_play
    jmp pierde_vida         ; cayó a un pozo
@fin:
    rts
.endproc

; Muriendo: cae con la física normal (sin control), frena, se arrodilla y
; a los T_MUERTE frames pierde una vida. Si cae a un pozo, la pierde antes.
.proc muere
    jsr frena
    jsr mover_x
    jsr mover_y
    lda y_wy
    cmp #FONDO
    bcc @t
    jmp pierde_vida
@t: dec y_t
    bne @fin
    jmp pierde_vida
@fin:
    rts
.endproc

; Entradas que cambian de estado desde E_NORMAL.
.proc acciones
    lda joy_new
    and #J_FIRE
    beq @rueda
    lda joy
    and #J_UP
    beq @golpe
    lda l_est               ; ARRIBA + FIRE: lanzar, o recuperar la clavada. Con la
    beq @lanza              ; lanza volando no hace nada (sólo hay una: no se borra)
    cmp #1
    beq @ya
    lda #0
    sta l_est
@ya:
    rts
@lanza:
    lda #E_LANZA
    sta y_est
    lda #DUR_LANZA
    sta y_t
    rts
@golpe:
    lda y_agacha            ; agachándose: la estocada baja, ya abajo
    beq @alta
    lda #AG_MAX
    sta y_agacha
@alta:
    lda #FX_ESTOCADA
    jsr snd_play
    lda #E_GOLPE
    sta y_est
    lda #DUR_GOLPE
    sta y_t
    rts
@rueda:
    lda y_suelo
    beq @liana
    lda joy_new
    and #J_BOT_A
    bne @rodar
    lda joy_new             ; ABAJO + botón 2
    and #J_FIRE2
    beq @liana
    lda joy
    and #J_DOWN
    beq @liana
@rodar:
    lda #0
    sta y_agacha
    lda #FX_RUEDA
    jsr snd_play
    lda #E_RUEDA
    sta y_est
    lda #DUR_RUEDA
    sta y_t
    lda #<VRUEDA
    sta y_vx
    lda #>VRUEDA
    sta y_vx+1
    lda y_izq
    beq @fin
    jsr neg_vx
@fin:
    rts
@liana:
    lda joy
    and #J_UP
    beq @fin
    ldx #8                  ; ¿liana a la altura del pecho?
    lda #8
    jsr prop_xy
    and #P_TREPA
    beq @fin
    jmp agarra
.endproc

; Se agarra a la liana del metatile en px: X = columna * 16 - 4.
.proc agarra
    lda px
    and #$F0
    ldx mundo
    cpx #3
    bne @m
    ldx niv_num             ; (las cadenas del 3-4 se dibujan en el centro del metatile: ahí Yara
    cpx #4                  ; se agarra centrada; las del 3-2 y la liana de la selva, en los 8 px
    beq @c                  ; de la izquierda, 4 px a la izquierda)
@m: sec
    sbc #4
@c: sta y_wx
    lda px+1
    sbc #0
    sta y_wx+1
    lda #0
    sta y_wxf
    sta y_vx
    sta y_vx+1
    sta y_vy
    sta y_vy+1
    sta y_paso
    sta y_coyote
    lda #E_TREPA
    sta y_est
    rts
.endproc

; ---------------------------------------------------------------------------
.proc control_x
    lda joy
    and #J_RIGHT
    beq @izq
    lda #0
    sta y_izq
    lda y_vx
    clc
    adc #<ACC
    sta y_vx
    lda y_vx+1
    adc #>ACC
    sta y_vx+1
    bmi @fin                ; aún negativa: frenando
    jmp control_x_tope
@fin:
    rts
@izq:
    lda joy
    and #J_LEFT
    beq frena
    lda #1
    sta y_izq
    lda y_vx
    sec
    sbc #<ACC
    sta y_vx
    lda y_vx+1
    sbc #>ACC
    sta y_vx+1
    bpl @fin
    jsr neg_vx              ; comparar |vx| con VMAX
    jsr control_x_tope
    jmp neg_vx
.endproc

.proc control_x_tope        ; vx (>= 0) = min(vx, VMAX)
    lda y_vx
    cmp #<(VMAX+1)
    lda y_vx+1
    sbc #>(VMAX+1)
    bcc @fin
    lda #<VMAX
    sta y_vx
    lda #>VMAX
    sta y_vx+1
@fin:
    rts
.endproc

; Acerca vx a 0 en FRENO.
.proc frena
    lda y_vx+1
    bmi @neg
    lda y_vx
    sec
    sbc #<FRENO
    sta y_vx
    lda y_vx+1
    sbc #>FRENO
    sta y_vx+1
    bcs @fin
@cero:
    lda #0
    sta y_vx
    sta y_vx+1
@fin:
    rts
@neg:
    lda y_vx
    clc
    adc #<FRENO
    sta y_vx
    lda y_vx+1
    adc #>FRENO
    sta y_vx+1
    bcs @cero               ; pasó de negativo a >= 0
    rts
.endproc

.proc neg_vx
    lda #0
    sec
    sbc y_vx
    sta y_vx
    lda #0
    sbc y_vx+1
    sta y_vx+1
    rts
.endproc

; Salto con memoria (y_buf) y coyote; altura variable soltando ARRIBA.
.proc salto
    lda y_buf
    beq @corte
    lda y_suelo
    ora y_coyote
    beq @corte
    lda y_suelo             ; en el suelo: primero se agacha (SJ1) PREP_SALTO
    beq @lanza              ; frames; en el aire (coyote), salta ya
    lda y_prep
    beq @inicia
    dec y_prep
    bne @espera
    beq @lanza
@inicia:
    lda #PREP_SALTO
    sta y_prep
@espera:
    rts
@lanza:
    lda #<-VSALTO
    sta y_vy
    lda #>-VSALTO
    sta y_vy+1
    lda #0
    sta y_buf
    sta y_coyote
    sta y_suelo
    lda #FX_SALTO
    jsr snd_play
    rts
@corte:
    lda #0
    sta y_prep              ; (sin salto pendiente: no queda agachada)
    lda y_vy+1
    bpl @fin
    lda joy
    and #J_FIRE2
    bne @fin
    lda y_vy                ; vy < -VCORTE ?
    cmp #<-VCORTE
    lda y_vy+1
    sbc #>-VCORTE
    bpl @fin
    lda #<-VCORTE
    sta y_vy
    lda #>-VCORTE
    sta y_vy+1
@fin:
    rts
.endproc

; ---------------------------------------------------------------------------
; X += vx, límites del nivel y paredes.
.proc mover_x
    lda y_wxf
    clc
    adc y_vx
    sta y_wxf
    ldx #0
    lda y_vx+1
    bpl @p
    dex
@p: adc y_wx
    sta y_wx
    txa
    adc y_wx+1
    sta y_wx+1
    bpl @max
    lda #0                  ; < 0
    sta y_wx
    sta y_wx+1
    sta y_wxf
    jmp @paredes
@max:
    lda niv_px              ; > niv_px - 16 ?
    sec
    sbc #16
    tax
    lda niv_px+1
    sbc #0
    cmp y_wx+1
    bcc @tope
    bne @paredes
    cpx y_wx
    bcs @paredes
@tope:
    stx y_wx
    sta y_wx+1
    lda #0
    sta y_wxf
@paredes:
.ifdef FANTASMA
    rts
.endif
    lda y_vx
    ora y_vx+1
    bne @mov
    rts
@mov:
    lda y_vx+1
    bmi @izq
    lda #12                 ; borde derecho
    jsr choca
    beq @fin
    lda px                  ; X = columna * 16 - 13
    and #$F0
    sec
    sbc #13
    sta y_wx
    lda px+1
    sbc #0
    sta y_wx+1
    jmp @para
@izq:
    lda #3
    jsr choca
    beq @fin
    lda px                  ; X = columna * 16 + 13
    and #$F0
    clc
    adc #13
    sta y_wx
    lda px+1
    adc #0
    sta y_wx+1
@para:
    lda #0
    sta y_wxf
    sta y_vx
    sta y_vx+1
@fin:
    rts
.endproc

; ¿Hay algo sólido en la columna y_wx + A, a lo alto de la caja? A != 0: sí.
.proc choca
    jsr px_de
    ldx #2                  ; 3 puntos: arriba, medio, abajo
    lda y_est
    cmp #E_RUEDA
    bne @p
    ldx #5
@p: stx k1
    lda #3
    sta k2
@b: ldx k1
    lda alturas,x
    cmp #30                 ; en una rampa los pies no chocan con el relleno
    bne @a                  ; de al lado: el punto de abajo, 4 px más arriba
    ldy y_rampa
    beq @a
    lda #26
@a: clc
    adc y_wy
    sta py
    jsr prop
    and #P_SOLIDO
    bne @fin
    dec k1
    dec k2
    bne @b
    lda #0
@fin:
    rts
alturas: .byte 2, 16, 30, 18, 24, 30
.endproc

; Y += vy con gravedad; suelo, techo y la lanza clavada.
.proc mover_y
    lda y_wy
    cmp #256-32
    bcc @p
    lda #255-32
@p: clc
    adc #32
    sta pie0
    lda y_vy                ; gravedad
    clc
    adc #<GRAV
    sta y_vy
    lda y_vy+1
    adc #>GRAV
    sta y_vy+1
    bmi @suma
    cmp #>VCAIDA
    bcc @suma
    lda #<VCAIDA
    sta y_vy
    lda #>VCAIDA
    sta y_vy+1
@suma:
    lda y_suelo
    sta y_antes
    lda y_rampa
    sta y_antes+1
    lda #0
    sta y_suelo
    sta y_rampa
    lda y_wyf
    clc
    adc y_vy
    sta y_wyf
    lda y_wy
    adc y_vy+1
    sta y_wy
    ldx y_vy+1
    bmi @sube
    bcc @baja
    lda #255                ; pasó de 255: muy abajo
    sta y_wy
    rts
@sube:
    bcs @techo              ; con vy negativa, C = 0 es pasar de 0
    lda #0
    sta y_wy
    sta y_wyf
    sta y_vy
    sta y_vy+1
    rts
@techo:
    ldx #3
    lda #2
    jsr prop_xy
    and #P_SOLIDO
    bne @golpea
    ldx #12
    lda #2
    jsr prop_xy
    and #P_SOLIDO
    beq @fin
@golpea:
    lda py                  ; Y = fondo del metatile - 2
    and #$F0
    clc
    adc #14
    sta y_wy
    jmp @para
@baja:
    lda y_wy
    cmp #256-32
    bcs @fin
    jsr rampa               ; la rampa bajo el centro manda sobre los bordes
    bcs @suelo
    bne @fin                ; sobre una rampa, todavía en el aire
    ldx #3
    jsr pisa
    bne @aterriza
    ldx #12
    jsr pisa
    bne @aterriza
    jsr pisa_lanza
    bcs @lanza
    lda y_antes+1           ; al pie de una rampa el suelo llano queda hasta 3 px
    beq @fin                ; más abajo: bajar pegada, sin caerse
    ldx #3
    lda #36
    jsr prop_xy
    and #P_SOLIDO
    bne @aterriza           ; (py & $F0 es la cara de arriba de ese suelo)
    ldx #12
    lda #36
    jsr prop_xy
    and #P_SOLIDO
    bne @aterriza
    rts
@lanza:
    lda l_y                 ; de pie sobre el asta: Y = l_y + 3 - 32
    sec
    sbc #29
    sta y_wy
    jmp @suelo
@aterriza:
    lda py
    and #$F0
    sec
    sbc #32
    sta y_wy
@suelo:
    lda #1
    sta y_suelo
@para:
    lda #0
    sta y_wyf
    sta y_vy
    sta y_vy+1
@fin:
    rts
.endproc

; Rampas 1:2 (los 4 metatiles desde MT_RAMPA: sube A y B, baja A y B). La
; altura la da la columna de píxeles del centro de Yara. C = 1: de pie en una
; (y_wy ya puesta). C = 0 y A != 0: está sobre una, en el aire; A = 0: no hay.
.proc rampa
    lda #8
    jsr px_de
    lda y_wy
    clc
    adc #28                 ; 4 px por encima de los pies...
    sta py
    jsr celda
    bcs @hay
    lda py
    clc
    adc #8                  ; ...y 4 por debajo
    sta py
    jsr celda
    bcs @hay
    lda #0
    clc
    rts
@hay:
    sta k2                  ; k2 = Y de la superficie
    lda pie0
    sec
    sbc #4
    cmp k2
    beq @venia
    bcs @aire               ; los pies ya estaban muy por debajo
@venia:
    lda y_wy
    clc
    adc #32
    cmp k2
    bcs @pisa               ; han llegado
    lda y_antes             ; venía andando: pegada si le faltan 3 px o menos
    beq @aire
    lda y_wy
    clc
    adc #35
    cmp k2
    bcc @aire
@pisa:
    lda k2
    sec
    sbc #32
    sta y_wy
    lda #1
    sta y_rampa
    sec
    rts
@aire:
    lda #1
    clc
    rts
; C = 1 si (px, py) está en una rampa; A = Y de su superficie en esa columna.
celda:
    lda py
    cmp #FONDO
    bcs @no
    jsr prop                ; deja en X el índice del metatile
    cmp #0
    bne @no
    cpx #MT_RAMPA
    bcc @no
    lda px
    and #15
    lsr
    sta k1                  ; h = 0..7
    txa
    sec
    sbc #MT_RAMPA
    tay
    lda base,y
    cpy #2
    bcs @baja
    sec
    sbc k1                  ; sube: base - h
    jmp @s
@baja:
    clc
    adc k1
@s: sta k1
    lda py
    and #$F0
    clc
    adc k1
    sec
    rts
@no:
    clc
    rts
base: .byte 16, 8, 0, 8
.endproc
celda_rampa := rampa::celda     ; (los perros del mundo 3, actors.s)
.export celda_rampa

; ¿Pisa algo en la columna y_wx + X? A != 0: sí. Sólido, o "sólo por
; arriba" si antes los pies estaban encima.
.proc pisa
    lda #32
    jsr prop_xy
    tax
    and #P_SOLIDO
    bne @fin
    txa
    and #P_ARRIBA
    beq @fin
    lda py
    and #$F0
    cmp pie0
    bcc @no
    ldx #5                  ; sobre una plataforma de una sola cara, con el cuerpo encima
    lda #32                 ; (dos puntos algo dentro de la caja: si no, camina por el aire
    jsr prop_xy             ; sobre su borde)
    and #P_SOLIDO|P_ARRIBA
    beq @no
    ldx #10
    lda #32
    jsr prop_xy
    and #P_SOLIDO|P_ARRIBA
    beq @no
    lda #1
    rts
@no:
    lda #0
@fin:
    rts
.endproc

; C = 1 si cae sobre el asta de la lanza clavada.
.proc pisa_lanza
    lda l_est
    cmp #2
    bne @no
    lda l_y                 ; arriba del asta
    clc
    adc #3
    sta k0
    cmp pie0                ; antes los pies estaban encima...
    bcc @no
    lda y_wy                ; ...y ahora están a la altura o debajo
    clc
    adc #32
    cmp k0
    bcc @no
    ; solape en X: y_wx + 3 <= l_x + 15 y y_wx + 12 >= l_x
    lda l_x
    clc
    adc #15
    sta px
    lda l_x+1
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
    cmp l_x+1
    bcc @no
    bne @si
    cpx l_x
    bcc @no
@si:
    sec
    rts
@no:
    clc
    rts
.endproc

; ---------------------------------------------------------------------------
; Rodar: velocidad fija, caja baja. Termina al acabar el tiempo si hay sitio
; para levantarse, o al caerse de un borde.
.proc rueda
    lda #0                  ; rodando no se salta
    sta y_buf
    jsr mover_x
    lda y_vx
    ora y_vx+1
    bne @sigue
    lda #E_NORMAL           ; chocó con una pared
    sta y_est
@sigue:
    jsr mover_y
    lda y_suelo
    bne @t
    lda #E_NORMAL
    sta y_est
    jmp @mitad
@t: dec y_t
    bne @fin
    ldx #3                  ; ¿techo bajo? sigue rodando
    lda #2
    jsr prop_xy
    and #P_SOLIDO
    bne @mas
    ldx #12
    lda #2
    jsr prop_xy
    and #P_SOLIDO
    bne @mas
    lda #E_NORMAL
    sta y_est
@mitad:
    lda y_vx+1              ; sale con media velocidad
    cmp #$80
    ror y_vx+1
    ror y_vx
    jmp despues
@mas:
    lda #1
    sta y_t
@fin:
    jmp despues
.endproc

; Trepar: ARRIBA/ABAJO por la liana; izq./der. salta hacia ese lado.
.proc trepa
    lda joy_new
    and #J_FIRE2            ; botón 2: salta hacia el lado pulsado (o arriba)
    beq @lados
    lda joy
    and #J_LEFT|J_RIGHT
    bne @lado
    lda #0
    sta y_vx
    beq @suelta             ; (A = 0: y_vx+1)
@lados:
    lda joy_new
    and #J_LEFT|J_RIGHT
    beq @vert
@lado:
    and #J_LEFT
    beq @der
    lda #1
    sta y_izq
    lda #<-VMAX
    sta y_vx
    lda #>-VMAX
    bne @suelta
@der:
    lda #0
    sta y_izq
    lda #<VMAX
    sta y_vx
    lda #>VMAX
@suelta:
    sta y_vx+1
    lda #<-(VSALTO/2)
    sta y_vy
    lda #>-(VSALTO/2)
    sta y_vy+1
    lda #E_NORMAL
    sta y_est
    rts
@vert:
    lda joy
    and #J_UP
    beq @baja
    ldx #8                  ; ¿la viga por la que pasa la cadena (3-2)? se sube
    lda #31                 ; hasta quedar de pie encima
    jsr prop_xy
    and #P_ARRIBA
    beq @sube
    dec y_wy
    inc y_paso
    ldx #8
    lda #31
    jsr prop_xy
    and #P_ARRIBA
    beq @suelo
    rts
@sube:
    ldx #8                  ; sólo si sigue habiendo liana arriba
    lda #3
    jsr prop_xy
    and #P_TREPA
    beq @fin
    dec y_wy
    inc y_paso
    rts
@baja:
    lda joy
    and #J_DOWN
    beq @fin
    inc y_wy
    inc y_paso
    ldx #8
    lda #32                 ; ¿llega al suelo?
    jsr prop_xy
    and #P_SOLIDO
    bne @suelo
    ldx #8
    lda #16                 ; ¿se acabó la liana?
    jsr prop_xy
    and #P_TREPA
    bne @fin
@suelo:
    lda #E_NORMAL
    sta y_est
@fin:
    rts
.endproc

; ---------------------------------------------------------------------------
.proc suelta_lanza
    lda l_est
    bne @fin
    lda #FX_LANZAR
    jsr snd_play
    lda #1
    sta l_est
    lda #0
    sta l_dist
    lda y_izq
    sta l_izq
    lda y_wy
    clc
    adc #7
    sta l_y
    lda y_izq
    bne @izq
    lda #10
    jsr px_de
    jmp @pon
@izq:
    lda y_wx
    sec
    sbc #10
    sta px
    lda y_wx+1
    sbc #0
    sta px+1
@pon:
    lda px
    sta l_x
    lda px+1
    sta l_x+1
@fin:
    rts
.endproc

; Punta de la lanza en (px, py). C = 1 si está fuera del nivel por la derecha.
.proc punta
    lda l_izq
    bne @izq
    lda l_x                 ; mirando a la derecha: l_x + 15
    clc
    adc #15
    sta px
    lda l_x+1
    adc #0
    sta px+1
    jmp @y
@izq:
    lda l_x
    sta px
    lda l_x+1
    sta px+1
@y: lda l_y
    clc
    adc #3
    sta py
    lda px+1
    cmp niv_px+1
    bcc @dentro
    bne @fuera
    lda px
    cmp niv_px
    bcs @fuera
@dentro:
    clc
    rts
@fuera:
    sec
    rts
.endproc

; Vuelo de la lanza: se clava al tocar algo sólido; si no, vuelve sola.
.proc lanza_frame
    lda l_est
    cmp #1
    beq @vuela
    cmp #2
    bne @fin
    lda l_t                 ; clavada: cuenta atrás
    bne @dec
    dec l_t+1
@dec:
    dec l_t
    lda l_t
    ora l_t+1
    bne @fin
@vuelve:
    lda #0
    sta l_est
@fin:
    rts
@vuela:
    jsr punta               ; ¿la punta ya está en algo sólido? (al salir puede
    bcs @vuelve             ; estar dentro de una pared cercana)
    jsr prop
    and #P_SOLIDO
    bne @clava
    lda l_dist              ; no: avanza
    clc
    adc #VLANZA
    sta l_dist
    cmp #L_ALCANCE
    bcs @vuelve
    lda l_izq
    bne @izq
    lda l_x
    clc
    adc #VLANZA
    sta l_x
    bcc @fin2
    inc l_x+1
@fin2:
    rts
@izq:
    lda l_x
    sec
    sbc #VLANZA
    sta l_x
    bcs @fin2
    dec l_x+1
    bmi @vuelve             ; salió del nivel por la izquierda
    rts
@clava:
    lda #FX_CLAVA
    jsr snd_play
    lda #2                  ; se clava: 4 px dentro de la pared
    sta l_est
    lda #<L_CLAVADA
    sta l_t
    lda #>L_CLAVADA
    sta l_t+1
    lda l_izq
    bne @clava_i
    lda px
    and #$F0
    sec
    sbc #12
    sta l_x
    lda px+1
    sbc #0
    sta l_x+1
    rts
@clava_i:
    lda px
    and #$F0
    clc
    adc #12
    sta l_x
    lda px+1
    adc #0
    sta l_x+1
    rts
.endproc

; ---------------------------------------------------------------------------
; Elige el frame, lo pone en el búfer de patrones y coloca los sprites.
.proc jug_dibuja
    lda y_est
    cmp #E_MUERE
    bne @vive
    lda y_t
    cmp #T_MUERTE-20        ; los primeros frames, el dibujo de herida
    bcs @vive
    jmp muerte_dibuja
@vive:
    jsr elige
    sta y_frame             ; (el frame base: elige sigue la fase con él)
    ldx l_est               ; con la lanza en la mano, se ve su versión con
    bne @f                  ; lanza (mismo dy y paletas que el base)
    tax
    lda lanza_frames,x
@f: jsr anim_pon
    jsr pon_yara
    jmp pon_lanza
.endproc

.proc elige
    ldx y_est
    cpx #E_MUERE            ; (sólo el comienzo: lo demás, muerte_dibuja)
    beq @f_herida
@herida:
    lda y_herida            ; recién golpeada: dibujo de herida
    beq @trepa
    cpx #E_NORMAL
    bne @trepa
@f_herida:
    lda #F_HERIDA
    rts
@trepa:
    cpx #E_TREPA
    bne @rueda
    lda #0                  ; de espaldas, sin espejo: un frame cada 4 px
    sta y_izq
    lda y_paso
    lsr
    lsr
    and #3
    clc
    adc #F_TREPA1
    rts
@rueda:
    cpx #E_RUEDA
    bne @golpe
    lda y_t
    and #4
    beq @r1
    lda #F_RODAR2
    rts
@r1:
    lda #F_RODAR1
    rts
@golpe:
    cpx #E_GOLPE
    bcc @normal
    cpx #E_RUEDA            ; (E_MUERE ya se atendió)
    bcs @normal
    lda y_t
    cmp #DUR_GOLPE-4
    bcs @g1
    cpx #E_LANZA
    beq @g2
    cmp #DUR_GOLPE-5
    bcs @g1
@g2:
    lda y_agacha
    bne @b2
    lda #F_GOLPE2
    rts
@b2:
    lda #F_BAJO2
    rts
@g1:
    lda y_agacha
    bne @b1
    lda #F_GOLPE1
    rts
@b1:
    lda #F_BAJO1
    rts
@normal:
    lda y_suelo
    bne @pie
    lda y_aire              ; en el aire: las fases del salto (SJ2-SJ5)
    cmp #255
    beq @a1
    inc y_aire
@a1:
    lda y_vy+1
    bmi @sube
    beq @apogeo             ; bajando despacio: aún agrupada
    lda #F_SJ5              ; bajando: estira las piernas para caer
    rts
@sube:
    lda y_aire
    cmp #AIRE_SJ2
    bcs @sj3
    lda #F_SJ2              ; los 2 primeros frames: el empuje
    rts
@sj3:
    lda y_vy+1
    cmp #$FF
    bcs @apogeo             ; subiendo despacio: agrupada
    lda #F_SJ3              ; despegando: recoge las piernas
    rts
@apogeo:
    lda #F_SJ4
    rts
@pie:
    lda y_aire              ; ¿acaba de tocar suelo tras estar en el aire?
    beq @sin_aire
    cmp #AIRE_ATERRIZA
    bcc @sin_t
    lda #T_ATERRIZA
    sta y_aterr
@sin_t:
    lda #0
    sta y_aire
@sin_aire:
    lda y_aterr
    beq @no_aterr
    dec y_aterr
@no_aterr:
    lda y_prep              ; tomando impulso para saltar
    beq @sin_prep
    lda #F_SJ1
    rts
@sin_prep:
    lda y_agacha            ; agachándose / agachada
    beq @de_pie
    cmp #AG_ABAJO
    bcs @abajo
    lda #F_AGACHA1
    rts
@abajo:
    lda #F_AGACHA2
    rts
@de_pie:
    lda y_vx                ; k1:k0 = |vx|
    ldx y_vx+1
    bpl @abs
    eor #$FF
    clc
    adc #1
    pha
    txa
    eor #$FF
    adc #0
    tax
    pla
@abs:
    sta k1
    stx k0
    bne @corre              ; >= 1 px/frame: correr
    cmp #$40
    bcs @camina             ; >= 0,25: caminar
    ; reposo: 8 pasos, 6 frames de vídeo cada uno (gfx/yara/frames.txt: el
    ; busto se retrasa un solo paso al bajar y al subir)
    lda y_aterr             ; recién aterrizada y parada: amortigua (SJ6, SJ7)
    beq @quieta
    cmp #2
    bcc @sj7
    lda #F_SJ6
    rts
@sj7:
    lda #F_SJ7
    rts
@quieta:
    lda #F_QUIETA1
    ldx #8
    ldy #6
    jmp @ciclo              ; (F_QUIETA1 vale 0: no sirve bne)
@camina:
    lda #F_CAMINA1
    ldx #8
    ldy #7
    bne @ciclo
@corre:
    lda #F_CORRE1
    ldx #8
    ldy #5
; A = primer frame del ciclo, X = frames, Y = duración de cada uno. Conserva
; la fase al pasar de caminar a correr (y al revés).
@ciclo:
    sta k0
    stx k1
    sty k2
    lda y_frame             ; fase actual: 0-7 si estaba caminando o corriendo
    sec
    sbc #F_CAMINA1
    cmp #8
    bcc @fase
    lda y_frame
    sec
    sbc #F_CORRE1
    cmp #8
    bcc @fase
    lda y_frame
    sec
    sbc #F_QUIETA1
    cmp #8
    bcc @fase
    lda #0                  ; venía de otra cosa: empieza el ciclo
    sta y_anim
    beq @pon
@fase:
    cmp k1                  ; (todos los ciclos tienen 8 pasos)
    bcc @f
    and #7
@f: inc y_anim
    ldx y_anim
    cpx k2
    bcc @pon
    ldx #0
    stx y_anim
    clc
    adc #1
    cmp k1
    bcc @pon
    lda #0
@pon:
    clc
    adc k0
    rts
.endproc

; Sprites 0-7. X en pantalla = y_wx - cam_x; Y = y_wy + 24 + dy.
.proc pon_yara
    ldy anim_act            ; baldosas de pelo del frame que se ve
    lda pelo_tabla,y
    sta y_pelo
    lda y_frame             ; dy y paletas del frame
    jsr anim_dir
    ldy #9
    lda (fr_p),y
    sta k0                  ; paletas de las filas 0-1
    iny
    lda (fr_p),y
    sta k1                  ; filas 2-3
    ldy #8
    lda (fr_p),y            ; dy
    ldx y_oculta            ; dentro del pórtico: no se ve
    bne @fuera
    ldx y_est               ; muriendo: sin parpadeo
    cpx #E_MUERE
    beq @dy
    ldx y_inv               ; invulnerable: parpadea (oculta 4 de cada 8 frames)
    beq @dy
    pha
    txa
    and #4
    beq @ve
    pla
@fuera:
    lda #SPR_OFF
    sta py
    jmp @x
@ve:
    pla
@dy:
    clc
    adc y_wy
    clc
    adc #24
    clc
    adc y_hunde
    sta py                  ; arriba en pantalla (si se pasa, se apaga)
    bcc @x
    lda #SPR_OFF
    sta py
@x: lda y_wx
    sec
    sbc cam_x
    sta px
    lda y_wx+1
    sbc cam_x+1
    sta px+1
    lda anim_res            ; frame residente: sus patrones de VRAM salen del
    beq @s0                 ; registro del frame que se ve (anim_act)
    lda anim_act
    jsr anim_dir
@s0:
    ldx #0
@s: txa                     ; X: columna (con espejo, intercambiadas)
    and #1
    eor y_izq
    beq @c0
    lda #8
@c0:
    clc
    adc px
    ldy x5,x
    sta OAM_X,y
    lda px+1
    adc #0
    and #1
    asl                     ; bit 8 de X, en su sitio de FLAGS
    asl
    sta spr_x8
    lda anim_res
    beq @cach
    txa
    tay
    lda (fr_p),y            ; residente: el patrón de sprite que dice el frame
    jmp @tt
@cach:
    txa
    clc
    adc anim_base
@tt:
    ldy x5,x
    sta OAM_T,y
    txa                     ; paleta de la fila x/2
    and #4
    beq @p01
    lda k1
    bne @p
@p01:
    lda k0
@p: cpx #2                  ; filas impares: nibble alto
    bcc @bajo
    cpx #4
    bcc @alto
    cpx #6
    bcc @bajo
@alto:
    lsr
    lsr
    lsr
    lsr
@bajo:
    and #$0F
    sta k2
    lda bit_spr,x           ; baldosa de pelo: la paleta del pelo
    and y_pelo
    beq @no_pelo
    lda #SPR_PAL_PELO
    sta k2
@no_pelo:
    lda k2
    ldy y_izq
    beq @f
    ora #FLIP_X
@f: ora y_prio
    ora spr_x8
    ldy x5,x
    sta OAM_F,y
    txa                     ; Y: fila * 8
    lsr
    asl
    asl
    asl
    adc py
    ldy py
    cpy #SPR_OFF
    bcc @y
    lda #SPR_OFF
@y: cmp #240
    bcc @y2
    lda #SPR_OFF
@y2:
    ldy x5,x
    sta OAM_Y,y
    inx
    cpx #8
    beq @fin8
    jmp @s
@fin8:
    rts
.endproc

; Sprites 8-10: la lanza (en vuelo, clavada o en la estocada): punta y asta
; (S_LANZA, 16 px) y otro trozo de asta detrás (24 px).
.proc pon_lanza
    lda l_est
    beq @en_mano
    jmp @mundo
@en_mano:
    lda y_frame             ; en la mano: en la estocada y agachada
    cmp #F_AGACHA1
    bne @no_diag
    lda y_wy                ; agachándose: la lanza a 45 grados, 3 sprites (S_LANZA_D) en diagonal en una
    clc                     ; caja de 24x24 con la mano en el centro, (x+1, y+4); con espejo, (x-9, y+4)
    adc #4                  ; y los sprites al revés (modo 3 de las tablas)
    sta py
    lda y_izq
    sta k1
    lda #3
    sta k2
    lda #8
    sta k4
    jmp lanza_bucle
@no_diag:
    ldx #N_MANO-1
@busca:
    cmp mano_f,x
    beq @es
    dex
    bpl @busca
@lejos:
    jsr es_obs              ; con la Lanza de Obsidiana, en la mano (cuadros con lanza) va vertical, delante
    bcc @h0             ; de Yara (por eso en los sprites 0-4: los de ella pasan a los 8-12)
    ldx y_frame
    lda lanza_frames,x
    cmp y_frame
    beq @h0
    lda py
    cmp #SPR_OFF
    bcs @h0
    ldx #24
@mv:lda OAM_X,x
    sta OAM_X+40,x
    dex
    bpl @mv
    lda y_izq
    sta k1
    lda #2
    sta k2
    lda #0
    sta k4
    jmp lanza_bucle
@h0: jmp @oculta
@es:
    cpx #0                  ; la estocada de pie, sólo golpeando (no al lanzar)
    bne @mano
    lda y_est
    cmp #E_GOLPE
    bne @lejos
@mano:
    lda y_izq
    sta k1
    lda y_wy
    clc
    adc mano_y,x            ; asta (fila 3 del sprite) a la altura de la mano
    clc
    adc y_hunde             ; (con ella en el puente o en el tronco)
    sta py
    lda y_izq
    bne @mano_i
    lda mano_x,x            ; a la derecha: x + desplazamiento
    jsr px_de
    jmp @pantalla
@mano_i:
    lda mano_x,x            ; a la izquierda: x - desplazamiento
    sta k0
    lda y_wx
    sec
    sbc k0
    sta px
    lda y_wx+1
    sbc #0
    sta px+1
    jmp @pantalla
@mundo:
    lda l_izq
    sta k1
    lda l_x
    sta px
    lda l_x+1
    sta px+1
    lda l_y
    sta py
@pantalla:
    lda px                  ; px -= cam_x
    sec
    sbc cam_x
    sta px
    lda px+1
    sbc cam_x+1
    sta px+1
    jsr es_obs              ; modo 0: la azagaya (3 sprites); 1: la Lanza de Obsidiana horizontal (5)
    lda #0
    adc #0
    sta k2
    lda #8
    sta k4
    jmp lanza_bucle
@oculta:
    ldx #2
    jsr es_obs
    bcc @o
    ldx #12-8
@o: lda #SPR_OFF
@oc:ldy x5+8,x
    sta OAM_Y,y
    dex
    bpl @oc
    rts
.endproc

; Los sprites de lo_dx / lo_dy / lo_t desde lo_ini[modo] hasta el $7F; el sprite k4+i. Con espejo
; la X pasa de dx a 8 - dx (px es la X de Yara, o de la punta).
.proc lanza_bucle
    ldy k2
    lda lo_ini,y
    sta k3
    ldx k4
@s: ldy k3
    lda lo_dx,y
    cmp #$7F
    beq @fin
    ldy k1
    beq @dx
    sta k0
    lda #8
    sec
    sbc k0
@dx:sta k0
    and #$80                ; (con signo)
    beq @p
    lda #$FF
@p: sta spr_x8
    lda px
    clc
    adc k0
    sta k0
    lda px+1
    adc spr_x8
    beq @h
    cmp #1
    bne @off
    ldy k0
    cpy #320-256
    bcs @off
    lda #1
@h: asl                     ; bit 8 de X, en FLAGS
    asl
    sta spr_x8
    ldy x5,x
    lda k0
    sta OAM_X,y
    ldy k3
    lda py
    clc
    adc lo_dy,y
    ldy x5,x
    sta OAM_Y,y
    ldy k3
    lda lo_t,y
    ldy x5,x
    sta OAM_T,y
    ldy k2                  ; paleta de la lanza (3; la del General, 8)
    lda lo_pa,y
    ldy k1
    beq @f
    ora #FLIP_X
@f: ora spr_x8
    ldy x5,x
    sta OAM_F,y
    jmp @n
@off:
    lda #SPR_OFF
    ldy x5,x
    sta OAM_Y,y
@n: inc k3
    inx
    jmp @s
@fin:
    rts
.endproc

; La lanza que tira el General (sala.s): px y py puestos, A = espejo (1: la punta a la izquierda);
; los sprites 38-42, con la paleta 4 (la suya).
.proc lanza_ia
    sta k1
    lda #38
    sta k4
    lda #4
    sta k2
    jmp lanza_bucle
.endproc

; C = 1 si Yara lleva la Lanza de Obsidiana: el 3-5 (3.er mundo, 5.º nivel), con el General en la
; fase 3 y Yara viva (los sprites 11 y 12 son de su muerte).
.proc es_obs
    lda mundo
    cmp #3
    bne @no
    lda niv_num
    cmp #5
    bne @no
    lda y_est
    cmp #E_MUERE
    beq @no
    lda g_f
    cmp #3
    rts
@no:clc
    rts
.endproc

; ARRIBA o ABAJO aparte, izquierda / derecha sólo cambia hacia dónde mira.
.proc mira_lado
    lda joy
    and #J_LEFT|J_RIGHT
    beq @fin
    and #J_LEFT
    beq @der
    lda #1
    bne @pon
@der:
    lda #0
@pon:
    sta y_izq
@fin:
    rts
.endproc

; Agacharse: en el suelo, de pie (o en la estocada baja), con ABAJO; y_agacha
; cuenta los frames hasta AG_MAX (los dibujos: AGACHA1 y luego AGACHA2).
.proc agacha
    lda y_est
    cmp #E_GOLPE            ; la estocada baja sigue agachada
    beq @fin
    ldx #0
    cmp #E_NORMAL
    bne @pon
    lda y_suelo
    beq @pon
    lda joy
    and #J_DOWN
    beq @pon
    ldx y_agacha
    cpx #AG_MAX
    bcs @pon
    inx
@pon:
    stx y_agacha
@fin:
    rts
.endproc

.rodata
; Pelirroja (2026-12-01): en las baldosas de pelo (bit k de pelo_tabla, tras
; la tabla de frames de YARA.ANI, en YANI) el sprite k usa la paleta del pelo, s5 (rojo,
; caoba y piel con luz). FLAGS de la paleta 5: bits 1:0 = 1 y bit 3.
SPR_PAL_PELO = $09
pelo_tabla = YANI + N_FRAMES * 11
bit_spr: .byte 1, 2, 4, 8, 16, 32, 64, 128
; La lanza horizontal en la mano: frame, x del sprite de la punta (a la
; derecha; a la izquierda, x - esto) e y del sprite (el asta en su fila 3).
mano_f: .byte F_GOLPE2, F_AGACHA2, F_BAJO1, F_BAJO2
N_MANO = * - mano_f
mano_x: .byte 12,       10,        4,       16
mano_y: .byte 7,        18,        18,      19
; Los sprites de la lanza, por modo (pon_lanza): 0 la azagaya, en horizontal (cola, asta y punta);
; 1 la Lanza de Obsidiana en horizontal (asta x3, empalme y punta); 2 la misma en vertical sobre Yara
; (punta arriba, a 8 px sobre ella). dx: X del sprite respecto a px; $7F: fin del modo.
S_OBS = 112                 ; (patrones de sprite 112-117, de W3L5.CHR)
lo_ini: .byte 0, 4, 10, 16, 4
lo_pa:  .byte 3, 3, 3, 3, 8
lo_dx:  .byte <-8, 0, 8, $7F
        .byte <-24, <-16, <-8, 0, 8, $7F
        .byte 11, 11, 11, 11, 11, $7F
        .byte 1, 9, 17, $7F             ; (la diagonal)
lo_dy:  .byte 24, 24, 24, 0
        .byte 24, 24, 24, 24, 24, 0
        .byte <-8, 0, 8, 16, 24, 0
        .byte 40, 32, 24, 0
lo_t:   .byte S_LANZA, S_LANZA, S_LANZA+1, 0
        .byte S_OBS, S_OBS, S_OBS, S_OBS+1, S_OBS+2, 0
        .byte S_OBS+3, S_OBS+4, S_OBS+5, S_OBS+5, S_OBS+5, 0
        .byte S_LANZA_D, S_LANZA_D+1, S_LANZA_D+2, 0
lanza_frames: LANZA_FRAMES      ; frame -> con la lanza en la mano (yara_ani.py)
