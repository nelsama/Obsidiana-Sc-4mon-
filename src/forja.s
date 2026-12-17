; El 3-2, las forjas: módulo OVL5 (W3B.OVL en el almacén), que carga.s copia a
; la ventana de la PSRAM al entrar en el nivel, en lugar del del volcán
; (mundo3.s). Los dos empiezan con la misma tabla de saltos (W3_ENTRA... en
; hardware.s). El arte, en tools/forjas.py.
;
;   w3_entra  el fondo (W3B.SKY, filas 3-16), el nivel desde la fila 13, la tabla
;             de scroll por línea y la IRQ del cielo.
;   w3_juego  en cada frame, tras la cámara: las cuentas y las trampas.
;   w3_frame  en cada volcado: las bóvedas y los hornos en parallax.
.include "hardware.s"
.include "forjas.inc"
.import cambia, snd_play, jug_dano, abre, vid_gfx, y_mpack
.import agarra, prop_xy, cine_on, cine_joy, vid_spat_ps
.import a_tipo, a_est, a_xl, a_xh, a_y, a_t, a_ori, a_izq, a_anim, a_dist, a_vida
.import x5
MAX_ACT   = 8               ; (actors.s)
T_SOLDADO = 1
A_PERSIGUE = 1
A_ATACA   = 2
A_HERIDO  = 3
N_ENE     = 3               ; enemigos a la vista a la vez
V_FORJ    = 4               ; la vida del Forjador (el Lancero, la del soldado)
E_TREPA = 1                 ; (player.s)
.importzp o_col, o_fil, o_sellos, y_vidas, y_suelo, y_wx, y_wy, y_vy, y_est, y_oculta, joy
.importzp sl, cam_x, cam_mt, v_lo, v_hi, c_fila, c_col, c_pal
.import vc_lo, vc_hi, vc_x, v_w3, franja, vid_celda, pon_celda, y_agacha

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
S_FIN     = 48              ; sprites: tras los enemigos, hasta aquí
N_TRAMPAS = 16              ; las de su lista
N_GANCHOS = 4
N_FONDO   = 14 * 64         ; celdas del fondo (filas 3-16)

.segment "OVL5J"
    jmp w3_entra            ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp w3_frame            ; y W3_FLECHA: aquí no hay arqueros (ni perros:
    jmp w3_juego            ; actors.s usa código del volcán para ellos)
    jmp w3_hud
    jmp enemigo             ; W3_ARQ: soldados (Lanceros y Forjadores)
    jmp nada
    jmp sin_escudo

.segment "OVL5"
nada:
    rts
sin_escudo:
    clc                     ; W3_ESCUDO: aquí el escudo no existe
    rts

.proc w3_entra
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    lda #0                  ; los tiles del fondo...
    jsr area
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area
    jsr sprites
    jsr ene_ini
    lda #0
    sta mp_antes
    lda #8
    sta rj_h
    lda #<(13 * 64)         ; el nivel, desde la fila 13 (col_t desde la 10:
    sta vc_lo               ; la fila 5 de metatiles, línea 104)
    lda #>(13 * 64)
    sta vc_hi
    lda #10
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
    sta f_t
    sta con_llave           ; la celda: cerrada (8 filas de reja) y sin pista
    sta rj_t
    sta pi_e
    sta es_e
    sta bj_n
    sta cu_dada
    ldx #N_GANCHOS-1        ; los ganchos, sin colocar; martillos y chorros,
@g: sta gx_d,x              ; desacompasados y sin dibujar
    dex
    bpl @g
    ldx #N_TRAMPAS-1
@f: sta fo_t,x
    clc
    adc #37
    cmp #180
    bcc @f2
    sbc #180
@f2:pha
    lda #$FF
    sta fo_e,x
    pla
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
    lda cielo2_l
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

; ------------------------------------------------------------ enemigos
; actors.s los mueve como a soldados; aquí se dibujan (W3L2E.DAT: cada uno carga
; en un búfer libre el cuadro que toca) y tienen su alcance y su ataque.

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
.proc enemigo
    lda y_mpack
    bne @no
    stx en_x_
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
    jsr ataque
    jsr cual
    jsr carga_cuadro
    jsr pinta
    ldx en_x_
    rts
.endproc

; en_forj = 1 si el actor X es un Forjador (bit 7 de la fila en la lista).
.proc es_forj
    lda a_ori,x
    sta en_t
    asl
    clc
    adc en_t                ; * 3
    tay
    lda #0
    sta en_forj
    lda ACT_LISTA+3,y       ; (entradas desde +1: tipo, columna, fila)
    bpl @r
    inc en_forj
@r: rts
.endproc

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

; C = 1 si Yara está delante a menos de en_alc px y a su altura.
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
    cmp en_alc
    bcs @no
    ldy en_s
    lda y_wy                ; misma altura (+-19); la estocada alta, hasta 40
    sec                     ; por encima
    sbc a_y,x
    clc
    adc #19
    cmp #39
    bcc @si
    lda en_alta,y
    beq @no
    lda a_y,x
    sec
    sbc y_wy
    cmp #48
    bcs @no
@si:sec
    rts
@no:clc
    rts
.endproc

; El Lancero llega a 44 px (se esquiva rodando); si Yara salta, estocada alta.
; El Forjador, a 40 y con más vida.
.proc ataque
    jsr es_forj
    lda a_dist,x            ; recién salido
    bne @ya
    inc a_dist,x
    lda en_forj
    beq @ya
    lda #V_FORJ
    sta a_vida,x
@ya:lda #44
    ldy en_forj
    beq @a
    lda #40
@a: sta en_alc
    lda a_est,x
    cmp #A_ATACA
    bne @nogolpe
    jmp golpe_ene
@nogolpe:
    cmp #A_PERSIGUE
    bne @r
    lda a_t,x
    bne @r
    ldy en_s
    lda #0
    sta en_alta,y
    lda en_forj
    bne @v
    lda y_suelo
    bne @v
    lda #1
    sta en_alta,y
@v: jsr alcanza
    bcc @r
    lda #A_ATACA
    sta a_est,x
    lda #28
    sta a_t,x
    lda #FX_ESPADA
    jmp snd_play
@r: rts
.endproc

; A mitad del ataque (a_t del 12 al 5), si la alcanza, la hiere.
.proc golpe_ene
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
@r: rts
.endproc

; en_cf = el cuadro que toca.
.proc cual
    lda a_est,x
    cmp #A_HERIDO
    bne @n
    lda #10
    ldy en_forj
    beq @p
    lda #F_FORJ+11
@p: sta en_cf
    rts
@n: cmp #A_ATACA
    bne @anda
    lda en_forj
    bne @forj
    ldy en_s                ; Lancero: guardia, carga y estocada (o la alta)
    lda a_t,x
    ldx #6
    cmp #21
    bcs @f
    inx
    cmp #13
    bcs @f
    inx
    lda en_alta,y
    beq @f
    inx
    bne @f
@forj:
    lda a_t,x               ; Forjador: lo alza y lo deja caer
    ldx #F_FORJ+6
    cmp #22
    bcs @f
    inx
    cmp #16
    bcs @f
    inx
    cmp #13
    bcs @f
    inx
    cmp #9
    bcs @f
    inx
@f: stx en_cf
    ldx en_x_
    rts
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
    ldy en_forj
    beq @q
    clc
    adc #F_FORJ
@q: sta en_cf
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
    sta en_py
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

; Los sprites del lingote (W3L2S.CHR).
.proc sprites
    lda #<n_ling
    ldx #>n_ling
    jsr abre
    jmp vid_gfx
.endproc

.proc w3_hud
    lda #F_HUD2
    sta c_fila
    lda #1
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
    ldx #0
@t: lda txt_forjas,x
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
    ldx f_i
    lda cielo2_lo,x
    sta VID_PAL_LO
    lda cielo2_hi,x
    sta VID_PAL_HI
    inx
    cpx #N_CIELO2
    bcc @n
    ldx #0
@n: stx f_i
    lda cielo2_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; La tabla X: 24-55 las bóvedas (cam/4), 56-103 los hornos (cam/2) y 104-231 el
; juego (cam). Va por delante del haz.
.proc w3_frame
    inc f_t
    lda cam_x+1             ; cam / 2 en f_m2, cam / 4 en X/Y
    lsr
    sta f_m2+1
    tay
    lda cam_x
    ror
    sta f_m2
    tax
    tya
    lsr
    tay
    txa
    ror
    tax
    lda #24
    sta LS_LINE
    lda #32/8
    jsr franja
    ldx f_m2
    ldy f_m2+1
    lda #48/8
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #128/8
    jmp franja
.endproc

.proc w3_juego
    lda #0                  ; (un cuadro de enemigo por frame como mucho)
    sta en_subio
    lda y_mpack             ; al reaparecer (player.s ha vuelto a leer W3S.CHR,
    cmp mp_antes            ; que pisa el lingote): otra vez los suyos
    beq @m
    sta mp_antes
    cmp #0
    bne @m
    jsr sprites
    jsr ene_olvida          ; (la muerte pisó sus búferes)
@m: lda sl                  ; (en el primer frame aún no se ha puesto)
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
@c: jsr bajada
    jsr pista
    jsr forja
    ldx sl                  ; del 40 al 47 no los apaga actors.s: los que no se
    cpx #40                 ; han usado este frame, aquí
    bcs @a
    ldx #40
@a: cpx fo_lim              ; (de fo_lim en adelante, los lingotes)
    bcs @r
    ldy x5,x
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    inx
    bne @a
@r: rts
.endproc

; Las trampas del 3-2 (la lista del nivel). Martillos y chorros van por tiempo y
; los dibuja el código en el tilemap (filas 16-24, bajo la viga; tiles del banco
; 1, tools/forjas.py); el mapa tiene ahí aire. El gancho es de sprites.
.proc forja
    lda #S_FIN              ; los lingotes cogen sprites desde el final
    sta fo_lim
    lda #0
    sta fo_k
    sta fo_gk
    lda ACT_LISTA
    beq @fin
    sta l_n
    ldy #1
@e: lda ACT_LISTA+1,y
    sta l_c
    lda ACT_LISTA+2,y
    sta l_f
    sty l_y
    lda ACT_LISTA,y
    cmp #T_TRAMPA
    bcc @otra               ; (un enemigo: no cuenta)
    cmp #T_TRAMPA_LLAVE
    bne @r0
    jsr llave
    jmp @sig
@r0:cmp #T_TRAMPA_REJA
    bne @m0
    jsr reja
    jmp @sig
@m0:cmp #T_TRAMPA_MARTILLO
    bne @c
    jsr martillo
    jmp @sig
@c: cmp #T_TRAMPA_CHORRO
    bne @g
    jsr chorro
    jmp @sig
@g: cmp #T_TRAMPA_GANCHO
    bne @sig
    jsr gancho
@sig:
    inc fo_k
@otra:
    ldy l_y
    iny
    iny
    iny
    dec l_n
    bne @e
@fin:
    rts
.endproc

; ca_sx = fo_bx - cam_x; C = 1 si cae en la pantalla (o entra por la derecha).
.proc en_pantalla
    lda fo_bx
    sec
    sbc cam_x
    sta ca_sx
    lda fo_bx+1
    sbc cam_x+1
    sta ca_sx+1
    beq @si
    cmp #1
    bne @no
    lda ca_sx
    cmp #64
    bcs @no
@si:sec
    rts
@no:clc
    rts
.endproc

; La llave, en la viga (fila 5): al tocarla se quita del mapa.
.proc llave
    lda con_llave
    bne @r
    lda y_wy
    cmp #49
    bcc @r
    cmp #94
    bcs @r
    lda #0
    jsr base_col
    lda #12
    ldx #25
    jsr en_x
    bcc @r
    inc con_llave
    lda l_c
    sta o_col
    lda l_f
    sta o_fil
    lda #0
    jsr cambia
    lda #FX_SELLO
    jmp snd_play
@r: rts
.endproc

; La celda (columnas c..c+2): la cautiva dentro y la reja delante. Sólo sube
; cuando Yara llega a ella con la llave (para que se vea), fila a fila (rj_h
; filas de tile quedan; rj_t != 0 = subiendo); sin la llave, la cautiva dice
; dónde está. Los barrotes van en el tilemap con prioridad; lo que no deja pasar
; es la columna c del mapa.
.proc reja
    lda rj_h
    cmp #3
    beq @dib
    lda rj_t
    bne @sube
    jsr cerca
    bcc @dib
    lda con_llave
    bne @sube
    lda pi_e                ; (se repite mientras siga ahí)
    bne @dib
    ldx #0
    jsr di
    jmp @dib
@sube:
    inc rj_t
    lda rj_t
    cmp #11
    bcc @dib
    lda #1
    sta rj_t
    lda #FX_CLAVA
    jsr snd_play
    dec rj_h
    lda rj_h
    cmp #3                  ; hasta aquí: la jaula se sigue viendo
    bne @dib
    lda #FX_PUERTA
    jsr snd_play
    lda #7                  ; arriba del todo: ya se pasa
    sta fo_r
@q: lda l_c
    sta o_col
    lda fo_r
    sta o_fil
    lda #0
    jsr cambia
    inc fo_r
    lda fo_r
    cmp #11
    bcc @q
@dib:
    jsr cautiva
@b: lda rj_h
    jsr toca
    bcc @r
    lda #0
    sta fo_r
@f: lda fo_r
    clc
    adc #17
    jsr fila
    lda l_c
    asl
    sta fo_col
    lda #6
    sta fo_n
@k: lda fo_r
    cmp rj_h
    bcs @aire
    ldx #2                  ; la punta, en la última fila que queda
    adc #1                  ; (C = 0)
    cmp rj_h
    beq @t
    dex                     ; y un travesaño de cada 4
    lda fo_r
    and #3
    cmp #1
    beq @t
    dex
@t: lda rej_t,x
    ldy #$88                ; (delante de los sprites)
    bne @p
@aire:
    lda #0
    ldy #$08
@p: jsr celda
    dec fo_n
    bne @k
    inc fo_r
    lda fo_r
    cmp #8
    bcc @f
@r: rts
.endproc

; C = 1 si Yara está en el suelo junto a la celda (desde 2 columnas antes).
.proc cerca
    lda y_wy
    cmp #96
    bcc @r                  ; (en la viga, no)
    lda #0
    jsr base_col
    lda #32
    ldx #96
    jmp en_x
@r: rts
.endproc

; Empieza a escribir la frase X (desplazamiento desde txt_llave).
.proc di
    stx pi_b
    lda #1
    sta pi_e
    lda #0
    sta pi_i
    rts
.endproc

; La cautiva y la escena: es_e 0 espera tras la reja, 1 habla (Yara quieta),
; 2 Yara se acerca, 3 abrazadas, 4 huye por la izquierda, 5 ya no está.
.proc cautiva
    ldx es_e
    cpx #3
    bcc @v
    bne @f
    jmp @abrazo
@f: cpx #4
    bne @nada
    jmp @huye
@nada:
    rts
@v:
    lda #20
    jsr base_col
    lda es_e
    bne @e1
    lda rj_h                ; abierta y Yara entra: la cautiva habla
    cmp #3
    bne @q
    lda #32                 ; (frena un poco más allá)
    ldx #40
    jsr ya_en
    bcc @q
    lda #200
    jsr escena
    ldx #txt_pista - txt_llave
    jsr di
    jmp @q
@e1:cmp #1
    bne @e2
    dec es_t
    bne @q
    inc es_e
    lda #0
    sta cine_on
    beq @q
@e2:lda #8                  ; se abrazan
    jsr base_col
    lda #0
    ldx #40
    jsr ya_en
    php
    lda #20
    jsr base_col
    plp
    bcc @q
    lda y_est
    bne @q
    lda #90
    jsr escena
    lda #1
    sta y_oculta
    lda #FX_JADE
    jsr snd_play
@q: ldx #C_QUIETA
    ldy #N_QUIETA
    jmp figura
@abrazo:
    lda #8
    jsr base_col
    dec es_t
    bne @ab
    inc es_e                ; se suelta y huye
    lda #0
    sta y_oculta
    sta cine_on
    lda fo_bx
    sta y_wx
    lda fo_bx+1
    sta y_wx+1
    lda #12
    clc
    adc fo_bx
    sta cx
    lda fo_bx+1
    adc #0
    sta cx+1
    lda #FX_SILBIDO
    jsr snd_play
@ab:ldx #C_ABRAZO
    ldy #N_ABRAZO
    jmp figura
@huye:
    lda cx
    sec
    sbc #3
    sta cx
    sta fo_bx
    lda cx+1
    sbc #0
    sta cx+1
    sta fo_bx+1
    lda fo_bx               ; ya se salió por la izquierda
    sec
    sbc cam_x
    tax
    lda fo_bx+1
    sbc cam_x+1
    beq @corre
    cmp #$FF
    bne @ido
    cpx #$F0
    bcc @ido
@corre:
    lda f_t
    and #4
    beq @q
    ldx #C_PASO
    ldy #N_PASO
    jmp figura
@ido:
    inc es_e
    rts
.endproc

; C = 1 si Yara está en el suelo con y_wx en [fo_bx - A, fo_bx - A + X).
.proc ya_en
    ldy y_suelo
    beq @no
    jmp en_x
@no:clc
    rts
.endproc

; Pasa al siguiente estado de la escena, con Yara quieta A frames.
.proc escena
    sta es_t
    inc es_e
    lda #0
    sta cine_joy
    lda #1
    sta cine_on
    rts
.endproc

; Dibuja la pose caut_t+X (Y sprites) con su esquina en (fo_bx, 168).
.proc figura
    stx fo_n
    sty fo_r
    lda fo_bx
    sec
    sbc cam_x
    sta ca_sx
    lda fo_bx+1
    sbc cam_x+1
    sta ca_sx+1
    beq @s
    cmp #1
    bne @izq
    lda ca_sx
    cmp #64
    bcc @s
    rts
@izq:
    cmp #$FF                ; medio fuera por la izquierda
    bne @r
    lda ca_sx
    cmp #$E8
    bcc @r
@s: jsr toma
    bcc @r
    ldx fo_n
    lda caut_t+2,x
    sta OAM_SHADOW+2,y
    lda caut_t+1,x
    clc
    adc #168
    sta OAM_SHADOW+1,y
    lda #0
    sta OAM_SHADOW+4,y
    lda caut_t+3,x
    sta fo_tmp
    lda caut_t,x
    ldx fo_tmp
    jsr pon_x
    lda fo_n
    clc
    adc #4
    sta fo_n
    dec fo_r
    bne @s
@r: rts
.endproc

; En la viga, ABAJO sobre una cadena: Yara se descuelga (32 px, con el juego
; de su parte) hasta quedar agarrada, y ya trepa como siempre.
.proc bajada
    lda bj_n
    beq @ver
    dec bj_n
    lda y_wy
    clc
    adc #2
    sta y_wy
    lda #E_TREPA
    sta y_est
    lda bj_n
    bne @r
    sta cine_on
@r: rts
@ver:
    lda joy
    and #J_DOWN
    beq @r
    lda y_est
    bne @r
    lda y_suelo
    beq @r
    lda y_wy
    cmp #64                 ; (de pie sobre la viga)
    bne @r
    ldx #8
    lda #48                 ; ¿sigue la cadena por debajo?
    jsr prop_xy
    and #P_TREPA
    beq @r
    jsr agarra
    lda #0
    sta y_agacha
    sta cine_joy
    lda #1
    sta cine_on
    lda #16
    sta bj_n
    rts
.endproc

; Lo que dice la cautiva (dónde está la llave; la pista para el jefe), en la
; fila 0 del HUD: una letra por frame, se queda unos 6 s y se borra igual.
; pi_e: 0 nada, 1 escribiendo, 2 a la vista, 3 borrando.
.proc pista
    lda pi_e
    beq @r
    cmp #2
    bne @letra
    lda f_t
    and #1
    bne @r
    dec pi_t
    bne @r
    inc pi_e
    lda #0
    sta pi_i
@r: rts
@letra:
    lda #0
    sta c_fila
    lda pi_i
    clc
    adc #2
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
    lda pi_b
    clc
    adc pi_i
    tax
    lda txt_llave,x
    beq @fin
    ldy pi_e
    cpy #1
    beq @pon
    lda #' '
@pon:
    inc pi_i
    jmp pon_celda
@fin:
    lda #180
    sta pi_t
    inc pi_e
    lda pi_e
    cmp #4                  ; borrada
    bcc @r2
    lda #0
    sta pi_e
@r2:rts
.endproc

; fo_bx = columna l_c * 16 + A.
.proc base_col
    sta fo_tmp
    lda #0
    sta fo_bx+1
    lda l_c
    asl
    rol fo_bx+1
    asl
    rol fo_bx+1
    asl
    rol fo_bx+1
    asl
    rol fo_bx+1
    clc
    adc fo_tmp
    sta fo_bx
    bcc @r
    inc fo_bx+1
@r: rts
.endproc

; C = 1 si 0 <= y_wx + A - fo_bx < X; entonces A = 1 si Yara queda a la
; izquierda del medio (el golpe le viene de la derecha), 0 si no.
.proc en_x
    clc
    adc y_wx
    sta fo_tmp
    lda y_wx+1
    adc #0
    sta fo_tmp+1
    lda fo_tmp
    sec
    sbc fo_bx
    tay
    lda fo_tmp+1
    sbc fo_bx+1
    bne @no
    stx fo_tmp
    cpy fo_tmp
    bcs @no
    txa
    lsr
    sta fo_tmp
    cpy fo_tmp
    lda #0
    bcs @r
    lda #1
@r: sec
    rts
@no:clc
    rts
.endproc

; ¿Hay que dibujar? C = 1 si la trampa está cerca de la pantalla y su estado (A)
; cambió, o le toca repasarse (el scroll redibuja las columnas con aire).
.proc toca
    ldx fo_k
    tay
    lda l_c
    clc
    adc #4
    sec
    sbc cam_mt
    cmp #26
    bcs @no
    tya
    cmp fo_e,x
    bne @si
    lda f_t
    eor fo_k
    and #7
    beq @si
@no:clc
    rts
@si:tya
    sta fo_e,x
    lda l_c
    asl
    sta fo_col
    sec
    rts
.endproc

; fo_lo/fo_hi = el principio de la fila de tile A.
.proc fila
    pha
    lsr
    lsr
    sta fo_hi
    pla
    and #3
    lsr
    ror
    ror
    sta fo_lo
    rts
.endproc

; El tile A con el atributo Y en la columna fo_col de la fila, y a la siguiente.
.proc celda
    pha
    lda fo_col
    and #63
    ora fo_lo
    sta VID_ADDR_LO
    lda fo_hi
    sta VID_ADDR_HI
    pla
    sta VID_DATA
    lda fo_col
    and #63
    ora fo_lo
    sta VID_ADDR_LO
    lda fo_hi
    ora #AREA_ATTR
    sta VID_ADDR_HI
    sty VID_DATA
    inc fo_col
    rts
.endproc

; El martillo pilón: la cabeza (fo_g filas bajada, 0-6) entre sus guías. Es
; una plancha caliente: quema al tocarla a cualquier altura (al que está de pie
; sólo le llega desde la media caída; al que salta, también arriba).
.proc martillo
    ldx fo_k
    inc fo_t,x
    lda fo_t,x
    cmp #194
    bcc @t
    lda #0
    sta fo_t,x
@t: cmp #134
    bne @s
    pha
    lda l_c
    clc
    adc #4
    sec
    sbc cam_mt
    cmp #24
    bcs @m
    lda #FX_CLAVA
    jsr snd_play
@m: pla
@s: cmp #100                ; quieto, tiembla (el aviso), cae, aguanta y sube
    bcs @a
    lda #0
    beq @g
@a: cmp #130
    bcs @b
    and #4
    beq @g
    lda #7                  ; (7: la cabeza 2 px más abajo)
    bne @g
@b: cmp #134
    bcs @c
    lda #3
    bne @g
@c: cmp #170
    bcs @d
    lda #6
    bne @g
@d: sta fo_tmp
    lda #193
    sec
    sbc fo_tmp
    lsr
    lsr
@g: sta fo_g
    lda #0                  ; la cabeza: de la columna * 16 + 8 a + 48
    jsr base_col
    lda #4
    ldx #49
    jsr en_x
    bcc @dib
    sta fo_tmp              ; (el lado)
    lda fo_g                ; (temblando cuenta como arriba)
    cmp #7
    bne @h
    lda #0
@h: asl
    asl
    asl
    clc
    adc #72
    cmp y_wy
    bcs @dib                ; Yara por encima (en la viga)
    adc #52                 ; (C = 0) 124 + 8g
    cmp y_wy
    bcc @dib
    beq @dib
    lda fo_tmp
    jsr jug_dano
    lda fo_g                ; arriba sólo se llega saltando: rebota hacia abajo
    sec
    sbc #3
    cmp #4                  ; (de 3 a 6, bajando: no)
    bcc @dib
    lda #0
    sta y_vy
    lda #1
    sta y_vy+1
@dib:
    lda fo_g
    jsr toca
    bcc @r
    lda #0
    sta fo_r
@f: lda fo_g                ; temblando: sus 4 filas, aparte
    cmp #7
    bne @q
    lda fo_r
    cmp #4
    bcs @baja
    sta fo_tmp
    asl
    asl
    asl
    sec
    sbc fo_tmp
    clc
    adc #6*7
    bne @pon
@q: lda fo_r                ; qué fila de la tabla: cabeza, émbolo, guías, yunque
    sec
    sbc fo_g
    bcc @emb
    cmp #3
    bcs @baja
    sta fo_tmp              ; x 7
    asl
    asl
    asl
    sec
    sbc fo_tmp
    bpl @pon
@baja:
    lda fo_r
    cmp #8
    beq @yun
    lda #4*7
    bne @pon
@yun:
    lda #5*7
    bne @pon
@emb:
    lda #3*7
@pon:
    pha
    lda fo_r
    clc
    adc #16
    jsr fila
    lda l_c
    asl
    sta fo_col
    pla
    tax
    lda #7
    sta fo_n
@k: ldy mart_p,x
    lda mart_t,x
    jsr celda               ; (conserva X)
    inx
    dec fo_n
    bne @k
    inc fo_r
    lda fo_r
    cmp #9
    bcc @f
@r: rts
.endproc

; El chorro del crisol: nada, una gota (el aviso) o metal hasta el suelo.
.proc chorro
    ldx fo_k
    inc fo_t,x
    lda fo_t,x
    cmp #180
    bcc @t
    lda #0
    sta fo_t,x
@t: ldy #0                  ; fo_g: 0 nada, 1 gota, 2 y 3 cae (dos cuadros)
    cmp #90
    bcc @g
    iny
    cmp #120
    bcc @g
    iny
    lda f_t
    and #4
    beq @g
    iny
@g: sty fo_g
    cpy #2
    bcc @dib
    lda #5                  ; el chorro: de la columna * 16 + 17 a + 23
    jsr base_col
    lda #0
    ldx #15
    jsr en_x
    bcc @dib
    ldx y_wy
    cpx #113                ; (en la viga no llega)
    bcc @dib
    jsr jug_dano
@dib:
    lda fo_g
    jsr toca
    bcc @r
    lda #0
    sta fo_r
@f: lda fo_r
    clc
    adc #21
    jsr fila
    lda l_c                 ; 3 celdas: izquierda, chorro y derecha
    asl
    clc
    adc #1
    sta fo_col
    lda #3
    sta fo_n
    ldx #0
@k: stx fo_tmp
    lda fo_g
    beq @aire
    cmp #1
    beq @gota
    lda fo_r
    cmp #3
    beq @pie
    cpx #1
    bne @aire
    ldx fo_g                ; el chorro: cuadro 0 o 1
    lda chor_t-2,x
    jmp @metal
@pie:
    txa                     ; la salpicadura: 2 + cuadro x 3 + celda
    clc
    adc #2
    ldy fo_g
    cpy #3
    bne @p0
    adc #2                  ; (C = 1: + 3)
@p0:
    tax
    lda chor_t,x
    jmp @metal
@gota:
    cpx #1
    bne @aire
    lda fo_r
    bne @aire
    lda chor_t+8
@metal:
    ldy #$09
    bne @pon
@aire:
    lda #0
    ldy #$08
@pon:
    jsr celda
    ldx fo_tmp
    inx
    dec fo_n
    bne @k
    inc fo_r
    lda fo_r
    cmp #4
    bcc @f
@r: rts
.endproc

; El gancho: un lingote al rojo que va y viene por encima de la viga, a la
; altura de la cabeza (agachada o rodando, pasa por debajo). La lista trae la
; columna del principio y el largo del recorrido.
.proc gancho
    ldx fo_gk
    cpx #N_GANCHOS
    bcc @si
    rts
@si:inc fo_gk
    lda gx_d,x
    bne @va
    lda #0                  ; sin colocar: al principio
    jsr base_col
    lda fo_bx
    sta gx_l,x
    lda fo_bx+1
    sta gx_h,x
    lda #1
    sta gx_d,x
@va:cmp #1
    bne @izq
    inc gx_l,x
    bne @tope
    inc gx_h,x
@tope:
    lda l_c                 ; el final: (columna + largo) * 16 - 8
    clc
    adc l_f
    sta l_c
    lda #<-8
    jsr base_col
    dec fo_bx+1             ; (el - 8: 248 y una vuelta menos)
    lda gx_l,x
    cmp fo_bx
    bne @pos
    lda gx_h,x
    cmp fo_bx+1
    bne @pos
    lda #$FF
    sta gx_d,x
    bne @pos
@izq:
    lda gx_l,x
    bne @d
    dec gx_h,x
@d: dec gx_l,x
    lda #0
    jsr base_col
    lda gx_l,x
    cmp fo_bx
    bne @pos
    lda gx_h,x
    cmp fo_bx+1
    bne @pos
    lda #1
    sta gx_d,x
@pos:
    lda gx_l,x
    sta fo_bx
    lda gx_h,x
    sta fo_bx+1
    lda #9
    ldx #30
    jsr en_x
    bcc @dib
    sta fo_g                ; (el lado)
    lda y_wy
    cmp #37
    bcc @dib                ; salta por encima
    adc #1                  ; (C = 1) la cabeza: y + 2...
    ldy y_agacha
    cpy #4
    bcc @h
    ldy y_suelo
    beq @h
    adc #12                 ; ... agachada, y + 14
@h: cmp #73                 ; (la altura del lingote, 4 más arriba)
    bcs @dib
    lda fo_g
    jsr jug_dano
@dib:
    jsr en_pantalla
    bcc @r
    ; Sus 5 sprites se reservan al final: detrás de los enemigos, y sin que
    ; éstos puedan dejarlo sin ninguno (se borraba al juntarse varios).
    lda fo_lim
    sec
    sbc #5
    sta fo_lim
    tay
    lda x5,y
    tay
    lda #0
    sta fo_n
@p: ldx fo_n
    lda ga_tile,x
    sta OAM_SHADOW+2,y
    lda ga_y,x
    sta OAM_SHADOW+1,y
    lda #0
    sta OAM_SHADOW+4,y
    lda ga_fl,x
    pha
    lda ga_x,x
    tax
    pla
    stx fo_tmp
    tax
    lda fo_tmp
    jsr pon_x
    iny
    iny
    iny
    iny
    iny
    inc fo_n
    lda fo_n
    cmp #5
    bcc @p
@r: rts
.endproc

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

cielo2_l:  CIELO2_LINEAS
cielo2_lo: CIELO2_LO
cielo2_hi: CIELO2_HI
mart_t: MART_T              ; filas de 7: cabeza (3), émbolo, guías, yunque y temblor (4)
mart_p: MART_P
chor_t: CHOR_T              ; cae (2 cuadros), salpica (2 cuadros x 3) y la gota
ga_x:   .byte 0, 8, 16, 8, 8        ; el lingote (3) y su cadena (2)
ga_y:   .byte 88, 88, 88, 72, 80        ; (2026-12-17: 4 más arriba: rozaba el pelo de Yara agachada)
ga_tile: .byte T_LINGOTE, T_LINGOTE+1, T_LINGOTE+2, T_LINGOTE+3, T_LINGOTE+3
ga_fl:  .byte $0A, $0A, $0A, $01, $01
rej_t:  REJA_T              ; barrotes, con travesaño y la punta
caut_t: CAUT_T
txt_llave: .byte "LA LLAVE ESTA EN LA VIGA", 0
txt_pista: .byte "CUANDO LE BRILLEN LOS OJOS, NO HUYAS", 0
en_col0: .byte 0, 61, 122       ; la colocación de cada hueco (n y 20 x 3)
en_pat:  E_PATS                 ; (nunca del 155 al 232: ahí está Yara)
n_ene:      .byte "W3L2E.DAT", 0
n_sky:      .byte "W3B.SKY", 0
n_ling:     .byte "W3L2S.CHR", 0
txt_forjas: .byte " VOLCAN 3- ", 0  ; (el último, para la paleta del dígito)

; Las variables, en la ventana (en la RAM no quedan): w3_entra las pone a cero o
; las escribe antes de usarlas.
con_llave: .res 1           ; la celda: la llave, las filas de reja y su reloj
rj_h:     .res 1
rj_t:     .res 1
pi_e:     .res 1            ; la pista: estado, letra y tiempo
pi_i:     .res 1
pi_b:     .res 1            ; qué frase
es_e:     .res 1            ; la escena de la cautiva y su reloj
es_t:     .res 1
cx:       .res 2            ; por dónde va al huir
bj_n:     .res 1
en_base:  .res 3            ; W3L2E.DAT en la PSRAM
en_a:     .res 3            ; por hueco: actor, cuadro cargado y su búfer
en_f:     .res 3
en_b:     .res 3
en_alta:  .res 3
en_libre: .res 1
en_subio: .res 1
en_x_:    .res 1
en_s:     .res 1
en_cf:    .res 1
en_forj:  .res 1
en_alc:   .res 1
en_t:     .res 2
en_n:     .res 1
en_p:     .res 1
en_i:     .res 1
en_izq:   .res 1
en_px:    .res 2
en_py:    .res 1
lay:      .res 3*61            ; frames de descolgarse de la viga
pi_t:     .res 1
mp_antes: .res 1            ; y_mpack en el frame anterior
f_i:     .res 1             ; (IRQ) el próximo cambio del cielo
f_t:     .res 1             ; frames
f_m2:    .res 2             ; cam / 2
fo_lim:  .res 1             ; el primer sprite reservado para los lingotes
cu_dada: .res 1             ; la vida de las 3 cuentas, ya dada
l_c:     .res 1             ; la trampa en curso: columna y fila (o largo)
l_f:     .res 1
l_n:     .res 1             ; entradas de la lista que quedan, y por cuál va
l_y:     .res 1
su_n:    .res 1
ca_sx:   .res 2
fo_t:    .res N_TRAMPAS     ; martillos y chorros: su reloj y lo último dibujado
fo_e:    .res N_TRAMPAS
gx_l:    .res N_GANCHOS     ; los lingotes: X y sentido (0: sin colocar)
gx_h:    .res N_GANCHOS
gx_d:    .res N_GANCHOS
fo_k:    .res 1             ; la trampa en curso, y el gancho
fo_gk:   .res 1
fo_g:    .res 1
fo_r:    .res 1
fo_n:    .res 1
fo_col:  .res 1
fo_lo:   .res 1
fo_hi:   .res 1
fo_bx:   .res 2
fo_tmp:  .res 2
w3_t:    .res 1             ; frames
w3_nub:  .res 2             ; deriva de las nubes
w3_m2:   .res 2             ; cam / 2
w3_m4:   .res 2             ; cam / 4
