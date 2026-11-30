; Nivel en RAM: mapa de metatiles por columnas y tablas de metatiles.
; Formato del bloque en tools/nivel.py. carga.s lee el .LVL de la SD en CARGA,
; donde se queda: niv_carga lo copia otra vez al recargar el nivel.
.include "hardware.s"
.include "nivel.inc"
.export niv_carga, niv_columna, niv_mt, niv_pon
.export col_t, col_p
.exportzp niv_ancho, niv_px, niv_ini_c, niv_ini_r
.zeropage
niv_ancho: .res 1           ; columnas de metatiles (0 = 256)
niv_px:    .res 2           ; ancho en píxeles
niv_ini_c: .res 1
niv_ini_r: .res 1
n_mt:      .res 1
p_org:     .res 2
p_dst:     .res 2
p_col:     .res 2
t_mt:      .res 1
t_h:       .res 1
.bss
col_t: .res 26              ; una columna de tiles (filas 3-28)
col_p: .res 26              ; y sus paletas
.code
; Copia el nivel de CARGA a NIVEL y las tablas a las de 256 entradas.
.proc niv_carga
    lda #<CARGA             ; el .LVL leído de la SD (carga.s)
    sta p_org
    lda #>CARGA
    sta p_org+1
    ldy #2
    lda (p_org),y
    sta niv_ancho
    iny
    lda (p_org),y
    sta n_mt
    iny
    lda (p_org),y
    sta niv_ini_c
    iny
    lda (p_org),y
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
    lda p_org               ; origen = tablas (cabecera de 6 bytes)
    clc
    adc #6
    sta p_org
    bcc @t
    inc p_org+1
@t: lda #>MTT_TL             ; 6 tablas de n_mt bytes -> 6 páginas
    sta p_dst+1
    lda #0
    sta p_dst
    ldx #6
@tabla:
    ldy #0
@b: lda (p_org),y
    sta (p_dst),y
    iny
    cpy n_mt
    bne @b
    tya                     ; p_org += n_mt
    clc
    adc p_org
    sta p_org
    bcc @n
    inc p_org+1
@n: inc p_dst+1
    dex
    bne @tabla
    ; columnas: niv_ancho * 13 bytes a NIVEL
    lda #<NIVEL
    sta p_dst
    lda #>NIVEL
    sta p_dst+1
    ldx niv_ancho           ; 0 = 256 columnas
@col:
    ldy #FILAS_MT-1
@c: lda (p_org),y
    sta (p_dst),y
    dey
    bpl @c
    lda p_org
    clc
    adc #FILAS_MT
    sta p_org
    bcc @o
    inc p_org+1
@o: lda p_dst
    clc
    adc #FILAS_MT
    sta p_dst
    bcc @d
    inc p_dst+1
@d: dex
    bne @col
    ldy #0                  ; enemigos: n y n x 3 bytes
    lda (p_org),y
    sta ACT_LISTA
    asl
    adc ACT_LISTA           ; n * 3
    tax
    beq @fin                ; sin enemigos
@e: iny
    lda (p_org),y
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
    ldy t_mt
    inx
    inx
    iny
    cpy #FILAS_MT
    bne @m
    rts
.endproc
