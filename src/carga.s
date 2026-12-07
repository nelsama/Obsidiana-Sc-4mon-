; Carga de los datos desde la SD (fase 6a), con la ROM API del monitor v3
; (FAT, carpeta actual: los archivos van junto a OBSIDIAN.BIN).
;
;   carga_yara   al arrancar: YARA.ANI (caché de patrones de Yara y tabla de
;                frames) -> ANI, y MUSICA.SND (las canciones) -> MUS, para
;                todo el juego.
;   carga_menu   MENU.CHR -> CARGA -> VRAM, y TITULO.PAN o MAPA.PAN -> CARGA.
;   carga_juego  Wm.CHR (patrones de fondo y sprite y paletas del mundo) ->
;                CARGA ($3E00-$4DFF, 4 KB) -> VRAM, y el nivel niv_num.
;   carga_nivel  WmLn.LVL -> CARGA; niv_carga lo copia a NIVEL y las tablas.
; (m = mundo, n = niv_num.)
;
; Al entrar en un nivel se ve «SELVA 1-n» (o «TEMPLO 2-n») y «CARGANDO». Si falta un archivo (o no cabe)
; sale «FALTA nombre» y el pulsador B vuelve al monitor.
.include "hardware.s"
.include "gfx.inc"
.include "nivel.inc"
.include "menu.inc"
.import vid_gfx, pon_celda, input_read
.importzp c_fila, c_col, c_pal, joy
.export carga_ani, carga_muerte, carga_yara, carga_menu, carga_juego, carga_nivel, sav_lee, sav_guarda
.export sav, mundo
.importzp progreso, y_vidas, o_jade
.exportzp niv_num

R_OPEN  = $BF06             ; nombre en $F4
R_READ  = $BF09             ; búfer en $F0, largo en $F2; A/X = leídos
R_CLOSE = $BF0C
R_SIZE  = $BF0F             ; A/X = tamaño del archivo abierto
R_CREATE = $BF3C            ; nombre en $F4, tamaño en $F6 (lo deja abierto)
R_WRITE = $BF3F             ; búfer en $F4, largo en $F6
SAV_TAM = 32
SAV_VER = 1
FILA_TXT = 14

.assert ANI + YARA_ANI_TAM <= MUS, error, "YARA.ANI no cabe en ANI (hasta MUS)"
.assert W1_CHR_TAM <= CARGA_MAX, error, "W1.CHR no cabe en CARGA"
.assert W1S_CHR_TAM <= CARGA_MAX, error, "W1S.CHR no cabe en CARGA"
.assert MENU_CHR_TAM <= CARGA_MAX, error, "MENU.CHR no cabe en CARGA"

.zeropage
c_dst: .res 2               ; destino de lee
c_max: .res 2               ; y lo que cabe allí
c_nom: .res 2               ; nombre del archivo (para el aviso)
c_txt: .res 2               ; textos
c_y:   .res 1
niv_num: .res 1             ; nivel del mundo (1..N_NIV_W1)
.bss
mundo: .res 1               ; mundo en curso (1-3; se pone en main al arrancar)
n_lvl: .res 12              ; "WmLn.LVL" (o "PRUEBA.LVL", "PUERTAS.LVL")
sav:   .res SAV_TAM         ; OBSIDIAN.SAV: 'O','B', versión, progreso, vidas,
                            ; jade (BCD), 0..., suma de los 31 primeros
.code
; Al arrancar: «CARGANDO» y la caché de Yara (se queda para todo el juego).
.proc carga_yara
    ldx #<txt_cargando
    ldy #>txt_cargando
    jsr texto
    jsr carga_ani
    lda #<MUS
    sta c_dst
    lda #>MUS
    sta c_dst+1
    lda #<MUS_MAX
    sta c_max
    lda #>MUS_MAX
    sta c_max+1
    lda #<n_mus
    ldx #>n_mus
    jmp lee
.endproc

; YARA.ANI -> ANI (al arrancar y al reaparecer tras la muerte).
.proc carga_ani
    lda #<n_ani
    ldx #>n_ani
    ; (sigue)
.endproc

; Archivo A/X -> ANI.
.proc ani_lee
    pha
    lda #<ANI
    sta c_dst
    lda #>ANI
    sta c_dst+1
    lda #<(MUS - ANI)
    sta c_max
    lda #>(MUS - ANI)
    sta c_max+1
    pla
    jmp lee
.endproc

; Al morir Yara: MUERTE.ANI -> ANI, encima de su caché de patrones (que no hace
; falta mientras muere); al reaparecer se vuelve a leer YARA.ANI (carga_ani).
.proc carga_muerte
    lda #<n_muerte
    ldx #>n_muerte
    jmp ani_lee
.endproc

; Título, mapa o historia: los tiles a la VRAM (Y = 0: MENU.CHR; Y = n:
; Hn.CHR, la página n de la historia) y la pantalla A/X en CARGA (menu.s la
; dibuja).
.proc carga_menu
    pha
    txa
    pha
    jsr a_carga
    tya
    beq @menu
    ora #'0'                ; (el programa está en RAM: se cambia el dígito)
    sta n_hchr+1
    lda #<n_hchr
    ldx #>n_hchr
    bne @lee
@menu:
    lda #<n_menu
    ldx #>n_menu
@lee:
    jsr lee
    lda #<CARGA
    ldx #>CARGA
    jsr vid_gfx
    jsr a_carga
    pla
    tax
    pla
    jmp lee
.endproc

; Entrar en el nivel niv_num del mundo: «SELVA 1-n / CARGANDO», Wm.CHR a la
; VRAM y el nivel en CARGA.
.proc carga_juego
    ldx #<txt_carga         ; «SELVA 1-n» (o «TEMPLO 2-n») y «CARGANDO»
    ldy #>txt_carga
    lda mundo
    cmp #2
    bne @t
    ldx #<txt_carga2
    ldy #>txt_carga2
@t: jsr texto
    lda #FILA_TXT
    sta c_fila
    lda #22                 ; el dígito tras el nombre: 23 (SELVA), 24 (TEMPLO)
    clc
    adc mundo
    sta c_col
    lda niv_num
    ora #'0'
    jsr pon_celda
    lda mundo               ; "Wm.CHR", "WmS.CHR" (el programa está en RAM)
    ora #'0'
    sta n_chr+1
    sta n_spr+1
    lda #<n_chr
    ldx #>n_chr
    jsr chr_a_vram          ; tiles del fondo y paletas
    lda #<n_spr
    ldx #>n_spr
    jsr chr_a_vram          ; los patrones de sprite (enemigos y efectos)
    ldx #<txt_borra         ; los tiles propios del nivel van en huecos de la
    ldy #>txt_borra         ; fuente (la C y la G): «CARGANDO» se borra antes
    jsr texto
    jsr chr_propio          ; y los del nivel, si tiene (la aldea del 1-1)
    ; (sigue)
.endproc

; Lee el nivel niv_num en CARGA (W1Ln.LVL).
.proc carga_nivel
    jsr a_carga
    jsr nombre_nivel
    lda #<n_lvl
    ldx #>n_lvl
    jmp lee
.endproc

; (No va entre carga_juego y carga_nivel: carga_juego sigue en carga_nivel.)
; Lee el archivo A/X (formato de W1.CHR) en CARGA y lo vuelca a la VRAM.
.proc chr_a_vram
    pha
    txa
    pha
    jsr a_carga
    pla
    tax
    pla
    jsr lee
    lda #<CARGA
    ldx #>CARGA
    jmp vid_gfx
.endproc

; n_lvl = "W1Ln.LVL" (o el nivel fijo de las variantes de prueba).
.proc nombre_nivel
    ldx #11
@n: lda t_lvl,x
    sta n_lvl,x
    dex
    bpl @n
.ifndef NIVEL_FIJO
    lda niv_num
    ora #'0'
    sta n_lvl+3
    lda mundo
    ora #'0'
    sta n_lvl+1
.endif
    rts
.endproc

; Tiles propios del nivel (W1Ln.CHR, tools/chr_nivel.py), si existen: se
; vuelcan encima de los del mundo y ocupan sus huecos.
.proc chr_propio
.ifndef NIVEL_FIJO
    jsr nombre_nivel
    lda #'C'                ; "W1Ln.CHR"
    sta n_lvl+5
    lda #'H'
    sta n_lvl+6
    lda #'R'
    sta n_lvl+7
    lda #<n_lvl
    sta $F4
    lda #>n_lvl
    sta $F5
    jsr R_OPEN
    cmp #0
    bne @no                 ; no tiene: sólo los del mundo
    jsr R_CLOSE
    jsr a_carga
    lda #<n_lvl
    ldx #>n_lvl
    jsr lee
    lda #<CARGA
    ldx #>CARGA
    jmp vid_gfx
@no:
.endif
    rts
.endproc

; Partida guardada (OBSIDIAN.SAV, 32 bytes). Se crea la primera vez y
; después se reescribe en su sitio (como los récords de DeathCanyon).
; sav_lee: C = 0 si hay una válida (la deja en sav); C = 1 si no.
.proc sav_lee
    lda #<n_sav
    sta $F4
    lda #>n_sav
    sta $F5
    jsr R_OPEN
    cmp #0
    bne @no                 ; aún no existe
    jsr R_SIZE
    cmp #SAV_TAM
    bne @cierra
    txa
    bne @cierra
    jsr a_sav
    jsr R_READ
    jsr R_CLOSE
    lda sav                 ; ¿válida?
    cmp #'O'
    bne @no
    lda sav+1
    cmp #'B'
    bne @no
    lda sav+2
    cmp #SAV_VER
    bne @no
    jsr suma
    cmp sav+SAV_TAM-1
    bne @no
    clc
    rts
@cierra:
    jsr R_CLOSE
@no:
    sec
    rts
.endproc

; Guarda progreso, vidas y jade.
.proc sav_guarda
    ldx #SAV_TAM-1
    lda #0
@c: sta sav,x
    dex
    bpl @c
    lda #'O'
    sta sav
    lda #'B'
    sta sav+1
    lda #SAV_VER
    sta sav+2
    lda progreso
    sta sav+3
    lda y_vidas
    sta sav+4
    lda o_jade
    sta sav+5
    jsr suma
    sta sav+SAV_TAM-1
    lda #<n_sav
    sta $F4
    lda #>n_sav
    sta $F5
    jsr R_OPEN
    cmp #0
    beq @escribe
    lda #<n_sav             ; la primera vez: crearlo
    sta $F4
    lda #>n_sav
    sta $F5
    lda #SAV_TAM
    sta $F6
    lda #0
    sta $F7
    jsr R_CREATE
    cmp #0
    bne @fin                ; (sin sitio: no se guarda)
@escribe:
    lda #<sav
    sta $F4
    lda #>sav
    sta $F5
    lda #SAV_TAM
    sta $F6
    lda #0
    sta $F7
    jsr R_WRITE
    jmp R_CLOSE
@fin:
    rts
.endproc

; $F0/$F2 = sav, 32 bytes (para R_READ).
.proc a_sav
    lda #<sav
    sta $F0
    lda #>sav
    sta $F1
    lda #SAV_TAM
    sta $F2
    lda #0
    sta $F3
    rts
.endproc

; A = suma de los 31 primeros bytes de sav.
.proc suma
    lda #0
    ldx #SAV_TAM-2
    clc
@s: adc sav,x
    dex
    bpl @s
    rts
.endproc

; Destino: el búfer CARGA.
.proc a_carga
    lda #<CARGA
    sta c_dst
    lda #>CARGA
    sta c_dst+1
    lda #<CARGA_MAX
    sta c_max
    lda #>CARGA_MAX
    sta c_max+1
    rts
.endproc

; Lee el archivo A/X (nombre terminado en 0) en c_dst: como mucho c_max
; bytes. Si no está o no cabe, no vuelve (pantalla de aviso).
.proc lee
    sta $F4
    sta c_nom
    stx $F5
    stx c_nom+1
    jsr R_OPEN
    cmp #0
    bne falta
    jsr R_SIZE              ; ¿cabe?
    sta $F2
    stx $F3
    lda c_max
    cmp $F2
    lda c_max+1
    sbc $F3
    bcc @grande
    lda c_dst
    sta $F0
    lda c_dst+1
    sta $F1
    jsr R_READ
    jmp R_CLOSE
@grande:
    jsr R_CLOSE
    ; (sigue)
.endproc

; «FALTA nombre» y, con B, vuelta al monitor.
.proc falta
    ldx #<txt_falta
    ldy #>txt_falta
    jsr texto
    lda #FILA_TXT + 4
    sta c_fila
    lda #20
    sta c_col
    ldy #0
@c: lda (c_nom),y
    beq @espera
    sty c_y
    jsr pon_celda           ; (destruye Y)
    inc c_col
    ldy c_y
    iny
    bne @c
@espera:
    jsr input_read
    lda joy
    and #J_PAUSE
    beq @espera
    lda #1                  ; sin BOOT.INI
    sta SYSFLAGS
    jmp (RESET_VEC)
.endproc

; Escribe ya los textos X/Y: fila, columna, texto, 0; $FF = fin.
.proc texto
    stx c_txt
    sty c_txt+1
    ldy #0
@bloque:
    lda (c_txt),y
    cmp #$FF
    beq @fin
    sta c_fila
    iny
    lda (c_txt),y
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
@car:
    iny
    lda (c_txt),y
    beq @sig
    tax
    tya
    pha
    txa
    jsr pon_celda           ; (destruye Y)
    inc c_col
    pla
    tay
    bne @car
@sig:
    iny
    bne @bloque
@fin:
    rts
.endproc

.rodata
n_ani: .byte "YARA.ANI", 0
n_mus: .byte "MUSICA.SND", 0
n_muerte: .byte "MUERTE.ANI", 0
n_chr: .byte "W1.CHR", 0
n_spr: .byte "W1S.CHR", 0
n_menu: .byte "MENU.CHR", 0
n_hchr: .byte "H?.CHR", 0
n_sav:  .byte "OBSIDIAN.SAV", 0
.ifdef PUERTAS
t_lvl: .byte "PUERTAS.LVL", 0     ; (12 bytes, como n_lvl)
.elseif .defined(NIVEL_FIJO)
t_lvl: .byte "PRUEBA.LVL", 0, 0
.else
t_lvl: .byte "W1L?.LVL", 0, 0, 0, 0
.endif
txt_carga:
    .byte FILA_TXT, 15, "SELVA 1-", 0
    .byte FILA_TXT + 2, 15, "CARGANDO", 0, $FF
txt_carga2:
    .byte FILA_TXT, 15, "TEMPLO 2-", 0
txt_cargando:
    .byte FILA_TXT + 2, 15, "CARGANDO", 0, $FF
txt_borra:
    .byte FILA_TXT + 2, 15, "        ", 0, $FF
txt_falta:
    .byte FILA_TXT + 4, 14, "FALTA", 0
    .byte FILA_TXT + 6, 12, "B: AL MONITOR", 0, $FF
