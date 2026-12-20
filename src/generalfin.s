; El final del General (aprobado el 2026-12-19). Módulo OVL12 (W3G.OVL en el
; almacén): al vencerlo, main.s lo pone en la ventana en lugar de sala.s (ya
; copiado en el banco BANCO_FIN desde que se entra al 3-5) y llama a W3_ENTRA.
; Trae la misma tabla de saltos, así que el juego sigue llamándolo igual.
;
; De rodillas, con la Lanza clavada y luz saliendo de él; se levanta y ruge; su
; máscara salta partida en dos; se deshace en ceniza de arriba abajo; la Lanza
; cae y queda clavada; géiseres de lava; Yara va a recogerla, sale la frase del
; nivel («EL IMPERIO HA CAIDO») y acaba el juego (las páginas del final).
;
; La sala no tiene scroll: todo en coordenadas de pantalla.
.include "hardware.s"
.include "sala.inc"
.include "nivel.inc"
.include "general.inc"
.include "sala_vars.inc"
.include "genfin.inc"
.import vid_celda, v_w3, abre, vq_put, pq_put, cambia, snd_play, snd_pista, vid_spat_ps, vid_fade, vid_tiembla
.import vc_lo, vc_hi, vc_x, x5, sal_inicia, cine_on, cine_joy
.importzp y_wx, y_wy, y_oculta, l_est, l_x, l_y, v_lo, v_hi, o_col, o_fil

SUELO    = 200              ; la línea del suelo en pantalla (g_y)
T_GRITA  = 70               ; se levanta
T_ROMPE  = 104              ; cae de nuevo y la máscara salta
T_CENIZA = 136              ; empieza a deshacerse
T_FUERA  = 206              ; ya no queda nada
T_GEISER = 214
T_ANDA   = 300              ; Yara va a por la Lanza
CORTE_0  = SUELO - 66

.segment "OVL12J"
    jmp entra               ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp frame
    jmp juego
    jmp nada                ; W3_HUD
    jmp nada                ; W3_ARQ
    jmp nada                ; W3_FLECHA
    jmp sin_escudo          ; W3_ESCUDO

.segment "OVL12"
.include "sala_com.inc"
nada:
    rts
sin_escudo:
    clc
    rts

; Con las interrupciones cortadas (main.s).
.proc entra
    lda #<irq_cielo         ; la IRQ del cielo, ahora la de este módulo
    sta IRQ_VEC
    lda #>irq_cielo
    sta IRQ_VEC+1
    lda #0
    sta f_t
    sta f_t+1
    sta f_ya
    sta f_coge
    sta fl_on
    sta f_lx
    sta g_mf
    lda g_mi                ; (mira hacia donde miraba)
    beq @m
    lda #FLIP_X
    sta g_mf
@m: ldx #N_LOSAS-1          ; la sala vuelve a su sitio bajo el destello
@l: lda ls_t,x
    beq @n
    lda #0
    sta ls_t,x
    stx ls_i
    stx o_col
    lda #11
    sta o_fil
    lda #MT_SA_LOSA
    jsr cambia
    ldx ls_i
@n: dex
    bpl @l
    lda #SUELO
    sta g_y
    lda #G_ATURDIDO
    sta g_p
    lda #1
    sta cine_on
    lda #0
    sta cine_joy
    jsr lanza_fuera
    lda #$FF
    jsr snd_pista
    lda #$1F                ; destello blanco
    ldx #1
    ldy #1
    jsr vid_fade
    lda #20
    jsr vid_tiembla
    lda #FX_IMPACTO
    jmp snd_play
.endproc

; La lanza de Yara, fuera de la vista (la clavada la dibuja este módulo).
.proc lanza_fuera
    lda f_coge
    bne @r
    lda #2
    sta l_est
    lda #248
    sta l_y
    lda #4                  ; (y lejos a un lado: con sólo la Y, asomaba arriba)
    sta l_x+1
@r: rts
.endproc

; En VBLANK: la Lanza de Obsidiana (s3) y, cuando del General no queda nada, la
; lava (s6). (La máscara usa la s1, su oro; la s5 es de Yara.)
.proc frame
    lda fl_on
    beq @c
    dec fl_on
@c: ldy #29
    ldx #<$224
    lda #>$224
    jsr @pon
    ldy #30
    ldx #<$863
    lda #>$863
    jsr @pon
    ldy #31
    ldx #<$68B
    lda #>$68B
    jsr @pon
    lda f_t+1               ; la lava, desde T_FUERA
    bne @l
    lda f_t
    cmp #T_FUERA
    bcc @r
@l: ldy #57
    ldx #<$911
    lda #>$911
    jsr @pon
    ldy #58
    ldx #<$F72
    lda #>$F72
    jsr @pon
    ldy #59
    ldx #<$FD4
    lda #>$FD4
@pon:
    sty VID_PAL_PTR
    stx VID_PAL_LO
    sta VID_PAL_HI
@r: rts
.endproc

.proc juego
    inc f_t
    bne @a
    lda f_t+1
    cmp #3
    bcs @a
    inc f_t+1
@a: jsr llamas
    jsr lanza_fuera
    jsr guion
    lda f_t+1               ; el General, mientras quede algo de él
    bne @libre
    lda f_t
    cmp #T_FUERA
    bcs @libre
    jsr gen_carga
    jsr gen_dibuja
    jsr ceniza
    jmp @efectos
@libre:                     ; sus sprites, libres
    ldx #SLOT_G
@o: ldy x5,x
    lda #SPR_OFF
    sta OAM_Y,y
    inx
    cpx #NSPR
    bcc @o
@efectos:
    lda #SLOT_G
    sta f_s
    jsr lanza
    jsr mascara
    jsr geiseres
    jsr brasas
    jsr camina
    rts
.endproc

; f_t >= X (bajo) con f_t+1 = 0: igual -> Z.
.proc guion
    lda f_t+1
    bne @r
    lda f_t
    cmp #T_GRITA
    bne @1
    lda #G_GUARDIA
    sta g_p
    lda #40
    jsr vid_tiembla
    lda #FX_IMPACTO
    jmp snd_play
@1: cmp #T_ROMPE
    bne @2
    lda #G_ATURDIDO
    sta g_p
    lda #3
    sta fl_on
    lda #24
    jsr vid_tiembla
    lda #FX_GOLPE
    jmp snd_play
@2: cmp #T_CENIZA
    bne @3
    lda #60
    jsr vid_tiembla
    lda #FX_MUERE
    jmp snd_play
@3: cmp #T_GEISER
    bne @4
    lda #2
    sta fl_on
    lda #64
    jsr vid_tiembla
    lda #FX_IMPACTO
    jmp snd_play
@4: cmp #T_GRITA
    bcs @r
    and #15                 ; de rodillas: latidos
    bne @r
    lda #6
    jsr vid_tiembla
    lda #FX_GOLPE
    jmp snd_play
@r: rts
.endproc

; La ceniza: borra los patrones del General fila a fila, de arriba abajo, y
; esconde los sprites que ya no tienen nada.
.proc ceniza
    lda f_t+1
    bne @r
    lda f_t
    cmp #T_CENIZA
    bcc @r
    sbc #T_CENIZA
    clc
    adc #CORTE_0
    sta f_corte
    ldx #SLOT_G
@s: stx f_x
    ldy x5,x
    lda OAM_Y,y
    cmp #SPR_OFF
    bcs @n
    lda f_corte
    sec
    sbc OAM_Y,y
    bcc @n                  ; aún entero
    cmp #8
    bcc @fila
    lda #SPR_OFF
    sta OAM_Y,y
    bne @n
@fila:
    sta f_k                 ; la fila
    lda OAM_T,y             ; patrón * 8 + fila, plano 0 y 1
    tax
    asl
    asl
    asl
    ora f_k
    sta VID_ADDR_LO
    txa
    lsr
    lsr
    lsr
    lsr
    lsr
    ora #AREA_SPAT0
    sta VID_ADDR_HI
    ldx #0
    stx VID_DATA
    ora #$20
    sta VID_ADDR_HI
    lda #0
    sta VID_DATA
@n: ldx f_x
    inx
    cpx #NSPR
    bcc @s
@r: rts
.endproc

; A/Y = la lista, en (f_dx, f_dy), en el siguiente sprite libre desde f_s.
.proc dib
    sta @l0+1
    sty @l0+2
    sta @l1+1
    sty @l1+2
    sta @l2+1
    sty @l2+2
    sta @l3+1
    sty @l3+2
    ldy #0
@s:
@l0: lda $FFFF,y
    cmp #$80
    beq @r
    sta f_d
@busca:
    ldx f_s
    cpx #NSPR
    bcs @r
    inc f_s
    lda x5,x
    tax
    lda OAM_Y,x
    cmp #SPR_OFF
    bcc @busca
    lda f_dx
    clc
    adc f_d
    sta OAM_X,x
    lda f_dx+1              ; (hay 320 de ancho: el bit 8, en los flags)
    adc #0
    and #1
    sta f_d
    iny
@l1: lda $FFFF,y
    clc
    adc f_dy
    sta OAM_Y,x
    iny
@l2: lda $FFFF,y
    pha
    lda f_d
    beq @f
    lda #SPR_X8
@f: sta f_d
    pla
    ora f_d
    sta OAM_F,x
    iny
@l3: lda $FFFF,y
    sta OAM_T,x
    lda #0
    sta OAM_SHADOW+4,x
    iny
    bne @s
@r: rts
.endproc

; A (con signo) + g_x -> f_dx.
.proc junto_a_g
    ldy #0
    cmp #$80
    bcc @p
    dey
@p: clc
    adc g_x
    sta f_dx
    tya
    adc g_x+1
    sta f_dx+1
    rts
.endproc

; La Lanza: atravesada en el pecho; cuando la ceniza la suelta, cae de pie.
.proc lanza
    lda f_coge
    bne @r
    lda f_t+1
    bne @suelo
    lda f_t
    cmp #176
    bcs @cae
    ; en el pecho: el asta sale hacia el lado de Yara
    lda #168
    sta f_dy
    lda g_mi
    bne @der
    lda #<-30
    jsr junto_a_g
    jmp @asta
@der:
    lda #6
    jsr junto_a_g
@asta:
    ldx #3
@u: stx f_x
    lda #<gf_asta
    ldy #>gf_asta
    jsr dib
    lda f_dx
    clc
    adc #8
    sta f_dx
    bcc @s
    inc f_dx+1
@s: ldx f_x
    dex
    bne @u
@r: rts
@cae:                       ; de 130 a 164 (la punta, hundida en la losa)
    sbc #176
    cmp #9
    bcs @toca
    asl
    asl                     ; 0, 4... 32
    bcc @c
@toca:
    lda f_lx
    bne @suelo
    inc f_lx                ; (llegó: el golpe)
    lda #12
    jsr vid_tiembla
    lda #FX_CLAVA
    jsr snd_play
@suelo:
    lda #36
@c: clc
    adc #128
    sta f_dy
    lda #<-4
    jsr junto_a_g
    lda #<gf_lanza
    ldy #>gf_lanza
    jmp dib
.endproc

; La máscara: dos mitades que saltan de su cara y quedan en el suelo.
.proc mascara
    lda f_t+1
    bne @quietas
    lda f_t
    cmp #T_ROMPE
    bcc @r
    sbc #T_ROMPE
    cmp #32
    bcc @v
@quietas:
    lda #32
@v: sta f_k                 ; 0..32
    lsr
    lsr                     ; altura: parábola de 0 a 0
    tay
    lda arco,y
    sta f_h
    lda f_k                 ; de la cabeza (SUELO-56) al suelo (SUELO-16)
    clc
    adc f_k
    lsr
    lsr
    lsr                     ; 0..8
    asl
    asl                     ; 0..32
    clc
    adc #SUELO-48
    sec
    sbc f_h
    sta f_dy
    lda f_dy
    sta f_h
    lda #<-16               ; la izquierda: hasta 48 px a la izquierda
    sec
    sbc f_k
    jsr junto_a_g
    lda #<gf_mascara
    ldy #>gf_mascara
    jsr dib
    lda f_h
    sta f_dy
    lda f_k
    jsr junto_a_g
    lda #<gf_mascara_der
    ldy #>gf_mascara_der
    jmp dib
@r: rts
.endproc
arco:   .byte 0, 14, 24, 30, 32, 30, 24, 14, 0

; Cuatro géiseres de lava, dos a cada lado, a destiempo.
.proc geiseres
    lda f_t+1
    bne @va
    lda f_t
    cmp #T_GEISER
    bcc @r
@va:
    ldx #3
@g: stx f_x
    lda f_t                 ; cada uno sube y baja cada 64 frames
    clc
    adc fase,x
    and #63
    lsr
    lsr
    tay
    lda alto,y
    beq @n
    sta f_k
    lda ge_xl,x
    sta f_dx
    lda ge_xh,x
    sta f_dx+1
    lda #SUELO-16
    sta f_dy
@s: dec f_k
    beq @top
    lda #<gf_chorro
    ldy #>gf_chorro
    jsr dib
    lda f_dy
    sec
    sbc #16
    sta f_dy
    jmp @s
@top:
    lda #<gf_espuma
    ldy #>gf_espuma
    jsr dib
@n: ldx f_x
    dex
    bpl @g
@r: rts
.endproc
alto:   .byte 2, 3, 4, 5, 6, 6, 5, 4, 3, 2, 0, 0, 0, 0, 0, 0
fase:   .byte 0, 40, 16, 52
ge_xl:  .byte <24, <72, <232, <280
ge_xh:  .byte >24, >72, >232, >280

; Brasas: mientras se deshace, suben de él; después, llueven.
.proc brasas
    lda f_t+1
    bne @llueve
    lda f_t
    cmp #8
    bcc @r
    cmp #T_CENIZA
    bcc @luz
    cmp #T_FUERA
    bcs @llueve
@luz:                       ; de rodillas: chispas que salen de su pecho; al deshacerse, del corte
    ldx #5
@b: stx f_x
    txa
    asl
    asl
    asl
    adc f_t
    and #31
    sta f_k                 ; edad 0..31
    lda f_t
    cmp #T_CENIZA
    bcc @pecho
    lda f_corte
    sec
    sbc f_k
    jmp @y
@pecho:
    lda #172
    sec
    sbc f_k
@y: sta f_dy
    lda f_x
    and #1
    bne @izq
    lda f_k
    lsr
    clc
    adc f_x
    jmp @x
@izq:
    lda f_k
    lsr
    clc
    adc f_x
    eor #$FF
@x: jsr junto_a_g
    jsr ascua
    ldx f_x
    dex
    bpl @b
@r: rts
@llueve:
    ldx #5
@c: stx f_x
    lda lluvia_x,x
    sta f_dx
    lda #0
    sta f_dx+1
    lda f_t
    asl
    clc
    adc lluvia_y,x
    and #127
    adc #40
    sta f_dy
    jsr ascua
    ldx f_x
    dex
    bpl @c
    rts
.endproc
lluvia_x: .byte 20, 62, 108, 150, 196, 244
lluvia_y: .byte 0, 80, 30, 110, 55, 15

; Una brasa (patrón 110, paleta 1) en el siguiente sprite libre.
.proc ascua
@busca:
    ldx f_s
    cpx #NSPR
    bcs @r
    inc f_s
    lda x5,x
    tax
    lda OAM_Y,x
    cmp #SPR_OFF
    bcc @busca
    lda f_dx+1
    and #1
    beq @f
    lda #SPR_X8
@f: ora #1
    sta OAM_F,x
    lda f_dx
    sta OAM_X,x
    lda f_dy
    sta OAM_Y,x
    lda #110
    sta OAM_T,x
    lda #0
    sta OAM_SHADOW+4,x
@r: rts
.endproc

; Yara va a por la Lanza; al llegar la toma y, un momento después, la frase.
.proc camina
    lda f_coge
    bne @tomada
    lda f_t+1               ; (T_ANDA pasa de 255)
    beq @r
    cmp #>T_ANDA
    bne @va
    lda f_t
    cmp #<T_ANDA
    bcc @r
@va:
    ldx #J_RIGHT
    lda g_x                 ; (g_x - 4) - (y_wx + 4)
    sec
    sbc #8
    sta f_k
    lda g_x+1
    sbc #0
    sta f_h
    lda f_k
    sec
    sbc y_wx
    sta f_k
    lda f_h
    sbc y_wx+1
    bpl @p
    ldx #J_LEFT
    eor #$FF
    sta f_h
    lda f_k
    eor #$FF
    sta f_k
    lda f_h
@p: bne @anda
    lda f_k
    cmp #8
    bcc @llega
@anda:
    stx cine_joy
@r: rts
@llega:
    lda #0
    sta cine_joy
    sta l_est               ; en la mano
    inc f_coge
    lda #2
    sta fl_on
    lda #FX_SELLO
    jmp snd_play
@tomada:
    lda f_coge
    cmp #60
    bcs @fin
    inc f_coge
    rts
@fin:
    lda f_ya
    bne @q
    inc f_ya
    jsr sal_inicia          ; la fanfarria y «EL IMPERIO HA CAIDO»
    lda #0
    sta y_oculta
@q: rts
.endproc

GENFIN_LISTAS

; (El estado va con el módulo: entra lo pone a cero.)
f_t:     .res 2             ; frames desde que cae
f_s:     .res 1             ; siguiente sprite libre
f_x:     .res 1
f_k:     .res 1
f_h:     .res 1
f_d:     .res 1
f_dx:    .res 2
f_dy:    .res 1
f_corte: .res 1
f_lx:    .res 1             ; la Lanza ya cayó
f_coge:  .res 1             ; 0 no la tiene; si no, frames desde que la tomó
f_ya:    .res 1
