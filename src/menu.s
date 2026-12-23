; Pantalla de título y mapa del mundo (fase 7a). Tiles de MENU.CHR y
; pantallas TITULO.PAN y MAPA.PAN (tools/menu.py; formato allí): se dibujan
; enteras con la pantalla recién borrada (vid_init), sin esperar al VBLANK.
; Lo que cambia después (cursor, nombre del nivel) va por la cola de vídeo.
.include "hardware.s"
.include "gfx.inc"
.include "nivel.inc"
.include "menu.inc"
MB_INI  = NIVEL             ; las tablas de los mapas de los mundos 2 y 3 (tools/mapa_tab.py)
MB_FILA = NIVEL + 8
MB_COL  = NIVEL + 13
MB_NLO  = NIVEL + 18
MB_NHI  = NIVEL + 23
MB_TM   = NIVEL + 28
MB_CEL  = NIVEL + 32
.import vid_fundido, vid_negro
.import vid_init, vid_frame, vid_flush, vid_celda, vq_put, spr_prepara
.import x5
.import pag_car, carga_menu, carga_anim_menu, carga_tab, sav_lee, input_read, snd_frame, snd_play, snd_pista, anim_init, anim_pon
.importzp v_lo, v_hi, joy_new, anim_base, niv_num
.import mundo
.export titulo, mapa, historia, interludio, interludio2, final
.exportzp progreso, p_visto, N_NIV_W1   ; (N_NIV_W1: la música del jefe, main.s)

COL_CURSOR = 12

.zeropage
progreso: .res 1            ; niveles del mundo superados (abre el siguiente)
p_visto: .res 1             ; tramos del camino ya dibujados (los nuevos se animan)
m_n:    .res 1
m_i:    .res 1
m_t:    .res 1
m_modo: .res 1              ; tramo: bit 7 = animado
m_hay:  .res 1              ; 1 = hay partida guardada
m_chr:  .res 1              ; tiles de la pantalla (0 menú, n historia)
m_sel:  .res 1              ; opción o nodo elegido
m_p:    .res 2              ; puntero a los tiles de la pantalla
m_q:    .res 2              ; y a sus paletas
m_pb:   .res 1
m_f:    .res 1
m_c:    .res 1
m_x:    .res 1
m_y:    .res 1
.bss
m_fin:  .res 1              ; página siguiente a la última
m_col:  .res 1              ; el color que cambia: entrada, tabla y contador
m_tab:  .res 1
m_cnt:  .res 1
m_pelo: .res 1              ; baldosas de pelo de Yara (yara_en)
m_w2:   .res 1              ; el mapa en pantalla: 0 mundo 1, $80 mundo 2
m_prog: .res 1              ; niveles superados del mundo del mapa
m_tmh:  .res 1              ; tiles de los nodos: superado, abierto y cerrado
m_tma:  .res 1
m_tmc:  .res 1
m_cf:   .res 1              ; la celda del camino que se dibuja: fila, columna y tile
m_cc:   .res 1
m_ct:   .res 1
m_cam:  .res 1              ; $80: se llega al mapa del 2 desde el del 1 (Yara en el primer nivel)
.code

; Título: devuelve A = 0 (nueva partida), 1 (continuar: la partida guardada
; queda en sav) o 2 (salir). CONTINUAR sólo si hay partida.
.proc titulo
    lda #<n_titulo
    ldx #>n_titulo
    ldy #29                 ; (sus tiles: HT.CHR, el título de tools/titulo.py)
    jsr pantalla
    jsr figura              ; (sus sprites: a continuación en el mismo archivo)
    lda #7                  ; la lava late (color de la paleta 1)
    sta m_col
    lda #TIT_TAB
    sta m_tab
    lda #0
    sta m_sel
    sta m_cam
    jsr sav_lee
    lda #0
    bcs @sin
    jsr pon_continuar
    lda #1
@sin:
    sta m_hay
    jsr cursor
    jsr fundido_a_vista
@bucle:
    jsr frame
    lda joy_new
    and #J_UP|J_DOWN
    beq @fire
    lda #' '                ; borra el cursor y lo mueve
    jsr cursor_a
    lda joy_new
    and #J_DOWN
    beq @sube
    inc m_sel               ; abajo: 0 -> 1 -> 2 -> 0 (sin el 1 si no hay)
    lda m_sel
    cmp #3
    bcc @salta
    lda #0
    sta m_sel
    beq @salta
@sube:
    dec m_sel               ; arriba: al revés
    bpl @salta1
    lda #2
    sta m_sel
@salta1:
    lda m_sel
    cmp #1
    bne @movido
    lda m_hay
    bne @movido
    dec m_sel               ; (sin partida: de 1 a 0)
    beq @movido
@salta:
    lda m_sel
    cmp #1
    bne @movido
    lda m_hay
    bne @movido
    inc m_sel               ; (sin partida: de 1 a 2)
@movido:
    jsr cursor
    lda #FX_JADE
    jsr snd_play
@fire:
    lda joy_new
    and #J_FIRE
    beq @bucle
    jsr vid_negro
    ldx #NSPR-1             ; los sprites de Yara, fuera (SALIR no pasa por vid_init)
@quita:
    ldy x5,x
    lda #SPR_OFF
    sta OAM_Y,y
    dex
    bpl @quita
    jsr spr_prepara
    lda m_sel
    rts
.endproc

; Los sprites de Yara en el título (tools/titulo.py): tras la pantalla, en el
; puerto, el número y x, y, patrón y atributos de cada uno.
.proc figura
    lda PS_DATA
    beq @fin
    sta m_c
    ldx #0
@s: ldy x5,x
    lda PS_DATA
    sta OAM_X,y
    lda PS_DATA
    sta OAM_Y,y
    lda PS_DATA
    sta OAM_T,y
    lda PS_DATA
    sta OAM_F,y
    inx
    cpx m_c
    bne @s
    jsr spr_prepara
@fin:
    rts
.endproc

; Mapa del mundo 1: Yara elige entre los niveles abiertos (los superados y el
; siguiente). Devuelve el elegido en niv_num; 0 = quiere el mapa del otro mundo
; (izquierda desde el primer nivel del 2 o del 3, derecha desde el último del 1);
; $FF = el mapa del volcán (derecha desde el último del 2).
.proc mapa
    ldx #0                  ; el mapa del mundo en curso (los mundos 2 y 3, con sus
    stx m_w2                ; tiles, pantalla y nodos: MENUm.CHR, MAPAm.PAN, MAPm.TAB)
    lda progreso
    ldy mundo
    cpy #2
    bcc @w1
    ldx #$80                ; (bit 7 = mundo 2 o 3)
    stx m_w2
    sec
    sbc #N_NIV_W1           ; (progreso: N_NIV_W1 + n = el 2-n superado)
    bcs @w2
    lda #0
@w2:cpy #3
    bne @w1
    sec
    sbc #5                  ; (el 3-n superado: N_NIV_W1 + 5 + n)
    bcs @w1
    lda #0
@w1:sta m_prog
    lda #TM_NODO_HECHO
    sta m_tmh
    lda #TM_NODO_ABIERTO
    sta m_tma
    lda #TM_NODO_CERRADO
    sta m_tmc
    lda #<n_mapa
    ldx #>n_mapa
    ldy #0
    bit m_w2
    bpl @pan1
    jsr carga_tab           ; sus tablas, a NIVEL (MB_*)
    lda MB_TM
    sta m_tmh
    lda MB_TM+1
    sta m_tma
    lda MB_TM+2
    sta m_tmc
    lda mundo
    ora #'0'                ; (el programa está en RAM: se cambia el dígito)
    sta n_mapa2+4
    lda #<n_mapa2
    ldx #>n_mapa2
    ldy #$FF
@pan1:
    jsr pantalla
    ldx #N_NODOS - 1        ; nodos: superado, abierto o cerrado
@n: stx m_sel
    lda m_tmc
    cpx m_prog
    bcc @hecho
    bne @pon
    cpx #N_NIV_W1           ; (el siguiente, si existe)
    bcs @pon
    lda m_tma
    bne @pon
@hecho:
    lda m_tmh
@pon:
    jsr nodo
    ldx m_sel
    dex
    bpl @n
    lda #0
    ldy m_w2
    beq @an
    lda #$FF
@an:jsr carga_anim_menu     ; el río fluye (MAPA.AN1; el agua del 2, la lava del 3)
    ldx #0                  ; los tramos del camino ya vistos
@t: cpx p_visto
    bcs @nuevos
    cpx #N_NIV_W1 - 1
    bcs @nuevos
    stx m_t
    clc
    jsr tramo
    ldx m_t
    inx
    bne @t
@nuevos:
    lda p_visto             ; Yara donde estaba
    ldx m_cam
    beq @p1
    lda #0                  ; (llegando del mapa del 1: en el primer nivel)
@p1:jsr a_sel
    jsr elige
    jsr fundido_a_vista
@tn:
    lda p_visto             ; los tramos nuevos se dibujan paso a paso
    cmp m_prog
    bcs @listo
    cmp #N_NIV_W1 - 1       ; (sólo hacia niveles que existen; el último
    bcs @listo              ; es el campamento del Cazador, el 1-5)
    tax
    sec
    jsr tramo
    inc p_visto
    bne @tn
@listo:
    lda m_prog              ; y salta al último abierto
    ldx m_cam
    beq @p2
    lda #0
@p2:jsr a_sel
    jsr elige
    lda #0
    sta m_cam
@bucle:
    jsr frame
    lda joy_new
    and #J_RIGHT|J_UP
    beq @izq
    lda m_sel               ; al siguiente, si está abierto
    cmp m_prog
    bcs @fire
    cmp #N_NIV_W1 - 1
    bcc @inc
    lda m_prog              ; pasado el último nivel del 1: al mapa del 2, si ya
    bit m_w2                ; se llegó a él (el 2-1 superado); pasado el del 2,
    bmi @der2               ; al del 3, si ya se superó el 2-5
    cmp #N_NIV_W1 + 1
    bcc @fire
    bcs @cambia
@der2:
    cmp #N_NIV_W1
    bcc @fire
    ldx mundo               ; (el volcán no tiene mapa a su derecha: el 3-5 es el último)
    cpx #3
    beq @fire
    ldx #$FF                ; niv_num = $FF: al mapa del volcán (main)
    bne @fx
@inc:
    inc m_sel
    bne @mueve
@izq:
    lda joy_new
    and #J_LEFT|J_DOWN
    beq @fire
    lda m_sel
    bne @dec
    bit m_w2                ; antes del primero del 2: de vuelta al mapa del 1
    bpl @fire
@cambia:
    ldx #0
    bit m_w2
    bmi @fx
    lda #$80                ; del mapa del 1 al del 2: Yara llegará al primer nivel
    sta m_cam
@fx:stx niv_num             ; 0: cambio de mapa (main)
    lda #FX_SALTO
    jsr snd_play
    jsr vid_negro
    rts
@dec:
    dec m_sel
@mueve:
    jsr elige
    lda #FX_SALTO
    jsr snd_play
@fire:
    lda joy_new
    and #J_FIRE
    beq @bucle
    jsr vid_negro
    ldx m_sel
    inx
    stx niv_num
    rts
.endproc

; La historia del comienzo (partida nueva) y el interludio 1 -> 2: páginas con
; sus tiles (Hn.CHR) y su pantalla (Hn.PAN); FIRE pasa de página.
.proc interludio
    lda #N_PAGINAS + 1
    ldx #N_PAGINAS + N_INTER + 1
    bne paginas
.endproc

.proc interludio2          ; interludio 2 -> 3: la señal, el volcán y el General
    lda #N_PAGINAS + N_INTER + 1
    ldx #N_PAGINAS + N_INTER + N_INTER2 + 1
    bne paginas
.endproc

.proc final                 ; el final: la máscara partida, las cautivas, las canoas y FIN
    lda #N_PAGINAS + N_INTER + N_INTER2 + 1
    ldx #N_PAGINAS + N_INTER + N_INTER2 + N_FINAL + 1
    bne paginas
.endproc

.proc historia
    lda #1
    ldx #N_PAGINAS + 1
.endproc                    ; (sigue)

.proc paginas               ; desde la A hasta la X - 1
    sta m_sel
    stx m_fin
@pag:
    lda m_sel
    jsr pag_car             ; (en RAM: se cambia la letra)
    sta n_hpan+1
    lda #<n_hpan
    ldx #>n_hpan
    ldy m_sel
    jsr pantalla
    ldx m_sel
    lda hist_col_i-1,x      ; el color que cambia (los grabados, el fuego)
    sta m_col
    lda hist_col_t-1,x
    sta m_tab
    lda hist_anim-1,x       ; sus grupos de tiles animados
    beq @yara
    sta m_n
    ldy #0
@a: sty m_i
    lda m_sel
    jsr carga_anim_menu
    ldy m_i
    iny
    cpy m_n
    bne @a
@yara:
    ldx m_sel
    lda hist_yara_x-1,x     ; y Yara, si sale
    beq @vista
    ldy hist_yara_y-1,x
    tax
    jsr yara_en
@vista:
    jsr fundido_a_vista
@espera:
    jsr frame
    lda joy_new
    and #J_FIRE
    beq @espera
    jsr vid_negro
    inc m_sel
    lda m_sel
    cmp m_fin
    bcc @pag
    rts
.endproc

; El color que cambia de la página (m_col = su entrada, 0 = ninguno): 16
; colores, uno cada 8 frames. Justo tras el volcado, aún en el VBLANK.
.proc color
    lda m_col
    beq @r
    sta VID_PAL_PTR
    inc m_cnt
    lda m_cnt
    lsr
    lsr
    and #$1E
    clc
    adc m_tab
    tay
    lda hist_colores,y
    sta VID_PAL_LO
    lda hist_colores+1,y
    sta VID_PAL_HI
@r: rts
.endproc

; m_sel = A, pero no más allá del último nivel del mundo.
.proc a_sel
    cmp #N_NIV_W1
    bcc @s
    lda #N_NIV_W1 - 1
@s: sta m_sel
    rts
.endproc

; Tramo X del camino (tools/menu.py): con C = 0, de golpe (pantalla recién
; dibujada); con C = 1, celda a celda por la cola, con un chasquido cada una.
.proc tramo
    ror m_modo              ; (bit 7 = C; m_t es el contador de quien llama)
    bit m_w2
    bmi @i2
    lda tramo_ini+1,x
    sta m_n
    lda tramo_ini,x
    jmp @c
@i2:lda MB_INI+1,x
    sta m_n
    lda MB_INI,x
@c: cmp m_n
    bcs @fin
    sta m_i
    tay
    bit m_w2
    bmi @c2
    lda tramo_celdas,y      ; fila, columna, tile
    sta m_cf
    lda tramo_celdas+1,y
    sta m_cc
    lda tramo_celdas+2,y
    jmp @cel
@c2:lda MB_CEL,y
    sta m_cf
    lda MB_CEL+1,y
    sta m_cc
    lda MB_CEL+2,y
@cel:
    sta m_ct
    ldx m_cf
    lda m_cc
    jsr dir_v
    lda m_ct
    bit m_modo
    bmi @cola
    jsr vid_celda
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vid_celda
    jmp @sig
@cola:
    jsr vq_put
    jsr attr_texto
    lda #FX_JADE
    jsr snd_play
    ldx #4
@e: txa
    pha
    jsr frame
    pla
    tax
    dex
    bne @e
@sig:
    lda m_i
    clc
    adc #3
    bne @c
@fin:
    rts
.endproc

; Pantalla nueva: borra la VRAM, carga los tiles (Y = 0: MENU.CHR; n: los
; de la página n de la historia) y la pantalla A/X, y la dibuja.
.proc pantalla
    sty m_chr
    ldy #0
    sty m_col               ; (sin color que cambie)
    sty m_cnt
    pha
    txa
    pha
    jsr vid_negro     ; (ya lo está, salvo la primera vez)
    jsr vid_init
    jsr anim_init
    lda #PISTA_HISTORIA
    jsr snd_pista
    pla
    tax
    pla
    ldy m_chr
    jsr carga_menu
    jsr @fila0              ; la pantalla viene en orden por el puerto:
@celda:                     ; primero las 1200 celdas...
    jsr @dir
    lda PS_DATA
    jsr vid_celda
    jsr @sig
    bne @celda
    jsr @fila0
@atr:                       ; ...y después sus paletas (1 byte cada 4 celdas)
    jsr @dir
    lda m_c
    and #3
    bne @pal
    lda PS_DATA
    sta m_pb
@pal:
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    lda m_pb
    and #3
    jsr vid_celda
    lsr m_pb
    lsr m_pb
    jsr @sig
    bne @atr
    rts
@fila0:
    lda #0
    sta m_f
    sta m_c
    rts
@dir:
    lda m_f                 ; v = fila * 64 + columna
    and #3
    lsr
    ror
    ror
    ora m_c
    sta v_lo
    lda m_f
    lsr
    lsr
    sta v_hi
    rts
@sig:                       ; la celda siguiente; Z = 1: no quedan
    inc m_c
    lda m_c
    cmp #40
    bne @quedan
    lda #0
    sta m_c
    inc m_f
    lda m_f
    cmp #30
@quedan:
    rts
.endproc

; Fundidos entre pantallas (vid_fundido, 2 frames por paso: ~0,5 s). Se pasa a
; negro antes de borrar la VRAM y se vuelve a la vista con la pantalla hecha.
.proc fundido_a_vista
    lda #0
    ldx #2
    jmp vid_fundido
.endproc

; Un frame: OAM, VBLANK, sonido y mandos.
.proc frame
    jsr spr_prepara
    jsr vid_frame
    jsr vid_flush
    jsr color
    jsr snd_frame
    jmp input_read
.endproc

; «CONTINUAR» en la fila del medio (directo: la pantalla está recién hecha).
.proc pon_continuar
    ldx #FILA_MENU + 2
    lda #14
    jsr dir_v
    ldy #0
@c: lda txt_cont,y
    beq @fin
    jsr vid_celda
    lda v_hi
    pha
    ora #AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vid_celda
    pla
    sta v_hi
    inc v_lo
    iny
    bne @c
@fin:
    rts
.endproc

; Cursor «>» en la opción m_sel (filas FILA_MENU, + 2 y + 4).
.proc cursor
    lda #'>'
.endproc                    ; (sigue)
.proc cursor_a
    pha
    lda m_sel
    asl
    adc #FILA_MENU
    tax
    lda #COL_CURSOR
    jsr dir_v
    pla
    jsr vq_put
    jmp attr_texto
.endproc

; v_lo/v_hi de la celda (fila X, columna A).
.proc dir_v
    sta v_lo
    txa
    and #3
    lsr
    ror
    ror
    ora v_lo
    sta v_lo
    txa
    lsr
    lsr
    sta v_hi
    rts
.endproc

; Paleta del texto en la celda v (por la cola).
.proc attr_texto
    lda v_hi
    pha
    ora #AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jsr vq_put
    pla
    sta v_hi
    rts
.endproc

; Nodo m_sel con los 4 tiles desde A (ya hay pantalla: directo a la VRAM).
.proc nodo
    sta m_x
    jsr pos_nodo            ; A = columna, X = fila
    jsr dir_v
    lda m_x
    jsr vid_celda
    inc v_lo
    lda m_x
    clc
    adc #1
    jsr vid_celda
    lda v_lo                ; fila siguiente: +64 - 1
    clc
    adc #63
    sta v_lo
    bcc @b
    inc v_hi
@b: lda m_x
    clc
    adc #2
    jsr vid_celda
    inc v_lo
    lda m_x
    clc
    adc #3
    jmp vid_celda
.endproc

; Yara sobre el nodo m_sel y su nombre abajo («1-n  NOMBRE»).
.proc elige
    jsr pos_nodo            ; x = col * 8, y = (fila + 1) * 8 - 16
    asl
    asl
    asl
    pha
    txa
    asl
    asl
    asl
    sec
    sbc #8
    tay
    pla
    tax
    jsr yara_en
    ldx #27                 ; nombre: fila 27, columnas 2-23
    lda #2
    jsr dir_v
    lda mundo               ; «m-n  NOMBRE»
    ora #'0'
    jsr letra
    lda #'-'
    jsr letra
    lda m_sel
    clc
    adc #'1'
    jsr letra
    lda #' '
    jsr letra
    lda #' '
    jsr letra
    ldx m_sel
    bit m_w2
    bmi @n2
    lda nombres_lo,x
    sta m_p
    lda nombres_hi,x
    jmp @np
@n2:lda MB_NLO,x
    sta m_p
    lda MB_NHI,x
@np:sta m_p+1
    ldy #0
    sty m_c
@c: ldy m_c
    lda (m_p),y
    beq @blanco
    jsr letra
    inc m_c
    bne @c
@blanco:                    ; rellena hasta la columna 23 (borra el anterior)
    lda v_lo
    and #63
    cmp #24
    bcs @fin
    lda #' '
    jsr letra
    jmp @blanco
@fin:
    rts
.endproc

; El nodo m_sel del mapa en pantalla: A = columna, X = fila.
.proc pos_nodo
    ldx m_sel
    bit m_w2
    bmi @w2
    ldy nodos_fila,x
    lda nodos_col,x
    jmp @r
@w2:ldy MB_FILA,x
    lda MB_COL,x
@r: pha
    tya
    tax
    pla
    rts
.endproc

; Encola la letra A en v con la paleta del texto y avanza una columna.
.proc letra
    jsr vq_put
    jsr attr_texto
    inc v_lo
    rts
.endproc

; Yara de pie (frame de reposo con la lanza) en x = X, y = Y (sprites 0-7).
; Las baldosas de pelo (pelo_tabla, como en player.s) van con su paleta.
.proc yara_en
    stx m_x
    sty m_y
    lda #F_QUIETA1_L
    jsr anim_pon
    lda pelo_tabla+F_QUIETA1_L
    sta m_pelo
    ldx #0
@s: ldy x5,x
    txa
    and #1
    asl
    asl
    asl
    adc m_x
    sta OAM_X,y
    lda #0
    lsr m_pelo              ; bit x: baldosa de pelo
    bcc @p
    lda #SPR_PAL_PELO
@p: sta OAM_F,y
    txa
    lsr
    asl
    asl
    asl
    adc m_y
    sta OAM_Y,y
    txa
    clc
    adc anim_base
    sta OAM_T,y
    inx
    cpx #8
    bne @s
    rts
.endproc

SPR_PAL_PELO = $09          ; (como en player.s: la paleta de sprite 5)
pelo_tabla = YANI + N_FRAMES * 11
.rodata
n_titulo: .byte "TITULO.PAN", 0
txt_cont: .byte "CONTINUAR", 0
n_mapa:   .byte "MAPA.PAN", 0
n_mapa2:  .byte "MAPA2.PAN", 0
n_hpan:   .byte "H?.PAN", 0
.include "historia.inc"     ; N_PAGINAS, anim_h1 (las llamas), Yara
nodos_fila: NODOS_FILA
nodos_col:  NODOS_COL
nom1: NOMBRE_1
nom2: NOMBRE_2
nom3: NOMBRE_3
nom4: NOMBRE_4
nom5: NOMBRE_5
nombres_lo: .lobytes nom1, nom2, nom3, nom4, nom5
nombres_hi: .hibytes nom1, nom2, nom3, nom4, nom5
.include "menu_anim.inc"    ; los tramos del camino

