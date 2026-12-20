; Lo que comparten la sala del General (sala.s) y su final (generalfin.s): la IRQ
; del cielo, las llamas y el dibujo del General. Cada módulo lleva su copia.
; El color de fondo (el cielo), en la línea que toca.
.proc irq_cielo
    pha
    txa
    pha
    lda #15
    sta VID_PAL_PTR
    ldx f_i
    lda fl_on               ; el destello del choque: el cielo, blanco (y luego casi)
    beq @n0
    cmp #2
    bcs @bl
    lda #$BB
    sta VID_PAL_LO
    lda #$0B
    bne @h
@bl:lda #$FF
    sta VID_PAL_LO
    lda #$0F
    bne @h
@n0:lda cielo5_lo,x
    sta VID_PAL_LO
    lda cielo5_hi,x
@h: sta VID_PAL_HI
    inx
    cpx #N_CIELO5
    bcc @n
    ldx #0
@n: stx f_i
    lda cielo5_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

; Las llamas: cada 8 frames un cuadro nuevo en las 16 celdas (tiles y atributos) de
; un brasero: el izquierdo cuando fl_t & 7 = 0, el derecho cuando es 4. Cuadros
; 0, 1, 2, 1 de llama_t / llama_a (cada uno, 32 celdas: 16 por brasero).
.proc llamas
    inc fl_t
    lda fl_t
    tax
    and #3
    bne @r
    txa
    and #4
    asl                     ; el grupo (4 -> 8 -> 16)
    asl
    sta fl_b
    txa
    lsr
    lsr
    lsr
    and #3
    tay
    lda fl_seq,y
    sta fl_o
    ldx #LL_GRUPO-1
@c: txa
    clc
    adc fl_b
    sta fl_y
    tax                     ; X = celda; la dirección y el cuadro
    lda llama_lo,x
    sta v_lo
    lda llama_hi,x
    sta v_hi
    lda fl_y
    clc
    adc fl_o
    tay
    lda llama_t,y
    jsr vq_put              ; (destruye Y)
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    lda fl_y
    clc
    adc fl_o
    tay
    lda llama_a,y
    jsr vq_put
    lda fl_y
    sec
    sbc fl_b
    tax
    dex
    bpl @c
@r: rts
.endproc

; El puerto de la PSRAM en el trozo A (pose), patrón X (el 40 es la colocación).
.proc g_ptr
    sta gt0
    txa
    lsr
    lsr
    lsr
    lsr
    sta gt1
    lda gt0
    asl
    asl
    clc
    adc gt1
    sta gt1
    txa
    asl
    asl
    asl
    asl
    clc
    adc g_base
    sta PS_PTR0
    lda gt1
    adc g_base+1
    sta PS_PTR1
    lda #0
    adc g_base+2
    sta PS_PTR2
    rts
.endproc

.proc gen_carga
    lda g_l
    cmp #$FF
    bne @sigue
    lda g_p
    cmp g_c
    beq @r
    sta g_l                 ; empieza: primero la colocación, en el búfer que no se ve
    lda g_b
    eor #1
    sta g_ob
    lda g_l
    ldx #40
    jsr g_ptr
    ldx g_ob
    lda lay_off,x
    tax
    lda PS_DATA
    sta g_np
    sta lay,x
    inx
    lda PS_DATA
    sta lay,x
    asl
    asl
    sta gt0
    beq @z
@l: inx
    lda PS_DATA
    sta lay,x
    dec gt0
    bne @l
@z: lda #0
    sta g_k
@r: rts
@sigue:
    ldx g_k
    jsr g_ptr
    lda #G_TROZO
    sta gt2
@p: lda g_k
    cmp g_np
    bcs @listo
    ldx g_ob
    clc
    adc buf_base,x
    jsr vid_spat_ps         ; (destruye X e Y)
    inc g_k
    dec gt2
    bne @p
    rts
@listo:
    lda g_ob                ; entera: ya se ve
    sta g_b
    lda g_l
    sta g_c
    lda #$FF
    sta g_l
    rts
.endproc

; Pone los sprites del General en la OAM sombra (X = g_x, línea del suelo = g_y).
.proc gen_dibuja
    lda g_c
    cmp #$FF
    bne @hay
    rts
@hay:
    ldx g_b
    lda buf_base,x
    sta gt4
    lda lay_off,x
    tax
    lda lay+1,x
    sta gt0                 ; sprites
    inx
    inx
    stx gt3                 ; la colocación del primero
    ldy #SLOT_G*5
@s: ldx gt3
    lda lay,x               ; dx, con signo
    sty gt5
    ldy g_mi
    beq @nm
    eor #$FF                ; (de espaldas: -dx - 8)
    sec
    sbc #7
@nm:ldy #0
    cmp #$80
    bcc @e
    dey
@e: clc
    adc g_x
    sta gt6
    tya
    adc g_x+1
    ldy gt5
    cmp #2                  ; fuera de la pantalla (hay 320 de ancho)
    bcs @off
    cmp #1
    beq @x8
    lda #0
    beq @pon
@x8:lda #SPR_X8
@pon:
    ora lay+2,x
    eor g_mf
    sta OAM_SHADOW+3,y
    lda gt6
    sta OAM_SHADOW,y
    lda lay+1,x
    clc
    adc g_y
    sta OAM_SHADOW+1,y
    lda lay+3,x
    clc
    adc gt4
    sta OAM_SHADOW+2,y
    lda #0
    sta OAM_SHADOW+4,y
    beq @sig
@off:
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
@sig:
    lda gt3
    clc
    adc #4
    sta gt3
    tya
    clc
    adc #5
    tay
    dec gt0
    bne @s
@h: cpy #NSPR*5             ; los demás, apagados
    bcs @fuera
    lda #SPR_OFF
    sta OAM_SHADOW+1,y
    tya
    clc
    adc #5
    tay
    bne @h
@fuera:
    rts
.endproc

lay_off:   .byte 0, G_LAY
buf_base:  .byte G_PAT_A, G_PAT_B
fl_seq:    .byte 0, 32, 64, 32
llama_lo:  LLAMA_LO
llama_hi:  LLAMA_HI
llama_t:   LLAMA_T0
           LLAMA_T1
           LLAMA_T2
llama_a:   LLAMA_A0
           LLAMA_A1
           LLAMA_A2
cielo5_l:  CIELO5_LINEAS
cielo5_lo: CIELO5_LO
cielo5_hi: CIELO5_HI
