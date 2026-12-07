; Enemigos del mundo 2: el módulo se ejecuta en la ventana de la PSRAM ($E000,
; segmento OVL2). Va dentro del .BIN y carga_fondo (carga.s) lo copia allí al
; entrar a un nivel del templo; actors.s sólo lo llama en el mundo 2 (con los
; tipos T_W2 en adelante). Sus variables están en la BSS normal.
;
; Los cuadros (W2.ENE, tools/w2ene.py) están en la PSRAM. Cada cuadro tiene un
; registro (n, y por sprite dx, dy, FLAGS y dónde está su patrón); al cambiar de
; cuadro se lee el registro a la RAM y sus patrones se copian al búfer de
; sprites que no se está viendo (doble búfer, como el de Yara). Sólo cabe uno
; de la escolta en pantalla: un búfer.
.include "hardware.s"
.include "w2ene.inc"
.import vid_spat_i, prop, snd_play
.import mide, mira, mueve_x, px_act
.import a_tipo, a_est, a_xl, a_xh, a_xf, a_y, a_vx, a_t, a_ori, a_izq, a_dist, a_anim
.import x5, spr_x8, sl_fin
.import w2e_ps
.importzp i, dist, dyab, yizq, k0, k1, k2, sx, sy, sl, px, py, cam_x, y_wx, y_wy
.export w2_init, w2_piensa, w2_dibuja

MAX_ACT = 8
A_PATRULLA = 0
A_ATACA    = 2              ; (el arquero: acaba de soltar la cuerda)
A_HERIDO   = 3
A_APUNTA   = 5
; búferes de sprite de la escolta (libres en el mundo 2: no hay soldados ni
; perros): 18 patrones cada uno
BUF0 = 18
BUF1 = 87
REG_MAX = 1 + 17 * 5

.bss
e_cuadro: .res 1            ; cuadro que hay en el búfer en uso ($FF = ninguno)
e_base:   .res 1            ; primer patrón de ese búfer
e_k:      .res 1
e_reg:    .res REG_MAX      ; su registro

.code
; Nivel nuevo (o vuelta a empezar): nada cargado. En RAM normal: se llama
; antes de que el módulo esté copiado.
.proc w2_init
    lda #$FF
    sta e_cuadro
    lda #BUF1
    sta e_base
    rts
.endproc

.segment "OVL2"

; La casilla X (= i), de tipo >= T_W2.
.proc w2_piensa
    lda a_tipo,x
    cmp #T_ARQUERO2
    beq arquero
    jmp flecha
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
    beq escolta
    jmp dibuja_flecha
.endproc

; El de la escolta: su cuadro, cargado en el búfer si cambió.
.proc escolta
    lda a_est,x             ; herido: parpadea
    cmp #A_HERIDO
    bne @v
    lda a_t,x
    and #2
    beq @v
    rts
@v: jsr cuadro_arquero
    cmp e_cuadro
    beq @esta
    jsr carga_cuadro
@esta:
    ldx i
    lda a_izq,x
    sta k1                  ; 1 = mira a la izquierda
    lda e_reg
    sta k2                  ; sprites que quedan
    lda #0
    sta sy                  ; índice en e_reg (5 por sprite)
    sta e_k                 ; y número de sprite (su patrón del búfer)
@s: lda sl
    cmp sl_fin
    bcs @fin
    ldy sy
    lda e_reg+1,y           ; dx (con signo); mirando a la izquierda, 8 - dx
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
    beq @entra              ; 0..255
    cmp #1
    bne @salta              ; fuera por la izquierda o muy a la derecha
    lda k0
    cmp #<320
    bcs @salta
    lda #$04                ; bit 8 de X, en FLAGS
    bne @f
@entra:
    lda #0
@f: sta spr_x8
    ldx i
    lda a_y,x
    clc
    adc e_reg+2,y           ; dy
    bcs @salta              ; por debajo de la pantalla
    ldx sl
    pha
    lda x5,x
    tax                     ; X = su sitio en la OAM
    pla
    sta OAM_Y,x
    lda k0
    sta OAM_X,x
    lda e_base
    clc
    adc e_k
    sta OAM_T,x
    lda e_reg+3,y           ; FLAGS
    ldy k1
    beq @nf
    ora #FLIP_X
@nf:ora spr_x8
    sta OAM_F,x
    inc sl
@salta:
    inc e_k
    lda sy
    clc
    adc #5
    sta sy
    dec k2
    bne @s
@fin:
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

; A = cuadro: su registro a e_reg y sus patrones al búfer que no se ve.
.proc carga_cuadro
    sta e_cuadro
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
    lda PS_DATA             ; n sprites
    sta e_reg
    asl
    asl
    adc e_reg               ; n * 5
    tax
    ldy #0
@l: lda PS_DATA
    sta e_reg+1,y
    iny
    dex
    bne @l
    lda e_base              ; el otro búfer
    eor #BUF0 ^ BUF1
    sta e_base
    lda #0
    sta e_k
@p: lda e_k                 ; desplazamiento del patrón: e_reg + 4 + k * 5
    asl
    asl
    adc e_k
    tay
    lda e_reg+4,y
    clc
    adc w2e_ps
    sta PS_PTR0
    lda e_reg+5,y
    adc w2e_ps+1
    sta PS_PTR1
    lda w2e_ps+2
    adc #0
    sta PS_PTR2
    lda e_base
    clc
    adc e_k
    jsr vid_spat_i
    inc e_k
    lda e_k
    cmp e_reg
    bne @p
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
