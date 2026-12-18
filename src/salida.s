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
.import vq_put, snd_pista, snd_play
.include "cazador.inc"
.importzp cam_x, sc_x, v_lo, v_hi, y_est, l_est, y_oculta, niv_num
.export sal_init, sal_inicia, sal_frame, tab_inicia, tab_frame, tab_dibuja
.importzp cam_x, y_wx, y_wy, y_suelo
.import mundo, abre
.exportzp n_fin

N_FIN    = 255              ; frames de la secuencia (~4,3 s)
N_CALLA  = 63               ; la fanfarria dura 32 pasos x 6 = 192 frames
FILA_TXT = 9                ; fila de tile del mensaje (aire de la selva lejana)
TAB_SPR  = 28 * 5           ; la tablilla: sprites 28-31 (en la OAM sombra)

.zeropage
n_fin:  .res 1              ; frames que quedan (0 = jugando)
s_col:  .res 1
.bss
s_n:    .res 1              ; letras que quedan por escribir de su frase
s_p:    .res 3              ; y dónde están en la PSRAM (FRASES.TXT)
s_k:    .res 1
s_h:    .res 1
t_on:   .res 1              ; la tablilla: 0 no hay, 1 cayendo, 2 en el suelo,
                            ; 3 ya se puede recoger
t_x:    .res 2
t_yf:   .res 1              ; su Y (fracción y entero) y su velocidad (8.8)
t_y:    .res 1
t_vy:   .res 2
t_suelo:.res 1
t_cnt:  .res 1
.code
.proc sal_init
    lda #0
    sta n_fin
    sta s_n                 ; (nada que escribir)
    sta t_on
    rts
.endproc

.proc sal_inicia
    lda n_fin
    beq @go
    rts
@go:lda #N_FIN
    sta n_fin
    lda #1                  ; entra en la oscuridad del pórtico
    sta y_oculta
    lda #0                  ; (E_NORMAL; la lanza vuelve a la mano)
    sta y_est
    sta l_est
    lda #PISTA_VICTORIA
    jsr snd_pista
    lda mundo               ; su frase en FRASES.TXT (PSRAM): el registro
    asl                     ; (mundo - 1) * 5 + niv_num - 1, de 64 bytes
    asl
    clc
    adc mundo
    clc
    adc niv_num
    sec
    sbc #6
    sta s_h
    lda #<n_fra
    ldx #>n_fra
    jsr abre
    lda s_h                 ; desplazamiento = registro * 64 (el acarreo del byte bajo pasa al alto)
    lsr
    lsr
    sta s_k
    lda s_h
    asl
    asl
    asl
    asl
    asl
    asl
    clc
    adc PS_PTR0
    sta PS_PTR0
    lda s_k
    adc PS_PTR1
    sta PS_PTR1
    lda PS_PTR2
    adc #0
    sta PS_PTR2
    lda PS_DATA             ; el largo, y la frase a continuación
    sta s_n
    lda PS_PTR0
    sta s_p
    lda PS_PTR1
    sta s_p+1
    lda PS_PTR2
    sta s_p+2
    lda #40                 ; centrada: (40 - largo) / 2
    sec
    sbc s_n
    lsr
    sta s_h
    lda sc_x+1              ; primera columna de tile a la vista = sc_x / 8
    lsr
    lda sc_x
    ror
    lsr
    lsr
    ldx mundo
    cpx #2
    bcc @cl                 ; (mundo 1: la fila va con el juego)
    ldy #5                  ; mundo 2: el cielo va a cam / 4
    cpx #3
    bne @m
    ldx niv_num             ; (en el volcán esa fila va más lenta que el juego:
    ldy sh_cam-1,x          ; cam / 2, / 4 u / 8 según el nivel)
@m: lda cam_x+1
    sta s_k
    lda cam_x
@sh:lsr s_k
    ror
    dey
    bne @sh
@cl:clc
    adc s_h
    sta s_col
@r: rts
.endproc

; Escribe la frase de dos en dos letras por frame (la cola de vídeo no
; admite más de VQ_MAX celdas: letra y color son 2).
.proc escribe
    lda s_n
    beq @r
    lda s_p                 ; la frase, desde donde se quedó
    sta PS_PTR0
    lda s_p+1
    sta PS_PTR1
    lda s_p+2
    sta PS_PTR2
    lda #2
    sta s_k
@c: lda s_n
    beq @f
    lda s_col               ; v = fila * 64 + (columna & 63)
    and #63
    ora #(FILA_TXT & 3) << 6
    sta v_lo
    lda #FILA_TXT >> 2
    sta v_hi
    lda PS_DATA
    jsr vq_put
    lda #(FILA_TXT >> 2) | AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vq_put
    inc s_col
    dec s_n
    dec s_k
    bne @c
@f: lda PS_PTR0
    sta s_p
    lda PS_PTR1
    sta s_p+1
    lda PS_PTR2
    sta s_p+2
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

; El Cazador vencido suelta la tablilla de bronce: salta de él, rebota donde
; cayó y brilla; pasado un momento, Yara la recoge al pisarla y acaba el nivel.
; A/X = la X del jefe en el mundo, Y = su Y.
.proc tab_inicia
    clc
    adc #4
    sta t_x
    txa
    adc #0
    sta t_x+1
    sty t_y                 ; sale a la altura de la cabeza
    tya
    clc
    adc #17                 ; su Y en el suelo (la caja del jefe, 32 de alto)
    sta t_suelo
    lda #0
    sta t_yf
    sta t_cnt
    lda #<($10000 - $280)
    sta t_vy
    lda #>($10000 - $280)
    sta t_vy+1
    lda #1
    sta t_on
    lda #$FF                ; calla la música del jefe
    jmp snd_pista
.endproc

.proc tab_frame
    lda t_on
    bne @hay
    rts
@hay:
    inc t_cnt
    cmp #2
    bcc @cae
    jmp tab_coge
@cae:
    lda t_vy                ; gravedad
    clc
    adc #$50
    sta t_vy
    bcc @y
    inc t_vy+1
@y: lda t_yf
    clc
    adc t_vy
    sta t_yf
    lda t_y
    adc t_vy+1
    sta t_y
    lda t_vy+1
    bmi @r
    lda t_y
    cmp t_suelo
    bcc @r
    lda t_suelo
    sta t_y
    lda #0
    sta t_yf
    lsr t_vy+1              ; rebota con la mitad
    ror t_vy
    lda #0
    sec
    sbc t_vy
    sta t_vy
    lda #0
    sbc t_vy+1
    sta t_vy+1
    cmp #$FF                ; menos de 1 px/frame: se queda
    bne @r
    lda #2
    sta t_on
    lda #0
    sta t_cnt
    lda #FX_JADE
    jmp snd_play
@r: rts
.endproc

; La tablilla en el suelo: Yara la recoge al pisarla.
.proc tab_coge
    cmp #3                  ; (A = t_on) que se vea antes de poder cogerla
    beq @lista
    lda t_cnt
    cmp #48
    bcc @r
    inc t_on
@lista:
    lda y_suelo
    beq @r
    lda y_wy                ; Yara a su altura (de pie: y_wy + 16 = t_y - 1)
    clc
    adc #20
    sec
    sbc t_y
    cmp #9
    bcs @r
    lda y_wx                ; y encima: -9 <= y_wx - t_x <= 9
    sec
    sbc t_x
    tax
    lda y_wx+1
    sbc t_x+1
    beq @der
    cmp #$FF
    bne @r
    cpx #<-9
    bcs @coge
    rts
@der:
    cpx #10
    bcs @r
@coge:
    lda #0
    sta t_on
    jsr sal_inicia          ; la fanfarria y la frase del 1-5
    lda #0
    sta y_oculta            ; (a la vista: no entra en ningún pórtico)
@r: rts
.endproc

; La tablilla en la OAM sombra (después de act_dibuja).
.proc tab_dibuja
    lda t_on
    beq @r
    cmp #2
    bcs @q
    lda t_cnt               ; cayendo, gira: cuadros 0, 1, 2, 1
    lsr
    lsr
    and #3
    cmp #3
    bne @f
    lda #1
    bne @f
@q: lda t_cnt               ; en el suelo, un destello cada ~1 s
    and #63
    lsr
    lsr
    lsr
    tax
    lda destello,x
@f: asl
    asl
    tay                     ; Y = cuadro * 4 + trozo (bit 0 columna, 1 fila)
    lda t_x
    sec
    sbc cam_x
    sta s_k
    lda t_x+1
    sbc cam_x+1
    sta s_h
    ldx #0                  ; trozo * 5
@s: lda tab_pat,y
    sta OAM_T+TAB_SPR,x
    tya
    and #1
    beq @c
    lda #8
@c: clc
    adc s_k
    sta OAM_X+TAB_SPR,x
    lda s_h
    adc #0
    and #1
    asl
    asl
    ora #1                  ; paleta s1 (bronce) y el bit 8 de X
    sta OAM_F+TAB_SPR,x
    tya
    and #2
    asl
    asl
    adc t_y                 ; (C = 0)
    adc #24
    sta OAM_Y+TAB_SPR,x
    iny
    txa
    clc
    adc #5
    tax
    cpx #20
    bne @s
@r: rts
.endproc

.rodata
tab_pat: TAB_FRAMES
destello: .byte 3, 4, 0, 0, 0, 0, 0, 0
n_fra:  .byte "FRASES.TXT", 0     ; las frases (tools/frases.py): 64 bytes por nivel
sh_cam: .byte 5, 4, 6, 5, 5        ; 3-1 a 3-5: cam / 32, / 16, / 64, / 32 (cam / 4, / 2, / 8, / 4 en píxeles)
