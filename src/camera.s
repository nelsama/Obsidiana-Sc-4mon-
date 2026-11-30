; Cámara y anillo horizontal del scroll.
;
; El mapa de VRAM mide 64 tiles = 32 columnas de metatile (512 px). La
; columna de nivel c va siempre a las columnas de tile (2c) & 63 y (2c+1) & 63.
; Invariante: con la cámara en la columna k (cam_x / 16), en VRAM están bien
; las columnas k-4 .. k+24 (29 de 32). Se ven k .. k+20. Al pasar a k+1 se
; dibuja k+25; al pasar a k-1, k-5. Lo dibujado nunca se ve: no hace falta
; esperar al VBLANK.
.include "hardware.s"
.import niv_columna, vid_col
.importzp niv_ancho, niv_px, sc_x
.export cam_init, cam_sigue
.exportzp cam_x, cam_mt, cam_cols
ZONA_IZQ = 120              ; zona muerta de Yara en pantalla (px)
ZONA_DER = 184
.zeropage
cam_x:   .res 2
cam_mt:  .res 1             ; cam_x / 16
cam_max: .res 2             ; niv_px - 320 (o 0)
c_obj:   .res 2
c_c:     .res 1
c_i:     .res 1
c_n:     .res 1
cam_cols: .res 1            ; columnas dibujadas en el último cam_sigue
.code
; A/X = X de Yara en el mundo (bajo/alto). Coloca la cámara y dibuja la
; ventana entera (fuera del frame: escribe directamente).
.proc cam_init
    ldy #0
    sty cam_x
    sty cam_x+1
    jsr calcula
    lda c_obj
    sta cam_x
    lda c_obj+1
    sta cam_x+1
    jsr mt_de_cam
    sta cam_mt
    sec
    sbc #4
    sta c_i                 ; desde k-4 (si es negativo, dibuja lo salta)
    lda #29
    sta c_n
@d: lda c_i
    jsr dibuja
    inc c_i
    dec c_n
    bne @d
    jmp pon_scroll
.endproc

; A/X = X de Yara en el mundo. Mueve la cámara y dibuja lo que entra.
.proc cam_sigue
    ldy #0
    sty cam_cols
    jsr calcula
    lda c_obj
    sta cam_x
    lda c_obj+1
    sta cam_x+1
@paso:
    jsr mt_de_cam
    cmp cam_mt
    beq pon_scroll
    bcc @izq
    inc cam_cols
    inc cam_mt              ; a la derecha: entra k+24
    lda cam_mt
    clc
    adc #24
    jsr dibuja
    jmp @paso
@izq:
    inc cam_cols
    dec cam_mt              ; a la izquierda: entra k-4
    lda cam_mt
    sec
    sbc #4
    jsr dibuja
    jmp @paso
.endproc

.proc pon_scroll
    lda cam_x
    sta sc_x
    lda cam_x+1
    and #$01
    sta sc_x+1
    rts
.endproc

; A = cam_x / 16 (el nivel mide como mucho 4096 px).
.proc mt_de_cam
    lda cam_x+1
    sta c_c
    lda cam_x
    lsr c_c
    ror
    lsr c_c
    ror
    lsr c_c
    ror
    lsr c_c
    ror
    rts
.endproc

; c_obj = cámara deseada para Yara en A/X, con zona muerta y límites.
; La cámara sólo se mueve lo justo para que Yara quede entre ZONA_IZQ y
; ZONA_DER.
.proc calcula
    sta c_obj
    stx c_obj+1
    ; máximo = niv_px - 320 (0 si el nivel es más estrecho)
    lda niv_px
    sec
    sbc #<320
    sta cam_max
    lda niv_px+1
    sbc #>320
    sta cam_max+1
    bcs @m
    lda #0
    sta cam_max
    sta cam_max+1
@m: ; sx = yx - cam_x
    lda c_obj
    sec
    sbc cam_x
    tay
    lda c_obj+1
    sbc cam_x+1
    bmi @izq                ; Yara a la izquierda de la cámara
    bne @der                ; >= 256: muy a la derecha
    cpy #ZONA_DER
    bcs @der
    cpy #ZONA_IZQ
    bcc @izq
    lda cam_x               ; dentro de la zona: no se mueve
    sta c_obj
    lda cam_x+1
    sta c_obj+1
    rts
@der:
    lda c_obj               ; cam = yx - ZONA_DER
    sec
    sbc #ZONA_DER
    sta c_obj
    bcs @limite
    dec c_obj+1
    jmp @limite
@izq:
    lda c_obj               ; cam = yx - ZONA_IZQ (mínimo 0)
    sec
    sbc #ZONA_IZQ
    sta c_obj
    lda c_obj+1
    sbc #0
    sta c_obj+1
    bcs @limite
    lda #0
    sta c_obj
    sta c_obj+1
    rts
@limite:
    lda cam_max             ; c_obj = min(c_obj, cam_max)
    cmp c_obj
    lda cam_max+1
    sbc c_obj+1
    bcs @ok
    lda cam_max
    sta c_obj
    lda cam_max+1
    sta c_obj+1
@ok:
    rts
.endproc

; Dibuja la columna de nivel A. Fuera del nivel no hace nada: las negativas
; llegan como >= 252 y el nivel mide como mucho 224 columnas (nivel.py).
.proc dibuja
    sta c_c
    cmp niv_ancho
    bcs @no
    lda c_c
    ldx #0
    jsr niv_columna
    lda c_c
    asl
    and #63
    jsr vid_col
    lda c_c
    ldx #1
    jsr niv_columna
    lda c_c
    asl
    ora #1
    and #63
    jmp vid_col
@no:
    rts
.endproc
