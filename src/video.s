; Única puerta a la VRAM (basado en DeathCanyon/src/video.s).
; La lógica encola (spr_*, vq_put, pq_put) y vid_flush vuelca las colas dentro
; del VBLANK: ahí sólo se copia, no se decide nada.
.include "hardware.s"
.include "gfx.inc"
.import col_t, col_p
.export vid_gfx, vid_anim, anim_liana
.export vid_init, vid_frame, vid_flush, spr_prepara, vq_put, pq_put, vid_celda, vid_col, vid_spat
.export spr_x, spr_xh, spr_y, spr_t, spr_f
.exportzp sc_x, tarde, v_lo, v_hi, vq_n, vp
.zeropage
ptr:     .res 2
sc_x:    .res 2             ; scroll X de la banda de juego (0-511)
tarde:   .res 1             ; frames con el vídeo fuera del VBLANK
l_t:     .res 1             ; (anima: frames y fase del hueco que se copia)
l_fase:  .res 1
an_p:    .res 2             ; su estructura
an_d:    .res 2             ; datos de la fase (plano 0)
an_e:    .res 2             ; y plano 1
an_n:    .res 1
an_lo:   .res 1
an_hi:   .res 1
v_lo:    .res 1
v_hi:    .res 1
v_a:     .res 1
oq_n:    .res 1             ; bytes de OAM pendientes (máx. 128)
vq_n:    .res 1             ; celdas pendientes (máx. VQ_MAX)
pq_n:    .res 1             ; colores pendientes
t0:      .res 1
vp:      .res 2             ; origen de vid_spat
.bss
; Lo que la lógica quiere ver. spr_xh = bit 8 de X (0/1); spr_f sin ese bit.
spr_x:  .res NSPR
spr_xh: .res NSPR
spr_y:  .res NSPR
spr_t:  .res NSPR
spr_f:  .res NSPR
; Lo que hay en el OAM.
c_x:   .res NSPR
c_y:   .res NSPR
c_t:   .res NSPR
c_f:   .res NSPR
oq_a:  .res 128
oq_d:  .res 128
vq_lo: .res VQ_MAX
vq_hi: .res VQ_MAX
vq_d:  .res VQ_MAX
pq_e:  .res PQ_MAX
pq_l:  .res PQ_MAX
pq_h:  .res PQ_MAX
N_ANIM = 3                  ; huecos de tiles animados (0: liana o agua; 1-2: llamas)
s_on:   .res N_ANIM         ; 1 = en marcha
s_t:    .res N_ANIM         ; frames hasta su siguiente fase
s_fase: .res N_ANIM
s_plo:  .res N_ANIM         ; su estructura
s_phi:  .res N_ANIM
.code
; Escribe A en la celda v_lo/v_hi ahora mismo (arranque, no en el frame).
.proc vid_celda
    sta v_a
    lda v_lo
    sta VID_ADDR_LO
    lda v_hi
    sta VID_ADDR_HI
    lda v_a
    sta VID_DATA
    rts
.endproc

; Encola A para la celda v_lo/v_hi. Destruye Y. Con la cola llena, descarta.
.proc vq_put
    ldy vq_n
    cpy #VQ_MAX
    bcs @fin
    sta vq_d,y
    lda v_lo
    sta vq_lo,y
    lda v_hi
    sta vq_hi,y
    inc vq_n
@fin:
    rts
.endproc

; Encola un color: Y = entrada, X = byte bajo, A = byte alto.
.proc pq_put
    sta v_a
    tya
    ldy pq_n
    cpy #PQ_MAX
    bcs @fin
    sta pq_e,y
    txa
    sta pq_l,y
    lda v_a
    sta pq_h,y
    inc pq_n
@fin:
    rts
.endproc

.proc vid_init
    lda #0                  ; sin tiles animados hasta vid_anim
    sta s_on
    sta s_on+1
    sta s_on+2
@r: lda VID_STATUS
    and #ST_READY
    beq @r
    lda #3                  ; la fuente se pinta con el color 3
    sta VID_FONT
    sta VID_SETUP
@b: lda VID_SETUP_ST
    and #$01
    bne @b
@s: lda VID_STATUS
    and #ST_READY
    beq @s
    lda #<pal_carga         ; paleta mínima para la pantalla de carga
    sta ptr
    lda #>pal_carga
    sta ptr+1
    jsr paletas
    jmp sprites
.endproc

; Patrones y paletas desde la RAM (A/X = W1.CHR leído de la SD): entradas de
; tipo (0 fondo, 1 sprite), índice y 16 bytes hasta $FF; después, paletas
; (entrada, bajo, alto) hasta $FF. Fuera del juego: la pantalla de carga no
; usa estos patrones.
.proc vid_gfx
    sta ptr
    stx ptr+1
@pat:
    ldy #0
    lda (ptr),y             ; 0 fondo, 1 sprite, $FF fin
    bmi @oam
    beq @fondo
    lda #AREA_SPAT0-AREA_PAT0
@fondo:
    ora #AREA_PAT0          ; $80 fondo, $C8 sprite
    sta t0
    iny
    lda (ptr),y
    pha
    asl
    asl
    asl
    sta v_lo                ; índice*8
    pla
    lsr
    lsr
    lsr
    lsr
    lsr
    ora t0
    sta v_hi
    ldx #8
@fila:
    iny                     ; plano 0: bytes 2..9
    lda (ptr),y
    jsr vid_celda
    lda v_hi
    ora #$20
    sta v_hi
    tya
    clc
    adc #8                  ; plano 1: bytes 10..17
    tay
    lda (ptr),y
    jsr vid_celda
    tya
    sec
    sbc #8
    tay
    lda v_hi
    and #$DF
    sta v_hi
    inc v_lo
    dex
    bne @fila
    lda ptr
    clc
    adc #18
    sta ptr
    bcc @pat
    inc ptr+1
    bne @pat
@oam:
    inc ptr                 ; tras el $FF, las paletas
    bne paletas
    inc ptr+1
.endproc                    ; (sigue)

; Paletas desde ptr: entrada, bajo, alto; $FF = fin.
.proc paletas
    ldy #0
@p: lda (ptr),y
    cmp #$FF
    beq @fin
    sta VID_PAL_PTR
    iny
    lda (ptr),y
    sta VID_PAL_LO
    iny
    lda (ptr),y
    sta VID_PAL_HI
    iny
    bne @p
@fin:
    rts
.endproc

; Sprites apagados y registros de scroll y bandas (resto de vid_init).
.proc sprites
    ldx #NSPR-1             ; sprites apagados: deseado y caché iguales
@c: lda #0
    sta spr_x,x
    sta spr_xh,x
    sta spr_t,x
    sta spr_f,x
    sta c_x,x
    sta c_t,x
    sta c_f,x
    lda #SPR_OFF
    sta spr_y,x
    sta c_y,x
    dex
    bpl @c
    lda #AREA_OAM
    sta VID_ADDR_HI
    ldy #0
@o: ldx #0
@campo:
    sty VID_ADDR_LO
    lda #0
    cpx #1
    bne @w
    lda #SPR_OFF
@w: sta VID_DATA
    iny
    inx
    cpx #5
    bne @campo
    cpy #NSPR*5
    bne @o
    lda #0
    sta oq_n
    sta vq_n
    sta pq_n
    sta tarde
    sta sc_x
    sta sc_x+1
    sta VID_SX_LO
    sta VID_SX_HI
    sta VID_SY_LO
    sta VID_SY_HI
    sta VID_B2X_LO          ; HUD: banda superior quieta en (0,0)
    sta VID_B2X_HI
    sta VID_B2Y_LO
    sta VID_B2Y_HI
    lda #LINEA_HUD
    sta VID_LINE0
    lda #$FF                ; sin banda inferior
    sta VID_LINE1
    rts
.endproc

.rodata
; f2 color 3 (texto) y el fondo, para «CARGANDO» antes de leer W1.CHR.
pal_carga: .byte PAL_TEXTO * 4 + 3, $DB, $0E, 15, $11, $00, $FF
.code

; Compara lo deseado con el OAM y encola las diferencias. Fuera del VBLANK.
; CAMPO_A compara el valor que ya está en A.
.macro CAMPO_A cache, despl
    .local igual
    cmp cache,x
    beq igual
    sta cache,x
    sta oq_d,y
    lda t0
    .if despl > 0
    clc
    adc #despl
    .endif
    sta oq_a,y
    iny
igual:
.endmacro
.macro CAMPO quiero, cache, despl
    lda quiero,x
    CAMPO_A cache, despl
.endmacro
.proc spr_prepara
    ldx #0
    stx t0
    ldy #0
bucle:
    CAMPO spr_x, c_x, 0
    CAMPO spr_y, c_y, 1
    CAMPO spr_t, c_t, 2
    lda spr_xh,x            ; el bit 8 de X va en FLAGS(2)
    beq @x8
    lda #SPR_X8
@x8:
    ora spr_f,x
    CAMPO_A c_f, 3
    lda t0
    clc
    adc #5
    sta t0
    inx
    cpx #NSPR
    bne bucle
    sty oq_n
    rts
.endproc

; Espera el comienzo de un VBLANK (si ya se está dentro, el siguiente).
.proc vid_frame
@f: bit VID_STATUS
    bmi @f
@i: bit VID_STATUS
    bpl @i
    rts
.endproc

.proc vid_flush
    lda sc_x                ; scroll primero: es lo que más se nota tarde
    sta VID_SX_LO
    lda sc_x+1
    and #$01
    sta VID_SX_HI
    ldx oq_n
    beq @celdas
    lda #AREA_OAM
    sta VID_ADDR_HI
@o: lda oq_a-1,x
    sta VID_ADDR_LO
    lda oq_d-1,x
    sta VID_DATA
    dex
    bne @o
    stx oq_n
@celdas:
    ldx pq_n
    beq @c0
@p: lda pq_e-1,x
    sta VID_PAL_PTR
    lda pq_l-1,x
    sta VID_PAL_LO
    lda pq_h-1,x
    sta VID_PAL_HI
    dex
    bne @p
    stx pq_n
@c0:
    ldx #0
@c: cpx vq_n
    beq @fin
    lda vq_lo,x
    sta VID_ADDR_LO
    lda vq_hi,x
    sta VID_ADDR_HI
    lda vq_d,x
    sta VID_DATA
    inx
    bne @c
@fin:
    lda #0
    sta vq_n
    ldx #0                  ; tiles animados: como mucho una copia por
@an:                        ; VBLANK (los demás esperan al siguiente)
    lda s_on,x
    beq @sig
    dec s_t,x
    bne @sig
    jsr anima_x
    jmp @tarde
@sig:
    inx
    cpx #N_ANIM
    bne @an
@tarde:
    bit VID_STATUS
    bmi @ok
    inc tarde
@ok:
    rts
.endproc

; Tiles animados (lianas, el agua del mapa, las llamas de la aldea): A/X =
; su estructura (tools/tiles_anim.py): tile, bytes por plano, fases
; (potencia de 2), frames por fase y una palabra por fase con sus datos;
; Y = hueco (0-2). vid_init los apaga (fuera de su pantalla esos tiles son
; otros). Los huecos empiezan desfasados para no copiar en el mismo VBLANK.
.proc vid_anim
    sta s_plo,y
    txa
    sta s_phi,y
    lda #1
    sta s_on,y
    tya
    asl
    adc #1
    sta s_t,y
    lda #0
    sta s_fase,y
    rts
.endproc

; La fase siguiente del hueco X (desde el volcado).
.proc anima_x
    lda s_plo,x
    sta an_p
    lda s_phi,x
    sta an_p+1
    lda s_fase,x
    sta l_fase
    txa
    pha
    jsr anima
    pla
    tax
    lda l_fase
    sta s_fase,x
    lda l_t
    sta s_t,x
    rts
.endproc

; La fase siguiente, en los patrones (se ven: sólo dentro del VBLANK).
; ~40 ciclos por byte: 16 de la liana ~190 µs, 24 del agua ~290 µs.
.proc anima
    ldy #3                  ; frames hasta la siguiente
    lda (an_p),y
    sta l_t
    dey                     ; fase siguiente (fases - 1 es la máscara)
    inc l_fase
    lda (an_p),y
    sec
    sbc #1
    and l_fase
    sta l_fase
    asl                     ; su puntero: 4 + 2 * fase
    clc
    adc #4
    tay
    lda (an_p),y
    sta an_d
    iny
    lda (an_p),y
    sta an_d+1
    ldy #1                  ; n: plano 1 en an_d + n
    lda (an_p),y
    sta an_n
    clc
    adc an_d
    sta an_e
    lda an_d+1
    adc #0
    sta an_e+1
    dey                     ; dirección: tile * 8
    lda (an_p),y
    pha
    asl
    asl
    asl
    sta an_lo
    pla
    lsr
    lsr
    lsr
    lsr
    lsr
    ora #AREA_PAT0
    sta an_hi
@f: tya
    clc
    adc an_lo
    sta VID_ADDR_LO
    lda an_hi
    sta VID_ADDR_HI
    lda (an_d),y
    sta VID_DATA
    lda an_hi
    ora #$20                ; plano 1
    sta VID_ADDR_HI
    lda (an_e),y
    sta VID_DATA
    iny
    cpy an_n
    bne @f
    rts
.endproc

.rodata
.include "liana.inc"        ; anim_liana
.code


; Escribe ya col_t/col_p en la columna A (0-63) del tilemap, filas 3-28.
; Sin cola: sólo para columnas que no se ven (anillo del scroll) o antes de
; mostrar la pantalla. ~26 x 2 escrituras.
.proc vid_col
    ora #F_JUEGO*64 & $FF   ; fila 3 = 192 + columna
    sta v_lo
    lda #(F_JUEGO*64) >> 8
    sta v_hi
    ldx #0
@f: lda v_lo
    sta VID_ADDR_LO
    lda v_hi
    sta VID_ADDR_HI
    lda col_t,x
    sta VID_DATA
    lda v_hi
    ora #AREA_ATTR
    sta VID_ADDR_HI
    lda col_p,x
    sta VID_DATA
    lda v_lo                ; siguiente fila: +64
    clc
    adc #64
    sta v_lo
    bcc @n
    inc v_hi
@n: inx
    cpx #F_JUEGO_FIN-F_JUEGO+1
    bne @f
    rts
.endproc

; Escribe ya el patrón de sprite A (0-63) con los 16 bytes de (vp): 8 del
; plano 0 y 8 del plano 1. Sin cola: sólo para patrones que ningún sprite está
; usando (doble búfer de anim.s). Destruye X e Y.
.proc vid_spat
    tax
    asl
    asl
    asl
    sta v_lo                ; patrón * 8 (bits 7:0)
    txa
    lsr
    lsr
    lsr
    lsr
    lsr
    sta v_hi                ; bit 8 de la dirección
    ldy #0
@f: tya
    ora v_lo
    sta VID_ADDR_LO
    lda v_hi
    ora #AREA_SPAT0
    sta VID_ADDR_HI
    lda (vp),y
    sta VID_DATA
    lda v_hi
    ora #AREA_SPAT0+$20     ; plano 1
    sta VID_ADDR_HI
    tya
    clc
    adc #8
    tay
    lda (vp),y
    sta VID_DATA
    tya
    sec
    sbc #7                  ; siguiente fila
    tay
    cpy #8
    bne @f
    rts
.endproc
