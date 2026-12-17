; El 3-4, La colada: módulo OVL8 (W34.OVL en el almacén), que carga.s copia a la
; ventana de la PSRAM al entrar en el nivel. Empieza con la misma tabla de
; saltos que los otros del mundo 3 (W3_ENTRA... en hardware.s). El arte, en
; tools/colada.py.
;
;   w3_entra  el fondo (W3D.SKY, filas 3-10), el nivel desde la fila 11 (la 4 de
;             metatiles, línea 88), la tabla de scroll por línea y la IRQ del cielo.
;   w3_juego  en cada frame, tras la cámara: la vida de las 3 cuentas.
;   w3_frame  en cada volcado: el cráter y la ladera en parallax.
;
; Fase 1 (2026-12-15): la lava está quieta (la fila 12 del nivel); sin enemigos,
; balsas ni calderos. La lava que sube pasa a la tabla de scroll en Y (fase 2).
.include "hardware.s"
.include "colada.inc"
.include "volcan.inc"            ; T_BRASA y los cuadros del Arquero (AQ_*, ARQ_CUADROS)
.include "nivel.inc"
.import a_vx, a_vy, mide
.importzp dist, dyab, yizq
.import a_tipo, a_est, a_xl, a_xh, a_y, a_t, a_izq, a_ori, a_anim, dibuja_w1, vid_spat_ps
.importzp sl, py
T_ARQUERO = 3               ; (actors.s)
A_HERIDO  = 3
A_APUNTA  = 5
T_SOLDADO = 1
A_PERSIGUE = 1
A_ATACA   = 2
N_ENE     = 3               ; enemigos grandes (Lancero y Escudero) a la vista a la vez
ALC_ESC   = 34              ; hasta dónde llega la estocada del Escudero
BLOQUEO   = 12              ; frames con el escudo alzado tras un golpe
.import vid_fade, jug_dano, snd_play, abre, vid_celda, pon_celda, v_w3, franja, pierde_vida, vid_gfx, cambia, x5, y_mpack
.import vc_lo, vc_hi, vc_x
.importzp y_suelo, y_hunde, o_col, o_fil, y_wx, y_wy, y_est, o_sellos, y_vidas, cam_x, v_lo, v_hi, c_fila, c_col, c_pal

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_FONDO   = 8 * 64          ; celdas del fondo (filas 3-10)
E_MUERE   = 5               ; (player.s)
L_REPOSO  = 216             ; línea del borde de la lava en reposo (fila 12)
; Las balsas (2026-12-16): 4 sprites de 8x8 cada una (32-47), fijas sobre la lava en
; reposo (línea 205). Al pisarla (t = 1): cede 2 px; de 8 a 55 avisa (tiembla y
; parpadea al rojo); de 56 a 80 se hunde 2 px cada 2 frames y a los 62 se le quita el
; suelo (metatile invisible de la fila 11); de 81 a 169 sólo burbujas y vapor; de 170
; a 199 sube y a los 190 recupera el suelo. La cresta de la lava (con prioridad) la
; tapa al hundirse.
T_PISA    = 62              ; se le quita el suelo
T_PONE    = 190             ; y se le devuelve
T_FIN     = 200
Y_BALSA   = 200             ; línea de su borde de arriba en reposo (fila 11)
Y_SUP     = 205             ; la cresta de la lava en el río
T_BAL     = 245             ; patrones (colada.py)
T_BAL_B   = 249
T_BURB    = 53
PAL_ROCA  = $08             ; flags: paleta 4 (la roca; la 5 es el pelo de Yara) y paleta 6 (el fuego)
PAL_FUEGO = $0A
L_PIES    = 50              ; Yara se quema con y_wy >= línea - 50 (pies 6 px dentro)

.segment "OVL8J"
    jmp w3_entra            ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp w3_frame            ; y W3_FLECHA: aquí las flechas no son actores
    jmp w3_juego
    jmp w3_hud
    jmp w3_arq              ; W3_ARQ: el Arquero (el soldado y el perro, como siempre)
    jmp w3_flecha           ; W3_FLECHA
    jmp escudo              ; W3_ESCUDO: el del Escudero

.segment "OVL8"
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
    jsr sprites             ; las balsas (abre otro archivo: tras el fondo)
    jsr ene_ini             ; y los enemigos grandes
    lda #<(11 * 64)         ; el nivel, desde la fila 11 (col_t desde la 8:
    sta vc_lo               ; la fila 4 de metatiles, línea 88)
    lda #>(11 * 64)
    sta vc_hi
    lda #8
    sta vc_x
    lda #0                  ; las tablas X e Y, las 240 líneas a 0
    sta LS_LINE
    ldx #240
    stx LS_COUNT
    sta LS_LO
    sta LS_HI               ; (la X; avanza hasta la 240)
    sta LS_LINE
    ldx #$80
    stx LS_HI               ; (la Y)
    ldx #1
    stx LS_COUNT
    ldx #3
    stx LS_CTRL             ; X e Y por línea
    sta f_i
    sta cu_dada
    sta lv_t
    sta mp_antes
    ldx #N_BALSAS4-1
@z: sta bs_t,x
    dex
    bpl @z
    ldx #N_CALD4-1          ; los calderos, fríos y cada uno en su punto del ciclo
@k: lda cd_t0,x
    sta cd_t,x
    lda #0
    sta cd_e,x
    dex
    bpl @k
    sta lava_d              ; (se dibuja en el primer frame: lava_l nunca vale 0)
    sta bl_t
    sta bl_x
    sta lejos
    sta er_t
    sta er_h
    sta tm
    lda #32
    sta s_fin
    lda #L_REPOSO
    sta lava_l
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
    lda cielo4_l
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

; Tiles (A = 0) o atributos (A = AREA_ATTR): el fondo en las filas 3-10 y, detrás,
; las filas 29 y 30 (la costra de la lava, que baja de la fila 28).
.proc area
    sta v_hi
    pha
    lda #<(3 * 64)
    sta v_lo
    ldy #<N_FONDO           ; (N_FONDO = 512: el byte bajo es 0, así que sobra el + 1)
    ldx #>N_FONDO
    jsr @celdas
    pla
    clc
    adc #>(29 * 64)         ; (29 * 64 = $740)
    sta v_hi
    lda #<(29 * 64)
    sta v_lo
    ldy #128
    ldx #1
@celdas:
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
@t: lda txt_colada,x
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
    lda cielo4_lo,x
    sta VID_PAL_LO
    lda cielo4_hi,x
    sta VID_PAL_HI
    inx
    cpx #N_CIELO4
    bcc @n
    ldx #0
@n: stx f_i
    lda cielo4_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; La tabla X: 24-71 el cráter (cam/8), 72-87 la ladera (cam/4) y 88-231 el
; juego (cam). Va por delante del haz.
.proc w3_frame
    lda #0                  ; el temblor de la erupción: X - 3 en la mitad de los frames
    sta sh_l
    sta sh_h
    lda tm
    beq @q
    dec tm
    and #2
    beq @q
    lda #$FD
    sta sh_l
    dec sh_h
@q: lda cam_x+1             ; cam / 4 en f_m4, cam / 8 en X/Y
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
    lda #48/8
    jsr sacude
    jsr franja
    ldx f_m4
    ldy f_m4+1
    lda #16/8
    jsr sacude
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #152/8              ; (hasta la 239: la lava llega hasta abajo)
    jsr sacude
    jsr franja
    ; (sigue en dibuja_lava: nadie más la llama; estuvo mal colocada y la lava no subía)
.endproc

; La lava: desde la línea lava_l hasta abajo, la tabla Y manda cada línea a la
; fila de tiles de la lava (la 27, la cresta, y la 28, la costra, repetida): las
; 8 líneas de la cresta y, debajo, bloques de 8 con la misma Y. Sólo cuando
; cambia la altura. Y = fila_de_tiles * 8 - línea (módulo 256, el mapa).
.proc dibuja_lava
    lda lava_l
    cmp lava_d
    beq @r
    sta lava_d
    lda #88                 ; hasta la lava, el nivel tal cual (Y = 0)
    sta LS_LINE
    lda lava_l
    sec
    sbc #88
    sta LS_COUNT
    lda #0
    sta LS_LO
    lda #$80
    sta LS_HI
    lda #8
    sta LS_COUNT
    lda #247                ; bloques de 8 líneas hasta la 239
    sec
    sbc lava_l
    lsr
    lsr
    lsr
    tax
    lda #L_REPOSO           ; 1.º (la cresta) y 2.º, Y = 216 - L; luego, 8 menos cada uno
    sec
    sbc lava_l
    sta lv_v
    jsr @pon
    dex
    beq @f
    lda #0
    sta lv_k
@b: jsr @pon                ; la costra: filas 28, 29 y 30 del tilemap, en ciclo (la misma Y
    inc lv_k                ; los tres bloques y 24 menos al volver a la 28)
    lda lv_k
    cmp #3
    bcc @s
    lda #0
    sta lv_k
    lda lv_v
    sec
    sbc #24
    sta lv_v
@s: dex
    bne @b
@f: lda #1
    sta LS_COUNT
@r: rts
@pon:
    lda lv_v
    sta LS_LO
    lda #$80
    sta LS_HI
    rts
.endproc

; X/Y (el scroll de una franja) más el temblor; conserva A.
.proc sacude
    pha
    txa
    clc
    adc sh_l
    tax
    tya
    adc sh_h
    and #7
    tay
    pla
    rts
.endproc

; La erupción: un destello blanco, el golpe grave y la pantalla tiembla 60 frames.
.proc erupcion
    lda #$18
    ldx #3
    ldy #1
    jsr vid_fade
    lda #FX_IMPACTO
    jsr snd_play
    lda #60
    sta tm
    rts
.endproc

.proc sprites
    lda #<n_spr
    ldx #>n_spr
    jsr abre
    jmp vid_gfx
.endproc

; La balsa X: su metatile A en sus dos columnas (fila 11).
.proc suelo_balsa
    sta bl_m
    lda bcol,x
    sta o_col
    lda #11
    sta o_fil
    lda bl_m
    jsr cambia
    ldx bl_i
    lda bcol,x
    clc
    adc #1
    sta o_col
    lda #11
    sta o_fil
    lda bl_m
    jmp cambia
.endproc

; Un sprite de balsa o de burbuja: slot bl_sl, a bl_sx + bl_dx, línea bl_y, patrón bl_pt.
.proc pon_pieza
    ldx bl_sl
    ldy x5,x
    lda bl_dx
    clc
    adc bl_sx
    sta OAM_SHADOW,y
    lda bl_sx+1
    adc #0
    beq @ok
    cmp #1
    bne @off
    lda OAM_SHADOW,y
    cmp #64
    bcs @off
    lda bl_fl
    ora #SPR_X8
    bne @f
@ok:lda bl_fl
@f: sta OAM_SHADOW+3,y
    lda bl_y
    sta OAM_SHADOW+1,y
    lda bl_pt
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    rts
@off:
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    rts
.endproc

.proc apaga_pieza           ; el slot bl_sl
    ldx bl_sl
    ldy x5,x
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    rts
.endproc

.proc balsas
    lda #0
    sta bl_ya
    sta bl_h
    lda y_suelo             ; ¿Yara de pie sobre la fila 11?
    beq @n
    lda y_wy
    cmp #144                ; (16 * 11 - 32)
    bne @n
    lda y_wx                ; su columna: (x + 8) / 16
    clc
    adc #8
    sta bl_c
    lda y_wx+1
    adc #0
    lsr
    ror bl_c
    lsr
    ror bl_c
    lsr
    ror bl_c
    lsr
    ror bl_c
    inc bl_ya
@n: ldx #N_BALSAS4-1
@l: stx bl_i
    lda bs_t,x
    bne @corre
    lda bl_ya               ; en reposo: ¿la pisa?
    beq @fin
    lda bl_c
    sec
    sbc bcol,x
    cmp #2
    bcs @fin
    lda #1
    sta bs_t,x
    bne @fin
@corre:
    inc bs_t,x
    lda bs_t,x
    cmp #T_FIN
    bcc @t
    lda #0
    sta bs_t,x
    beq @fin
@t: cmp #T_PISA
    bne @p
    lda #0
    jsr suelo_balsa
    jmp @fin
@p: cmp #T_PONE
    bne @fin
    lda #MT_CO_BALSA
    jsr suelo_balsa
@fin:
    ldx bl_i
    jsr pinta_balsa
    ldx bl_i
    dex
    bpl @l
    lda bl_h
    sta y_hunde
    rts
.endproc

; Cuánto está hundida la balsa X (bl_dy), su patrón y su temblor; y la dibuja.
.proc pinta_balsa
    lda bs_t,x
    bne @t
    lda lv_t                ; en reposo, se mece 1 px
    lsr
    lsr
    lsr
    sta bl_dy
    txa
    asl
    clc
    adc bl_dy
    and #7
    tay
    lda mece,y
    sta bl_dy
    lda #0
    sta bl_ex
    sta bl_pb
    beq @sube_h
@t: cmp #81
    bcc @a
    cmp #170
    bcs @r
    jmp burbujas
@r: sec                     ; 170-199: sube
    sbc #170
    lsr
    sta bl_dy
    lda #14
    sec
    sbc bl_dy
    sta bl_dy
    lda #0
    sta bl_ex
    sta bl_pb
    beq @sube_h
@a: cmp #56
    bcs @hunde
    lda #2                  ; cede y avisa
    sta bl_dy
    lda #0
    sta bl_ex
    sta bl_pb
    lda bs_t,x
    cmp #8
    bcc @sube_h
    and #4
    sta bl_pb               ; (parpadea al rojo)
    lda bs_t,x
    cmp #24
    bcc @sube_h
    and #1
    sta bl_ex
    jmp @sube_h
@hunde:
    sec
    sbc #56
    lsr
    clc
    adc #2
    sta bl_dy
    lda #0
    sta bl_ex
    lda #1
    sta bl_pb
@sube_h:
    lda bl_ya               ; si Yara está encima, se hunde con ella
    beq @d
    lda bl_c
    sec
    sbc bcol,x
    cmp #2
    bcs @d
    lda bs_t,x
    cmp #T_PISA
    bcc @y
    cmp #T_PONE
    bcc @d
@y: lda bl_dy
    sta bl_h
@d: jsr bal_x
    lda #Y_BALSA
    clc
    adc bl_dy
    sta bl_y
    lda bl_pb
    beq @pa
    lda #PAL_FUEGO
    sta bl_fl
    lda #T_BAL_B
    bne @pp
@pa:lda #PAL_ROCA
    sta bl_fl
    lda #T_BAL
@pp:sta bl_pt
    txa                     ; sus 4 sprites: 32 + 4 X
    asl
    asl
    clc
    adc #32
    sta bl_sl
    lda #0
    sta bl_dx
@k: jsr pon_pieza
    inc bl_pt
    inc bl_sl
    lda bl_dx
    clc
    adc #8
    sta bl_dx
    cmp #32
    bcc @k
    rts
.endproc

; bl_sx (16 bits) = la x en pantalla de la balsa X, más bl_ex.
.proc bal_x
    lda bcol,x
    lsr
    lsr
    lsr
    lsr
    sta bl_sx+1
    lda bcol,x
    asl
    asl
    asl
    asl
    clc
    adc bl_ex
    sta bl_sx
    bcc @c
    inc bl_sx+1
@c: lda bl_sx
    sec
    sbc cam_x
    sta bl_sx
    lda bl_sx+1
    sbc cam_x+1
    sta bl_sx+1
    rts
.endproc

; Bajo la lava: tres burbujas que suben y se deshacen en vapor (y el cuarto sprite, apagado).
.proc burbujas
    txa
    asl
    asl
    clc
    adc #32
    sta bl_sl
    lda #0
    sta bl_ex
    sta bl_dx
    jsr bal_x
    lda #PAL_FUEGO
    sta bl_fl
    lda bs_t,x
    lsr                     ; (una burbuja cambia de cuadro cada 4 frames)
    lsr
    sta bl_f0
    lda #0
    sta bl_j
@b: ldx bl_j                ; f = (t / 2 + 5 j) mod 12
    lda bl_f0
    clc
    adc bub5,x
    sta bl_f
@m: cmp #12
    bcc @f
    sbc #12
    sta bl_f
    bcs @m
@f: lda dxb,x
    sta bl_dx
    lda bl_f
    cmp #7
    bcs @vapor
    ldx #0                  ; anillo: 53 + f / 3
    sec
@a3:sbc #3
    bcc @h
    inx
    bne @a3
@h: txa
    clc
    adc #T_BURB
    sta bl_pt
    lda bl_f
    lsr
    sta bl_y
    lda #Y_BALSA
    sec
    sbc bl_y
    sta bl_y
    bne @pon
@vapor:
    lda #T_BURB+3
    sta bl_pt
    lda #Y_SUP-6
    sec
    sbc bl_f
    sta bl_y
@pon:
    jsr pon_pieza
    inc bl_sl
    inc bl_j
    lda bl_j
    cmp #3
    bcc @b
    jmp apaga_pieza
.endproc

; X = la columna de Yara (x / 16).
.proc col_yara
    lda y_wx+1
    asl
    asl
    asl
    asl
    sta lv_c
    lda y_wx
    lsr
    lsr
    lsr
    lsr
    ora lv_c
    tax
    rts
.endproc

; La lava sube a su paso (1 px cada 4 frames) hacia la altura que toca a la
; columna de Yara y baja más deprisa (1 px cada 2). Si Yara la toca, pierde una vida.
.proc lava_marcha
    inc lv_t
    jsr col_yara
    lda lava_tab,x
    cmp lava_l
    beq @k
    bcs @baja
    lda lv_t
    and #7                  ; sube 1 px cada 8 frames: la lava es espesa
    bne @k
    dec lava_l
    bne @k
@baja:
    lda lv_t
    and #1                  ; y baja 1 px cada 2 (a 1 cada 4 aún cubría la copa de la 99 al caer sobre ella)
    bne @k
    inc lava_l
@k: lda y_est
    cmp #E_MUERE
    beq @r
    lda lava_l
    sec
    sbc #L_PIES
    sta lv_c
    lda y_wy
    cmp lv_c
    bcc @r
    lda #FX_MUERE
    jsr snd_play
    jsr pierde_vida         ; como en un pozo: Yara reaparece...
    jsr col_yara
    lda lava_tab,x          ; ...y la lava vuelve a la altura de su columna
    sta lava_l
@r: rts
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
    jsr sprites
    jsr ene_olvida
@m: lda bl_t                ; el gesto del escudo
    beq @b
    dec bl_t
@b: jsr lava_marcha
    lda #0                  ; ¿hay balsas a la vista? (columnas 33-50: x 528-847)
    sta lejos
    lda cam_x+1
    bne @h
    lda cam_x
    cmp #$D0
    bcs @rio
    bcc @lj
@h: cmp #3
    bcc @rio
    bne @lj
    lda cam_x
    cmp #$50
    bcc @rio
@lj:inc lejos
@rio:
    lda lejos
    bne @lejos
    lda #32                 ; con balsas: los enemigos en 11-31 (32-47, las balsas)
    sta s_fin
    jsr balsas
    jmp @c
@lejos:
    lda #48                 ; sin ellas, los enemigos pueden usar hasta el 47 (y lo
    sta s_fin               ; que no se use, apagado: del 40 al 47 no lo hace actors.s)
    ldx sl
    cpx #40
    bcs @a
    ldx #40
@a: cpx #48
    bcs @c
    ldy x5,x
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    inx
    bne @a
@c: jsr calderos
    inc er_t                ; la erupción, cada 512 frames (8,5 s)
    bne @q2
    inc er_h
    lda er_h
    cmp #2
    bcc @q2
    lda #0
    sta er_h
    jsr erupcion
@q2:    lda o_sellos            ; las 3 cuentas del nivel: una vida (una vez)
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

; Los calderos (fase 4): cuelgan de dos cadenas en las filas 4 y 5 (el mapa) sobre
; la columna del chorro y la anterior. Ciclo de 150 frames: 0-69 fríos; 70-99 aviso
; (al rojo, y una gota en el pico); 100-149 vierten (el chorro cambia de cuadro cada
; 4 frames) hasta el suelo; quema si Yara lo cruza. Los cambios van al mapa con
; `cambia` (sólo cuando cambia el estado). cd_s: 0 frío, 1 aviso, 2 y 3 chorro.
.proc calderos
    ldx #N_CALD4-1
@l: stx cd_i
    inc cd_t,x
    lda cd_t,x
    cmp #150
    bcc @t
    lda #0
    sta cd_t,x
@t: cmp #100
    bcs @v
    cmp #70
    lda #0
    bcc @st
    lda #1
    bne @st
@v: lsr                     ; el chorro cambia de cuadro cada 16 frames (la lava no es agua)
    lsr
    lsr
    lsr
    and #1
    clc
    adc #2
@st:sta cd_s
    cmp cd_e,x
    beq @d
    sta cd_e,x
    jsr dibuja_cald
@d: lda cd_s
    cmp #2
    bcc @n
    jsr quema
@n: ldx cd_i
    dex
    bpl @l
    rts
.endproc

.proc dibuja_cald
    ldx cd_i
    lda cald_col,x
    sta cd_c
    lda cald_pie,x
    sta cd_p
    lda #MT_CO_CAL_I        ; (el cuerpo al rojo, +2: CAL_IV y CAL_DV; el derecho, +1)
    ldy cd_s
    beq @fr
    lda #MT_CO_CAL_IV
@fr:sta cd_a
    lda cd_c
    sec
    sbc #1
    sta o_col
    lda #5
    sta o_fil
    lda cd_a
    jsr cambia
    lda cd_c
    sta o_col
    lda #5
    sta o_fil
    lda cd_a
    clc
    adc #1
    jsr cambia
    lda #6
    sta cd_r
@r: lda cd_c
    sta o_col
    lda cd_r
    sta o_fil
    lda cd_s
    beq @aire
    cmp #1
    beq @gota
    lda cd_r                ; la última fila (sobre el suelo): la salpicadura
    clc
    adc #1
    cmp cd_p
    bne @cho
    lda #MT_CO_SALPICA
    bne @pon
@cho:
    lda #MT_CO_CHORRO_A
    ldy cd_s
    cpy #3
    bne @pon
    lda #MT_CO_CHORRO_B
    bne @pon
@gota:
    lda cd_r
    cmp #6
    bne @aire
    lda #MT_CO_GOTA
    bne @pon
@aire:
    lda #0
@pon:
    jsr cambia
    inc cd_r
    lda cd_r
    cmp cd_p
    bcc @r
    rts
.endproc

; Yara dentro del chorro (|x - 16 * columna| < 8, con el chorro a la vista): una herida.
.proc quema
    lda y_wy
    cmp #64
    bcc @r
    ldx cd_i
    lda y_wx
    sec
    sbc cald_xl,x
    sta cd_l
    lda y_wx+1
    sbc cald_xh,x
    beq @p
    cmp #$FF
    bne @r
    lda cd_l
    cmp #$F9
    bcs @h
    rts
@p: lda cd_l
    cmp #8
    bcs @r
@h: lda #0
    jmp jug_dano
@r: rts
.endproc

; ---------------------------------------------------------------------------
; El Arquero de las murallas (actor X): el comportamiento es el del arquero de
; siempre (actors.s); aquí, su dibujo, sprite a sprite y cada uno con su paleta.
.proc arquero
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
    lda lv_t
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
    cmp s_fin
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

; ------------------------------------------------------------ enemigos
; El Soldado y el Perro, como siempre (actors.s los mueve y dibuja_w1 los dibuja); el
; Arquero, con el dibujo del 3-1. El Lancero (3-2) y el Escudero (3-3) son soldados
; con una marca en la fila de la lista (bit 6: Lancero; bit 7: Escudero): actors.s
; los mueve; aquí se dibujan (W3L4E.DAT: cada uno carga en un búfer libre el cuadro
; que toca) y tienen su alcance, su ataque y, el Escudero, su escudo.

; A = 0 soldado de siempre, 1 Lancero, 2 Escudero (el actor X). Destruye Y y en_t.
.proc clase
    lda a_ori,x
    sta en_t
    asl
    clc
    adc en_t                ; * 3
    tay
    lda ACT_LISTA+3,y       ; la fila, con las marcas
    asl
    bcs @e
    bmi @l
    lda #0
    rts
@l: lda #1
    rts
@e: lda #2
    rts
.endproc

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
    lda a_tipo,x
    cmp #T_ARQUERO
    bne @s
    jsr clase               ; (un Arquero con el bit 7 de la fila: un murciélago)
    cmp #2
    bne @aq
    lda #3
    bne @gr
@aq:jmp arquero
@s: cmp #T_SOLDADO
    bne @cl
    jsr clase
    bne @gr
@cl:jmp dibuja_w1           ; soldados de siempre y perros
@gr:sta en_esc
    stx en_x_
    lda y_mpack
    bne @no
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
    lda en_esc
    cmp #3
    bne @sd
    jsr murcielago
    jmp @cu
@sd:jsr ataque
@cu:ldx en_x_
    jsr cual
    jsr carga_cuadro
    jsr pinta
    ldx en_x_
    rts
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

; El Lancero llega a 44 px (se esquiva rodando); si Yara salta, estocada alta. El
; Escudero, a ALC_ESC y sólo a su altura.
.proc ataque
    lda #44
    ldy en_esc
    cpy #2
    bne @a
    lda #ALC_ESC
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
    lda en_esc
    cmp #2
    beq @v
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
    lda a_t,x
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

; W3_ESCUDO, desde hiere (actors.s) con X = el soldado y py = la altura de la
; punta. C = 1: rebota. De frente y a la altura del pecho, sólo en el Escudero.
.proc escudo
    jsr clase
    cmp #2
    bne @pasa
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

; en_cf = el cuadro que toca (Lancero 0-10; Escudero desde F_ESC).
.proc cual
    lda en_esc
    cmp #3
    bne @nb
    jmp cual_mur
@nb:lda a_est,x
    cmp #A_HERIDO
    bne @n
    lda #10
    ldy en_esc
    cpy #2
    bne @f
    lda #9 + F_ESC
    bne @f
@n: ldy en_esc
    cpy #2
    bne @l
    cpx bl_x                ; el Escudero que acaba de rechazar un golpe
    bne @a
    lda bl_t
    beq @a
    lda #6 + F_ESC
    bne @f
@a: lda a_est,x
    cmp #A_ATACA
    bne @anda
    lda a_t,x               ; carga y estocada
    cmp #15
    lda #7 + F_ESC
    bcs @f
    lda #8 + F_ESC
    bne @f
@l: lda a_est,x             ; Lancero: guardia, carga y estocada (o la alta)
    cmp #A_ATACA
    bne @anda
    ldy en_s
    lda a_t,x
    ldx #6
    cmp #21
    bcs @g
    inx
    cmp #13
    bcs @g
    inx
    lda en_alta,y
    beq @g
    inx
@g: stx en_cf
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
    ldy en_esc
    cpy #2
    bne @f
    clc
    adc #F_ESC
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

; Los murciélagos: un Arquero de la lista con el bit 7 de la fila (letra m): actors.s lo
; cuida (una vida, el daño al tocar, el humo al morir); aquí se mueve y se dibuja.
; a_vx: 0 colgado, 1 en vuelo, 2 picando; a_vy: lo que dura la picada y luego la espera.
MU_VUELA  = 1
MU_PICA   = 2

; N = 1 si el actor X es un murciélago.
.proc murcielago
    inc a_anim,x
    lda a_est,x             ; (no dispara: actors.s lo trata como a un Arquero)
    cmp #A_HERIDO
    beq @h
    lda #100
    sta a_t,x
@h:    jsr mide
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


lava_tab:  LAVA4_TAB
bcol:      BALSA4_COL
en_col0:   .byte 0, 46, 92        ; la colocación de cada hueco (n y 15 x 3)
en_pat:    E_PATS               ; (nunca del 155 al 232: ahí está Yara)
n_ene:     .byte "W3L4E.DAT", 0
cald_col:  CALD4_COL
cald_pie:  CALD4_PIE
cald_xl:   CALD4_XL
cald_xh:   CALD4_XH
.assert MT_CO_CAL_D = MT_CO_CAL_I + 1 && MT_CO_CAL_IV = MT_CO_CAL_I + 2 && MT_CO_CAL_DV = MT_CO_CAL_I + 3, error, "los metatiles del caldero no van seguidos"
cd_t0:     .byte 0, 50, 100
mece:      .byte 0, 0, 1, 1, 1, 1, 0, 0
bub5:      .byte 0, 5, 10
dxb:       .byte 2, 11, 20
n_spr:     .byte "W3L4S.CHR", 0
cielo4_l:  CIELO4_LINEAS
cielo4_lo: CIELO4_LO
cielo4_hi: CIELO4_HI
n_sky:     .byte "W3D.SKY", 0
txt_colada: .byte " VOLCAN 3- ", 0     ; (el último, para la paleta del dígito)

f_i:     .res 1             ; (IRQ) el próximo cambio del cielo
f_m4:    .res 2             ; cam / 4
cu_dada: .res 1             ; la vida de las 3 cuentas, ya dada
lava_l:  .res 1             ; la línea del borde de arriba de la lava (88-239)
lava_d:  .res 1             ; la que ya está en la tabla
lv_t:    .res 1
lv_v:    .res 1
lv_c:    .res 1
lv_k:    .res 1
cd_t:    .res N_CALD4       ; cada caldero: su reloj (0-149) y el estado ya dibujado
cd_e:    .res N_CALD4
; (cd_i = ca_sx)
; (cd_s = ca_sx+1)
; (cd_c = ar_fl)
; (cd_p = ar_dx)
; (cd_r = su_n)
; (cd_a = cr_py)
; (cd_b = ar_o)
; (cd_h = ar_n)
; (cd_l = ar_izq)
ca_sx:   .res 2             ; (el dibujo de los enemigos; los calderos usan estos temporales entre frames: no)
cr_py:   .res 1
ar_o:    .res 1
ar_n:    .res 1
ar_izq:  .res 1
ar_fl:   .res 1
ar_dx:   .res 1
su_n:    .res 1
en_base: .res 3             ; W3L4E.DAT en la PSRAM
en_a:    .res N_ENE         ; por hueco: actor, cuadro cargado y su búfer
en_f:    .res N_ENE
en_b:    .res N_ENE
en_alta: .res N_ENE
en_libre: .res 1
en_subio: .res 1
en_x_:   .res 1
en_s:    .res 1
en_cf:   .res 1
en_esc:  .res 1             ; 1 Lancero, 2 Escudero
en_alc:  .res 1
en_t:    .res 2
en_n:    .res 1
en_p:    .res 1
en_i:    .res 1
en_izq:  .res 1
en_px:   .res 2
en_py:   .res 1
bl_x:    .res 1             ; el Escudero que rechazó el último golpe...
bl_t:    .res 1             ; ...y cuánto le dura el gesto
s_fin:   .res 1             ; el primer sprite que no es de los enemigos (32 con balsas a la vista)
lejos:   .res 1             ; 1: ninguna balsa a la vista
lay:     .res 3*46          ; colocación de cada hueco
; Los temporales de los calderos (fuera de los enemigos, que ya se dibujaron): los de
; los enemigos y del arquero
cd_a = cr_py
cd_b = ar_o
cd_h = ar_n
cd_l = ar_izq
cd_c = ar_fl
cd_p = ar_dx
cd_r = su_n
cd_i = ca_sx
cd_s = ca_sx+1
bl_j = en_py
bl_f0 = en_px+1
bl_f = en_px
bl_pt = en_i
bl_y = en_p
bl_dx = en_n
bl_sx = en_t
er_t:    .res 1             ; la erupción: reloj (cada 256 frames sube er_h), y el temblor que queda
er_h:    .res 1
tm:      .res 1
sh_l:    .res 1             ; el temblor de este frame (con signo, 16 bits)
sh_h:    .res 1
mp_antes: .res 1            ; y_mpack en el frame anterior
bs_t:    .res 4             ; cada balsa: 0 en reposo, o los frames desde que se pisó
bl_i:    .res 1
bl_m:    .res 1
bl_c:    .res 1
bl_ya:   .res 1
bl_h:    .res 1
bl_dy:   .res 1
bl_ex:   .res 1
bl_pb:   .res 1
bl_fl:   .res 1
bl_sl:   .res 1
