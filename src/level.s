; Nivel en RAM: mapa de metatiles por columnas y tablas de metatiles.
; Formato del bloque en tools/nivel.py. El .LVL se queda en la PSRAM (niv_ps,
; carga.s) y niv_carga lo lee en orden por el puerto, también al recargar.
.include "hardware.s"
.include "nivel.inc"
.export niv_carga, niv_columna, niv_mt, niv_pon
.export col_t, col_p, niv_tapa
.import niv_ps
.exportzp niv_ancho, niv_px, niv_ini_c, niv_ini_r
.zeropage
niv_ancho: .res 1           ; columnas de metatiles (0 = 256)
niv_px:    .res 2           ; ancho en píxeles
niv_ini_c: .res 1
niv_ini_r: .res 1
n_mt:      .res 1
p_dst:     .res 2
p_col:     .res 2
t_mt:      .res 1
t_h:       .res 1
.bss
col_t: .res 26              ; una columna de tiles (filas 3-28)
col_p: .res 26              ; y sus paletas
niv_tapa: .res 1            ; 1 = las filas 11-12 (el agua) tapan a los sprites (PRIO de celda)
.code
; Copia el nivel a NIVEL y las tablas a las de 256 entradas.
.proc niv_carga
    lda niv_ps
    sta PS_PTR0
    lda niv_ps+1
    sta PS_PTR1
    lda niv_ps+2
    sta PS_PTR2
    lda PS_DATA             ; 'L' y la versión
    lda PS_DATA
    lda PS_DATA
    sta niv_ancho
    lda PS_DATA
    sta n_mt
    lda PS_DATA
    sta niv_ini_c
    lda PS_DATA
    sta niv_ini_r
    lda #0                  ; niv_px = ancho * 16 (0 = 256 -> 4096)
    sta niv_px+1
    lda niv_ancho
    bne @w
    lda #$10
    sta niv_px+1
    lda #0
    beq @w0
@w: asl
    rol niv_px+1
    asl
    rol niv_px+1
    asl
    rol niv_px+1
    asl
    rol niv_px+1
@w0:
    sta niv_px
    lda #>MTT_TL            ; 6 tablas de n_mt bytes -> 6 páginas
    sta p_dst+1
    lda #0
    sta p_dst
    ldx #6
@tabla:
    ldy #0
@b: lda PS_DATA
    sta (p_dst),y
    iny
    cpy n_mt
    bne @b
    inc p_dst+1
    dex
    bne @tabla
    ; columnas: niv_ancho * 13 bytes a NIVEL
    lda #<NIVEL
    sta p_dst
    lda #>NIVEL
    sta p_dst+1
    ldx niv_ancho           ; 0 = 256 columnas
@col:
    ldy #0
@c: lda PS_DATA
    sta (p_dst),y
    iny
    cpy #FILAS_MT
    bne @c
    lda p_dst
    clc
    adc #FILAS_MT
    sta p_dst
    bcc @d
    inc p_dst+1
@d: dex
    bne @col
    lda PS_DATA             ; enemigos: n y n x 3 bytes
    sta ACT_LISTA
    asl
    adc ACT_LISTA           ; n * 3
    tax
    beq @fin                ; sin enemigos
    ldy #0
@e: iny
    lda PS_DATA
    sta ACT_LISTA,y
    dex
    bne @e
@fin:
    rts
.endproc

; p_col = NIVEL + A * 13.
.proc dir_col
    sta t_mt
    lda #0
    sta p_col+1
    lda t_mt                ; A*12 = (A*3)*4
    asl
    rol p_col+1
    adc t_mt
    bcc @a
    inc p_col+1
@a: asl
    rol p_col+1
    asl
    rol p_col+1
    adc t_mt                ; + A
    bcc @b
    inc p_col+1
@b: clc
    adc #<NIVEL
    sta p_col
    lda p_col+1
    adc #>NIVEL
    sta p_col+1
    rts
.endproc

; A = metatile de la columna X, fila Y (para la colisión, fase 4).
.proc niv_mt
    tya
    pha
    txa
    jsr dir_col
    pla
    tay
    lda (p_col),y
    rts
.endproc

; Pone el metatile A en la columna X, fila Y (objetos recogidos, altares).
.proc niv_pon
    pha
    tya
    pha
    txa
    jsr dir_col
    pla
    tay
    pla
    sta (p_col),y
    rts
.endproc

; Llena col_t/col_p con la columna de tiles 2*A + X (X = 0 izquierda, 1
; derecha) del nivel. 13 metatiles -> 26 tiles.
.proc niv_columna
    stx t_h
    jsr dir_col
    ldy #0                  ; fila de metatile
    ldx #0                  ; fila de tile
@m: lda (p_col),y
    sty t_mt                ; (reutilizado: guarda Y)
    tay
    lda t_h
    bne @der
    lda MTT_TL,y
    sta col_t,x
    lda MTT_BL,y
    sta col_t+1,x
    lda MTT_PAL,y            ; AI en 1:0, BI en 5:4
    and #$03
    sta col_p,x
    lda MTT_PAL,y
    lsr
    lsr
    lsr
    lsr
    and #$03
    sta col_p+1,x
    jmp @sig
@der:
    lda MTT_TR,y
    sta col_t,x
    lda MTT_BR,y
    sta col_t+1,x
    lda MTT_PAL,y            ; AD en 3:2, BD en 7:6
    lsr
    lsr
    and #$03
    sta col_p,x
    lda MTT_PAL,y
    rol
    rol
    rol
    and #$03
    sta col_p+1,x
@sig:
    tya                     ; los metatiles MT_PRIO0.. van por delante de los sprites
    sec
    sbc #MT_PRIO0
    cmp #MT_PRIO_N
    bcs @np
    lda col_p,x
    ora #$80                ; PRIO de la celda
    sta col_p,x
    lda col_p+1,x
    ora #$80
    sta col_p+1,x
@np:
    ldy t_mt
    inx
    inx
    iny
    cpy #FILAS_MT
    bne @m
    lda niv_tapa            ; el agua de la poza (2-5): los sprites salen de ella
    beq @r
    ldx #22
@t: lda col_p,x
    ora #$80                ; PRIO de la celda
    sta col_p,x
    inx
    cpx #26
    bne @t
@r: rts
.endproc
