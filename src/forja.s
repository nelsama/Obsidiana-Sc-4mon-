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
.importzp o_col, o_fil, o_sellos, y_vidas, y_suelo, y_wx, y_wy, y_vy
.importzp sl, cam_x, cam_mt, v_lo, v_hi, c_fila, c_col, c_pal
.import vc_lo, vc_hi, vc_x, v_w3, franja, vid_celda, pon_celda, y_agacha

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
S_FIN     = 40              ; sprites: tras los enemigos, hasta aquí
N_TRAMPAS = 16              ; las de su lista
N_GANCHOS = 4
N_FONDO   = 14 * 64         ; celdas del fondo (filas 3-16)

.segment "OVL5J"
    jmp w3_entra            ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp w3_frame            ; y W3_FLECHA: aquí no hay arqueros (ni perros:
    jmp w3_juego            ; actors.s usa código del volcán para ellos)
    jmp w3_hud
    jmp nada
    jmp nada

.segment "OVL5"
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
    jsr sprites
    lda #0
    sta mp_antes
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
    lda y_mpack             ; al reaparecer (player.s ha vuelto a leer W3S.CHR,
    cmp mp_antes            ; que pisa el lingote): otra vez los suyos
    beq @m
    sta mp_antes
    cmp #0
    bne @m
    jsr sprites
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
@c: jmp forja
.endproc

; Las trampas del 3-2 (la lista del nivel). Martillos y chorros van por tiempo y
; los dibuja el código en el tilemap (filas 16-24, bajo la viga; tiles del banco
; 1, tools/forjas.py); el mapa tiene ahí aire. El gancho es de sprites.
.proc forja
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
    cmp #T_TRAMPA_MARTILLO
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
    ldy l_y
    iny
    iny
    iny
    dec l_n
    bne @e
@fin:
    rts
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
    lsr
    lsr
    and #1
    jmp @g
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
    lda fo_g
    asl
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
    cmp #3
    bcs @dib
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
@f: lda fo_r                ; qué fila de la tabla: cabeza, émbolo, guías, yunque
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
@h: cmp #77
    bcs @dib
    lda fo_g
    jsr jug_dano
@dib:
    lda fo_bx
    sec
    sbc cam_x
    sta ca_sx
    lda fo_bx+1
    sbc cam_x+1
    sta ca_sx+1
    beq @s                  ; (fuera de la pantalla, sin sprites)
    cmp #1
    bne @r
    lda ca_sx
    cmp #64
    bcs @r
@s: lda #0
    sta fo_n
@p: jsr toma
    bcc @r
    ldx fo_n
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
mart_t: MART_T              ; 6 filas de 7: cabeza (3), émbolo, guías y yunque
mart_p: MART_P
chor_t: CHOR_T              ; cae (2 cuadros), salpica (2 cuadros x 3) y la gota
ga_x:   .byte 0, 8, 16, 8, 8        ; el lingote (3) y su cadena (2)
ga_y:   .byte 92, 92, 92, 76, 84
ga_tile: .byte T_LINGOTE, T_LINGOTE+1, T_LINGOTE+2, T_LINGOTE+3, T_LINGOTE+3
ga_fl:  .byte $0A, $0A, $0A, $01, $01
n_sky:      .byte "W3B.SKY", 0
n_ling:     .byte "W3L2S.CHR", 0
txt_forjas: .byte " VOLCAN 3- ", 0  ; (el último, para la paleta del dígito)

; Las variables, en la ventana (en la RAM no quedan): w3_entra las pone a cero o
; las escribe antes de usarlas.
mp_antes: .res 1            ; y_mpack en el frame anterior
f_i:     .res 1             ; (IRQ) el próximo cambio del cielo
f_t:     .res 1             ; frames
f_m2:    .res 2             ; cam / 2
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
