; Fin del nivel: Yara entra en el pórtico (metatiles con la propiedad E).
;
; objetos.s llama a sal_inicia al tocar el hueco. Yara desaparece en la
; oscuridad, suena la fanfarria (PISTA_VICTORIA), sale el mensaje en el centro
; de la pantalla y el juego se queda quieto N_FIN frames. Después main recarga
; el nivel (en la fase 6 cargará el siguiente) conservando vidas y jade.
;
; El mensaje va a la cola de vídeo (vq_put), como cualquier celda visible. No
; hace falta borrarlo: la recarga del nivel redibuja la ventana entera.
.include "hardware.s"
.import vq_put, snd_pista
.importzp sc_x, v_lo, v_hi, y_est, l_est, y_oculta
.export sal_init, sal_inicia, sal_frame
.exportzp n_fin

N_FIN    = 255              ; frames de la secuencia (~4,3 s)
N_CALLA  = 63               ; la fanfarria dura 32 pasos x 6 = 192 frames
FILA_TXT = 9                ; fila de tile del mensaje (aire de la selva lejana)

.zeropage
n_fin:  .res 1              ; frames que quedan (0 = jugando)
s_col:  .res 1
.code
.proc sal_init
    lda #0
    sta n_fin
    rts
.endproc

.proc sal_inicia
    lda n_fin
    bne @r
    lda #N_FIN
    sta n_fin
    lda #1                  ; entra en la oscuridad del pórtico
    sta y_oculta
    lda #0                  ; (E_NORMAL; la lanza vuelve a la mano)
    sta y_est
    sta l_est
    lda #PISTA_VICTORIA
    jsr snd_pista
    lda sc_x+1              ; primera columna de tile a la vista = sc_x / 8
    lsr
    lda sc_x
    ror
    lsr
    lsr
    clc
    adc #(40 - TXT_LARGO) / 2
    sta s_col
    ldx #0
@car:
    lda s_col               ; v = fila * 64 + (columna & 63)
    and #63
    ora #(FILA_TXT & 3) << 6
    sta v_lo
    lda #FILA_TXT >> 2
    sta v_hi
    lda txt,x
    jsr vq_put              ; (conserva X)
    lda #(FILA_TXT >> 2) | AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vq_put
    inc s_col
    inx
    cpx #TXT_LARGO
    bne @car
@r: rts
.endproc

; Una vez por frame mientras n_fin > 0. Devuelve Z = 1 cuando se acaba.
.proc sal_frame
    dec n_fin
    lda n_fin
    cmp #N_CALLA
    bne @r
    lda #$FF                ; termina la fanfarria: silencio hasta el final
    jsr snd_pista
@r: lda n_fin               ; Z = 1 si llegó a 0
    rts
.endproc

.rodata
txt: .byte "SELVA SUPERADA"
TXT_LARGO = * - txt
