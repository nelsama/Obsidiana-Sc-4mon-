; Prueba técnica del mundo 2 (2026-12-07): parallax por franjas y agua que
; ondula. No es parte del juego; se compila con `make parallax`.
;
; Todo con la tabla de scroll X por línea (LS_CTRL = 1), sin IRQ:
;     0- 23  HUD: X = 0 (se escribe una vez al empezar)
;    24- 87  lejos: X = cam/4
;    88-135  medio: X = cam/2
;   136-191  juego: X = cam
;   192-239  agua:  X = cam + onda[(L + t) & 31] (-2..+2 px): cada línea se
;            corre de lado, el brillo del agua tiembla
;
; Las entradas se escriben de arriba abajo justo tras el VBLANK: ~8 ciclos por
; línea en las franjas (desenrollado) y ~30 en el agua, frente a los 214 que
; tarda el haz en cada línea, así que siempre van por delante del haz.
; Se mide en µs con el timer: us_vbl/us_vbl_max (toda la tabla).
; Pulsar A o B vuelve al monitor.

.include "../src/hardware.s"

LS_CTRL   = $D819
LS_LINE   = $D81A
LS_LO     = $D81B
LS_HI     = $D81C

.zeropage
cam:     .res 2
fase:    .res 1
ptr:     .res 2
fila:    .res 1
col:     .res 1
t0:      .res 1
t1:      .res 1

.bss
us_vbl:     .res 2
us_vbl_max: .res 2
n_irq:      .res 2             ; (sin uso: se deja a 0)
frames:     .res 2
us_ini:     .res 2

.code
inicio:
    sei
    cld
    jsr vid_prepara
    jsr paletas
    jsr patrones
    jsr mapa
    lda #0
    ldx #9
@z: sta us_vbl,x
    dex
    bpl @z
    sta cam
    sta cam+1
    sta fase
    ; una sola banda; el scroll Y global a 0
    lda #$FF
    sta VID_LINE0
    sta VID_LINE1
    lda #0
    sta VID_SX_LO
    sta VID_SX_HI
    sta VID_SY_LO
    sta VID_SY_HI
    ; tabla X: las 240 líneas a 0 (el HUD, 0-23, ya no se toca)
    sta LS_LINE
    ldx #240
@tx:lda #0
    sta LS_LO
    sta LS_HI
    dex
    bne @tx
    lda #1                  ; sólo la tabla X
    sta LS_CTRL

bucle:
@a: bit VID_STATUS          ; esperar al principio del VBLANK
    bmi @a
@b: bit VID_STATUS
    bpl @b
    jsr lee_us
    stx us_ini
    sta us_ini+1
    ; --- la tabla X, de la línea 24 hacia abajo ---
    lda #24
    sta LS_LINE
    lda cam+1               ; lejos = cam/4
    sta t0
    lda cam
    lsr t0
    ror a
    lsr t0
    ror a
    tax
    ldy t0
    .repeat 64
    stx LS_LO
    sty LS_HI
    .endrep
    lda cam+1               ; medio = cam/2
    lsr a
    tay
    lda cam
    ror a
    tax
    .repeat 48
    stx LS_LO
    sty LS_HI
    .endrep
    ldx cam                 ; juego = cam
    ldy cam+1
    .repeat 56
    stx LS_LO
    sty LS_HI
    .endrep
    lda fase                ; agua = cam + onda
    lsr a
    and #31
    tax
    ldy #48
@w: lda cam
    clc
    adc onda_lo,x
    sta LS_LO
    lda cam+1
    adc onda_hi,x
    and #$07
    sta LS_HI
    inx
    dey
    bne @w
    jsr lee_us
    jsr resta
    stx us_vbl
    sta us_vbl+1
    cpx us_vbl_max
    sbc us_vbl_max+1
    bcc @nm
    lda us_vbl
    sta us_vbl_max
    lda us_vbl+1
    sta us_vbl_max+1
@nm:
    ; --- la lógica: la cámara avanza sola ---
    inc frames
    bne @f
    inc frames+1
@f: inc fase
    inc cam
    bne @c
    inc cam+1
    lda cam+1
    and #$07                ; 11 bits
    sta cam+1
@c: lda BOTONES             ; A o B: volver al monitor
    and #$03
    cmp #$03
    beq @s
    jmp fin
@s: jmp bucle

fin:
    lda #0
    sta LS_CTRL
    rts

; µs del timer: X = bajo, A = alto.
lee_us:
    lda #$02
    sta TIM_LATCH
    ldx TIM_USEC0
    lda TIM_USEC1
    rts

; X/A -= us_ini
resta:
    sta t1
    txa
    sec
    sbc us_ini
    tax
    lda t1
    sbc us_ini+1
    rts

; --- preparación (fuera del frame) ---------------------------------------
vid_prepara:
@r: lda VID_STATUS
    and #ST_READY
    beq @r
    lda #3
    sta VID_FONT
    sta VID_SETUP
@s: lda VID_SETUP_ST
    and #$01
    bne @s
@t: lda VID_STATUS
    and #ST_READY
    beq @t
    rts

paletas:
    lda #0
    sta VID_PAL_PTR
    ldx #0
@p: lda pal,x
    sta VID_PAL_LO
    lda pal+1,x
    sta VID_PAL_HI
    inx
    inx
    cpx #32
    bne @p
    lda #15                 ; el color de fondo
    sta VID_PAL_PTR
    lda #<$012
    sta VID_PAL_LO
    lda #>$012
    sta VID_PAL_HI
    rts

; patrones $80-$85 desde pats (8 filas plano 0 + 8 filas plano 1 cada uno)
patrones:
    lda #<pats
    sta ptr
    lda #>pats
    sta ptr+1
    lda #0
    sta t0                  ; patrón 0-5
@pat:
    lda t0
    clc
    adc #$80                ; D = (tile)*8 + fila; tile $80+ -> D >= $400
    sta t1
    ldy #0
@fila:
    ; D = t1*8 + y: bajo = (t1<<3 | y) & $FF, alto = t1 >> 5
    lda t1
    asl a
    asl a
    asl a
    sta fila
    tya
    ora fila
    sta VID_ADDR_LO
    lda t1
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    ora #AREA_PAT0
    sta VID_ADDR_HI
    lda (ptr),y
    sta VID_DATA
    lda fila
    sta col
    tya
    ora col
    sta VID_ADDR_LO
    lda t1
    lsr a
    lsr a
    lsr a
    lsr a
    lsr a
    ora #AREA_PAT0 | $20
    sta VID_ADDR_HI
    tya
    pha
    clc
    adc #8
    tay
    lda (ptr),y
    sta VID_DATA
    pla
    tay
    iny
    cpy #8
    bne @fila
    lda ptr
    clc
    adc #16
    sta ptr
    bcc @n
    inc ptr+1
@n: inc t0
    lda t0
    cmp #7
    bne @pat
    rts

; El mapa: 32 filas x 64 columnas, tile y atributo (paleta) por franja.
mapa:
    lda #0
    sta fila
@f: lda #0
    sta col
@c: jsr celda               ; A = tile, X = paleta
    pha
    ; dirección = fila*64 + col
    lda fila
    lsr a
    lsr a
    sta t1
    lda fila
    and #$03
    lsr a
    ror a
    ror a
    ora col
    sta t0
    lda t0
    sta VID_ADDR_LO
    lda t1
    sta VID_ADDR_HI
    pla
    sta VID_DATA
    lda t0
    sta VID_ADDR_LO
    lda t1
    ora #AREA_ATTR
    sta VID_ADDR_HI
    stx VID_DATA
    inc col
    lda col
    cmp #64
    bne @c
    inc fila
    lda fila
    cmp #32
    bne @f
    jmp hud

; A = tile y X = paleta de (fila, col)
celda:
    lda fila
    cmp #3
    bcs @l
    lda #' '
    ldx #0
    rts
@l: cmp #11
    bcs @m
    ; lejos: pirámides cada 8 columnas (tiles $80 y $81)
    lda col
    and #7
    cmp #4
    bcs @nada
    lda fila
    cmp #7
    bcc @nada
    lda #$80
    ldx #1
    rts
@m: cmp #17
    bcs @j
    ; medio: columnas cada 6 tiles
    lda col
    and #3
    bne @nada
    lda #$81
    ldx #2
    rts
@j: cmp #24
    bcs @ag
    ; juego: sillares en las filas 21-23, con huecos
    cmp #21
    bcc @nada
    lda col
    and #15
    cmp #12
    bcs @nada
    lda #$82
    ldx #0
    rts
@ag:
    ; agua: la superficie en la fila 24; debajo, tres tiles alternados
    cmp #24
    bne @hon
    lda #$83
    ldx #3
    rts
@hon:
    lda fila
    clc
    adc col
    adc col
@m3:cmp #3
    bcc @ok3
    sbc #3
    jmp @m3
@ok3:
    clc
    adc #$84
    ldx #3
    rts
@nada:
    lda #0
    ldx #0
    rts

hud:
    ldx #0
@t: lda texto,x
    beq @fin
    pha
    txa
    clc
    adc #<(64 + 2)          ; fila 1, columna 2
    sta VID_ADDR_LO
    lda #>(64 + 2)
    sta VID_ADDR_HI
    pla
    sta VID_DATA
    inx
    bne @t
@fin:
    rts

.rodata
texto: .byte "PRUEBA: PARALLAX Y AGUA (A/B SALE)", 0
; la onda del agua (-2..+2 px), 32 + 48 entradas para no enmascarar
onda_lo: .byte 0,0,1,1,1,2,2,2,2,2,2,2,1,1,1,0,0,0,255,255,255,254,254,254,254,254,254,254,255,255,255,0,0,0,1,1,1,2,2,2,2,2,2,2,1,1,1,0,0,0,255,255,255,254,254,254,254,254,254,254,255,255,255,0,0,0,1,1,1,2,2,2,2,2,2,2,1,1,1,0
onda_hi: .byte 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,255,255,255,255,255,255,255,255,255,255,255,255,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,255,255,255,255,255,255,255,255,255,255,255,255,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
; paletas de fondo 0-3 (16 entradas RGB444): juego, lejos, medio, agua
pal:   .word $012, $245, $79A, $EDB
       .word $012, $123, $234, $356
       .word $012, $134, $257, $389
       .word $012, $136, $36B, $9DF
pats:
    ; $80 lejos: grada
    .byte $00,$18,$3C,$7E,$FF,$FF,$FF,$FF,  $00,$00,$18,$3C,$7E,$81,$FF,$00
    ; $81 medio: columna
    .byte $3C,$3C,$3C,$3C,$3C,$3C,$3C,$3C,  $20,$20,$20,$20,$20,$20,$20,$20
    ; $82 juego: sillar
    .byte $FF,$80,$80,$80,$80,$80,$80,$FF,  $FF,$7F,$7F,$7F,$7F,$7F,$7F,$00
    ; $83 agua: la superficie; $84-$86 agua honda (se alternan)
    .byte $E7,$38,$00,$82,$C7,$FF,$EF,$FF,  $FF,$FF,$FF,$7D,$38,$00,$10,$00
    .byte $FF,$C7,$99,$FF,$FF,$FF,$FF,$FF,  $00,$38,$66,$00,$00,$04,$00,$00
    .byte $FF,$FF,$3C,$83,$FF,$FF,$FF,$FF,  $00,$00,$C3,$7C,$00,$00,$40,$00
    .byte $FF,$FF,$FF,$F1,$CC,$FF,$FF,$FF,  $00,$00,$00,$0E,$33,$00,$00,$00

