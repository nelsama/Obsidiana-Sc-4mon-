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
.importzp sc_x, v_lo, v_hi, y_est, l_est, y_oculta, niv_num
.export sal_init, sal_inicia, sal_frame
.import mundo
.exportzp n_fin

N_FIN    = 255              ; frames de la secuencia (~4,3 s)
N_CALLA  = 63               ; la fanfarria dura 32 pasos x 6 = 192 frames
FILA_TXT = 9                ; fila de tile del mensaje (aire de la selva lejana)

.zeropage
n_fin:  .res 1              ; frames que quedan (0 = jugando)
s_col:  .res 1
.bss
s_fin:  .res 1              ; fin de su frase en txt
s_i:    .res 1              ; la siguiente letra por escribir
s_k:    .res 1
s_h:    .res 1
.code
.proc sal_init
    lda #0
    sta n_fin
    sta s_i                 ; (nada que escribir)
    sta s_fin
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
    lda niv_num             ; la frase de este nivel (niv_num = 1..5; las del
    ldx mundo               ; mundo 2 van tras las 5 del 1)
    cpx #2
    bne @m1
    clc
    adc #5
@m1:tay
    dey
    lda t_ini+1,y
    sta s_fin
    sec
    sbc t_ini,y             ; largo
    sta s_h
    lda #40                 ; centrada: (40 - largo) / 2
    sec
    sbc s_h
    lsr
    sta s_h
    lda sc_x+1              ; primera columna de tile a la vista = sc_x / 8
    lsr
    lda sc_x
    ror
    lsr
    lsr
    clc
    adc s_h
    sta s_col
    lda t_ini,y
    sta s_i
@r: rts
.endproc

; Escribe la frase de dos en dos letras por frame (la cola de vídeo no
; admite más de VQ_MAX celdas: letra y color son 2).
.proc escribe
    lda #2
    sta s_k
@c: ldx s_i
    cpx s_fin
    beq @r
    lda s_col               ; v = fila * 64 + (columna & 63)
    and #63
    ora #(FILA_TXT & 3) << 6
    sta v_lo
    lda #FILA_TXT >> 2
    sta v_hi
    lda txt,x
    jsr vq_put
    lda #(FILA_TXT >> 2) | AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vq_put
    inc s_col
    inc s_i
    dec s_k
    bne @c
@r: rts
.endproc

; Una vez por frame mientras n_fin > 0. Devuelve Z = 1 cuando se acaba.
.proc sal_frame
    jsr escribe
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
; Una frase por nivel del mundo 1 (la historia que sigue, no «nivel superado»).
; Sólo con letras que los tiles del nivel no pisan (tools/probar_salida.py lo
; comprueba): el 1-1 conserva  -:.0-9ABDEFILMNOPRSTUVW; el 1-5, no C G H J K Q X Y Z.
txt:
    .byte "LAS PISADAS SE ADENTRAN EN LA SELVA"
    .byte "PASARON POR AQUI HACE POCO"
    .byte "TRAS LA PUERTA, EL RUMOR DEL RIO"
    .byte "HUMO RIO ARRIBA: EL CAMPAMENTO"
    .byte "LA OBSIDIANA VUELVE A SUS MANOS"
    .byte "CADENAS EN EL BARRO: SIGUEN CERCA"
t_ini:
    .byte 0, 35, 61, 93, 123, 154, 187
