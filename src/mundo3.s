; Mundo 3, el volcán: módulo OVL4 (W3.OVL en el almacén), que carga.s copia a la
; ventana de la PSRAM al entrar en un nivel. El arte, en tools/volcan.py.
;
;   w3_entra  el fondo (W3.SKY, filas 3-16), el nivel desde la fila 17, la
;             tabla de scroll por línea, las brasas y la IRQ del cielo.
;   w3_hud    el nombre del mundo en el HUD (tras hud_init).
;   w3_frame  en cada volcado (vid_flush): las franjas del parallax, la onda
;             de la lava y las brasas.
; vid_init apaga la IRQ y los sprites 32-47: hasta entonces la ventana no se
; puede cambiar de banco.
.include "hardware.s"
.include "volcan.inc"
.import vc_lo, vc_hi, vc_x, v_w3, onda, franja, vid_celda, abre, pon_celda
.importzp cam_x, v_lo, v_hi, c_fila, c_col, c_pal
.export w3_entra, w3_hud, w3_frame

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_BRASAS  = 16              ; sprites 32-47
OAM_BRASA = OAM_SHADOW + 32 * 5
N_FONDO   = 14 * 64         ; celdas del fondo (filas 3-16)

.bss
w3_i:    .res 1             ; (IRQ) el próximo cambio del cielo
w3_t:    .res 1             ; frames
w3_nub:  .res 2             ; deriva de las nubes
w3_m2:   .res 2             ; cam / 2
w3_m4:   .res 2             ; cam / 4
br_y:    .res N_BRASAS

.segment "OVL4"
.proc w3_entra
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    lda #0                  ; los tiles del fondo...
    jsr area
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area
    lda #<(17 * 64)         ; el nivel, desde la fila 17 (col_t desde la 14:
    sta vc_lo               ; la fila 7 de metatiles, línea 136)
    lda #>(17 * 64)
    sta vc_hi
    lda #14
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
    sta w3_t
    sta w3_nub
    sta w3_nub+1
    sta w3_i
    ldx #N_BRASAS-1
@b: lda br_ini,x
    sta br_y,x
    dex
    bpl @b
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
    lda cielo_l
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

; N_FONDO bytes del puerto desde la fila 3 (A = 0: tiles; AREA_ATTR: atributos).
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
@t: lda txt_volcan,x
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
    ldx w3_i
    lda cielo_lo,x
    sta VID_PAL_LO
    lda cielo_hi,x
    sta VID_PAL_HI
    inx
    cpx #N_CIELO
    bcc @n
    ldx #0
@n: stx w3_i
    lda cielo_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; La tabla X: 24-47 las nubes (cam/8 y deriva), 48-103 el volcán (cam/4),
; 104-135 las murallas (cam/2), 136-223 el juego (cam) y 224-231 la lava, que
; tiembla (cam + onda). Va por delante del haz.
.proc w3_frame
    inc w3_t
    lda w3_t
    and #7
    bne @s
    inc w3_nub
    bne @s
    inc w3_nub+1
@s: lda cam_x+1
    lsr
    sta w3_m2+1
    lda cam_x
    ror
    sta w3_m2
    lda w3_m2+1
    lsr
    sta w3_m4+1
    lda w3_m2
    ror
    sta w3_m4
    lda #24
    sta LS_LINE
    lda w3_m4+1
    lsr
    tay
    lda w3_m4
    ror                     ; cam / 8 + deriva
    clc
    adc w3_nub
    tax
    tya
    adc w3_nub+1
    and #$07
    tay
    lda #24/8
    jsr franja
    ldx w3_m4
    ldy w3_m4+1
    lda #56/8
    jsr franja
    ldx w3_m2
    ldy w3_m2+1
    lda #32/8
    jsr franja
    ldx cam_x
    lda cam_x+1
    and #$07
    tay
    lda #88/8
    jsr franja
    lda w3_t                ; la onda de calor: líneas 224-231
    lsr
    lsr
    and #31
    tax
    ldy #8
@w: lda onda,x
    bmi @neg
    clc
    adc cam_x
    sta LS_LO
    lda cam_x+1
    adc #0
    jmp @hi
@neg:
    clc
    adc cam_x
    sta LS_LO
    lda cam_x+1
    adc #$FF
    bpl @hi
    lda #0                  ; (en el borde izquierdo no se pasa de 0)
    sta LS_LO
@hi:and #$07
    sta LS_HI
    inx
    txa
    and #31
    tax
    dey
    bne @w
    ; las brasas suben (una línea o dos por frame) y se mecen
    ldx #N_BRASAS-1
@e: ldy br_oam,x
    txa
    and #1
    eor #$FF                ; A = -1 o -2
    clc
    adc br_y,x
    cmp #24
    bcs @ok
    lda #229
@ok:sta br_y,x
    sta OAM_BRASA + 1,y
    lsr
    lsr
    lsr
    stx w3_m4               ; (libre hasta el próximo frame)
    clc
    adc w3_m4
    and #31
    tax
    lda onda,x
    ldx w3_m4
    clc
    adc br_x,x
    sta OAM_BRASA,y
    lda #T_BRASA
    sta OAM_BRASA + 2,y
    lda #$0A                ; paleta s6 (brasas)
    sta OAM_BRASA + 3,y
    lda #0
    sta OAM_BRASA + 4,y
    dex
    bpl @e
    rts
.endproc

cielo_l:  CIELO_LINEAS
cielo_lo: CIELO_LO
cielo_hi: CIELO_HI
br_x:   .byte 14, 250, 66, 180, 112, 34, 220, 146, 90, 200, 46, 236, 128, 164, 20, 102
br_ini: .byte 200, 60, 130, 220, 96, 170, 40, 150, 210, 76, 112, 188, 52, 228, 140, 120
br_oam: .repeat N_BRASAS, i
        .byte i * 5
        .endrepeat
n_sky:      .byte "W3.SKY", 0
txt_volcan: .byte " VOLCAN 3- ", 0  ; (el último, para la paleta del dígito)
