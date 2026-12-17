; HUD: filas 1 y 2, en la banda superior fija (scroll 0,0).
; Fase 2: textos fijos + medición de tiempos (CPU y VBLANK, en hex, µs).
.include "hardware.s"
.include "gfx.inc"
.import vq_put, vid_celda, act_jefe
.importzp v_lo, v_hi
.importzp us_cpu_max, us_vbl_max, y_vida, y_vidas, o_jade, niv_num, o_sellos
.import mundo
.export hud_init, hud_frame, pon_celda
.exportzp c_fila, c_col, c_pal
.zeropage
c_fila: .res 1              ; parámetros de pon_celda
c_col:  .res 1
c_pal:  .res 1
c_t:    .res 1
h_p:    .res 2
h_vida: .res 1              ; lo que muestra el HUD ($FF = nada todavía)
h_vidas: .res 1
h_jade: .res 1
h_niv:  .res 1
h_sellos: .res 1
h_jefe: .res 1              ; vida del jefe que muestra la barra (0 = sin barra)
.code
T_BARRA   = 254             ; segmentos de la barra del jefe (lleno y vacío):
T_BARRA_V = 255             ; tiles del nivel del jefe (W1L5.CHR, campamento.py)
N_BARRA   = 8               ; segmentos (la vida del Cazador)
; Calcula v_lo/v_hi de la celda (c_fila, c_col) del tilemap.
.proc dir_celda
    lda c_fila
    lsr
    lsr
    sta v_hi
    lda c_fila
    and #3
    lsr
    ror
    ror                     ; (fila & 3) << 6
    ora c_col
    sta v_lo
    rts
.endproc

; Escribe ya (fuera del frame) el tile A con la paleta c_pal en (c_fila, c_col).
.proc pon_celda
    sta c_t
    jsr dir_celda
    lda c_t
    jsr vid_celda
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    lda c_pal
    jmp vid_celda
.endproc

.proc hud_init
    lda #$FF
    sta h_vida
    sta h_vidas
    sta h_jade
    sta h_niv
    sta h_sellos
    lda #0                  ; sin jefe, la barra no se dibuja
    sta h_jefe
    lda #<txt_hud
    ldx #>txt_hud
    jsr bloques
    lda #<txt_m1            ; el nombre del mundo: «SELVA 1-1», «TEMPLO 2-1»
    ldx #>txt_m1
    ldy mundo
    cpy #2
    bne bloques
    lda #<txt_m2
    ldx #>txt_m2
    ; (sigue)
.endproc

; Escribe ya los bloques de A/X: fila, col, paleta, texto, 0; $FF = fin.
.proc bloques
    sta h_p
    stx h_p+1
@bloque:
    ldy #0
    lda (h_p),y             ; fila, col, paleta, texto, 0. $FF = fin
    cmp #$FF
    beq @fin
    sta c_fila
    iny
    lda (h_p),y
    sta c_col
    iny
    lda (h_p),y
    cmp #PAL_COR            ; los corazones: en el mundo 3, la paleta 6 (roja en los tres niveles)
    bne @t
    lda mundo
    cmp #3
    lda #PAL_ROJA
    bcs @sp
    lda #PAL_TEXTO          ; (en los otros, como el texto)
@t: cmp #PAL_TEXTO          ; en el mundo 1, el HUD usa la copia de la paleta 2 (PAL_HUD):
    bne @sp                 ; las llamas de la aldea hacen parpadear la 2
    lda mundo
    cmp #2
    lda #PAL_TEXTO
    bcs @sp
    lda #PAL_HUD
@sp:sta c_pal
@car:
    iny
    lda (h_p),y
    beq @sig
    tya                     ; pon_celda destruye Y

    pha
    lda (h_p),y
    jsr pon_celda
    pla
    tay
    inc c_col
    bne @car
@sig:
    iny                     ; saltar el 0
    tya
    clc
    adc h_p
    sta h_p
    bcc @bloque
    inc h_p+1
    bne @bloque
@fin:
    rts
.endproc

; Corazones y vidas (sólo si cambian) y los 7 dígitos de las medidas.
.proc hud_frame
    lda y_vida
    cmp h_vida
    beq @vidas
    sta h_vida
    lda #0
    sta v_hi
    ldx #0
@c: txa
    clc
    adc #64*F_HUD1+1        ; corazones: fila 1, columnas 1-4
    sta v_lo
    lda #T_CORAZON
    cpx h_vida
    bcc @lleno
    lda #T_CORAZON_V
@lleno:
    stx h_p                 ; (vq_put destruye Y; X se conserva)
    jsr vq_put
    ldx h_p
    inx
    cpx #4
    bne @c
@vidas:
    lda y_vidas
    cmp h_vidas
    beq @medidas
    sta h_vidas
    lda #0
    sta v_hi
    lda #64*F_HUD1+20       ; "VIDAS n": el dígito en la columna 20
    sta v_lo
    ldx #'0'                ; decenas (con más de 9 vidas, como al probar)
    lda h_vidas
@dec:
    cmp #10
    bcc @un
    sbc #10                 ; (C = 1)
    inx
    bne @dec
@un:
    ora #'0'
    pha
    cpx #'0'
    beq @solo
    txa                     ; dos cifras: decenas en la columna 20, unidades en la 21
    jsr vq_put
    inc v_lo
    pla
    jsr vq_put
    jmp @medidas
@solo:
    pla                     ; una cifra: en la columna 20 y la 21 en blanco
    jsr vq_put
    inc v_lo
    lda #' '
    jsr vq_put
@medidas:
    lda niv_num             ; «SELVA 1-n»: el dígito en la columna 9 (10 en
    cmp h_niv               ; «TEMPLO 2-n»: 8 + mundo)
    beq @jade
    sta h_niv
    lda #0
    sta v_hi
    lda #64*F_HUD2+8
    clc
    adc mundo
    sta v_lo
    lda h_niv
    ora #'0'
    jsr vq_put
@jade:
    lda o_sellos            ; sellos: columnas 17-19 (hueco o su icono)
    cmp h_sellos
    beq @jade2
    sta h_sellos
    lda #0
    sta v_hi
    ldx #0
@s: txa
    clc
    adc #64*F_HUD2+17
    sta v_lo
    lda h_sellos
    and bit_sello,x
    beq @hueco
    txa
    adc #1                  ; (C = 0) T_SELLO_HUD + 1 + k
@hueco:
    clc
    adc #T_SELLO_HUD
    stx h_p
    jsr vq_put
    ldx h_p
    inx
    cpx #3
    bne @s
@jade2:
    jsr act_jefe            ; barra del jefe: columnas 22-29 (sólo si lo hay)
    cmp h_jefe
    beq @jade3
    sta h_jefe
    lda #0
    sta v_hi
    ldx #0
@b: txa
    clc
    adc #64*F_HUD2+22
    sta v_lo
    lda #T_BARRA
    cpx h_jefe
    bcc @lleno2
    lda #T_BARRA_V
@lleno2:
    stx h_p
    jsr vq_put
    ldx h_p
    inx
    cpx #N_BARRA
    bne @b
@jade3:
    lda o_jade              ; jade: 2 dígitos BCD en las columnas 8-9
    cmp h_jade
    beq @cpu
    sta h_jade
    lda #0
    sta v_hi
    lda #64*F_HUD1+8
    sta v_lo
    lda h_jade
    jsr hex2
@cpu:
.ifdef DEPURA
    lda #0
    sta v_hi                ; filas 1 y 2: v_hi = 0
    lda #64*F_HUD2+35       ; CPU: 4 dígitos
    sta v_lo
    lda us_cpu_max+1
    jsr hex2
    lda us_cpu_max
    jsr hex2
    lda #64*F_HUD1+36       ; VBL: 3 dígitos
    sta v_lo
    lda us_vbl_max+1
    jsr hex1
    lda us_vbl_max
    jmp hex2
.else
    rts
.endif
.endproc

.proc hex2
    pha
    lsr
    lsr
    lsr
    lsr
    jsr hex1
    pla
.endproc
.proc hex1                  ; cae desde hex2
    and #$0F
.ifdef DEPURA
    tax
    lda t_hex,x
.else
    ora #'0'                ; sólo el jade (BCD): 0-9
.endif
    jsr vq_put
    inc v_lo
    rts
.endproc

.rodata
bit_sello: .byte 1, 2, 4
.ifdef DEPURA
t_hex: .byte "0123456789ABCDEF"
.endif
txt_hud:
    .byte F_HUD1, 1,  PAL_COR, T_CORAZON, T_CORAZON, T_CORAZON, T_CORAZON_V, 0
    .byte F_HUD1, 7,  PAL_VERDE, T_JADE, 0
    .byte F_HUD1, 8,  PAL_TEXTO, "00", 0
    .byte F_HUD1, 14, PAL_TEXTO, "VIDAS 3", 0
.ifdef DEPURA
    .byte F_HUD1, 32, PAL_TEXTO, "VBL 000", 0
.endif
    .byte F_HUD2, 14, PAL_TEXTO, T_LANZA, 0
    .byte F_HUD2, 17, PAL_TEXTO, T_SELLO_HUD, 0    ; huecos de los sellos, con
    .byte F_HUD2, 18, PAL_SUELO, T_SELLO_HUD, 0    ; la paleta de cada uno
    .byte F_HUD2, 19, PAL_VERDE, T_SELLO_HUD, 0
    .byte F_HUD2, 22, PAL_TEXTO, "        ", 0    ; (la barra del jefe: su paleta)
.ifdef DEPURA
    .byte F_HUD2, 31, PAL_TEXTO, "CPU 0000", 0
.endif
    .byte $FF
txt_m1:
    .byte F_HUD2, 1,  PAL_TEXTO, "SELVA 1-1", 0, $FF
txt_m2:
    .byte F_HUD2, 1,  PAL_TEXTO, "TEMPLO 2-1", 0, $FF
