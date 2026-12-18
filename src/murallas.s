; El 3-3, las murallas: módulo OVL6 (W33.OVL en el almacén), que carga.s copia a
; la ventana de la PSRAM al entrar en el nivel. Empieza con la misma tabla de
; saltos que los otros del mundo 3 (W3_ENTRA... en hardware.s). El arte, en
; tools/murallas.py.
;
;   w3_entra  el fondo (W3C.SKY, filas 3-16), el nivel desde la fila 15, la tabla
;             de scroll por línea y la IRQ del cielo.
;   w3_juego  en cada frame, tras la cámara: la vida de las 3 cuentas y el fuego
;             de los puentes, el puente que cede bajo Yara y las ráfagas de
;             flechas.
;   w3_frame  en cada volcado: el cielo y la ciudad en parallax.
.include "hardware.s"
.include "murallas.inc"
.include "nivel.inc"
.include "volcan.inc"             ; T_BRASA (la punta de las flechas)
.import snd_play, abre, cambia, niv_mt, jug_dano, vq_put, y_mpack, y_agacha
.import x5, vid_spat_ps, mide
.import a_tipo, a_est, a_xl, a_xh, a_y, a_vx, a_vy, a_t, a_ori, a_izq, a_anim, l_flag
.importzp frames, sl, py, dist, dyab, yizq
.importzp o_sellos, y_vidas, o_col, o_fil, y_wx, y_wy, y_suelo
.importzp y_hunde, cam_mt, cam_x, v_lo, v_hi, c_fila, c_col, c_pal
.import pies, base_puente, es_puente, tope_, pon_tile, plano, mira_mt, barre, rehace, ennegrece, fuente, sin_fuego
.export sg_yt, sg_s, sg_yc, sg_yh, sg_bl, sg_br, sg_on, sg_fl, sg_wx, sg_hondo, sg_var, sg_barre, sg_mc_, sg_r_, sg_par, sg_fila, sg_quiere, sg_i, sg_d, fu_tmp
.import vc_lo, vc_hi, vc_x, v_w3, franja, vid_celda, pon_celda

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_FONDO   = 14 * 64         ; celdas del fondo (filas 3-16)
MAX_ACT   = 8               ; (actors.s)
T_SOLDADO = 1
T_ARQUERO = 3
A_HERIDO  = 3
A_PERSIGUE = 1
A_ATACA   = 2
ALC_ESC   = 34              ; hasta dónde llega la estocada del Escudero
BLOQUEO   = 12              ; frames con el escudo alzado tras un golpe
N_ENE     = 3               ; enemigos a la vista a la vez
S_FIN     = 48              ; sprites: tras los enemigos y las flechas, hasta aquí
N_FUEGOS  = 4               ; puentes que arden
F_AVISO   = 45              ; frames desde que Yara lo pisa hasta que prende
F_COLUMNA = 12              ; frames por columna (Yara corre una en 9)
; el puente cede: cuánto (px) según las columnas de tile hasta Yara, y el
; rebote al caer de un salto
CEDE      = 4               ; bajo sus pies (con el rebote, de 2 a HONDO)
N_REBOTE  = 10
; un jade recogido deja una casilla "de fondo" (0 o, en las filas 7-9, los
; índices del muro lejano del mundo 1): aquí todas se ven vacías
N_VACIAS  = 6
; las ráfagas de flechas: el Arquero delante de Yara dispara tres (asta de 16 px:
; 4 sprites; la alta se pasa agachada, la baja y la media se saltan)
N_FLECHAS  = 3              ; en vuelo
RAF_PRIMERA = 30            ; frames: hasta la primera, entre dos, entre ráfagas
RAF_SEGUIDA = 45
RAF_PAUSA  = 120
RAF_GRACIA = 90             ; tras perder una vida
T_ASTA     = 48             ; el asta (W3S.CHR)
; fu_e: 0 sin prender, 1 ardiendo, 2 reponiéndose (tras perder una vida)

.segment "OVL6J"
    jmp w3_entra            ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp w3_frame            ; y W3_FLECHA: aquí las flechas no son actores
    jmp w3_juego
    jmp w3_hud
    jmp w3_arq
    jmp nada
    jmp escudo              ; W3_ESCUDO

.segment "OVL6"
nada:
    rts

.proc w3_entra
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    lda #0                  ; los tiles del fondo...
    jsr area
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area
    lda #<(15 * 64)         ; el nivel, desde la fila 15 (col_t desde la 12:
    sta vc_lo               ; la fila 6 de metatiles, línea 120)
    lda #>(15 * 64)
    sta vc_hi
    lda #12
    sta vc_x
    lda #0                  ; la tabla X, las 240 líneas a 0
    sta LS_LINE
    ldx #240
    stx LS_COUNT
    sta LS_LO
    sta LS_HI
    ldx #1
    stx LS_COUNT
    stx LS_CTRL
    sta f_i
    sta cu_dada
    sta vi_antes
    sta sg_antes
    sta ra_gr
    sta ra_r
    sta mp_antes
    sta bl_t
    sta bl_x
    jsr ene_ini
    jsr sin_flechas
    lda #160
    sta ra_piso
    lda #N_REBOTE
    sta sg_b
    jsr plano
    ldx #N_FUEGOS-1
@f: sta fu_e,x
    dex
    bpl @f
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
    lda cielo3_l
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
@t: lda txt_murallas,x
    beq @r
    jsr pon_celda           ; (conserva X)
    inc c_col
    inx
    bne @t
@r: rts
.endproc

; El color de fondo (el cielo), en la línea que toca (como en el 3-2).
.proc irq_cielo
    pha
    txa
    pha
    lda #15
    sta VID_PAL_PTR
    ldx f_i
    lda cielo3_lo,x
    sta VID_PAL_LO
    lda cielo3_hi,x
    sta VID_PAL_HI
    inx
    cpx #N_CIELO3
    bcc @n
    ldx #0
@n: stx f_i
    lda cielo3_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; La tabla X: 24-79 el cielo (cam/8), 80-119 la ciudad (cam/4) y 120-231 el
; juego (cam). Va por delante del haz.
.proc w3_frame
    lda cam_x+1             ; cam / 4 en f_m4, cam / 8 en X/Y
    sta f_m4+1
    lda cam_x
    sta f_m4
    lsr f_m4+1
    ror f_m4
    lsr f_m4+1
    ror f_m4
    lda f_m4+1
    lsr
    tay
    lda f_m4
    ror
    tax
    lda #24
    sta LS_LINE
    lda #56/8
    jsr franja
    ldx f_m4
    ldy f_m4+1
    lda #40/8
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #112/8
    jmp franja
.endproc

.proc w3_juego
    lda #0                  ; (un cuadro de enemigo por frame como mucho)
    sta en_subio
    lda y_mpack             ; al reaparecer (player.s ha vuelto a leer W3S.CHR):
    cmp mp_antes            ; otra vez los suyos
    beq @m
    sta mp_antes
    cmp #0
    bne @m
    jsr ene_olvida
@m: lda bl_t
    beq @b
    dec bl_t
@b: jsr fuegos
    jsr balanceo
    jsr barre               ; (en el residente: los jades recogidos en los puentes)
    jsr flechas
    ldx sl                  ; del 40 al 47 no los apaga actors.s: los que no se
    cpx #40                 ; han usado este frame, aquí
    bcs @a
    ldx #40
@a: cpx #S_FIN
    bcs @o
    ldy x5,x
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    inx
    bne @a
@o:
    lda o_sellos            ; las 3 cuentas del nivel: una vida (una vez)
    cmp #7
    bne @r
    lda cu_dada
    bne @r
    inc cu_dada
    lda y_vidas
    cmp #9
    bcs @r
    inc y_vidas
    lda #FX_VIDA
    jmp snd_play
@r: rts
.endproc

; ------------------------------------------------------------ el fuego
; La lista del nivel trae cada puente que arde: (T_TRAMPA_FUEGO, columna, largo,
; con el bit 7 si va en la fila 10). Prende al pisarlo y avanza desde la
; izquierda: una columna se enciende y, dos después, se hunde.
.proc fuegos
    lda y_vidas             ; ¿ha perdido una vida? los puentes, como estaban
    cmp vi_antes
    sta vi_antes
    bcs @n
    jsr plano               ; (la pantalla se vuelve a dibujar)
    jsr sin_flechas
    lda #RAF_GRACIA
    sta ra_gr
    ldx #N_FUEGOS-1
@q: lda fu_e,x
    cmp #1
    bne @s
    lda #2
    sta fu_e,x
@s: dex
    bpl @q
@n: lda #0
    sta fu_k
    sta repuesto
    lda ACT_LISTA
    beq @fin
    sta fu_l
    ldy #0
@e: lda ACT_LISTA+1,y
    cmp #T_TRAMPA_FUEGO
    bne @sig
    lda ACT_LISTA+2,y
    sta fu_c
    lda ACT_LISTA+3,y
    pha
    and #$7F
    sta fu_n
    pla
    ldx #9
    asl
    bcc @f
    inx
@f: stx fu_f
    sty fu_y
    jsr uno
    ldy fu_y
    inc fu_k
@sig:
    iny
    iny
    iny
    dec fu_l
    bne @e
@fin:
    rts
.endproc

.proc uno
    ldx fu_k
    cpx #N_FUEGOS
    bcs @r
    lda fu_e,x
    beq espera
    cmp #1
    beq arde
    jmp repone
@r: rts
.endproc

; ¿Yara está de pie encima?
.proc espera
    lda y_suelo
    beq @r
    lda fu_f                ; de pie en la fila f: y_wy = 16 f - 32
    asl
    asl
    asl
    asl
    sec
    sbc #32
    cmp y_wy
    bne @r
    jsr col_yara
    sec
    sbc fu_c
    cmp fu_n
    bcs @r
    lda #1
    sta fu_e,x
    lda #0
    sta fu_i,x
    lda #F_AVISO
    sta fu_t,x
    lda #FX_FLECHA
    jmp snd_play
@r: rts
.endproc

; A = la columna en la que están los pies de Yara. Conserva X.
.proc col_yara
    lda y_wx
    sta sg_wx
    lda y_wx+1
    sta sg_wx+1
.endproc
.proc col_de                ; A = la casilla de sg_wx (px de x)
    lda sg_wx
    clc
    adc #8
    sta fu_tmp
    lda sg_wx+1
    adc #0
    lsr
    ror fu_tmp
    lsr
    ror fu_tmp
    lsr
    ror fu_tmp
    lsr
    ror fu_tmp
    lda fu_tmp
    rts
.endproc

.proc arde
    jsr quema
    ldx fu_k
    dec fu_t,x
    bne @r
    lda #F_COLUMNA
    sta fu_t,x
    lda fu_i,x
    sec
    sbc #2
    cmp fu_n
    bcs @enc                ; (también mientras i < 2)
    clc                     ; se hunde la columna i - 2: el piso, lo de encima
    adc fu_c                ; y la soga
    sta o_col
    jsr hunde
@enc:
    ldx fu_k
    lda fu_i,x
    cmp fu_n
    bcs @mas
    clc                     ; prende la columna i (donde estaba el poste)
    adc fu_c
    sta o_col
    lda fu_f
    sec
    sbc #1
    sta o_fil
    jsr mira_mt
    cmp #N_VACIAS
    bcc @pon
    and #$F8                ; (el poste, sin ennegrecer; otra cosa: no se toca)
    cmp #MT_MU_POSTEV
    bne @mas
@pon:
    lda #MT_MU_FUEGO
    jsr cambia
@mas:
    ldx fu_k
    lda fu_n                ; hasta que se hunde la última
    clc
    adc #2
    cmp fu_i,x
    bcc @r
    inc fu_i,x
@r: rts
.endproc

; Quita la columna o_col del puente.
.proc hunde
    lda fu_f
    sta o_fil
    jsr mira_mt
    ora #$20                ; el caído: su casilla + 32 (vacía; la comba se recuerda)
    jsr cambia
    jmp ennegrece           ; el poste y la soga de arriba quedan, quemados
.endproc

; Las llamas hieren: las columnas i - 2 .. i - 1, de la altura de los pies 14 px
; hacia arriba (se salta por encima).
.proc quema
    lda fu_f
    asl
    asl
    asl
    asl
    sec
    sbc #32                 ; y_wy de pie en el puente
    sec
    sbc y_wy                ; cuánto está por encima
    cmp #14
    bcs @r                  ; (o por debajo: cayendo)
    ldx fu_k
    jsr col_yara
    sec
    sbc fu_c
    bcc @r
    cmp fu_n
    bcs @r
    sec
    adc #1                  ; col + 2
    sec
    sbc fu_i,x              ; (col + 2) - i: 0 o 1 = está en las llamas
    cmp #2
    bcs @r
    lda #0                  ; la empuja hacia delante
    jmp jug_dano
@r: rts
.endproc

; Repone una columna por frame (de la última encendida hacia atrás).
.proc repone
    lda repuesto
    bne @r
    inc repuesto
    lda fu_i,x
    beq @listo
    dec fu_i,x
    lda fu_i,x
    cmp fu_n
    bcs @r
    clc
    adc fu_c
    sta o_col
    lda fu_f
    sta o_fil
    jsr mira_mt
    and #$DF                ; el puente otra vez, con su comba
    jsr cambia
    ldx #1                  ; y su poste y su soga, sin fuego ni quemaduras
    jmp rehace
@listo:
    sta fu_e,x              ; (A = 0)
@r: rts
.endproc

.proc balanceo
    lda #0
    sta sg_on
    sta sg_on+1
    sta sg_dy
    sta sg_dy+1
    sta sg_i
    jsr yara_pesa
    jsr enemigo_pesa
    lda y_suelo
    sta sg_antes
    lda #6
    sta sg_quedan
@c: ldy #1                  ; (las columnas a 7 de una fuente (Yara o el Escudero, si están en
@f: lda sg_on,y             ; un puente), cada frame; las demás, quietas, un frame de cada 4)
    beq @g
    lda sg_i
    sec
    sbc sg_yt,y
    clc
    adc #7
    and #63
    cmp #15
    bcc @j
@g: dey
    bpl @f
    lda sg_i
    eor frames
    and #3
    bne @n
@j: jsr columna_puente
@n: inc sg_i
    lda sg_i
    cmp #64
    bcc @c
    lda sg_dy
    sta y_hunde
    rts
.endproc

; Yara es una fuente de peso (la 0) si está de pie en un puente.
.proc yara_pesa
    lda y_mpack
    bne @r
    lda y_suelo
    beq @r
    lda y_wy
    and #15
    bne @r
    lda y_wy
    jsr pies
    jsr col_yara
    ldx #0
    jsr fuente
    lda sg_on
    beq @r
    lda sg_antes            ; ¿acaba de caer? rebota
    bne @l
    sta sg_b
@l: lda #CEDE
    ldx sg_b
    cpx #N_REBOTE
    bcs @sin
    clc
    adc rebote,x
    inc sg_b
@sin:
    sta sg_hondo
@r: rts
.endproc

; El primer Escudero de pie en un puente es la otra fuente (la 1): el puente
; cede también bajo él y se dibuja más abajo (sg_ex, sg_dy + 1).
.proc enemigo_pesa
    ldy #N_ENE-1
@l: lda en_a,y
    bmi @n
    tax
    lda a_tipo,x
    cmp #T_SOLDADO
    bne @n
    lda a_est,x
    cmp #A_HERIDO
    bcs @n
    lda a_y,x
    jsr pies
    lda a_xl,x
    sta sg_wx
    lda a_xh,x
    sta sg_wx+1
    stx sg_ex
    tya
    pha
    jsr col_de
    ldx #1
    jsr fuente
    pla
    tay
    lda sg_on+1
    bne @r
@n: dey
    bpl @l
@r: rts
.endproc

; Y = la fuente: C = 1 si cubre la columna sg_i, y entonces sg_quiere = lo que
; baja ahí (y sg_mc_, sg_r_, sg_par, sg_k, de qué casilla y mitad es).
.proc calcula
    sty sg_s
    lda sg_i
    sec
    sbc sg_yt,y
    clc
    adc #7
    and #63
    cmp #15
    bcc @c
    clc                     ; (lejos)
    rts
@c: sec
    sbc #7                  ; k = columnas desde la suya (con signo)
    pha
    bpl @abs
    eor #$FF
    clc
    adc #1
@abs:
    tax                     ; |k|
    pla
    clc
    adc sg_yh,y             ; t = su mitad + k: casilla yc + t / 2, mitad t & 1
    pha
    and #1
    sta sg_par
    pla
    cmp #$80
    ror
    clc
    adc sg_yc,y
    sta sg_mc_
    lda sg_fl,y
    sta sg_r_
    stx sg_k
    lda sg_hondo,y
    sec
    sbc cae_con,x
    bcs @p
    lda #0
@p: sta sg_quiere
    lda sg_mc_              ; junto a las torres casi no cede: tantos px como
    sec                     ; columnas hay hasta el extremo, como mucho
    sbc sg_bl,y
    bcc @nada
    asl
    ora sg_par
    jsr tope_
    ldy sg_s
    lda sg_br,y
    sec
    sbc sg_mc_
    bcc @nada
    asl
    ora sg_par
    eor #1
    jsr tope_
    jsr base_puente         ; la comba, más lo que cede
    clc
    adc sg_quiere
    cmp #HONDO+1
    bcc @h
    lda #HONDO
@h: sta sg_quiere
    ldy sg_s
    ldx sg_k
    bne @si
    sta sg_dy,y             ; (la de sus pies: lo que baja él)
    beq @si
@nada:
    lda #0
    sta sg_quiere
@si:
    sec
    rts
.endproc

; La columna sg_i del tilemap: cuánto le toca hundirse y, si cambia, dibujarla.
; Lo que baja es lo de la fuente que más la hunde.
.proc columna_puente
    lda #$FF
    sta sg_q
    ldy #1
@s: lda sg_on,y
    beq @n
    jsr calcula
    ldy sg_s
    bcc @n
    lda sg_q
    cmp #$FF
    beq @t
    cmp sg_quiere
    bcs @n
@t: lda sg_quiere
    sta sg_q
@n: dey
    bpl @s
    lda sg_q
    bmi @fuera
    sta sg_quiere
    jmp @aplica
@sal:
    rts
@fuera:
    ldx sg_i
    lda sg_d,x
    beq @sal
    lda sg_mc,x
    sta sg_mc_
    txa
    and #1
    sta sg_par
    ldx sg_mc_              ; su fila: la del puente (9 o 10; no hay dos en una columna)
    ldy #10
    jsr niv_mt
    and #$E0
    cmp #MT_MU_PUENTE
    beq @f
    ldy #9
@f: sty sg_r_
    jsr base_puente
    sta sg_quiere
@aplica:
    lda sg_quiere
    jsr sin_fuego           ; (bajo las llamas, el tablón a ras de ellas)
    sta sg_quiere
    ldx sg_i
    cmp sg_d,x
    bne @cambia
    cmp #0
    beq @r
    lda sg_mc_
    cmp sg_mc,x
    bne @cambia
    ldx sg_mc_              ; (la misma casilla: ¿se recogió el jade de encima?
    ldy sg_r_               ; entonces vuelven el poste y la soga)
    dey
    dey
    jsr niv_mt
    cmp #N_VACIAS
    bcs @r
@cambia:
    lda sg_quedan
    beq @r
    lda sg_mc_              ; sólo si está en pantalla...
    sec
    sbc cam_mt
    clc
    adc #3
    cmp #27
    bcs @olvida
    ldx sg_mc_              ; ...y sigue habiendo puente
    ldy sg_r_
    jsr niv_mt
    and #$E0
    cmp #MT_MU_PUENTE
    bne @olvida
    dec sg_quedan
    ldx sg_i
    lda sg_quiere
    sta sg_d,x
    lda sg_mc_
    sta sg_mc,x
    jmp dibuja_col
@olvida:
    ldx sg_i
    lda #0
    sta sg_d,x
@r: rts
.endproc

; Los tiles de la columna sg_i: el tablón (2) y la soga (2). Donde había un jade
; ya recogido, vuelven el poste y la soga (cambia encola sus celdas: las que se
; dibujan después van encima).
.proc dibuja_col
    lda sg_mc_              ; donde había un jade recogido, el poste y la soga
    sta o_col
    lda sg_r_
    sta o_fil
    ldx #0
    jsr rehace
    inc o_fil               ; (queda en la fila de la soga)
    jsr mira_mt
    sta sg_enc              ; lo que hay encima (el poste, el fuego o una cosa)
    lda sg_r_
    asl
    clc
    adc #F_JUEGO
    sta sg_ty
    lda #0                  ; ¿va el poste? (mitad izquierda, y si está)
    ldx sg_par
    bne @p
    lda sg_enc
    and #$F8
    cmp #MT_MU_POSTEV
    bne @n
    lda #1
    bne @p
@n: lda #0
@p: sta fu_tmp
    lda sg_quiere
    asl
    ora fu_tmp
    sta sg_n
    tax
    lda tab_arr,x
    ldx sg_ty
    jsr pon_tile
    ldx sg_n
    lda tab_aba,x
    ldx sg_ty
    inx
    jsr pon_tile
    lda sg_enc
    and #$F8
    cmp #MT_MU_POSTEV
    bne @r                  ; (ardiendo, o una cosa: la soga no se toca)
    ldx sg_mc_
    ldy sg_r_
    dey
    dey
    jsr niv_mt
    and #$F8
    cmp #MT_MU_SOGAV
    bne @r
    lda sg_quiere           ; la soga baja la mitad
    clc
    adc #1
    and #$FE                ; 2 * ((d + 1) / 2)
    ldx sg_par
    bne @s
    ora #1
@s: sta sg_n
    tax
    lda soga_arr,x
    ldx sg_ty
    dex
    dex
    dex
    jsr pon_tile
    ldx sg_n
    lda soga_aba,x
    ldx sg_ty
    dex
    dex
    jsr pon_tile
@r: rts
.endproc

; ------------------------------------------------------------ enemigos
; actors.s los mueve; aquí se dibujan (W3L3E.DAT: cada uno carga en un búfer
; libre el cuadro que toca; como en forja.s, el 3-2).

.proc ene_ini
    lda #<n_ene
    ldx #>n_ene
    jsr abre
    lda PS_PTR0
    sta en_base
    lda PS_PTR1
    sta en_base+1
    lda PS_PTR2
    sta en_base+2
    ldx #N_ENE-1
@l: lda #$FF
    sta en_a,x
    txa
    sta en_b,x
    dex
    bpl @l
    lda #N_ENE              ; el búfer libre
    sta en_libre
    lda #0
    sta en_subio
    ; (sigue: ningún búfer tiene todavía nada)
.endproc
.proc ene_olvida
    lda #$FF
    sta en_f
    sta en_f+1
    sta en_f+2
    rts
.endproc

; El puerto de la PSRAM, en el trozo A (cuadro * 4 + búfer); Y = 0 sus patrones,
; 1 su colocación (+384).
.proc ene_ptr
    asl                     ; trozos de 512
    sta en_t
    lda #0
    rol
    sta en_t+1
    lda #0
    cpy #0
    beq @p
    inc en_t                ; (en_t era par)
    lda #$80
@p: clc
    adc en_base
    sta PS_PTR0
    lda en_t
    adc en_base+1
    sta PS_PTR1
    lda en_t+1
    adc en_base+2
    sta PS_PTR2
    rts
.endproc

; El actor X (desde act_dibuja). Muriendo Yara no se dibujan: su animación usa
; esos patrones.
.proc w3_arq
    lda y_mpack
    bne @no
    lda a_tipo,x
    cmp #T_ARQUERO
    beq @ok
    cmp #T_SOLDADO
    bne @no
@ok:stx en_x_
    ldy #N_ENE-1            ; su hueco
@b: lda en_a,y
    cmp en_x_
    beq @mio
    dey
    bpl @b
    ldy #N_ENE-1            ; no tiene: uno libre (o de uno que ya no está)
@l: lda en_a,y
    bmi @coge
    tax
    lda a_tipo,x
    beq @coge
    dey
    bpl @l
@no:ldx en_x_
    rts
@coge:
    lda en_x_
    sta en_a,y
    lda #$FF
    sta en_f,y
@mio:
    sty en_s
    ldx en_x_
    lda a_tipo,x
    cmp #T_SOLDADO
    bne @arq
    jsr ataque
    jmp @cu
@arq:
    jsr es_mur
    bmi @mur
    jsr piensa
    jmp @cu
@mur:
    ldx en_x_
    jsr murcielago
@cu:ldx en_x_
    jsr cual
    jsr carga_cuadro
    jsr pinta
    ldx en_x_
    rts
.endproc

; El Arquero no dispara solo: mira a la izquierda y nunca llega a apuntar (el
; que apunta es el reloj de las ráfagas, en flechas).
.proc piensa
    lda a_est,x
    cmp #A_HERIDO
    beq @r
    lda #100
    sta a_t,x
    lda #1
    sta a_izq,x
@r: rts
.endproc

; en_cf = el cuadro que toca.
.proc cual
    lda a_tipo,x
    cmp #T_SOLDADO
    bne @ar
    jmp cual_esc
@ar:jsr es_mur
    bpl @ap
    jmp cual_mur
@ap:lda a_est,x
    cmp #A_HERIDO
    bne @n
    lda #F_ARQ+8
    bne @f
@n: cpx ra_x                ; el que dispara: tensa el arco y suelta
    bne @quieto
    lda ra_su
    beq @t
    lda #F_ARQ+5
    ldy ra_n                ; (la siguiente es la primera: la soltada fue la alta)
    bne @f
    lda #F_ARQ+7
    bne @f
@t: lda ra_t
    cmp #25
    bcs @quieto
    ldy ra_n
    bne @t2
    lda #F_ARQ+6            ; apunta alto
    bne @f
@t2:cmp #17
    bcs @c1
    cmp #9
    bcs @c2
    lda #F_ARQ+4
    bne @f
@c1:lda #F_ARQ+2
    bne @f
@c2:lda #F_ARQ+3
    bne @f
@quieto:
    lda ra_r                ; respira: cambia cada 32 frames
    lsr
    lsr
    lsr
    lsr
    lsr
    and #1
    clc
    adc #F_ARQ
@f: sta en_cf
    rts
.endproc

; ------------------------------------------------------------ los murciélagos
; Un Arquero de la lista con el bit 7 de la fila (letra `m`): actors.s lo
; cuida (una vida, la estocada, el daño al tocar, el humo al morir); aquí se
; mueve y se dibuja. a_vx: 0 colgado, 1 en vuelo, 2 picando; a_vy: lo que
; dura la picada y luego la espera hasta la siguiente.
MU_VUELA  = 1
MU_PICA   = 2

; N = 1 si el actor X es un murciélago.
.proc es_mur
    lda a_ori,x
    sta en_t
    asl
    clc
    adc en_t                ; * 3
    tay
    lda ACT_LISTA+3,y       ; (entradas desde +1: tipo, columna, fila)
    rts
.endproc

.proc murcielago
    inc a_anim,x
    jsr mide
    lda a_vx,x
    bne @vuela
    lda dist                ; colgado: despierta con Yara cerca
    cmp #120
    bcs @r
    lda dyab
    cmp #96
    bcs @r
    lda yizq
    sta a_izq,x
    inc a_vx,x
@r: rts
@vuela:
    lda dist                ; de lejos, hacia ella; de cerca, sigue de largo
    cmp #56
    bcc @x
    lda yizq
    sta a_izq,x
@x: lda a_anim,x            ; 1,5 px por frame
    and #1
    sec
    adc #0
    sta en_t
    lda a_izq,x
    bne @izq
    lda a_xl,x
    clc
    adc en_t
    sta a_xl,x
    bcc @y
    inc a_xh,x
    bcs @y
@izq:
    lda a_xl,x
    sec
    sbc en_t
    sta a_xl,x
    bcs @y
    dec a_xh,x
@y: lda a_vx,x
    cmp #MU_PICA
    beq @pica
    lda a_vy,x
    beq @listo
    dec a_vy,x
@listo:
    lda y_wy                ; en onda, 20 px por encima de ella
    sec
    sbc #20
    sta en_t
    lda a_anim,x
    and #32
    beq @o
    lda en_t
    sec
    sbc #16
    sta en_t
@o: lda a_anim,x
    and #1
    bne @p
    lda a_y,x
    cmp en_t
    beq @p
    bcs @sube
    inc a_y,x
    bne @p
@sube:
    dec a_y,x
@p: lda a_vy,x
    bne @f
    lda dist
    cmp #40
    bcs @f
    lda y_wy                ; sólo si está más abajo
    cmp a_y,x
    bcc @f
    lda #MU_PICA
    sta a_vx,x
    lda #20
    sta a_vy,x
@f: rts
@pica:
    lda a_y,x
    clc
    adc #2
    cmp y_wy
    bcs @d
    sta a_y,x
@d: dec a_vy,x
    bne @f
    lda #MU_VUELA
    sta a_vx,x
    lda #90
    sta a_vy,x
    rts
.endproc

; en_cf = el cuadro del murciélago: aleteo de 6 (uno cada 4 frames) o picada.
.proc cual_mur
    lda a_anim,x
    lsr
    lsr
    ldy a_vx,x
    cpy #MU_PICA
    bne @v
    and #1
    clc
    adc #F_MUR+6
    bne @f
@v: cmp #6
    bcc @c
    sbc #6
    bcs @v
@c: clc
    adc #F_MUR
@f: sta en_cf
    rts
.endproc

; ------------------------------------------------------------ el Escudero
; Un soldado de actors.s (anda, persigue, se planta): aquí su estocada y su
; escudo. De frente y a la altura del pecho el golpe rebota; por detrás, o
; saltando (la punta pasa por encima del escudo), lo hiere.

; dx16 (en_t) = y_wx - a_x.
.proc donde
    lda y_wx
    sec
    sbc a_xl,x
    sta en_t
    lda y_wx+1
    sbc a_xh,x
    sta en_t+1
    rts
.endproc

; C = 1 si Yara está delante a menos de ALC_ESC px y a su altura.
.proc alcanza
    jsr donde
    lda a_izq,x
    beq @d
    lda #0                  ; mira a la izquierda: al revés
    sec
    sbc en_t
    sta en_t
    lda #0
    sbc en_t+1
    sta en_t+1
@d: lda en_t+1
    bne @no
    lda en_t
    cmp #ALC_ESC
    bcs @no
    lda y_wy                ; misma altura (+-19)
    sec
    sbc a_y,x
    clc
    adc #19
    cmp #39
    bcc @si
@no:clc
    rts
@si:sec
    rts
.endproc

.proc ataque
    lda a_est,x
    cmp #A_ATACA
    bne @nogolpe
    lda a_t,x               ; el golpe, del 12 al 5
    cmp #13
    bcs @r
    cmp #5
    bcc @r
    jsr alcanza
    bcc @r
    jsr donde
    lda en_t+1              ; 1: Yara a la izquierda (el golpe le viene de la
    asl                     ; derecha)
    lda #0
    rol
    jsr jug_dano
    ldx en_x_
    rts
@nogolpe:
    cmp #A_PERSIGUE
    bne @r
    lda a_t,x
    bne @r
    jsr alcanza
    bcc @r
    lda #A_ATACA
    sta a_est,x
    lda #28
    sta a_t,x
    lda #FX_ESPADA
    jmp snd_play
@r: rts
.endproc

; W3_ESCUDO, desde hiere (actors.s) con X = el soldado y py = la altura de la
; punta. C = 1: rebota.
.proc escudo
    lda a_est,x
    cmp #A_HERIDO
    bcs @pasa
    lda y_wx                ; ¿Yara por delante?
    sec
    sbc a_xl,x
    lda y_wx+1
    sbc a_xh,x
    asl                     ; C = 1: Yara a su izquierda
    lda #0
    rol
    eor a_izq,x
    bne @pasa               ; por detrás
    lda py                  ; ¿por encima del escudo (a_y + 6)?
    sec
    sbc a_y,x
    bcc @pasa
    cmp #6
    bcc @pasa
    stx bl_x
    lda #BLOQUEO
    sta bl_t
    sec
    rts
@pasa:
    clc
    rts
.endproc

; en_cf = el cuadro del Escudero.
.proc cual_esc
    lda a_est,x
    cmp #A_HERIDO
    bne @n
    lda #9
    bne @f
@n: cpx bl_x                ; acaba de rechazar un golpe
    bne @a
    lda bl_t
    beq @a
    lda #6
    bne @f
@a: lda a_est,x
    cmp #A_ATACA
    bne @anda
    lda a_t,x               ; carga y estocada
    cmp #15
    lda #7
    bcs @f
    lda #8
    bne @f
@anda:
    lda a_anim,x            ; 6 cuadros, uno cada 6 frames
@m: cmp #36
    bcc @d
    sbc #36
    bcs @m
@d: ldy #$FF
@s: iny
    sec
    sbc #6
    bcs @s
    tya
@f: sta en_cf
    rts
.endproc

; Si el hueco en_s no tiene el cuadro en_cf, lo sube al búfer libre.
.proc carga_cuadro
    ldy en_s
    lda en_cf
    cmp en_f,y
    beq @r
    lda en_subio
    bne @r
    inc en_subio
    lda en_cf
    asl
    asl
    ora en_libre
    pha
    ldy #1
    jsr ene_ptr             ; la colocación
    lda PS_DATA
    sta en_n
    ldy en_s
    ldx en_col0,y
    sta lay,x
    asl
    adc en_n                ; * 3
    sta en_t
@c: lda PS_DATA
    inx
    sta lay,x
    dec en_t
    bne @c
    pla
    ldy #0
    jsr ene_ptr             ; y los patrones
    lda en_libre
    jsr pat_de
    sta en_p
@p: lda en_p
    jsr vid_spat_ps
    inc en_p
    dec en_n
    bne @p
    ldy en_s                ; el búfer que tenía queda libre
    ldx en_b,y
    lda en_libre
    sta en_b,y
    stx en_libre
    lda en_cf
    sta en_f,y
@r: rts
.endproc

; A = primer patrón del búfer A.
.proc pat_de
    tax
    lda en_pat,x
    rts
.endproc

; Dibuja el cuadro cargado en el hueco en_s.
.proc pinta
    ldx en_x_
    ldy en_s
    lda en_f,y
    cmp #$FF
    bne @hay
    rts
@hay:
    lda a_est,x             ; herido: parpadea
    cmp #A_HERIDO
    bne @v
    lda a_t,x
    and #2
    beq @v
    rts
@v: lda a_xl,x
    sec
    sbc cam_x
    sta en_px
    lda a_xh,x
    sbc cam_x+1
    sta en_px+1
    lda a_y,x
    clc
    adc #24
    cpx sg_ex
    bne @y
    adc sg_dy+1             ; (el que pesa en un puente baja con él)
@y: sta en_py
    lda a_izq,x
    sta en_izq
    lda en_b,y
    jsr pat_de
    sta en_p
    ldy en_s
    ldx en_col0,y
    lda lay,x
    sta en_n
    inx
    stx en_i
@s: ldx en_i
    lda lay,x               ; dx (en espejo: 8 - dx)
    ldy en_izq
    beq @d
    eor #$FF
    clc
    adc #9
@d: ldy #0                  ; X = en_px + dx (con signo)
    cmp #$80
    bcc @e
    dey
@e: clc
    adc en_px
    sta en_t
    tya
    adc en_px+1
    beq @cabe
    cmp #1
    bne @sig
    lda en_t
    cmp #64
    bcs @sig
    lda #1
@cabe:
    sta en_t+1              ; bit 8
    jsr toma
    bcc @r
    ldx en_i
    lda lay+1,x
    clc
    adc en_py
    sta OAM_SHADOW+1,y
    lda en_t
    sta OAM_SHADOW,y
    lda en_p
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    lda lay+2,x
    ldx en_izq
    beq @f
    eor #FLIP_X
@f: ldx en_t+1
    beq @g
    ora #SPR_X8
@g: sta OAM_SHADOW+3,y
@sig:
    inc en_p
    lda en_i
    clc
    adc #3
    sta en_i
    dec en_n
    bne @s
@r: rts
.endproc

; El siguiente sprite libre (hasta en_lim: el resto es de las flechas): Y = 5 *
; sprite. C = 0 si no queda.
.proc toma
    lda sl
    cmp en_lim
    bcs @no
    inc sl
    sta su_n
    asl
    asl
    adc su_n
    tay
    sec
    rts
@no:clc
    rts
.endproc

; ------------------------------------------------------------ las flechas
.proc sin_flechas
    ldx #N_FLECHAS-1
    lda #0
@f: sta fl_on,x
    dex
    bpl @f
    lda #$FF
    sta ra_x
    lda #0
    sta fl_res
    sta ra_su
    lda #S_FIN
    sta en_lim
    rts
.endproc

; Los Arqueros (actors.s los pone en su sitio; aquí sólo se dibujan) disparan
; ráfagas de 3 flechas: el que esté a 80-255 px delante de Yara (a su derecha)
; y vivo. Si muere o ella pasa de largo, se acaba; las que van en vuelo siguen.
.proc flechas
    inc ra_r
    lda y_mpack
    beq @vive
    jmp sin_flechas
@vive:
    lda ra_gr
    beq @g
    dec ra_gr
@g: lda ra_su
    beq @h
    dec ra_su
@h: lda y_suelo             ; las alturas, sobre el último suelo que pisó
    beq @z
    lda y_wy
    clc
    adc #32
    sta ra_piso
@z: jsr busca_arq           ; ¿qué Arquero dispara?
    cpx ra_x
    beq @sigue
    stx ra_x
    cpx #$FF
    beq @vuelan
    lda ra_gr
    cmp #RAF_PRIMERA
    bcs @t
    lda #RAF_PRIMERA
@t: sta ra_t
    lda #0
    sta ra_n
@sigue:
    lda ra_x
    cmp #$FF
    beq @vuelan
    dec ra_t
    bne @vuelan
    jsr lanza
@vuelan:
    lda #0
    sta fl_res
    ldx #N_FLECHAS-1
@v: stx fl_k
    lda fl_on,x
    beq @s
    jsr vuela
    ldx fl_k
    lda fl_on,x
    beq @s
    jsr pinta_flecha
    lda fl_res              ; sus sprites, apartados para el frame que viene
    clc
    adc #4
    sta fl_res
@s: ldx fl_k
    dex
    bpl @v
    lda #S_FIN
    sec
    sbc fl_res
    sta en_lim
    rts
.endproc

; X = el actor del Arquero a 80-255 px a la derecha de Yara ($FF: ninguno).
.proc busca_arq
    ldx #MAX_ACT-1
@a: lda a_tipo,x
    cmp #T_ARQUERO
    bne @n
    jsr es_mur              ; (un murciélago no dispara)
    bmi @n
    lda a_xl,x
    sec
    sbc y_wx
    sta fu_tmp
    lda a_xh,x
    sbc y_wx+1
    bne @n                  ; (a su izquierda o a más de 255)
    lda fu_tmp
    cmp #80
    bcc @n
    rts
@n: dex
    bpl @a
    rts                     ; (X = $FF)
.endproc

; La flecha ra_n de la ráfaga, desde el arco del Arquero ra_x.
.proc lanza
    lda #RAF_SEGUIDA
    sta ra_t
    ldy #N_FLECHAS-1
@h: lda fl_on,y
    beq @libre
    dey
    bpl @h
    rts
@libre:
    ldx ra_x
    lda a_xl,x
    sec
    sbc #12
    sta fl_xl,y
    lda a_xh,x
    sbc #0
    sta fl_xh,y
    lda a_y,x               ; el arco, a Y + 10
    clc
    adc #10
    sta fl_y,y
    ldx ra_n
    lda ra_piso
    sec
    sbc raf_dy,x
    sta fl_ty,y
    txa
    sta fl_alta,y           ; 0: la alta
    lda #1
    sta fl_on,y
    lda #14                 ; el Arquero suelta
    sta ra_su
    inx
    cpx #3
    bcc @n
    ldx #0
    lda #RAF_PAUSA
    sta ra_t
@n: stx ra_n
    lda #FX_FLECHA
    jmp snd_play
.endproc

; La flecha X: 3 px a la izquierda, fuera o contra Yara.
.proc vuela
    lda fl_xl,x
    sec
    sbc #3
    sta fl_xl,x
    bcs @c
    dec fl_xh,x
@c: lda fl_xl,x
    sec
    sbc cam_x
    lda fl_xh,x
    sbc cam_x+1
    bmi @fuera              ; salió por la izquierda
    lda fl_y,x              ; sube o baja, 2 px por frame, hasta su altura
    cmp fl_ty,x
    beq @alt
    bcc @baja
    sbc #2
    cmp fl_ty,x
    bcs @pon
    lda fl_ty,x
    jmp @pon
@baja:
    adc #2
    cmp fl_ty,x
    bcc @pon
    lda fl_ty,x
@pon:
    sta fl_y,x
@alt:
    lda fl_alta,x
    bne @y
    lda y_agacha            ; agachada del todo, la alta pasa por encima
    cmp #4                  ; AG_ABAJO (player.s)
    bcs @r
@y: lda fl_y,x              ; entre y_wy + 2 e y_wy + 31
    sec
    sbc y_wy
    bcc @r
    cmp #2
    bcc @r
    cmp #32
    bcs @r
    lda fl_xl,x             ; flecha x-5 .. x+15; Yara x+3 .. x+12
    sec
    sbc y_wx
    sta fu_tmp
    lda fl_xh,x
    sbc y_wx+1
    tay
    lda fu_tmp
    clc
    adc #12
    sta fu_tmp
    bcc @d
    iny
@d: cpy #0
    bne @r
    lda fu_tmp
    cmp #30
    bcs @r
    lda #1                  ; la empuja hacia atrás
    jsr jug_dano
    ldx fl_k
@fuera:
    lda #0
    sta fl_on,x
@r: rts
.endproc

; La flecha fl_k: el asta y dos llamas en la punta (la de atrás titila).
.proc pinta_flecha
    lda sl                  ; (en el primer frame aún no se ha puesto)
    cmp #11
    bcs @s
    lda #11
    sta sl
@s: lda fl_y,x
    clc
    adc #20                 ; el asta va en la línea 4 de su celda
    sta fl_py
    lda fl_xl,x
    sec
    sbc cam_x
    sta fl_sx
    lda fl_xh,x
    sbc cam_x+1
    sta fl_sx+1
    lda #3 | FLIP_X
    sta fl_fl
    lda #0
    sta fl_dx
    lda #T_ASTA
    jsr pon_spr
    lda #8                  ; el asta, de 16 px: otro trozo detrás
    sta fl_dx
    lda #T_ASTA
    jsr pon_spr
    lda #$0A                ; las brasas
    sta fl_fl
    lda #<-5
    sta fl_dx
    lda #T_BRASA
    jsr pon_spr
    lda ra_r
    and #2
    beq @q
    dec fl_py
@q: lda #<-1
    sta fl_dx
    lda #T_BRASA
    jmp pon_spr
.endproc

; Un sprite con el patrón A en fl_sx + fl_dx (con signo), fl_py.
.proc pon_spr
    sta fu_tmp
    ldx sl
    cpx #S_FIN
    bcs @r
    ldy x5,x
    ldx #0
    lda fl_dx
    bpl @p
    dex
@p: clc
    adc fl_sx
    sta OAM_SHADOW,y
    txa
    adc fl_sx+1
    beq @d
    cmp #1
    bne @r                  ; fuera de la pantalla: no se gasta el sprite
    lda OAM_SHADOW,y
    cmp #64
    bcs @r
    lda fl_fl
    ora #SPR_X8
    bne @f
@d: lda fl_fl
@f: sta OAM_SHADOW+3,y
    lda fl_py
    sta OAM_SHADOW+1,y
    lda fu_tmp
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    inc sl
@r: rts
.endproc

raf_dy:  .byte 27, 7, 16                ; alta, baja y media (px sobre el suelo)

en_col0: .byte 0, 61, 122       ; la colocación de cada hueco (n y 20 x 3)
en_pat:  E_PATS                 ; (nunca del 155 al 232: ahí está Yara)
n_ene:   .byte "W3L3E.DAT", 0

rebote:  .byte 2, 2, 1, 0, <-1, <-2, <-1, 0, 1, 0
cae_con: .byte 0, 0, 1, 1, 2, 3, 3, 6    ; cuánto menos cede a |k| columnas
tab_arr: TAB_ARR
tab_aba: TAB_ABA
soga_arr: SOGA_ARR
soga_aba: SOGA_ABA

cielo3_l:  CIELO3_LINEAS
cielo3_lo: CIELO3_LO
cielo3_hi: CIELO3_HI
n_sky:        .byte "W3C.SKY", 0
txt_murallas: .byte " VOLCAN 3- ", 0   ; (el último, para la paleta del dígito)

f_i:     .res 1             ; (IRQ) el próximo cambio del cielo
f_m4:    .res 2             ; cam / 4
cu_dada: .res 1             ; la vida de las 3 cuentas, ya dada
vi_antes: .res 1            ; las vidas del frame anterior
fu_e:    .res N_FUEGOS      ; cada puente: estado, columnas encendidas y reloj
fu_i:    .res N_FUEGOS
fu_t:    .res N_FUEGOS
fu_k:    .res 1             ; el que se está mirando: cuál, por dónde va la
fu_l:    .res 1             ; lista, columna, largo y fila
fu_y:    .res 1
fu_c:    .res 1
fu_n:    .res 1
fu_f:    .res 1
fu_tmp:  .res 1
sg_var:  .res 1             ; la variante de la soga del puente en curso
sg_barre: .res 1            ; por qué columna de la pantalla va el repaso de los puentes
repuesto: .res 1            ; ya se ha repuesto una columna en este frame
sg_d:    .res 64            ; el puente: lo hundido en cada columna del tilemap
sg_mc:   .res 64            ; y de qué casilla del nivel es
sg_on:   .res 2             ; Yara está en uno: su fila, casilla y mitad, los
sg_ex:   .res 1             ; el actor que pesa (la fuente 1)
sg_fila: .res 1             ; extremos del puente y lo que cede
sg_yc:   .res 2
sg_yh:   .res 2
sg_yt:   .res 2
sg_bl:   .res 2
sg_br:   .res 2
sg_hondo: .res 2
sg_dy:   .res 2             ; lo que baja ella
sg_fl:   .res 2             ; la fila de cada fuente
sg_wx:   .res 2
sg_s:    .res 1
sg_q:    .res 1
sg_antes: .res 1            ; y_suelo del frame anterior
sg_b:    .res 1             ; por dónde va el rebote
sg_quedan: .res 1           ; columnas que aún se pueden dibujar este frame
sg_i:    .res 1             ; la columna en curso
sg_mc_:  .res 1
sg_r_:   .res 1
sg_par:  .res 1
sg_k:    .res 1
sg_quiere: .res 1
sg_enc:  .res 1
sg_ty:   .res 1
sg_n:    .res 1
sg_pon:  .res 1
bl_x:     .res 1            ; el Escudero que rechazó el último golpe...
bl_t:     .res 1            ; ...y cuánto le dura el gesto
mp_antes: .res 1            ; y_mpack en el frame anterior
en_base:  .res 3            ; W3L3E.DAT en la PSRAM
en_a:     .res 3            ; por hueco: actor, cuadro cargado y su búfer
en_f:     .res 3
en_b:     .res 3
en_libre: .res 1
en_subio: .res 1
en_x_:    .res 1
en_s:     .res 1
en_cf:    .res 1
en_t:     .res 2
en_n:     .res 1
en_p:     .res 1
en_i:     .res 1
en_izq:   .res 1
en_px:    .res 2
en_py:    .res 1
su_n:     .res 1
lay:      .res 3*61         ; colocación de cada hueco
ra_x:    .res 1             ; el Arquero que dispara ($FF: ninguno),
ra_t:    .res 1             ; el reloj, la flecha que toca, la gracia tras
ra_su:   .res 1             ; el tiempo que lleva suelta,
fl_res:  .res 1             ; los sprites de las flechas (los enemigos, hasta en_lim)
en_lim:  .res 1
fl_ty:   .res N_FLECHAS
ra_n:    .res 1             ; morir, el suelo y un contador
ra_gr:   .res 1
ra_piso: .res 1
ra_r:    .res 1
fl_on:   .res N_FLECHAS     ; las flechas en vuelo
fl_xl:   .res N_FLECHAS
fl_xh:   .res N_FLECHAS
fl_y:    .res N_FLECHAS
fl_alta: .res N_FLECHAS
fl_k:    .res 1
fl_sx:   .res 2
fl_dx:   .res 1
fl_fl:   .res 1
fl_py:   .res 1
