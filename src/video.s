; Única puerta a la VRAM (basado en DeathCanyon/src/video.s).
; La lógica encola (spr_*, vq_put, pq_put) y vid_flush vuelca las colas dentro
; del VBLANK: ahí sólo se copia, no se decide nada.
.include "hardware.s"
.include "gfx.inc"
.include "templo.inc"
.import col_t, col_p, snd_frame
.export vid_gfx, vid_anim, vid_w2, vid_sol, vid_tiembla
.import sol_ps
.importzp cam_x
.export vid_fade_ini, vid_fade, vid_fundido, vid_negro
.export vc_lo, vc_hi, vc_x, v_w3, onda, franja
.export vid_init, vid_frame, vid_flush, spr_prepara, vq_put, pq_put, vid_celda, vid_col, vid_spat_ps
.export x5, spr_so, spr_x8, vid_colores, vid_spat_i
.exportzp sc_x, tarde, v_lo, v_hi, vq_n, vp
.zeropage
ptr:     .res 2
sc_x:    .res 2             ; scroll X de la banda de juego (0-511)
tarde:   .res 1             ; frames con el vídeo fuera del VBLANK
l_t:     .res 1             ; (anima: frames y fase del hueco que se copia)
l_fase:  .res 1
an_p:    .res 3             ; su archivo en la PSRAM
an_n:    .res 1             ; filas
an_lo:   .res 1
an_hi:   .res 1
v_lo:    .res 1
v_hi:    .res 1
v_a:     .res 1
vq_n:    .res 1             ; celdas pendientes (máx. VQ_MAX)
pq_n:    .res 1             ; colores pendientes
t0:      .res 1
vp:      .res 2             ; temporal de anim_pon
v_n:     .res 1             ; (franja)
.bss
; Los sprites se escriben directo en la OAM sombra (OAM_X...). Auxiliares:
spr_so: .res 1             ; desplazamiento (5 x sprite) del que se escribe
fd_act: .res 1             ; fundido: nivel puesto en VID_FADE ($10 = a blanco)
fd_obj: .res 1             ; nivel al que va
fd_v:   .res 1             ; frames por paso
fd_c:   .res 1             ; frames hasta el siguiente paso
fd_vuel: .res 1            ; 1 = al llegar, vuelve a 0 (destello)
spr_x8: .res 1             ; su bit 8 de X, ya en su sitio de FLAGS (0 o SPR_X8)
vq_lo: .res VQ_MAX
vq_hi: .res VQ_MAX
vq_d:  .res VQ_MAX
pq_e:  .res PQ_MAX
pq_l:  .res PQ_MAX
pq_h:  .res PQ_MAX
N_ANIM = 4                  ; huecos de tiles animados (0: liana o agua; 1-2: llamas;
                            ; 3: el jade que flota)
s_on:   .res N_ANIM         ; 1 = en marcha
s_t:    .res N_ANIM         ; frames hasta su siguiente fase
s_fase: .res N_ANIM
s_b0:   .res N_ANIM         ; su archivo en la PSRAM (22 bits)
s_b1:   .res N_ANIM
s_b2:   .res N_ANIM
spat_buf: .res 16           ; vid_spat_ps: el patrón leído de la PSRAM
vc_lo:  .res 1              ; vid_col: dirección de la fila donde empieza y su
vc_hi:  .res 1              ; índice en col_t (mundo 1: fila 3; mundo 2: la 15)
vc_x:   .res 1
v_w2:   .res 1              ; 1 = mundo 2 en pantalla (cielo, tabla y sol)
v_w3:   .res 1              ; $80 = mundo 3 en pantalla (mundo3.s)
v_tiem: .res 1              ; frames de temblor del suelo que quedan
v_t:    .res 1              ; frames (nubes y onda del agua)
v_nub:  .res 2              ; deriva de las nubes
v_ucam: .res 2              ; cámara con que se escribió la tabla
v_q:    .res 2              ; cámara / 4
sol_k:  .res 1              ; recorte del sol que está en la VRAM
sol_b:  .res 1              ; y su búfer (0 / 2)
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
    sei                     ; la IRQ del cielo del mundo 3, fuera
    lda #0
    sta $D81E               ; IRQ_CTRL
    sta v_w3
    sta v_w2
    sta v_tiem
    sta LS_CTRL             ; sin tabla de scroll por línea
    sta vc_hi
    sta vc_x
    lda #(F_JUEGO*64) & $FF
    sta vc_lo
    lda #0                  ; sin tiles animados hasta vid_anim
    sta s_on
    sta s_on+1
    sta s_on+2
    sta s_on+3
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

; Patrones y paletas desde la PSRAM (el puerto ya apunta a un .CHR; fase PSRAM
; P4): entradas de tipo (0 fondo, 1 sprite, 2 fondo del banco 1), índice y 16
; bytes hasta $FF; después, paletas (entrada, bajo, alto) hasta $FF. Fuera del
; juego: la pantalla de carga no usa estos patrones.
.proc vid_gfx
@pat:
    lda PS_DATA             ; 0 fondo, 1 sprite, 2 banco 1, $FF fin
    bmi @pal
    beq @fondo
    lsr                     ; 1: C = 1 (sprite); 2: C = 0 (banco 1)
    lda #AREA_SPAT0-AREA_PAT0
    bcs @fondo
    lda #$10                ; $90: fondo, banco 1
@fondo:
    ora #AREA_PAT0          ; $80 fondo, $C8 sprite
    sta t0
    lda PS_DATA             ; índice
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
    ldy #0                  ; los 16 bytes: plano 0 y plano 1
@l: lda PS_DATA
    sta spat_buf,y
    iny
    cpy #16
    bne @l
    ldy #0
@fila:                      ; cada fila, sus dos planos seguidos
    lda spat_buf,y
    jsr vid_celda
    lda v_hi
    ora #$20
    sta v_hi
    lda spat_buf+8,y
    jsr vid_celda
    lda v_hi
    and #$DF
    sta v_hi
    inc v_lo
    iny
    cpy #8
    bne @fila
    beq @pat
@pal:
    lda PS_DATA             ; entrada, bajo, alto; $FF = fin
    cmp #$FF
    beq @fin
    sta VID_PAL_PTR
    lda PS_DATA
    sta VID_PAL_LO
    lda PS_DATA
    sta VID_PAL_HI
    jmp @pal
@fin:
    rts
.endproc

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

; 3 colores seguidos desde la entrada Y de las paletas (A/X: bajo y alto de
; cada uno). Sólo en el VBLANK (el destello de la pantalla de carga).
.proc vid_colores
    sta ptr
    stx ptr+1
    sty VID_PAL_PTR
    ldy #0
@c: lda (ptr),y
    sta VID_PAL_LO
    iny
    lda (ptr),y
    sta VID_PAL_HI          ; (y PAL_PTR + 1)
    iny
    cpy #6
    bne @c
    rts
.endproc

; Sprites apagados y registros de scroll y bandas (resto de vid_init).
.proc sprites
    ldx #NSPR-1             ; sprites apagados
@c: ldy x5,x
    lda #0
    sta OAM_X,y
    sta OAM_T,y
    sta OAM_F,y
    sta OAM_SHADOW+4,y      ; COLL
    lda #SPR_OFF
    sta OAM_Y,y
    dex
    bpl @c
    jsr spr_prepara         ; (la sombra, entera, y su copia al OAM)
    lda #0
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
    ldx #15*5               ; y los sprites 32-47 (las brasas del mundo 3)
@b: lda #SPR_OFF
    sta OAM_Y + 32*5,x
    txa
    sec
    sbc #5
    tax
    bcs @b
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

; Pide la copia de la OAM sombra al OAM: el vídeo la hace entera y de golpe al
; empezar el próximo VBLANK, así que esto va fuera de él y no hay cola ni caché.
; (La lógica ya escribió la sombra directamente.)
.proc spr_prepara
    sta OAM_COMMIT          ; (cualquier valor)
    rts
.endproc

.rodata
; 5 x n: desplazamiento del sprite n en la OAM sombra.
x5: .repeat NSPR, i
    .byte i * 5
    .endrepeat
.code

; A = frames de temblor del suelo (la banda de juego se sacude en X).
.proc vid_tiembla
    sta v_tiem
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
    ldx #N_ANIM-1           ; tiles animados: todos cuentan sus frames, pero
@an:                        ; como mucho se copia uno por VBLANK (los demás,
    lda s_t,x               ; en el siguiente)
    beq @sig
    dec s_t,x
@sig:
    dex
    bpl @an
    ldx #0
@co:lda s_on,x
    beq @no
    lda s_t,x
    bne @no
    jsr anima_x
    jmp @tarde
@no:inx
    cpx #N_ANIM
    bne @co
@tarde:
    jsr fade_tick
    bit VID_STATUS
    bmi @ok
    inc tarde
@ok:
    lda v_w2                ; mundo 2: la tabla, por delante del haz (no
    beq @w3                 ; cuenta para «tarde»: puede acabar tras el VBLANK)
    jmp lineas
@w3:bit v_w3                ; mundo 3: la suya (en la ventana)
    bpl @r
    jmp W3_FRAME
@r: rts
.endproc

; Fundido (VID_FADE, $D825): el hardware lo aplica en el VBLANK siguiente. Un
; paso por vid_flush, cada fd_v frames. Los niveles van de 0 (normal) a 15
; (negro, o blanco con el bit 4); de un color al otro se pasa siempre por 0.
; Reset: negro (la primera pantalla se dibuja a oscuras).
.proc vid_fade_ini
    lda #15
    sta fd_act
    sta fd_obj
    sta VID_FADE
    lda #0
    sta fd_vuel
    rts
.endproc

; A = nivel al que ir, X = frames por paso (>= 1), Y = 1: al llegar, vuelve a 0
; (destello; entonces A es el color: $1F blanco).
.proc vid_fade
    sta fd_obj
    stx fd_v
    lda #1
    sta fd_c                ; el primer paso, ya
    sty fd_vuel
    rts
.endproc

.proc fade_tick
    lda fd_act
    cmp fd_obj
    bne @mueve
    lda fd_vuel
    beq @r
    lda #0                  ; llegó: ahora de vuelta a la imagen normal
    sta fd_vuel
    sta fd_obj
    lda #1
    sta fd_c
@r: rts
@mueve:
    dec fd_c
    bne @r
    lda fd_v
    sta fd_c
    lda fd_act
    beq @sube0
    eor fd_obj
    and #$10
    bne @baja               ; otro color: primero a 0
    lda fd_act              ; (del mismo color: comparar es comparar los niveles)
    cmp fd_obj
    bcc @sube
@baja:
    dec fd_act
    lda fd_act
    and #$0F
    bne @pon
    sta fd_act              ; (sin el bit del blanco)
    beq @pon
@sube0:
    lda fd_obj
    and #$10
    ora #1
    sta fd_act
    bne @pon
@sube:
    inc fd_act
@pon:
    lda fd_act
    sta VID_FADE
    rts
.endproc

; ------------------------------------------------------------- mundo 2 -----
; Al entrar en un nivel del templo (a oscuras, tras W2.CHR, con el puerto en
; W2.SKY): el cielo en las filas 3-14, el agua de la fila 29, el HUD opaco, el
; nivel desde la fila 15 (las filas 0-5 del nivel son aire) y la tabla de
; scroll por línea. vid_init lo deshace todo.
.proc vid_w2
    lda #0                  ; los tiles del cielo...
    jsr area_cielo
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area_cielo
    ldx #63                 ; fila 29: agua honda
@a: txa
    clc
    adc #(29*64) & $FF
    sta v_lo
    lda #(29*64) >> 8
    sta v_hi
    txa
    lsr
    lda #T_HONDA0
    bcc @t
    lda #T_HONDA1
@t: jsr vid_celda
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    lda #3
    jsr vid_celda
    dex
    bpl @a
    ldx #0                  ; HUD (filas 0-2): espacios con fondo (opacos)
@h: stx v_lo
    lda #0
    sta v_hi
    lda #' '
    jsr vid_celda
    lda #AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vid_celda
    inx
    cpx #3*64
    bne @h
    lda #(15*64) & $FF      ; el nivel, desde la fila 15 (col_t desde la 12)
    sta vc_lo
    lda #(15*64) >> 8
    sta vc_hi
    lda #12
    sta vc_x
    lda #0
    sta LS_LINE
    ldx #240                ; las 240 líneas a 0 con una escritura (LS_COUNT)
    stx LS_COUNT
    sta LS_LO
    sta LS_HI
    ldx #1
    stx LS_COUNT
    sta v_t
    sta v_nub
    sta v_nub+1
    sta sol_b
    lda #$FF
    sta v_ucam+1
    sta sol_k
    lda #1
    sta LS_CTRL
    sta v_w2
    rts
.endproc

; 768 bytes del puerto a las filas 3-14 del área A.
.proc area_cielo
    sta v_hi
    lda #(3*64) & $FF
    sta v_lo
    ldx #3
    ldy #0
@c: lda PS_DATA
    jsr vid_celda
    inc v_lo
    bne @s
    inc v_hi
@s: iny
    bne @c
    dex
    bne @c
    rts
.endproc

; La tabla X (el HUD, líneas 0-23, a 0): 24-39 las nubes (cam/8 y deriva),
; 40-119 el cielo (cam/4), 120-223 el juego (cam) y 224-239 el agua, que
; tiembla (cam + onda). Las franjas sólo se reescriben si algo se mueve.
.proc lineas
    inc v_t
    lda v_t
    and #7
    bne @c
    inc v_nub
    bne @todo
    inc v_nub+1
    jmp @todo
@c: lda v_tiem            ; temblor: se reescribe cada frame (y una más al acabar)
    beq @s
    dec v_tiem
    jmp @todo
@s: lda cam_x
    cmp v_ucam
    bne @todo
    lda cam_x+1
    cmp v_ucam+1
    beq @agua
@todo:
    lda cam_x
    sta v_ucam
    lda cam_x+1
    sta v_ucam+1
    lsr
    sta v_q+1
    lda cam_x
    ror
    lsr v_q+1
    ror
    sta v_q                 ; cam / 4
    lda #24
    sta LS_LINE
    lda v_q+1
    lsr
    tay
    lda v_q
    ror                     ; cam / 8 + deriva
    clc
    adc v_nub
    tax
    tya
    adc v_nub+1
    and #$07
    tay
    lda #16/8
    jsr franja
    ldx v_q
    ldy v_q+1
    lda #80/8
    jsr franja
    lda v_tiem              ; el suelo tiembla: +-1..5 px, alternando y a menos
    clc
    adc #3
    lsr
    lsr
    sta t0
    lda v_tiem
    lsr
    bcc @mas
    lda #0
    sec
    sbc t0
    sta t0
@mas:
    lda t0                  ; (con signo)
    clc
    adc cam_x
    tax
    lda t0
    and #$80
    beq @pos
    lda #$FF
@pos:
    adc cam_x+1
    bpl @tv
    ldx #0                  ; (en el borde izquierdo no se pasa de 0)
    lda #0
@tv:and #$07
    tay
    lda #104/8
    jsr franja
@agua:
    lda #224
    sta LS_LINE
    lda v_t
    lsr
    lsr
    and #31
    tax
    ldy #16
@w: lda cam_x
    clc
    adc onda,x
    sta t0
    lda onda,x
    and #$80                ; signo
    beq @p
    lda #$FF
@p: adc cam_x+1
    bpl @v
    lda #0                  ; (en el borde izquierdo no se pasa de 0)
    sta t0
@v: and #$07
    pha
    lda t0
    sta LS_LO
    pla
    sta LS_HI
    inx
    txa
    and #31
    tax
    dey
    bne @w
    rts
.endproc

; A x 8 líneas con X = bajo, Y = alto.
.proc franja
    asl                     ; (8 líneas por unidad) LS_COUNT = A x 8: toda la
    asl                     ; franja con una escritura, y otra vez a 1 para las
    asl                     ; que van línea a línea (el agua)
    sta LS_COUNT
    stx LS_LO
    sty LS_HI
    lda #1
    sta LS_COUNT
    rts
.endproc

.rodata
onda:  .byte 0,0,1,1,1,2,2,2,2,2,2,2,1,1,1,0,0,0,255,255,255,254,254,254,254,254,254,254,255,255,255,0
.code

; El medio sol que se pone (sólo en el mundo 2): sprites 30 y 31 al doble, a
; cam/16. Va recortado contra la montaña (que va a cam/4): el recorte k es el
; de la columna del cielo SOL_X + 2k, así que x = SOL_X + 2k - cam/4. Al
; cambiar de recorte, sus 2 patrones van al búfer que no se ve.
.proc vid_sol
    lda v_w2
    bne @si
    rts
@si:lda cam_x+1             ; t1:t0 = cam / 4
    lsr
    sta t0
    lda cam_x
    ror
    lsr t0
    ror
    sta vp
    lda t0
    sta vp+1                ; vp = cam / 4
    lsr
    sta t0
    lda vp
    ror
    lsr t0
    ror                     ; A = cam / 16 (bajo)
    sta v_n
    lda vp
    sec
    sbc v_n
    sta v_n
    lda vp+1
    sbc t0                  ; (cam/4 - cam/16) / 2 = recorte
    lsr
    lda v_n
    ror
    cmp #N_SOL
    bcc @k
    lda #N_SOL-1
@k: pha
    asl
    clc
    adc #SOL_X
    sec
    sbc vp                  ; x en pantalla (48-178)
    sta OAM_X + 30 * 5
    clc
    adc #16
    sta OAM_X + 31 * 5
    pla
    cmp sol_k
    beq @oam
    sta sol_k
    sta t0                  ; PSRAM: sol_ps + k * 32
    lda #0
    asl t0
    rol
    asl t0
    rol
    asl t0
    rol
    asl t0
    rol
    asl t0
    rol
    tax
    lda t0
    clc
    adc sol_ps
    sta PS_PTR0
    txa
    adc sol_ps+1
    sta PS_PTR1
    lda sol_ps+2
    adc #0
    sta PS_PTR2
    lda sol_b
    eor #2
    sta sol_b
    clc
    adc #T_SOL
    jsr vid_spat_ps
    lda sol_b
    clc
    adc #T_SOL+1
    jsr vid_spat_ps
@oam:
    lda sol_b
    clc
    adc #T_SOL
    sta OAM_T + 30 * 5
    adc #1
    sta OAM_T + 31 * 5
    lda #3*8 + 72           ; su borde de abajo, en el horizonte
    sta OAM_Y + 30 * 5
    sta OAM_Y + 31 * 5
    lda #$1A                ; paleta s6, al doble
    sta OAM_F + 30 * 5
    sta OAM_F + 31 * 5
    rts
.endproc

; Fundido a negro, esperándolo (entre pantallas: 2 frames por paso, ~0,5 s).
.proc vid_negro
    lda #15
    ldx #2
    ; (sigue)
.endproc

; Fundido a A / X frames por paso, esperándolo (sigue la música). Z = 1.
.proc vid_fundido
    ldy #0
    jsr vid_fade
@e: jsr vid_frame
    jsr vid_flush
    jsr snd_frame
    lda fd_act
    cmp fd_obj
    bne @e
    rts
.endproc

; Tiles animados (lianas, el agua del mapa, las llamas): Y = hueco (0-3) y el
; puerto de la PSRAM apuntando a su archivo (tools/tiles_anim.py): tile, filas,
; fases (potencia de 2), frames por fase, una palabra por fase (desplazamiento
; desde el principio) y las fases. vid_init los apaga (fuera de su pantalla
; esos tiles son otros). Los huecos empiezan desfasados para no copiar en el
; mismo VBLANK.
.proc vid_anim
    lda PS_PTR0
    sta s_b0,y
    lda PS_PTR1
    sta s_b1,y
    lda PS_PTR2
    sta s_b2,y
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
    lda s_b0,x
    sta an_p
    lda s_b1,x
    sta an_p+1
    lda s_b2,x
    sta an_p+2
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
; Los datos vienen del puerto: ~35 ciclos por fila de tile (desenrollado por
; tiles: con bucle, el agua del 2-1 costaba 1 ms).
.proc anima
    lda #0
    jsr an_pon              ; cabecera
    lda PS_DATA             ; tile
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
    lda PS_DATA             ; filas
    sta an_n
    lda PS_DATA             ; fase siguiente (fases - 1 es la máscara)
    sec
    sbc #1
    inc l_fase
    and l_fase
    sta l_fase
    lda PS_DATA             ; frames hasta la siguiente (bit 7: tiles del banco 1)
    bpl @b0
    and #$7F
    pha
    lda an_hi
    ora #$10                ; ($80 -> $90: el fondo del banco 1)
    sta an_hi
    pla
@b0:sta l_t
    lda l_fase              ; su desplazamiento: 4 + 2 * fase
    asl
    clc
    adc #4
    jsr an_pon
    ldx PS_DATA
    lda PS_DATA
    tay                     ; Y:X = desplazamiento de la fase
    txa
    clc
    adc an_p
    sta PS_PTR0
    tya
    adc an_p+1
    sta PS_PTR1
    lda an_p+2
    adc #0
    sta PS_PTR2
    ldx an_hi               ; X = parte alta del plano 0
    lda an_hi
    ora #$20
    tay                     ; Y = la del plano 1
@t:                          ; un tile (las filas vienen de 8 en 8)
.repeat 8, f
    lda an_lo
    ora #f
    sta VID_ADDR_LO
    stx VID_ADDR_HI
    lda PS_DATA             ; plano 0
    sta VID_DATA
    sty VID_ADDR_HI
    lda PS_DATA             ; plano 1
    sta VID_DATA
.endrepeat
    lda an_lo
    clc
    adc #8
    sta an_lo
    lda an_n
    sec
    sbc #8
    sta an_n
    beq @r
    jmp @t
@r: rts
.endproc

; Puerto = an_p + A.
.proc an_pon
    clc
    adc an_p
    sta PS_PTR0
    lda an_p+1
    adc #0
    sta PS_PTR1
    lda an_p+2
    adc #0
    sta PS_PTR2
    rts
.endproc


; Escribe ya col_t/col_p en la columna A (0-63) del tilemap, filas 3-28.
; Sin cola: sólo para columnas que no se ven (anillo del scroll) o antes de
; mostrar la pantalla. ~26 x 2 escrituras.
.proc vid_col
    ora vc_lo               ; fila 3 (o 15) + columna
    sta v_lo
    lda vc_hi
    sta v_hi
    ldx vc_x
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

; El patrón de sprite A desde el puerto de la PSRAM (PS_DATA, ya apuntando a
; él: 8 filas del plano 0 y 8 del 1). Para la caché de Yara, su muerte y el
; sol. La VRAM de patrones es de palabras: el plano 0 se queda en un latch y la
; palabra se escribe con el plano 1, así que hay que escribir cada fila con sus
; dos planos seguidos: por eso el patrón se lee antes a spat_buf (escribir los
; 8 planos 0 y luego los 8 planos 1 dejaba el plano 0 de la fila 7 en todas).
; Desenrollado: con bucles, los 8 patrones de Yara eran 2,7 ms del frame.
; Destruye X e Y.
.proc vid_spat_ps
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
    ora #AREA_SPAT0
    tax                     ; X = parte alta del plano 0
    ora #$20
    tay                     ; Y = la del plano 1
.repeat 16, k
    lda PS_DATA
    sta spat_buf+k
.endrepeat
.repeat 8, f
    lda v_lo
    ora #f
    sta VID_ADDR_LO
    stx VID_ADDR_HI
    lda spat_buf+f
    sta VID_DATA
    sty VID_ADDR_HI
    lda spat_buf+8+f
    sta VID_DATA
.endrepeat
    rts
.endproc

; El patrón de sprite A con los 16 bytes del puerto ya entrelazados (fila 0:
; plano 0 y plano 1; fila 1: ...): sin búfer, algo menos que vid_spat_ps.
; Para los enemigos del mundo 2 (W2.ENE). Destruye X e Y.
.proc vid_spat_i
    tax
    asl
    asl
    asl
    sta v_lo
    txa
    lsr
    lsr
    lsr
    lsr
    lsr
    ora #AREA_SPAT0
    tax                     ; X = parte alta del plano 0
    ora #$20
    tay                     ; Y = la del plano 1
.repeat 8, f
    lda v_lo
    ora #f
    sta VID_ADDR_LO
    stx VID_ADDR_HI
    lda PS_DATA
    sta VID_DATA
    sty VID_ADDR_HI
    lda PS_DATA
    sta VID_DATA
.endrepeat
    rts
.endproc
