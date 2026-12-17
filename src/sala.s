; El 3-5, La sala de la máscara: módulo OVL9 (W35.OVL en el almacén), que carga.s
; copia a la ventana de la PSRAM al entrar en el nivel. Empieza con la misma tabla
; de saltos que los otros del mundo 3 (W3_ENTRA... en hardware.s). El arte, en
; tools/sala.py.
;
; Pantalla fija, sin scroll: la sala es fondo (W3L5.SKY, filas 3-24) y el suelo
; de losas y la lava, el nivel (filas 11 y 12, desde la fila de tile 25).
;
; Fase 1 (2026-12-16): la sala quieta. La salida (provisional) es el borde derecho:
; x >= 296 llama a sal_inicia.
; Fase 5 (2026-12-16): la fase 1 del combate (ia): estocada, patada y barrido, cada
; uno con su aviso; tras cada barrido se rompe un par de losas (cols 4-5, 7-8 y 10-11).
; Caídos los tres, pasa a la fase 2 (aún sin hacer: se queda en guardia).
; Fase 4 (2026-12-16): la barra de vida del General (g_vida, 0-8 segmentos) en el HUD.
; Fase 3 (2026-12-16): el General (sus 12 poses, abajo). Quieto en guardia en x = 250;
; g_p pide otra pose.
; Fase 2 (2026-12-16): entorno. Las llamas de los braseros (celdas del fondo que
; cambian cada 8 frames: un brasero a los 0 y el otro a los 4), la lava (4 tiles
; animados, W3L5.AN1) y las losas que se rompen (losa_rompe: grieta, trozos y hueco).
.include "hardware.s"
.include "sala.inc"
.include "nivel.inc"
.include "general.inc"
.import vid_celda, pon_celda, v_w3, abre, vq_put, cambia, snd_play, vid_spat_ps, vid_gfx
.import vc_lo, vc_hi, vc_x, x5
.export g_f              ; (player.s: la Lanza de Obsidiana se ve desde la fase 3)
.importzp l_est, l_x, l_y
.import sal_inicia, jug_dano, y_agacha, lanza_ia
.importzp y_izq, px, py
.importzp y_est, y_vida, y_wx, y_wy, y_suelo, c_fila, c_col, c_pal, v_lo, v_hi, o_col, o_fil

IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_SALA    = 22 * 64         ; celdas de la sala (filas 3-24)
X_SALIDA  = 296             ; (provisional) a partir de aquí, fin del nivel
N_LOSAS   = 20              ; las losas de la fila 11 (una por columna)
T_GRIETA  = 2               ; frames (desde que empieza) hasta la grieta,
T_ROTA    = 42              ; hasta que los trozos ceden
T_HUECO   = 54              ; y hasta que ya no hay losa
LL_GRUPO  = 16              ; celdas de cada brasero
SLOT_G    = 13              ; el General: los sprites 13-47
G_TROZO   = 8               ; patrones que sube por frame
G_LAY     = 122             ; bytes de la colocación de un búfer (2 + 4 x 30): los dos caben en un índice de 8 bits
G_PAT_A   = 18              ; sus dos búferes de 30 patrones (fuera de Yara, la lanza...)
G_PAT_B   = 63
HOME      = 270             ; la X de sus pies al descansar
E_RUEDA   = 4               ; (player.s) y muriendo
E_MUERE   = 5
E_GOLPE   = 2
AG_ABAJO  = 4
N_BARRA   = 8               ; la barra de vida del General en el HUD (columnas 22-29)
T_BARRA   = 254             ; (segmento lleno y vacío: tiles de W3L5.CHR; como hud.s)
T_BARRA_V = 255
PAL_BARRA = 6               ; la del fuego (como los corazones): roja

.segment "OVL9J"
    jmp w3_entra            ; W3_ENTRA, W3_FRAME, W3_JUEGO, W3_HUD, W3_ARQ
    jmp w3_frame
    jmp w3_juego
    jmp w3_hud
    jmp nada                ; W3_ARQ: aquí no hay actores
    jmp nada                ; W3_FLECHA
    jmp sin_escudo          ; W3_ESCUDO

.segment "OVL9"
nada:
    rts
sin_escudo:
    clc                     ; aquí el escudo no existe
    rts

.proc w3_entra
    lda #0                  ; las variables, fuera del módulo, no vienen a cero
    ldx #.lobyte(VARS_N - 1)
@cz:sta VARS_0,x
    dex
    bpl @cz
    lda #<n_spr             ; las paletas de sprite del General
    ldx #>n_spr
    jsr abre
    jsr vid_gfx
    lda #<n_gen             ; y sus poses (W3L5E.DAT): dónde están en la PSRAM
    ldx #>n_gen
    jsr abre
    lda PS_PTR0
    sta g_base
    lda PS_PTR1
    sta g_base+1
    lda PS_PTR2
    sta g_base+2
    lda #$FF
    sta g_c
    sta g_l
    lda #0
    sta g_b
    sta g_p
    lda #N_BARRA            ; vida entera; la barra se dibuja en el primer frame
    sta g_vida
    lda #$FF
    sta g_vm
    lda #200
    sta g_y
    jsr ia_ini
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    lda #0                  ; los tiles de la sala...
    jsr area
    lda #AREA_ATTR          ; ...y sus atributos
    jsr area
    lda #<(25 * 64)         ; el nivel, desde la fila de tile 25
    sta vc_lo               ; (la fila 11: col_t desde la 22)
    lda #>(25 * 64)
    sta vc_hi
    lda #22
    sta vc_x
    lda #0
    sta LS_CTRL             ; sin tabla de scroll por línea
    sta f_i
    sta sal_ya
    sta fl_t
    sta fx_s                ; (la máscara, entera; sin brasas)
    sta em_on
    sta fl_on
    sta ch_t
    lda #N_EF
    sta fx_i
    lda #0
    ldx #N_LOSAS-1          ; las losas, enteras
@z: sta ls_t,x
    dex
    bpl @z
    sei
    lda #<irq_cielo
    sta IRQ_VEC
    lda #>irq_cielo
    sta IRQ_VEC+1
    lda #15                 ; el HUD, sobre negro
    sta VID_PAL_PTR
    lda #0
    sta VID_PAL_LO
    sta VID_PAL_HI
    lda cielo5_l
    sta IRQ_LINEA
    lda #$03                ; fuera lo pendiente
    sta IRQ_STAT
    lda #IRQ_DE_LINEA
    sta IRQ_CTRL
    lda #$80
    sta v_w3
    cli
    rts
.endproc

; Tiles (A = 0) o atributos (A = AREA_ATTR) de la sala, desde la fila 3.
.proc area
    sta v_hi                ; (3 * 64 = $C0: el byte alto es el del área)
    lda #<(3 * 64)
    sta v_lo
    ldy #<N_SALA
    ldx #>N_SALA
    inx                     ; (1408 = 5 * 256 + 128)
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

.proc w3_hud
    lda #F_HUD2
    sta c_fila
    lda #1
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
    ldx #0
@t: lda txt_sala,x
    beq @r
    jsr pon_celda           ; (conserva X)
    inc c_col
    inx
    bne @t
@r: rts
.endproc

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

; En VBLANK. Desde que Yara recoge la Lanza de Obsidiana (fase 3), la paleta de sprite 3 (la
; de su lanza) pasa a los colores de la propuesta: hoja de obsidiana, asta de madera y el
; filo que brilla (cambia cada 2 frames).
w3_frame:
    lda fl_on
    beq @fo
    dec fl_on
@fo:lda g_f
    cmp #3
    bcc @r
    lda #29
    sta VID_PAL_PTR
    lda #$24
    sta VID_PAL_LO
    lda #$02
    sta VID_PAL_HI
    lda #30
    sta VID_PAL_PTR
    lda #$63                ; (el asta, 863: la madera del General)
    sta VID_PAL_LO
    lda #$08
    sta VID_PAL_HI
    lda #31
    sta VID_PAL_PTR
    lda fl_t
    and #2
    beq @b
    lda #$DF                ; $0CDF
    ldx #$0C
    bne @e
@b: lda #$8B                ; $068B
    ldx #$06
@e: sta VID_PAL_LO
    stx VID_PAL_HI
@r: rts

; En cada frame, tras la cámara.
.proc w3_juego
    jsr fuego_arriba
    jsr llamas
    jsr losas
    jsr ia
    jsr gen_carga
    jsr gen_dibuja
    jsr lanza_tira
    jsr estrellas
    jsr brasas
    jsr chispas
    jsr mascara
    jsr barra
    rts
.endproc

; Las llamas de los dos braseros (líneas 29-56 de la pantalla, 5-32 del mundo; x 32-56 y 264-288):
; si Yara pasa o roza una, daño. Sus pies sobre el saliente de arriba (y = 32 de cabeza) no la tocan.
.proc fuego_arriba
    lda y_wy                ; (con signo: saltando por encima de la línea 24 da la vuelta)
    clc
    adc #26
    cmp #56
    bcs @r
    ldx #1
@z: lda y_wx                ; x - 20 (el brasero izquierdo) o x - 252 (el derecho) entre 0 y 33
    sec
    sbc fa_x,x
    sta gt0
    lda y_wx+1
    sbc #0
    bne @n
    lda gt0
    cmp #34
    bcc @h
@n: dex
    bpl @z
@r: rts
@h: lda #1
    jmp jug_dano
fa_x: .byte 20, <252
.endproc

; La máscara del fondo: los ojos encendidos mientras avisa y las grietas tras el segundo y el
; tercer golpe. Cada variante (grietas * 2 + ojos) cambia las N_EF celdas de ef_lo/ef_hi; se
; reponen 8 por frame para no llenar la cola de vídeo.
.proc mascara
    lda g_h                 ; las grietas
    cmp #3
    bcs @g2
    cmp #2
    bcs @g1
    lda #0
    beq @o
@g1:lda #2
    bne @o
@g2:lda #4
@o: sta gt0
    ldx g_e                 ; los ojos: el aviso en curso de cada ataque
    lda g_t
    cpx #1
    bne @a2
    cmp #32
    bcc @on
    bcs @of
@a2:cpx #2
    bne @a3
    cmp #24
    bcc @on
    bcs @of
@a3:cpx #3
    bne @a6
    cmp #28
    bcc @on
    bcs @of
@a6:cpx #6
    bne @of
    cmp #56
    bcc @on
@of:lda gt0
    jmp @d
@on:lda gt0
    ora #1
@d: cmp fx_s
    beq @y
    sta fx_s                ; variante nueva: otra vez desde la primera celda
    lda #0
    sta fx_i
@y: lda fx_i
    cmp #N_EF
    bcc @rep
    rts
@rep:
    lda #8
    sta gt1
@c: ldx fx_i
    cpx #N_EF
    bcs @fin
    lda ef_lo,x
    sta v_lo
    lda ef_hi,x
    sta v_hi
    lda fx_s                ; Y = variante * 22 + celda
    tay
    lda ef_base,y
    clc
    adc fx_i
    sta gt2
    tay
    lda ef_t,y
    jsr vq_put
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    ldy gt2
    lda ef_a,y
    jsr vq_put
    inc fx_i
    dec gt1
    bne @c
@fin:
    rts
.endproc

; Las chispas del choque: cuatro sprites (43-46, patrón 111) que se abren en diagonal durante 8
; frames desde (ch_x, ch_y); ch_t > 0 mientras duran. chispa_pon: A = X, Y = Y.
.proc chispa_pon
    sta ch_x
    sty ch_y
    lda #8
    sta ch_t
    rts
.endproc

.proc chispas
    lda ch_t
    bne @on
    rts
@on:
    dec ch_t
    lda #8
    sec
    sbc ch_t                ; k = 1..8
    asl
    sta gt0                 ; el radio: 2, 4... 16
    ldx #3
@l: ldy em_off,x
    lda ch_x
    cpx #2
    bcs @der
    sec
    sbc gt0
    jmp @px
@der:
    clc
    adc gt0
@px:sta OAM_SHADOW,y
    txa
    and #1
    bne @ab
    lda ch_y
    sec
    sbc gt0
    jmp @py
@ab:lda ch_y
    clc
    adc gt0
@py:sta OAM_SHADOW+1,y
    lda #CHISPA_PAT
    sta OAM_SHADOW+2,y
    lda #1
    sta OAM_SHADOW+3,y
    lda #0
    sta OAM_SHADOW+4,y
    dex
    bpl @l
    rts
.endproc

; Las brasas del techo (desde el primer golpe): cinco sprites (43-47) que caen despacio.
.proc brasas
    lda g_h
    bne @on
    rts
@on:
    lda em_on
    bne @mueve
    inc em_on
    ldx #4
@i: lda em_y0,x
    sta em_y,x
    lda em_x0,x
    sta em_x,x
    dex
    bpl @i
@mueve:
    ldx #4
@l: lda em_y,x
    clc
    adc #2
    cmp #200
    bcc @ok
    lda em_r                ; vuelve a caer desde el techo, en otra columna
    asl
    asl
    clc
    adc em_r
    adc #17
    sta em_r
    and #127
    clc
    adc #72
    sta em_x,x
    lda #26
@ok:sta em_y,x
    ldy em_off,x
    lda em_x,x
    sta OAM_SHADOW,y
    lda em_y,x
    sta OAM_SHADOW+1,y
    lda #EMBER_PAT
    sta OAM_SHADOW+2,y
    lda #1                  ; (la paleta de sprite 1: pardo, naranja y amarillo)
    sta OAM_SHADOW+3,y
    lda #0
    sta OAM_SHADOW+4,y
    dex
    bpl @l
    rts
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

; La losa de la columna A empieza a romperse (si estaba entera): grieta, trozos
; que ceden (ya no sostienen) y hueco; Yara cae a la lava.
.proc losa_rompe
    tax
    lda ls_t,x
    bne @r
    lda #1
    sta ls_t,x
@r: rts
.endproc

.proc losas
    ldx #N_LOSAS-1
@l: lda ls_t,x
    beq @n
    bmi @n                  ; ($FF: ya rota del todo)
    clc
    adc #1
    sta ls_t,x
    ldy #MT_SA_LOSA_G
    cmp #T_GRIETA
    beq @p
    ldy #MT_SA_LOSA_R
    cmp #T_ROTA
    beq @p
    cmp #T_HUECO
    bne @n
    lda #$FF
    sta ls_t,x
    ldy #MT_VACIO
@p: stx ls_i
    stx o_col
    lda #11
    sta o_fil
    tya
    jsr cambia
    lda #FX_GOLPE
    jsr snd_play
    ldx ls_i
@n: dex
    bpl @l
    rts
.endproc

; ------------------------------------------------------------ el General
; Sus poses (W3L5E.DAT, tools/general.py) se suben de una en una a un búfer de patrones
; (G_PAT_A o G_PAT_B) mientras se ve la pose del otro: g_p es la pose que se pide y
; g_c la que se ve. Cuando está entera, se cambia de búfer. Se dibuja con los sprites
; 13-47 (sin actores en este nivel); el resto de los 35 se apaga.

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

; ------------------------------------------------------------ la fase 1
; Estados (g_e): 0 descansa (guardia y respira), 1 estocada, 2 patada, 3 barrido, 4 vuelve a
; su sitio, 5 fase 2 (por hacer). g_t cuenta los frames del estado; g_n, los ataques hechos.
.proc ia_ini
    lda #$FF                ; sus poses se vuelven a subir (la muerte de Yara recarga W3S.CHR,
    sta g_c                 ; que pisa patrones de sus dos búferes)
    sta g_l
    lda #0
    sta g_ok
    sta g_h
    sta em_on
    lda #1
    sta g_f
    lda #0
    sta g_e
    sta g_t
    sta g_n
    sta g_p
    sta g_par
    sta g_lz
    lda #<HOME
    sta g_x
    lda #>HOME
    sta g_x+1
    lda #4                  ; (Yara entra con todos sus corazones)
    sta g_yv
    lda #N_BARRA
    sta g_vida
    rts
.endproc

; Yara reaparece tras morir: la fase vuelve a empezar, con las losas enteras.
.proc fase1_ini
    ldx #N_LOSAS-1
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
    jmp ia_ini
.endproc

; La Lanza en el suelo, al otro extremo: en un nicho de la pared (columnas 0-1 de la fila 10; el fondo
; de sala.py lo deja vacío, así que sin la Lanza no falta nada).
.proc lanza_pon
    ldx #MT_SA_LANZA_A
    ldy #MT_SA_LANZA_B
    jmp lanza_dos
.endproc

.proc lanza_quita
    ldx #MT_VACIO
    ldy #MT_VACIO
    jmp lanza_dos
.endproc

.proc lanza_dos                 ; X, Y: los metatiles de las columnas 0 y 1
    sty gt0
    lda #0
    sta o_col
    lda #10
    sta o_fil
    txa
    jsr cambia
    lda #1
    sta o_col
    lda #10
    sta o_fil
    lda gt0
    jmp cambia
.endproc

; Yara reaparece en la fase 2: la Lanza fuera, las losas siguen rotas.
.proc fase2_ini
    lda g_ok
    beq @n
    jsr lanza_quita
@n: jsr ia_ini
    lda #5
    sta g_e
    lda #2
    sta g_f
    lda #200
    sta g_y
    rts
.endproc

; Yara reaparece en la fase 3: el General vuelve a su sitio, entero.
.proc fase3_ini
    jsr ia_ini
    lda #3
    sta g_f
    lda #11
    sta g_e
    lda #0
    sta g_h
    lda #200
    sta g_y
    rts
.endproc

.proc ia
.ifdef ESPEJO                   ; (pruebas: el estado de la IA en RAM baja, que el emulador sí lee)
    lda g_e
    sta $7FF0
    lda g_t
    sta $7FF1
    lda g_n
    sta $7FF2
    lda g_f
    sta $7FF3
    lda g_h
    sta $7FF4
    lda g_vida
    sta $7FF5
.ifdef SALTA2                   ; (pruebas: empieza ya en la fase 2, con las seis losas rotas)
    lda g_e
    bne @n2
    lda g_t
    cmp #2
    bne @n2
    lda #0
    sta g_par
@l2:ldx g_par
    lda pares_col,x
    pha
    jsr losa_rompe
    pla
    clc
    adc #1
    jsr losa_rompe
    ldx g_par
    inx
    stx g_par
    cpx #3
    bcc @l2
    lda #5
    sta g_e
    lda #2
    sta g_f
    lda #0
    sta g_t
@n2:
.endif
.endif
    lda y_est               ; Yara muriendo: todo quieto
    cmp #E_MUERE
    bne @vive
    lda #0
    sta g_yv
    rts
@vive:
    lda g_e                 ; se vuelve hacia Yara (menos en pleno ataque)
    beq @um
    cmp #4
    bcc @nu
    cmp #6
    beq @nu
@um:lda g_x
    cmp y_wx
    lda g_x+1
    sbc y_wx+1
    bcs @l0
    lda #1
    ldx #$40
    bne @us
@l0:lda #0
    tax
@us:sta g_mi
    stx g_mf
@nu:lda y_vida              ; reaparece: tiene más corazones que antes (de 0, o de la lava)
    cmp g_yv
    bcc @ya
    beq @ya
    lda g_f
    cmp #2
    bne @f0
    jsr fase2_ini
    jmp @ya
@f0:cmp #3
    bne @f1
    jsr fase3_ini
    jmp @ya
@f1:jsr fase1_ini
@ya:
    lda y_vida
    sta g_yv
    ldx g_e
    bne @a
    jmp @descansa
@a: dex
    bne @b
    jmp @estocada
@b: dex
    bne @c
    jmp @patada
@c: dex
    bne @d
    jmp @barrido
@d: dex
    bne @fase2
    jmp @vuelve
@fase2:
    lda g_e
    cmp #5
    bne @f6
    jmp @espera2
@f6:cmp #6
    bne @f7
    jmp @fuerte
@f7:cmp #7
    bne @f8
    jmp @choque
@f8:cmp #8
    bne @f9
    jmp @persigue
@f9:cmp #10
    bne @fa
    jmp @aturdido
@fa:cmp #11
    bne @fb
    jmp @elige
@fb:cmp #12
    bne @fc
    jmp @recibe
@fc:cmp #13
    bne @fd
    jmp @vence
@fd:cmp #14
    bne @fe
    jmp @tira
@fe:rts

; --- fase 2: la estocada fuerte (aviso largo). Se desvía con la azagaya de cara a él
; (en E_GOLPE cuando le llega); si no, o se rueda, o hiere (y se repite).
@espera2:
    inc g_t
    lda g_t
    lsr
    lsr
    lsr
    lsr
    and #1
    sta g_p
    lda g_t
    cmp #50
    bcc @r2
    lda #0
    sta g_t
    lda #6
    sta g_e
@r2:rts

@fuerte:
    inc g_t
    lda g_t
    cmp #56                 ; el aviso largo (ojos que brillan: por hacer)
    bcs @g1
    lda #G_CARGA
    sta g_p
    rts
@g1:cmp #90
    bcs @g9
    lda #G_ESTOCADA
    sta g_p
    jsr avanza1
    jsr avanza1
    jsr avanza1
    lda y_est               ; ¿le sale al paso con la azagaya, de cara?
    cmp #E_GOLPE
    bne @g2
    lda y_izq
    cmp g_mi
    bne @g2
    jsr dist_y              ; (y a su alcance: a menos de 80 px: las puntas se tocan a unos 75)
    bne @g2
    cpx #80
    bcs @g2
    lda #FX_GOLPE
    jsr snd_play
    lda g_x                 ; las chispas y el destello del choque
    sec
    sbc #22
    ldy #178
    jsr chispa_pon
    lda #3
    sta fl_on
    lda #1
    sta g_ok
    lda #0
    sta g_t
    lda #7
    sta g_e
    jsr lanza_pon
    rts
@g2:lda g_t
    cmp #62                 ; (los primeros frames de la embestida aún no hieren: la ventana)
    bcs @g3
    rts
@g3:ldx #0
    jmp zona
@g9:lda #4                  ; falló: vuelve a su sitio y repite
    sta g_e
    lda #0
    sta g_t
    rts

; el choque: la Lanza sale volando al otro extremo y él, sin ella, retrocede
@choque:
    inc g_t
    lda #G_DESARMADO
    sta g_p
    jsr retira
    lda g_t
    cmp #24
    bcs @c2
    rts
@c2:
    lda #0
    sta g_t
    lda #8
    sta g_e
    rts

; la persecución: Yara corre a por la Lanza, saltando los huecos, y él detrás
@persigue:
    inc g_t
    lda g_t
    lsr
    lsr
    and #3                  ; (la carrera: cuatro poses, cuatro frames cada una)
    clc
    adc #G_CORRE_1
    sta g_p
    lda g_t                 ; 1,5 px por frame (tres de cada cuatro frames, 2 px)
    and #3
    beq @s0
    jsr avanza1
    jsr avanza1
@s0:jsr hueco
    lda y_wx+1              ; ¿ya tiene la Lanza? (en la losa de la izquierda)
    bne @sh
    lda y_wx
    cmp #48
    bcs @sh
    lda y_suelo
    beq @sh
    lda #200
    sta g_y
    jsr lanza_quita
    lda #2                  ; (el destello al empuñarla)
    sta fl_on
    lda #3
    sta g_f
    lda #4                  ; (vuelve a su sitio y empieza la fase 3)
    sta g_e
    lda #0
    sta g_t
    sta g_h
    rts
@sh:ldx #1
    jmp zona

@descansa:
    inc g_t
    lda g_t
    lsr
    lsr
    lsr
    lsr
    and #1
    sta g_p                 ; (G_GUARDIA = 0 y G_RESPIRA = 1)
    lda g_t
    cmp #45
    bcc @rd
    lda g_par               ; las tres parejas de losas rotas: la fase 2
    cmp #3
    bcc @ataca
    lda #5
    sta g_e
    lda #2
    sta g_f
    lda #0
    sta g_t
@rd:rts
@ataca:
    lda #0
    sta g_t
    jsr dist_y              ; si Yara está lejos (a más de 150 px), le tira la lanza
    bne @lejos
    cpx #150
    bcc @cerca
@lejos:
    lda #14
    sta g_e
    rts
@cerca:
    ldx g_n
    cpx #9
    bcc @ax
    ldx #0
    stx g_n
@ax:lda ataques,x
    sta g_e
    inc g_n
    rts

@estocada:
    inc g_t
    lda g_t
    cmp #32                 ; el aviso: echa la lanza atrás
    bcs @e1
    lda #G_CARGA
    sta g_p
    rts
@e1:cmp #50
    bcs @fin
    lda #G_ESTOCADA
    sta g_p
    jsr avanza1
ldx #2
    jmp zona
@fin:
    lda #4
    sta g_e
    lda g_f                 ; (fase 3: el ataque fallado lo deja aturdido, y se le puede herir)
    cmp #3
    bne @fn
    lda #0
    sta g_t
    lda #10
    sta g_e
@fn:rts

@patada:
    inc g_t
    lda g_t
    cmp #24                 ; el aviso: se agacha para saltar
    bcs @p1
    lda #G_PATADA_1
    sta g_p
    rts
@p1:cmp #52
    bcs @p2
    ldx #G_PATADA_2         ; despega (6 frames), la pierna horizontal (16) y baja (6)
    cmp #30
    bcc @ps
    ldx #G_PATADA_3
    cmp #46
    bcc @ps
    ldx #G_PATADA_4
@ps:stx g_p
    jsr avanza1
    jsr avanza1
ldx #3
    jmp zona
@p2:cmp #64
    bcc @p3
    jmp @fin
@p3:
    lda #G_PATADA_5
    sta g_p
    rts

@barrido:
    inc g_t
    lda g_t
    cmp #28                 ; el aviso: gira
    bcs @b1
    lda #G_BARRIDO_1
    sta g_p
    rts
@b1:bne @b2
    lda g_f
    cmp #1
    bne @b2s
    ldx g_par               ; (a los 28) si Yara se acerca, se rompe la pareja de losas que tiene delante
    cpx #3
    bcs @b2s
    lda y_wx+1
    bne @br
    lda y_wx
    cmp pares_x,x
    bcc @b2s
@br:lda pares_col,x
    pha
    jsr losa_rompe
    pla
    clc
    adc #1
    jsr losa_rompe
    inc g_par
@b2s:lda g_t
@b2:cmp #40
    bcs @b3
    lda #G_BARRIDO_2
    sta g_p
    jsr avanza1
    jsr avanza1
ldx #4
    jmp zona
@b3:cmp #56
    bcc @b4
    jmp @fin
@b4:
    lda #G_BARRIDO_3
    sta g_p
    rts

; la lanza: el aviso (28 frames); luego, sin ella en la mano, vuela hacia Yara 4 px por frame (g_t es
; la distancia de la punta a g_x, desde 30) hasta el final de la sala (255 px), y la recupera
@tira:
    lda g_t
    cmp #28
    bcs @vuela
    inc g_t
    lda #G_CARGA
    sta g_p
    lda g_t
    cmp #28
    bcc @rt
    lda #30
    sta g_t
@rt:rts
@vuela:
    lda #G_DESARMADO
    sta g_p
    lda g_t
    clc
    adc #4
    sta g_t
    bcc @tz                 ; (hasta el final de la sala: pasa de 255)
    lda #4
    sta g_e
    lda #0
    sta g_t
    rts
@tz:sta h_zl
    sec
    sbc #14
    sta h_zr
    lda #146
    sta h_y0
    lda #164
    sta h_y1
    jmp golpe

; --- fase 3: tras fallar un ataque queda aturdido y es cuando se le hiere (el golpe,
; de cara y a menos de 48 px). Tres golpes: la armadura, la máscara, y cae de rodillas.
@aturdido:
    inc g_t
    lda #G_ATURDIDO
    sta g_p
    lda y_est
    cmp #E_GOLPE
    bne @a1
    lda y_izq
    cmp g_mi
    bne @a1
    jsr dist_y
    bne @a1
    cpx #48
    bcs @a1
@herido:
    dec g_vida              ; herido: un segmento de la barra (la estocada; el lanzazo, medio)
    ldx g_vida
    lda etapa,x             ; y el estado de la armadura: 1 a los 3 golpes, 2 a los 6 y 3 al caer
    sta g_h
    lda #FX_GOLPE
    jsr snd_play
    lda g_x
    sec
    sbc #8
    ldy #166
    jsr chispa_pon
    lda #1                  ; el destello: más fuerte con el tercer golpe
    ldx g_h
    cpx #3
    bcc @fl
    lda #3
@fl:sta fl_on
    lda #0
    sta g_t
    lda #12
    sta g_e
    rts
@a1:lda l_est               ; la lanza arrojada que le da (en vuelo, a su altura y delante): medio golpe
    cmp #1
    bne @a4
    lda l_y
    cmp #130
    bcc @a4
    cmp #190
    bcs @a4
    lda l_x
    sec
    sbc g_x
    clc
    adc #40
    cmp #50
    bcs @a4
    lda #0
    sta l_est               ; (vuelve a la mano)
    lda g_lz
    eor #1
    sta g_lz
    beq @herido             ; el segundo lanzazo cuenta como un golpe
    lda #FX_GOLPE
    jsr snd_play
@a4:lda g_t
    cmp #54
    bcc @a2
    lda #4
    sta g_e
@a2:rts

@recibe:
    inc g_t
    lda #G_DESARMADO
    sta g_p
    jsr retira
    lda g_t
    cmp #20
    bcs @h2
    rts
@h2:lda #0
    sta g_t
    lda g_h
    cmp #3
    bcc @h3
    lda #13                 ; el tercer golpe: cae de rodillas
    sta g_e
    rts
@h3:lda #4
    sta g_e
    rts

@vence:
    inc g_t
    lda #G_ATURDIDO
    sta g_p
    lda g_t
    cmp #120
    bcc @v9
    lda sal_ya
    bne @v9
    inc sal_ya
    jmp sal_inicia
@v9:rts

@elige:                     ; (el siguiente ataque, por turnos: estocada, patada, barrido)
    lda g_n
    clc
    adc #1
    cmp #3
    bcc @e3
    lda #0
@e3:sta g_n
    tax
    lda ataques,x
    sta g_e
    lda #0
    sta g_t
    rts

@vuelve:
    lda #G_GUARDIA
    sta g_p
    lda #<HOME              ; HOME - g_x
    sec
    sbc g_x
    tax
    lda #>HOME
    sbc g_x+1
    bmi @atras              ; (el golpe lo echó más allá de su sitio)
    bne @mueve
    cpx #3
    bcs @mueve
    lda #<HOME
    sta g_x
    lda #>HOME
    sta g_x+1
    lda #0
    sta g_t
    lda g_f                 ; (en la fase 2 repite la estocada fuerte; en la 3, elige otro ataque)
    cmp #2
    bne @v1
    lda #5
    bne @v2
@v1:cmp #3
    bne @v3
    lda #11
    bne @v2
@v3:lda #0
@v2:sta g_e
    rts
@atras:
    lda g_x
    sec
    sbc #2
    sta g_x
    bcs @r0
    dec g_x+1
@r0:rts
@mueve:
    jsr hueco
    lda g_x
    clc
    adc #2
    sta g_x
    bcc @r
    inc g_x+1
@r: rts
.endproc

.proc hueco
lda g_x+1               ; salta los huecos: la columna de sus pies
    lsr
    lda g_x
    ror
    lsr
    lsr
    lsr
    tax
    cpx #N_LOSAS
    bcs @sj
    lda ls_t,x
    beq @sj
    lda #184
    .byte $2C
@sj:lda #200
    sta g_y
    rts
.endproc

.proc avanza1
    lda g_mi                ; un píxel hacia Yara
    bne @r
    lda g_x
    bne @d
    dec g_x+1
@d: dec g_x
    rts
@r: inc g_x
    bne @e
    inc g_x+1
@e: rts
.endproc

.proc retira                ; dos píxeles hacia atrás
    lda g_x
    ldx g_mi
    bne @i
    clc
    adc #2
    sta g_x
    bcc @r
    inc g_x+1
@r: rts
@i: sec
    sbc #2
    sta g_x
    bcs @r
    dec g_x+1
    rts
.endproc

; La lanza en vuelo del General (sprites 38-42, dibujada por player.s).
.proc lanza_tira
    lda g_e
    cmp #14
    bne @r
    lda g_t
    cmp #30
    bcc @r
    lda g_mi
    bne @der
    lda g_x                 ; mira a la izquierda: la punta en g_x - g_t
    sec
    sbc g_t
    sta px
    lda g_x+1
    sbc #0
    jmp @y
@der:
    lda g_t                 ; a la derecha: el sprite de la punta, 16 px antes de ella
    sec
    sbc #16
    clc
    adc g_x
    sta px
    lda g_x+1
    adc #0
@y: sta px+1
    lda #152
    sta py
    lda g_mi
    eor #1
    jmp lanza_ia
@r: rts
.endproc

; Las tres estrellitas del mareo (como las del Cazador: patrones 126 y 127, paleta 1) girando sobre la
; cabeza del General mientras está aturdido (sprites 38-40).
T_ESTRELLA = 126
.proc estrellas
    lda g_e
    cmp #10
    bne @r
    lda #<-16               ; (su cabeza: a 12 px de g_x, hacia donde mira)
    ldx g_mi
    beq @b
    lda #8
@b: sta gt5
    ldx #2
@s: stx gt0
    lda x5+38,x
    sta gt1                 ; el sprite
    lda g_t
    lsr
    lsr
    clc
    adc est_f,x
    and #7
    tax                     ; su posición en la órbita
    lda est_dx,x
    clc
    adc gt5
    sta gt3
    and #$80                ; (con signo)
    beq @p
    lda #$FF
@p: sta gt4
    lda g_x
    clc
    adc gt3
    ldy gt1
    sta OAM_X,y
    lda g_x+1
    adc gt4
    and #1
    asl
    asl
    ora #1                  ; paleta 1 (oro)
    sta OAM_F,y
    lda est_dy,x
    clc
    adc #140
    sta OAM_Y,y
    lda g_t
    lsr
    lsr
    lsr
    clc
    adc gt0
    and #1
    ora #T_ESTRELLA
    sta OAM_T,y
    ldx gt0
    dex
    bpl @s
@r: rts
.endproc
est_f:  .byte 0, 3, 5
est_dx: .byte 16, 11, 0, <-11, <-16, <-11, 0, 11
est_dy: .byte 0, 3, 4, 3, 0, <-3, <-4, <-3

; Distancia (A: alta, X: baja) de Yara al General, en el lado al que mira.
.proc dist_y
    lda g_mi
    bne @i
    lda g_x
    sec
    sbc y_wx
    tax
    lda g_x+1
    sbc y_wx+1
    rts
@i: lda y_wx
    sec
    sbc g_x
    tax
    lda y_wx+1
    sbc g_x+1
    rts
.endproc

; ¿Toca la zona de golpe (h_zl, h_zr: a la izquierda de g_x; h_y0, h_y1: líneas del
; mundo) a Yara? Entonces jug_dano.
.proc golpe
    lda g_mi
    bne @mir
    lda g_x
    sec
    sbc h_zl
    sta gt0                 ; xl
    lda g_x+1
    sbc #0
    sta gt1
    lda g_x
    sec
    sbc h_zr
    sta gt2                 ; xr
    lda g_x+1
    sbc #0
    sta gt3
    jmp @t0
@mir:                       ; (de cara a la derecha: la zona, al otro lado)
    lda g_x
    clc
    adc h_zr
    sta gt0
    lda g_x+1
    adc #0
    sta gt1
    lda g_x
    clc
    adc h_zl
    sta gt2
    lda g_x+1
    adc #0
    sta gt3
@t0:    lda y_wx                ; su borde derecho (x + 12) a la derecha de xl
    clc
    adc #12
    sta gt4
    lda y_wx+1
    adc #0
    sta gt5
    lda gt4
    cmp gt0
    lda gt5
    sbc gt1
    bcc @no
    lda y_wx                ; y su borde izquierdo (x + 3) a la izquierda de xr
    clc
    adc #3
    sta gt4
    lda y_wx+1
    adc #0
    sta gt5
    lda gt2
    cmp gt4
    lda gt3
    sbc gt5
    bcc @no
    lda y_wy                ; sus pies (y + 31) por debajo de y0
    clc
    adc #31
    cmp h_y0
    bcc @no
    ldx #2                  ; su cabeza (y + 2; agachada, y + 16) por encima de y1
    lda y_agacha
    cmp #AG_ABAJO
    bcc @t
    ldx #16
@t: lda y_est
    cmp #E_RUEDA
    bne @u
    ldx #16
@u: txa
    clc
    adc y_wy
    cmp h_y1
    beq @si
    bcs @no
@si:lda #1                  ; el golpe viene de la derecha (o de la izquierda, si se ha vuelto)
    ldx g_mi
    beq @go
    lda #0
@go:jmp jug_dano
@no:rts
.endproc

; Las zonas de golpe (h_zl, h_zr, h_y0, h_y1) de cada ataque: X = cuál (fuerte, tras la Lanza, estocada,
; patada, barrido).
.proc zona
    lda zn_l,x
    sta h_zl
    lda zn_r,x
    sta h_zr
    lda zn_y0,x
    sta h_y0
    lda zn_y1,x
    sta h_y1
    jmp golpe
.endproc
zn_l:  .byte 46, 6, 46, 28, 40
zn_r:  .byte 6, 0, 6, 0, 0
zn_y0: .byte 100, 130, 146, 134, 166
zn_y1: .byte 176, 190, 164, 156, 176

ataques:   .byte 1, 2, 3, 1, 2, 3, 1, 2, 3
etapa:     .byte 3, 2, 2, 1, 1, 1, 0, 0, 0   ; (por segmentos que le quedan)
pares_x:   .byte 40, 104, 168         ; (Yara a partir de aquí: se rompe la pareja que tiene delante)
pares_col: .byte 4, 8, 12

; La barra de vida: g_vida (0-8) segmentos llenos; sólo se redibuja si cambia.
.proc barra
    lda g_vida
    cmp g_vm
    beq @r
    sta g_vm
    ldx #0
@b: txa
    clc
    adc #64*F_HUD2+22
    sta v_lo
    lda #0
    sta v_hi
    lda #T_BARRA
    cpx g_vm
    bcc @l
    lda #T_BARRA_V
@l: stx gt0
    jsr vq_put              ; el tile...
    lda #AREA_ATTR
    sta v_hi
    lda #PAL_BARRA
    jsr vq_put              ; ...y su paleta
    ldx gt0
    inx
    cpx #N_BARRA
    bne @b
@r: rts
.endproc

lay_off:   .byte 0, G_LAY
buf_base:  .byte G_PAT_A, G_PAT_B
n_spr:     .byte "W3L5S.CHR", 0
n_gen:     .byte "W3L5E.DAT", 0
fl_seq:    .byte 0, 32, 64, 32
ef_lo:     EF_LO
ef_hi:     EF_HI
ef_t:      EF_T
ef_a:      EF_A
ef_base:   .byte 0, N_EF, N_EF*2, N_EF*3, N_EF*4, N_EF*5
em_y0:     .byte 40, 80, 120, 160, 190
em_x0:     .byte 90, 130, 170, 210, 110
em_off:    .byte 215, 220, 225, 230, 235     ; (SLOT_E + k) * 5, con SLOT_E = 43
EMBER_PAT  = 110
CHISPA_PAT = 111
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
n_sky:     .byte "W3L5.SKY", 0
txt_sala:  .byte " VOLCAN 3- ", 0     ; (el último, para la paleta del dígito)

VARS_0 = $5F20
_v .set VARS_0                ; (y tras ella las variables del módulo: también fuera de él, a ras de la ventana libre)
f_i = _v             ; (IRQ) el próximo cambio del cielo
_v .set _v + 1
fl_t = _v             ; frames (las llamas)
_v .set _v + 1
fl_b = _v             ; el brasero que toca (0 o 16)
_v .set _v + 1
fl_o = _v             ; el cuadro (0, 32 o 64)
_v .set _v + 1
fl_y = _v
_v .set _v + 1
ls_t = _v       ; losas: 0 entera, 1.. rompiéndose, $FF rota
_v .set _v + N_LOSAS
ls_i = _v
_v .set _v + 1
g_base = _v             ; W3L5E.DAT en la PSRAM
_v .set _v + 3
g_x = _v             ; el General: X de sus pies y línea del suelo
_v .set _v + 2
g_y = _v
_v .set _v + 1
g_p = _v             ; la pose que se pide, la que se ve y la que se sube
_v .set _v + 1
g_c = _v
_v .set _v + 1
g_l = _v
_v .set _v + 1
g_b = _v             ; el búfer que se ve y el que se llena
_v .set _v + 1
g_ob = _v
_v .set _v + 1
g_k = _v             ; patrones subidos y total
_v .set _v + 1
g_np = _v
_v .set _v + 1
g_e = _v             ; la IA: estado, frames, ataques hechos, par de losas, corazones de Yara
_v .set _v + 1
g_t = _v
_v .set _v + 1
g_n = _v
_v .set _v + 1
g_par = _v
_v .set _v + 1
g_yv = _v
_v .set _v + 1
g_f = _v             ; la fase del combate (1, 2) y si la Lanza está en el suelo
_v .set _v + 1
g_ok = _v
_v .set _v + 1
g_h = _v
_v .set _v + 1
g_mi = _v             ; mira hacia la derecha (Yara está a su derecha): 0 o 1, y su FLIP_X
_v .set _v + 1
g_mf = _v
_v .set _v + 1
fl_on = _v             ; destello (frames), y las chispas: cuántos faltan y dónde
_v .set _v + 1
ch_t = _v
_v .set _v + 1
ch_x = _v
_v .set _v + 1
ch_y = _v
_v .set _v + 1
fx_s = _v             ; la máscara: variante pedida, celda por la que va
_v .set _v + 1
fx_i = _v
_v .set _v + 1
em_on = _v             ; las brasas: si ya cayeron, su sitio, y la semilla
_v .set _v + 1
em_r = _v
_v .set _v + 1
em_y = _v
_v .set _v + 5
em_x = _v             ; golpes que ha recibido el General (fase 3)
_v .set _v + 5
h_zl = _v             ; la zona de golpe
_v .set _v + 1
h_zr = _v
_v .set _v + 1
h_y0 = _v
_v .set _v + 1
h_y1 = _v
_v .set _v + 1
g_vida = _v             ; la vida del General (segmentos de la barra) y la que muestra
_v .set _v + 1
g_vm = _v
_v .set _v + 1
g_lz = _v             ; 1 = ya le dio un lanzazo (el segundo cuenta como golpe)
_v .set _v + 1
gt0 = _v             ; temporales
_v .set _v + 1
gt1 = _v
_v .set _v + 1
gt2 = _v
_v .set _v + 1
gt3 = _v
_v .set _v + 1
gt4 = _v
_v .set _v + 1
gt5 = _v
_v .set _v + 1
gt6 = _v
_v .set _v + 1
lay = $5E00                ; (fuera de la ventana: el mapa del nivel mide aquí 20 columnas, y NIVEL llega a $62FF)
; la colocación de cada búfer: patrones, sprites, (dx, dy, flags, patrón)...
sal_ya = _v
_v .set _v + 1
VARS_N = _v - VARS_0
