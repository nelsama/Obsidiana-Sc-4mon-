; El final de la Serpiente de piedra (aprobado el 2026-12-19). Módulo OVL11
; (W2F.OVL en el almacén), en el banco BANCO_FIN de la ventana: trampas.s lo
; llama por sus puentes mientras la Serpiente está en S_MUERE.
;
; La cabeza se yergue sacudiéndose, el cuerpo revienta de la cola al cuello, la
; cabeza cae a la poza con su columna de agua y del agua salen la copa y la
; corona, el collar y una gema: la copa da una vida y lo demás, jade. Al recogerlo todo (o
; a los 4 s en el suelo) se acaba el nivel. La arena es de una pantalla: todo en
; coordenadas de pantalla (cam_x = 0).
.include "hardware.s"
.include "serpfin.inc"
.import snd_play, snd_pista, sal_inicia, vid_fade, vid_tiembla, vq_put, pq_put, x5
.import a_tipo, a_xl, a_y, a_t, s_muerta, s_dx, s_dy, s_fl, s_n, s_base
.import sl_fin
.importzp i, sl, y_wx, y_wy, y_oculta, y_vidas, o_jade, v_lo, v_hi

MAX_ACT   = 8
T_CHISPA  = 7
SUELO     = 184             ; la cara del suelo (y el agua) en pantalla
SPR_INI   = 11              ; sus sprites: del 11 al 47
N_OBJ     = 12              ; 0-7 cascotes, 8 copa, 9 corona, 10 collar, 11 gema
O_TESORO  = 8
N_SEG     = 7
T_CUERPO  = 40              ; revienta el primer anillo; luego, uno cada 12
T_CAE     = 132             ; la cabeza cae
E_SALE    = 6               ; (desde que toca el agua) sale el tesoro
E_COGE    = 56              ; ya se puede coger
E_FIN     = 250             ; y si no, se recoge solo

.segment "OVL11"
    jmp piensa              ; SF_PIENSA
    jmp dibuja              ; SF_DIBUJA

; X = el actor de la Serpiente.
.proc piensa
    lda a_t,x               ; la primera vez (90: recién vencida)
    cmp #90
    bne @va
    dec a_t,x
    jsr inicia
    ldx i
    rts
@va:
    lda sf_t
    cmp #255
    beq @f
    inc sf_t
@f: ldx #N_OBJ-1
@p: jsr fisica
    dex
    bpl @p
    lda y_wx+1              ; que no caiga al agua ahora
    bne @tope
    lda y_wx
    cmp #142
    bcc @libre
@tope:
    lda #142
    sta y_wx
    lda #0
    sta y_wx+1
@libre:
    lda sf_e
    bne @agua
    lda sf_t
    cmp #T_CAE
    bcs @cae
    jsr sube
    lda sf_t
    cmp #T_CUERPO
    bcc @fin
    sec
    sbc #T_CUERPO
    ldy sf_seg              ; ¿le toca al anillo sf_seg? (uno cada 12 frames)
    cpy #N_SEG
    bcs @fin
    cmp seg_t,y
    bcc @fin
    jsr revienta
@fin:
    ldx i
    rts
@cae:
    lda sf_vy               ; acelera y va hacia la poza
    clc
    adc #1
    sta sf_vy
    lsr
    clc
    adc sf_hy
    sta sf_hy
    lda sf_hx
    cmp #186
    bcs @y
    adc #3
    sta sf_hx
@y: lda sf_hy
    cmp #160
    bcc @fin
    lda #1                  ; al agua
    sta sf_e
    lda #FX_IMPACTO
    jsr snd_play
    lda #26
    jsr vid_tiembla
    ldx i
    rts
@agua:
    lda sf_e
    cmp #255
    beq @g
    inc sf_e
@g: lda sf_e
    cmp #E_SALE
    bne @h
    jsr tesoro
@h: lda sf_e
    cmp #E_COGE
    bcc @fin
    lda sf_ya
    bne @fin
    jsr coge
    lda sf_e
    cmp #E_FIN
    bcc @q
    ldx #N_OBJ-1            ; lo que quede, se lo lleva
@r: lda o_on,x
    beq @s
    jsr premio
@s: dex
    cpx #O_TESORO
    bcs @r
@q: lda o_on+8              ; ¿ya lo tiene todo?
    ora o_on+9
    ora o_on+10
    ora o_on+11
    bne @fin
    inc sf_ya
    jsr sal_inicia          ; la fanfarria y la frase del 2-5
    lda #0
    sta y_oculta
    ldx i
    rts
.endproc

seg_t:  .byte 0, 12, 24, 36, 48, 60, 72

.proc inicia
    lda #1
    sta s_muerta
    lda a_xl,x
    sta sf_hx
    lda a_y,x
    sta sf_hy
    lda #0
    sta sf_t
    sta sf_e
    sta sf_vy
    sta sf_seg
    sta sf_cas
    sta sf_txt
    sta sf_ya
    ldy #N_OBJ-1
@o: sta o_on,y
    dey
    bpl @o
    ldy #MAX_ACT-1          ; fuera las chispas
@c: lda a_tipo,y
    cmp #T_CHISPA
    bne @n
    lda #0
    sta a_tipo,y
@n: dey
    bpl @c
    lda #$FF
    jsr snd_pista
    lda #$1F                ; destello blanco
    ldx #1
    ldy #1
    jsr vid_fade
    lda #FX_IMPACTO
    jmp snd_play
.endproc

; La cabeza se yergue hacia (104, 48), sacudiéndose.
.proc sube
    lda sf_t
    and #2
    asl                     ; 0 o 4
    sec
    sbc #2
    clc
    adc #104
    sta sf_k
    lda sf_hx
    cmp sf_k
    beq @y
    bcc @mas
    sbc #2
    bne @x
@mas:
    adc #1                  ; (C = 0: +2 con el siguiente)
    adc #0
@x: sta sf_hx
@y: lda sf_hy
    cmp #49
    bcc @r
    sbc #3
    sta sf_hy
@r: rts
.endproc

; El punto del anillo Y (0 = la cola, en la poza) -> sf_px, sf_py (su centro).
; Del pie (184, SUELO) al cuello (cabeza + 22, + 32), a octavos, con comba.
.proc anillo
    iny
    sty sf_k
    lda sf_hx
    clc
    adc #22
    sec
    sbc #184
    jsr octavos
    clc
    adc #184
    sta sf_px
    ldy sf_k
    lda sf_hy
    clc
    adc #32
    sec
    sbc #SUELO
    jsr octavos
    clc
    adc #SUELO
    ldy sf_k
    sec
    sbc comba-1,y
    sta sf_py
    dey
    rts
.endproc
comba:  .byte 10, 18, 22, 22, 18, 12, 6

; A (con signo) * sf_k / 8.
.proc octavos
    sta sf_d
    ldx #0
    lda sf_d
    bpl @s
    dex
@s: stx sf_dh
    lda #0
    sta sf_a
    sta sf_ah
    ldx sf_k
@m: clc
    lda sf_a
    adc sf_d
    sta sf_a
    lda sf_ah
    adc sf_dh
    sta sf_ah
    dex
    bne @m
    ldx #3
@d: lda sf_ah
    cmp #$80
    ror sf_ah
    ror sf_a
    dex
    bne @d
    lda sf_a
    rts
.endproc

; Revienta el anillo sf_seg: dos cascotes saltan de él.
.proc revienta
    ldy sf_seg
    jsr anillo
    jsr @uno
    jsr @uno
    inc sf_seg
    lda #FX_GOLPE
    jsr snd_play
    lda #8
    jmp vid_tiembla
@uno:
    lda sf_cas              ; el siguiente de los 8
    and #7
    tax
    lda sf_cas
    inc sf_cas
    and #3
    tay
    lda cas_vxl,y
    sta o_vxl,x
    lda cas_vxh,y
    sta o_vxh,x
    lda cas_vyl,y
    sta o_vyl,x
    lda cas_vyh,y
    sta o_vyh,x
    lda sf_px
    sec
    sbc #4
    sta o_xl,x
    lda sf_py
    sec
    sbc #4
    sta o_y,x
    lda #0
    sta o_xf,x
    sta o_yf,x
    lda #SUELO-6
    sta o_suelo,x
    lda #1
    sta o_on,x
    rts
.endproc
cas_vxl: .byte <-$0180, <$0140, <-$0090, <$0200
cas_vxh: .byte >-$0180, >$0140, >-$0090, >$0200
cas_vyl: .byte <-$0400, <-$0300, <-$0500, <-$0200
cas_vyh: .byte >-$0400, >-$0300, >-$0500, >-$0200

; Del agua sale el tesoro (y la s2, ya sin cascotes ni cabeza, se hace jade).
.proc tesoro
    ldx #N_OBJ-1
@l: lda #192
    sta o_xl,x
    lda #SUELO-16
    sta o_y,x
    lda #0
    sta o_xf,x
    sta o_yf,x
    lda #SUELO-16
    sta o_suelo,x
    lda tes_vxl-O_TESORO,x
    sta o_vxl,x
    lda tes_vxh-O_TESORO,x
    sta o_vxh,x
    lda tes_vyl-O_TESORO,x
    sta o_vyl,x
    lda tes_vyh-O_TESORO,x
    sta o_vyh,x
    lda #1
    sta o_on,x
    dex
    cpx #O_TESORO
    bcs @l
    lda #0                  ; los cascotes, fuera
    ldx #O_TESORO-1
@c: sta o_on,x
    dex
    bpl @c
    ldy #25                 ; jade: sombra, verde y brillo
    ldx #<$174
    lda #>$174
    jsr pq_put
    ldy #26
    ldx #<$3C6
    lda #>$3C6
    jsr pq_put
    ldy #27
    ldx #<$DFE
    lda #>$DFE
    jsr pq_put
    lda #FX_GOLPE
    jmp snd_play
.endproc
;              copa    corona  collar  gema
tes_vxl: .byte <-$0200, <-$0160, <-$02A0, <-$0180
tes_vxh: .byte >-$0200, >-$0160, >-$02A0, >-$0180
tes_vyl: .byte <-$0600, <-$0500, <-$0680, <-$0440
tes_vyh: .byte >-$0600, >-$0500, >-$0680, >-$0440

; Gravedad, rebote y los lados.
.proc fisica
    lda o_on,x
    cmp #1
    beq @m
    rts
@m: lda o_vyl,x
    clc
    adc #$40
    sta o_vyl,x
    bcc @y
    inc o_vyh,x
@y: lda o_yf,x
    clc
    adc o_vyl,x
    sta o_yf,x
    lda o_y,x
    adc o_vyh,x
    sta o_y,x
    lda o_xf,x
    clc
    adc o_vxl,x
    sta o_xf,x
    lda o_xl,x
    adc o_vxh,x
    sta o_xl,x
    cmp #16
    bcs @l
    lda #16
    sta o_xl,x
    lda #0
    sta o_vxl,x
    sta o_vxh,x
@l: lda o_vyh,x
    bmi @r
    lda o_y,x
    cmp o_suelo,x
    bcc @r
    lda o_suelo,x
    sta o_y,x
    cpx #O_TESORO           ; el cascote se deshace al llegar al suelo
    bcs @t
    lda #0
    sta o_on,x
    rts
@t: lda o_vyh,x
    cmp #2
    bcs @bota
    lda #2
    sta o_on,x
@r: rts
@bota:                      ; vy = -vy / 2, vx = vx / 2
    lsr o_vyh,x
    ror o_vyl,x
    lda #0
    sec
    sbc o_vyl,x
    sta o_vyl,x
    lda #0
    sbc o_vyh,x
    sta o_vyh,x
    lda o_vxh,x
    cmp #$80
    ror o_vxh,x
    ror o_vxl,x
    rts
.endproc

; Yara coge lo que toca.
.proc coge
    ldx #N_OBJ-1
@l: lda o_on,x
    beq @n
    lda y_wx                ; -12 <= (y_wx + 8) - (x + 8) <= 12
    clc
    adc #12
    sec
    sbc o_xl,x
    cmp #25
    bcs @n
    lda y_wy
    clc
    adc #56
    sec
    sbc o_y,x
    cmp #44
    bcs @n
    jsr premio
@n: dex
    cpx #O_TESORO
    bcs @l
    rts
.endproc

; El premio del objeto X: la copa, una vida; corona y collar, 5 jades; la gema, 1.
; Conserva X.
.proc premio
    lda #0
    sta o_on,x
    stx sf_x
    cpx #9
    bcs @jade
    jsr vida
    lda #1                  ; a escribir el letrero
    sta sf_txt
    lda #FX_VIDA
    jsr snd_play
    ldx sf_x
    rts
@jade:
    ldy #1
    cpx #11
    beq @j
    ldy #5
@j: sty sf_k
@u: sed
    lda o_jade
    clc
    adc #1
    sta o_jade
    cld
    bcc @s
    jsr vida
@s: dec sf_k
    bne @u
    lda #FX_JADE
    jsr snd_play
    ldx sf_x
    rts
.endproc

.proc vida
    lda y_vidas
    cmp #9
    bcs @r
    inc y_vidas
@r: rts
.endproc

; En la OAM sombra, dentro de act_dibuja.
.proc dibuja
    lda a_t,x
    cmp #90                 ; (aún sin empezar)
    bne @va
    rts
@va:
    lda #SPR_INI
    sta sf_s
    ldx #N_OBJ-1            ; lo suelto, delante
@o: lda o_on,x
    beq @n
    stx sf_x
    lda o_xl,x
    sta sf_dx
    lda o_y,x
    sta sf_dy
    txa
    cpx #O_TESORO
    bcs @tes
    and #1                  ; cascotes de dos tamaños
    beq @c2
    lda #<sf_cascote
    ldy #>sf_cascote
    bne @d
@c2:lda #<sf_cascote2
    ldy #>sf_cascote2
    bne @d
@tes:
    sec
    sbc #O_TESORO
    asl
    tay
    lda tes_lista,y
    pha
    lda tes_lista+1,y
    tay
    pla
@d: jsr dib
    ldx sf_x
@n: dex
    bpl @o
    jsr agua
    jsr cabeza
    jsr cuerpo
    ldx sf_s                ; apaga los que sobran
@off:
    cpx #NSPR
    bcs @t
    ldy x5,x
    lda #SPR_OFF
    sta OAM_Y,y
    inx
    bne @off
@t: lda sl_fin              ; (act_dibuja no tiene nada más que apagar)
    sta sl
    jsr texto
    ldx i
    rts
.endproc
tes_lista: .word sf_copa, sf_corona, sf_collar, sf_gema

; La columna de agua: cuatro chorros de sprites al doble.
.proc agua
    lda sf_e
    beq @r
    cmp #40
    bcs @r
    ldx #3
@c: stx sf_x
    lda sf_e                ; alto (en sprites) según el tiempo y el chorro
    lsr
    lsr                     ; 0-9
    tay
    lda alto,y
    sec
    sbc baja,x
    bcc @n
    beq @n
    sta sf_n
    lda ch_x,x
    sta sf_dx
    lda #SUELO-16
    sta sf_dy
@s: dec sf_n
    beq @top
    lda #<sf_chorro
    ldy #>sf_chorro
    jsr dib
    lda sf_dy
    sec
    sbc #16
    sta sf_dy
    bne @s
@top:
    lda #<sf_espuma
    ldy #>sf_espuma
    jsr dib
@n: ldx sf_x
    dex
    bpl @c
@r: rts
.endproc
alto:   .byte 3, 5, 6, 6, 5, 5, 4, 3, 2, 1
baja:   .byte 2, 0, 1, 2
ch_x:   .byte 162, 180, 200, 220

; La cabeza, con su último cuadro (el de trampas.s), mientras no está en el
; agua. Del frame 90 en adelante, la luz de dentro: se enciende de oro.
.proc cabeza
    lda sf_e
    bne @r
    ldx #0
@h: stx sf_x
    cpx s_n
    bcs @r
    ldy sf_s
    cpy #NSPR
    bcs @r
    lda s_dy,x
    clc
    adc sf_hy
    cmp #225
    bcc @y
    lda #SPR_OFF
@y: sta sf_k
    lda x5,y
    tay
    lda sf_hx
    clc
    adc s_dx,x
    sta OAM_X,y
    lda sf_k
    sta OAM_Y,y
    lda sf_t
    cmp #90
    bcc @n
    and #4
    beq @n
    lda s_fl,x
    and #FLIP_X
    ora #$0A                ; la paleta del oro
    bne @f
@n: lda s_fl,x
@f: sta OAM_F,y
    txa
    clc
    adc s_base
    sta OAM_T,y
    inc sf_s
    ldx sf_x
    inx
    bne @h
@r: rts
.endproc

; Los anillos que quedan (240, al doble; alternan cuero y carmesí).
.proc cuerpo
    lda sf_t
    cmp #T_CAE
    bcs @r
    lda sf_seg
@l: cmp #N_SEG
    bcs @r
    sta sf_n
    tay
    jsr anillo
    ldy sf_s
    cpy #NSPR
    bcs @r
    lda x5,y
    tay
    lda sf_px
    sec
    sbc #8
    sta OAM_X,y
    lda sf_py
    sec
    sbc #8
    sta OAM_Y,y
    lda #240
    sta OAM_T,y
    lda sf_n
    and #1
    beq @a
    lda #$18
    bne @f
@a: lda #$12
@f: sta OAM_F,y
    inc sf_s
    lda sf_n
    clc
    adc #1
    bne @l
@r: rts
.endproc

; La lista A/Y (dx, dy, flags, patrón ... $80) en (sf_dx, sf_dy).
.proc dib
    sta @l0+1
    sty @l0+2
    sta @l1+1
    sty @l1+2
    sta @l2+1
    sty @l2+2
    sta @l3+1
    sty @l3+2
    ldy #0
@s:
@l0: lda $FFFF,y
    cmp #$80
    beq @r
    ldx sf_s
    cpx #NSPR
    bcs @r
    inc sf_s
    sta sf_d
    lda x5,x
    tax
    lda sf_dx
    clc
    adc sf_d
    sta OAM_X,x
    iny
@l1: lda $FFFF,y
    clc
    adc sf_dy
    sta OAM_Y,x
    iny
@l2: lda $FFFF,y
    sta OAM_F,x
    iny
@l3: lda $FFFF,y
    sta OAM_T,x
    iny
    bne @s
@r: rts
.endproc

; «1 VIDA MAS», una letra por frame.
TXT_FILA = 11
TXT_COL  = 14
.proc texto
    ldx sf_txt
    beq @r
    cpx #12
    bcs @r
    inc sf_txt
    txa
    clc
    adc #TXT_COL - 1
    ora #(TXT_FILA & 3) << 6
    sta v_lo
    lda #TXT_FILA >> 2
    sta v_hi
    lda txt_una-1,x
    jsr vq_put
    lda #(TXT_FILA >> 2) | AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jmp vq_put
@r: rts
.endproc
txt_una: .byte "1 VIDA MAS "

SERPFIN_LISTAS

; (El estado va con el módulo: inicia lo pone a cero.)
sf_t:    .res 1             ; frames desde que cae vencida
sf_e:    .res 1             ; y desde que la cabeza toca el agua
sf_hx:   .res 1             ; la cabeza
sf_hy:   .res 1
sf_vy:   .res 1
sf_seg:  .res 1             ; anillos reventados
sf_cas:  .res 1
sf_txt:  .res 1
sf_ya:   .res 1
sf_s:    .res 1             ; siguiente sprite
sf_x:    .res 1
sf_n:    .res 1
sf_k:    .res 1
sf_d:    .res 1
sf_dh:   .res 1
sf_a:    .res 1
sf_ah:   .res 1
sf_px:   .res 1
sf_py:   .res 1
sf_dx:   .res 1
sf_dy:   .res 1
o_on:    .res N_OBJ         ; 0 no hay, 1 en movimiento, 2 quieto
o_xf:    .res N_OBJ
o_xl:    .res N_OBJ
o_yf:    .res N_OBJ
o_y:     .res N_OBJ
o_vxl:   .res N_OBJ
o_vxh:   .res N_OBJ
o_vyl:   .res N_OBJ
o_vyh:   .res N_OBJ
o_suelo: .res N_OBJ
