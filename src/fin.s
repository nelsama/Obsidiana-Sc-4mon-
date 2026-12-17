; La animación final: módulo OVL10 (W36.OVL en el almacén), que carga.s copia a la
; ventana de la PSRAM (como los del mundo 3: niv_num = 6) y que main.s llama tras
; las cuatro páginas del final. Corre su propio bucle y vuelve al acabar. El arte,
; en tools/fin.py (a partir de tools/propuesta_fin.py).
;
; Pantalla entera, sin HUD: un mapa de 64 x 30 tiles (FIN.SKY) con tres franjas de
; scroll por línea (la tabla X, la misma del mundo 3): el cielo (líneas 0-87, cam/8),
; la selva y la cascada (88-135, cam/3) y la aldea (136-239, cam). El cielo es el
; color de fondo (entrada 15) y cambia por IRQ cada pocas líneas.
;
; Fase 2 (2026-12-17): el fondo quieto en su primer estado y la cámara. Faltan los
; tiles que cambian (el sol, la cascada, las llamas), los sprites, FIN y la música.
.include "hardware.s"
.include "fin.inc"
.import abre, vid_gfx, vid_celda, vid_init, vid_frame, vid_flush, spr_prepara
.import vid_negro, vid_fundido, franja, v_w3, snd_frame, input_read
.importzp v_lo, v_hi, joy_new

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_CELDAS  = 64 * 30
CAM_MAX   = 192             ; hasta dónde se mueve la cámara
F_ARRANCA = 48              ; frames quieta (8 cuadros de 6) antes de moverse
F_FIN     = 900             ; y cuándo acaba (15 s)

.segment "OVL10J"
    jmp fin_entra           ; W3_ENTRA
    jmp fin_frame           ; W3_FRAME: la tabla de scroll, tras cada VBLANK

.segment "OVL10"
.proc fin_entra
    jsr vid_negro
    jsr vid_init
    lda #<n_chr
    ldx #>n_chr
    jsr abre
    jsr vid_gfx             ; los patrones de los dos bancos y las paletas
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    lda #0                  ; los 1920 tiles y, detrás, sus atributos
    jsr celdas
    lda #AREA_ATTR
    jsr celdas
    lda #0                  ; las tablas X e Y, las 240 líneas a 0
    sta LS_LINE
    ldx #240
    stx LS_COUNT
    sta LS_LO
    sta LS_HI               ; (la X)
    sta LS_LINE
    ldx #$80
    stx LS_HI               ; (la Y)
    ldx #1
    stx LS_COUNT
    ldx #3
    stx LS_CTRL             ; X e Y por línea
    lda #0
    sta f_i
    sta f_f
    sta f_f+1
    sta f_x0
    sta f_x0+1
    sta f_x1
    sta f_x1+1
    sta f_x2
    sta f_x2+1
    lda #3
    sta f_c3
    lda #8
    sta f_c8
    jsr fin_frame
    sei
    lda #<irq_cielo
    sta IRQ_VEC
    lda #>irq_cielo
    sta IRQ_VEC+1
    lda #15                 ; el cielo de arriba
    sta VID_PAL_PTR
    lda #<CIELO_0
    sta VID_PAL_LO
    lda #>CIELO_0
    sta VID_PAL_HI
    lda cielo_l
    sta IRQ_LINEA
    lda #$03                ; fuera lo pendiente
    sta IRQ_STAT
    lda #IRQ_DE_LINEA
    sta IRQ_CTRL
    lda #$80
    sta v_w3
    cli
    lda #0                  ; a la vista
    ldx #2
    jsr vid_fundido
@bucle:
    jsr spr_prepara
    jsr vid_frame
    jsr vid_flush           ; (y fin_frame: el scroll)
    jsr snd_frame
    jsr input_read
    jsr avanza
    lda joy_new
    and #J_FIRE
    bne @fin
    lda f_f+1
    cmp #>F_FIN
    bcc @bucle
    lda f_f
    cmp #<F_FIN
    bcc @bucle
@fin:
    jsr vid_negro
    sei
    lda #0                  ; la IRQ del cielo y la tabla de scroll, fuera
    sta IRQ_CTRL
    sta v_w3
    sta LS_CTRL
    cli
    rts
.endproc

; N_CELDAS celdas desde la fila 0: A = 0 los tiles, AREA_ATTR los atributos.
.proc celdas
    sta v_hi
    lda #0
    sta v_lo
    ldy #<N_CELDAS          ; (128) y X páginas más
    ldx #>N_CELDAS + 1
@c: lda PS_DATA
    jsr vid_celda
    inc v_lo
    bne @s
    inc v_hi
@s: dey
    bne @c
    dex
    bne @c
    rts
.endproc

; Un frame de la película: la cámara avanza medio píxel por frame (3 por cuadro de
; 6) desde F_ARRANCA hasta CAM_MAX. x2 = cam, x1 = cam / 3 y x0 = cam / 8.
.proc avanza
    inc f_f
    bne @n
    inc f_f+1
@n: lda f_f+1
    bne @mueve
    lda f_f
    cmp #F_ARRANCA
    bcc @r
@mueve:
    lda f_f
    and #1
    bne @r
    lda f_x2+1
    bne @r
    lda f_x2
    cmp #CAM_MAX
    bcs @r
    inc f_x2
    dec f_c3
    bne @m8
    lda #3
    sta f_c3
    inc f_x1
@m8:dec f_c8
    bne @r
    lda #8
    sta f_c8
    inc f_x0
@r: rts
.endproc

; Dentro del VBLANK (vid_flush): la tabla X, por delante del haz.
.proc fin_frame
    lda #0
    sta LS_LINE
    ldx f_x0
    ldy f_x0+1
    lda #88 / 8
    jsr franja
    ldx f_x1
    ldy f_x1+1
    lda #48 / 8
    jsr franja
    ldx f_x2
    ldy f_x2+1
    lda #104 / 8
    jmp franja
.endproc

; El color de fondo (el cielo), en la línea que toca.
.proc irq_cielo
    pha
    txa
    pha
    lda #15
    sta VID_PAL_PTR
    ldx f_i
    lda cielo_lo,x
    sta VID_PAL_LO
    lda cielo_hi,x
    sta VID_PAL_HI
    inx
    cpx #N_CIELO
    bcc @n
    ldx #0
@n: stx f_i
    lda cielo_l,x
    sta IRQ_LINEA
    lda #IRQ_DE_LINEA
    sta IRQ_STAT
    pla
    tax
    pla
    rti
.endproc

cielo_l:  CIELO_LINEAS
cielo_lo: CIELO_LO
cielo_hi: CIELO_HI
n_chr:    .byte "FIN.CHR", 0
n_sky:    .byte "FIN.SKY", 0

f_i:  .res 1                ; (IRQ) el próximo cambio del cielo
f_f:  .res 2                ; frames desde el principio
f_x0: .res 2                ; el scroll de cada franja
f_x1: .res 2
f_x2: .res 2
f_c3: .res 1                ; cuenta atrás hasta que x1 avanza (cada 3 de cam)
f_c8: .res 1                ; y x0 (cada 8)
