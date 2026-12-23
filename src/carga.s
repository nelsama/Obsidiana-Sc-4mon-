; Carga de los datos (fase 6a; desde la PSRAM, fase PSRAM P2).
;
; Al arrancar se copia OBSIDIAN.DAT (todos los datos: tools/almacen.py) de la
; SD a la PSRAM, en $010000, con la ROM API ps_load (monitor v3.7). Después
; cada «archivo» se busca por su nombre en el directorio del .DAT y se copia
; por el puerto de la PSRAM: la SD sólo se lee al arrancar (y la partida).
;
;   carga_yara   al arrancar: el almacén (en trozos de 4 KB, con la pantalla
;                de carga: la Lanza se enciende de la contera a la punta); de YARA.ANI y MUERTE.ANI sólo las
;                tablas -> YANI y MANI (los patrones se quedan en la PSRAM,
;                en yara_ps y muerte_ps; fase PSRAM P3) y MUSICA.SND (las
;                canciones) -> MUS, para todo el juego.
;   carga_menu   MENU.CHR o Hn.CHR -> VRAM; deja el puerto en la pantalla.
;   carga_juego  Wm.CHR (patrones de fondo y sprite y paletas del mundo) ->
;                VRAM, y el nivel niv_num.
;   carga_nivel  guarda en niv_ps dónde está WmLn.LVL (niv_carga lo lee de ahí).
;   carga_anim_* / carga_liana: los tiles animados, que se leen de la PSRAM.
; Desde la fase PSRAM P4 no hay búfer: todo se lee en orden por el puerto.
; (m = mundo, n = niv_num.)
;
; Al entrar en un nivel se ve «SELVA 1-n» (o «TEMPLO 2-n») y «CARGANDO». Si falta un archivo (o no cabe)
; sale «FALTA nombre» y el pulsador B vuelve al monitor.
.include "hardware.s"
.include "gfx.inc"
.include "nivel.inc"
.include "menu.inc"
.include "muerte.inc"
.import vid_w2, vid_gfx, vid_anim, pon_celda, input_read, vid_frame, vid_fundido, vid_negro, vid_colores
.importzp c_fila, c_col, c_pal, joy
.export yara_ps, muerte_ps, niv_ps, niv_ver, carga_yara, carga_menu, carga_juego, carga_nivel, sav_lee, sav_guarda
.export carga_musica, carga_tab, carga_anim_menu, carga_anim_nivel, carga_liana, carga_fondo, sol_ps
.export w2e_ps, carga_spr_tras_morir, pag_car
.import __OVL2_RUN__, __OVL2_SIZE__, __OVL3_SIZE__, __OVL7_SIZE__, __OVL11_SIZE__, __OVL12_SIZE__
.export carga_w3, carga_jefe, abre
.export sav, mundo
.importzp progreso, y_vidas, o_jade
.exportzp niv_num

R_OPEN  = $BF06             ; nombre en $F4
R_READ  = $BF09             ; búfer en $F0, largo en $F2; A/X = leídos
R_CLOSE = $BF0C
R_SIZE  = $BF0F             ; A/X = tamaño del archivo abierto
R_CREATE = $BF3C            ; nombre en $F4, tamaño en $F6 (lo deja abierto)
R_WRITE = $BF3F             ; búfer en $F4, largo en $F6
PS_LOAD = $BFA0             ; ps_load_t en A/X (monitor v3.7)
SAV_TAM = 32
SAV_VER = 1
FILA_TXT = 14
; La pantalla de carga (tools/pantalla_carga.py, CARGA.CHR; su mapa y sus
; colores del destello se copian a YANI, que aún está libre):
TROZO_PAG = $10             ; trozos de 4 KB
L_COLS  = 30                ; la Lanza: 30 columnas x 3 filas de tiles del banco 1
L_COL0  = 5                 ; en la pantalla
L_FILA0 = 13
L_HOJA  = 22                ; primera columna de la hoja
L_DEST  = 90                ; en CARGA.CHR: los 3 colores del destello (x3)
L_CAB   = L_DEST + 18       ; y después la tabla de vid_gfx
L_ENT_HOJA = 32 + (6 - 4) * 4 + 1   ; entrada de la paleta 6 (hoja encendida), color 1

.assert YARA_ANI_TAM - N_YPAT * 16 <= YANI_MAX, error, "las tablas de YARA.ANI no caben en YANI"
.assert MUERTE_ANI_TAM - MUERTE_NP * 16 <= MANI_MAX, error, "las tablas de MUERTE.ANI no caben en MANI"

.zeropage
c_dst: .res 2               ; destino de lee
c_max: .res 2               ; y lo que cabe allí
c_nom: .res 2               ; nombre del archivo (para el aviso)
c_txt: .res 2               ; textos
c_y:   .res 1
niv_num: .res 1             ; nivel del mundo (1..N_NIV_W1)
.bss
ovl_bk: .res 1              ; banco de la ventana al copiar un módulo
mundo: .res 1               ; mundo en curso (1-3; se pone en main al arrancar)
n_lvl: .res 12              ; "WmLn.LVL" (o "PRUEBA.LVL", "PUERTAS.LVL")
a_ofs: .res 3               ; el archivo hallado por busca: desplazamiento
a_tam: .res 2               ; y tamaño
a_lon: .res 1               ; largo del nombre buscado, con su 0
a_sal: .res 2               ; tablas: los bytes de patrones que se saltan
blq:   .res 18              ; ps_load_t: nombre, desplazamiento, bytes (al volver,
                            ; los copiados), dirección en la PSRAM, tamaño (al volver)
l_tot: .res 2               ; tamaño del .DAT en páginas
l_acc: .res 2               ; reparto de los trozos entre las columnas (Bresenham)
l_enc: .res 1               ; columnas encendidas
l_dib: .res 1               ; de ellas, las ya dibujadas
l_x:   .res 1
l_i:   .res 1
yara_ps:   .res 3           ; dirección en la PSRAM de los patrones de Yara
muerte_ps: .res 3           ; y de los de su muerte (registros: p * 16 desde aquí)
niv_ps:    .res 3           ; y del nivel en curso
niv_ver:   .res 1           ; su versión
sol_ps:    .res 3           ; mundo 2: los recortes del sol (W2.SOL)
w2e_ps:    .res 3           ; y los cuadros de sus enemigos (W2.ENE)
sav:   .res SAV_TAM         ; OBSIDIAN.SAV: 'O','B', versión, progreso, vidas,
                            ; jade (BCD), 0..., suma de los 31 primeros
.code
; Al arrancar: OBSIDIAN.DAT a la PSRAM con la pantalla de carga, y las tablas
; de Yara y de su muerte y la música en la RAM (para todo el juego).
.proc carga_yara
    ldx #<txt_cargando
    ldy #>txt_cargando
    jsr texto
    jsr almacen
    lda #<n_ani             ; YARA.ANI: patrones en la PSRAM, tablas -> YANI
    ldx #>n_ani
    jsr nombre
    lda #<YANI
    ldx #>YANI
    jsr destino
    lda #<YANI_MAX
    sta c_max
    lda #>YANI_MAX
    sta c_max+1
    lda #<(N_YPAT * 16)
    ldx #>(N_YPAT * 16)
    jsr tablas
    ldx #2
@y: lda a_ofs,x
    sta yara_ps,x
    dex
    bpl @y
    lda #<n_muerte          ; MUERTE.ANI: igual, tablas -> MANI
    ldx #>n_muerte
    jsr nombre
    lda #<MANI
    ldx #>MANI
    jsr destino
    lda #<MANI_MAX
    sta c_max
    lda #>MANI_MAX
    sta c_max+1
    lda #<(MUERTE_NP * 16)
    ldx #>(MUERTE_NP * 16)
    jsr tablas
    ldx #2
@m: lda a_ofs,x
    sta muerte_ps,x
    dex
    bpl @m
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

; OBSIDIAN.DAT -> PSRAM $010000 en trozos de 4 KB (ps_load con desplazamiento).
; Tras el primero (que trae el directorio y CARGA.CHR) se ve la Lanza; tras
; cada uno se encienden las columnas que tocan. Al acabar, el destello y
; fundido a negro.
.proc almacen
    lda #<n_dat
    sta blq
    lda #>n_dat
    sta blq+1
    lda #0
    ldx #15
@z: sta blq+2,x
    dex
    bpl @z
    sta l_acc
    sta l_acc+1
    sta l_enc
    sta l_dib
@trozo:
    lda #0                  ; 4 KB
    sta blq+6
    sta blq+8
    sta blq+9
    sta blq+13
    lda #TROZO_PAG
    sta blq+7
    lda blq+2               ; destino: ALM_HI * $10000 + desplazamiento
    sta blq+10
    lda blq+3
    sta blq+11
    lda blq+4
    clc
    adc #ALM_HI
    sta blq+12
    lda #<blq
    ldx #>blq
    jsr PS_LOAD
    tax
    beq @bien
    lda #<n_dat
    sta c_nom
    lda #>n_dat
    sta c_nom+1
    jmp falta
@bien:
    lda blq+3               ; ¿el primero?
    ora blq+4
    bne @suma
    lda blq+14              ; el tamaño en páginas (redondeado arriba)
    cmp #1
    lda blq+15
    adc #0
    sta l_tot
    lda blq+16
    adc #0
    sta l_tot+1
    jsr lanza_ini
@suma:
    lda blq+3               ; desplazamiento += 4 KB
    clc
    adc #TROZO_PAG
    sta blq+3
    bcc @cols
    inc blq+4
@cols:
    lda l_acc               ; acc += 16 páginas x 30 columnas
    clc
    adc #<(TROZO_PAG * L_COLS)
    sta l_acc
    lda l_acc+1
    adc #>(TROZO_PAG * L_COLS)
    sta l_acc+1
@col:
    lda l_enc               ; mientras acc >= total: una columna más
    cmp #L_COLS
    bcs @pinta
    lda l_acc
    cmp l_tot
    lda l_acc+1
    sbc l_tot+1
    bcc @pinta
    sta l_acc+1
    lda l_acc
    sbc l_tot
    sta l_acc
    inc l_enc
    bne @col
@pinta:
    jsr lanza_pinta
    lda blq+2               ; ¿desplazamiento < tamaño? otro trozo
    cmp blq+14
    lda blq+3
    sbc blq+15
    lda blq+4
    sbc blq+16
    bcs @fin
    jmp @trozo
@fin:
    lda #L_COLS             ; toda encendida
    sta l_enc
    jsr lanza_pinta
    ; (sigue)
.endproc

; El destello de la hoja (oro claro, oro y la suya) y «CARGANDO» dorado;
; después, fundido a negro y la pantalla limpia para el título.
.proc destello
    lda #7                  ; «CARGANDO» con la paleta del frente (oro)
    ldx #<txt_cargando
    ldy #>txt_cargando
    jsr texto_pal
    lda #<(YANI + L_DEST)
    ldx #>(YANI + L_DEST)
    ldy #6
    jsr colores
    lda #<(YANI + L_DEST + 6)
    ldx #>(YANI + L_DEST + 6)
    ldy #8
    jsr colores
    lda #<(YANI + L_DEST + 12)
    ldx #>(YANI + L_DEST + 12)
    ldy #30
    jsr colores
    jsr vid_negro
    lda #$20                ; la Lanza y el texto fuera (espacios, paleta 0)
    ldx #0
@c: stx l_x
    lda #L_FILA0
    sta c_fila
    txa
    clc
    adc #L_COL0
    sta c_col
    lda #0
    sta c_pal
    ldy #3
@f: sty l_i
    lda #$20
    jsr pon_celda
    inc c_fila
    ldy l_i
    dey
    bne @f
    ldx l_x
    inx
    cpx #L_COLS
    bne @c
    ldx #<txt_nocarga
    ldy #>txt_nocarga
    jmp texto
.endproc

; En el VBLANK, los 3 colores de A/X a la hoja encendida y Y frames de espera.
.proc colores
    pha
    tya
    pha
    jsr vid_frame
    pla
    sta l_i
    pla
    ldy #L_ENT_HOJA
    jsr vid_colores
@e: jsr vid_frame
    dec l_i
    bne @e
    rts
.endproc

; Tras el primer trozo: el mapa de la Lanza y sus colores a YANI, sus tiles y
; paletas a la VRAM (aún a oscuras), la Lanza apagada y fundido para verla.
.proc lanza_ini
    lda #<n_cchr
    ldx #>n_cchr
    jsr abre
    ldy #0
@m: lda PS_DATA
    sta YANI,y
    iny
    cpy #L_CAB
    bne @m
    jsr vid_gfx             ; (el puerto sigue en la tabla)
    ldx #0
@c: lda #0
    jsr lanza_col
    inx
    cpx #L_COLS
    bne @c
    lda #0                  ; fundido para verla (1 frame por paso)
    ldx #1
    jmp vid_fundido
.endproc

; En el VBLANK: las columnas que faltan, encendidas, y las dos siguientes, el
; frente (oro).
.proc lanza_pinta
    jsr vid_frame
@enc:
    ldx l_dib
    cpx l_enc
    bcs @frente
    lda #1
    jsr lanza_col
    inc l_dib
    bne @enc
@frente:
    ldx l_enc
    cpx #L_COLS
    bcs @r
    lda #2
    jsr lanza_col
    inx
    cpx #L_COLS
    bcs @r
    lda #2
    jmp lanza_col
@r: rts
.endproc

; La columna X de la Lanza (se conserva) en el estado A: 0 apagada, 1
; encendida, 2 el frente. Sus celdas vacías no se tocan.
.proc lanza_col
    stx l_x
    tay
    lda pal_asta,y
    cpx #L_HOJA
    bcc @p
    lda pal_hoja,y
@p: ora #$08                ; banco 1
    sta c_pal
    lda #L_FILA0
    sta c_fila
    txa
    clc
    adc #L_COL0
    sta c_col
    txa
@f: sta l_i                 ; l_i = índice en el mapa de CARGA.CHR
    tay
    lda YANI,y
    beq @sig
    jsr pon_celda
@sig:
    inc c_fila
    lda l_i
    clc
    adc #L_COLS
    cmp #L_COLS * 3
    bcc @f
    ldx l_x
    rts
.endproc

.proc nombre                ; c_nom = A/X
    sta c_nom
    stx c_nom+1
    rts
.endproc

.proc destino               ; c_dst = A/X
    sta c_dst
    stx c_dst+1
    rts
.endproc

; Título, mapa o historia: los tiles a la VRAM (Y = 0: MENU.CHR; Y = n:
; Hn.CHR, la página n de la historia) y el puerto en la pantalla A/X (menu.s
; la dibuja leyéndola en orden).
.proc carga_menu
    pha
    txa
    pha
    tya
    beq @menu
    cmp #$FF
    beq @menu2
    jsr pag_car             ; (el programa está en RAM: se cambia la letra de la página)
    sta n_hchr+1
    lda #<n_hchr
    ldx #>n_hchr
    bne @lee
@menu2:
    lda mundo               ; el mapa del mundo 2 o 3 (MENU2.CHR, MENU3.CHR)
    ora #'0'
    sta n_menu2+4
    lda #<n_menu2
    ldx #>n_menu2
    bne @lee
@menu:
    lda #<n_menu
    ldx #>n_menu
@lee:
    jsr chr_a_vram
    pla
    tax
    pla
    jmp abre
.endproc

; Las tablas del mapa del mundo 2 o 3 (MAP2.TAB, MAP3.TAB; tools/mapa_tab.py) a
; NIVEL, que mientras se ve el mapa no se usa.
.proc carga_tab
    lda mundo
    ora #'0'
    sta n_tab+3
    lda #<NIVEL
    ldx #>NIVEL
    jsr destino
    lda #<512
    sta c_max
    lda #>512
    sta c_max+1
    lda #<n_tab
    ldx #>n_tab
    jmp lee
.endproc

; Las canciones en MUS: A = 0, MUSICA.SND; A = 1, MUSICA3.SND (las del mundo 3). Las dos no caben
; juntas en la RAM; snd_pista cambia de archivo al pasar de unas a otras (unos milisegundos).
.proc carga_musica
    pha
    lda #<MUS
    ldx #>MUS
    jsr destino
    lda #<MUS_MAX
    sta c_max
    lda #>MUS_MAX
    sta c_max+1
    pla
    bne @w3
    lda #<n_mus
    ldx #>n_mus
    jmp lee
@w3:lda #<n_mus3
    ldx #>n_mus3
    jmp lee
.endproc

; El carácter del nombre de la página A de la historia (Hn.CHR): 1-9 y desde la 10, A-D.
.proc pag_car
    cmp #10
    bcc @d
    adc #'A' - 11           ; (C = 1)
    rts
@d: ora #'0'
    rts
.endproc

; Los tiles animados de la pantalla: A = 0, el mapa (hueco 0); A = n, la
; página n de la historia, su grupo Y (Hn.AN1 o Hn.AN2, en el hueco Y).
.proc carga_anim_menu
    tax
    beq @mapa
    cmp #$FF
    beq @mapa2
    jsr pag_car
    sta n_han+1
    tya
    clc
    adc #'1'
    sta n_han+5
    lda #<n_han
    ldx #>n_han
    jmp carga_anim
@mapa2:
    lda mundo
    ora #'0'
    sta n_man2+4
    lda #<n_man2
    ldx #>n_man2
    ldy #0
    jsr carga_anim
    lda #'2'                ; MAPm.AN2 al hueco 1 (el volcán del 3; el mundo 2 no lo tiene)
    sta n_man2+8
    lda #<n_man2
    ldx #>n_man2
    ldy #1
    jsr carga_anim
    lda #'1'
    sta n_man2+8
    rts
@mapa:
    lda #<n_man
    ldx #>n_man
    ldy #0
    jmp carga_anim
.endproc

; La liana de la selva, en el hueco 0.
.proc carga_liana
    lda #<n_liana
    ldx #>n_liana
    ldy #0
    ; (sigue)
.endproc

; El archivo A/X, si está, animando en el hueco Y.
.proc carga_anim
    sta c_nom
    stx c_nom+1
    tya
    pha
    jsr busca
    pla
    tay
    bcs @no
    jmp vid_anim
@no:rts
.endproc

; Mundo 2: el cielo (W2.SKY) a la pantalla y dónde están los recortes del sol.
.proc carga_fondo
    lda #<n_sky
    ldx #>n_sky
    jsr abre
    jsr vid_w2
    lda #<n_sol
    ldx #>n_sol
    jsr abre
    lda PS_PTR0
    sta sol_ps
    lda PS_PTR1
    sta sol_ps+1
    lda PS_PTR2
    sta sol_ps+2
    lda #<n_ene
    ldx #>n_ene
    jsr abre
    lda PS_PTR0
    sta w2e_ps
    lda PS_PTR1
    sta w2e_ps+1
    lda PS_PTR2
    sta w2e_ps+2
    ; (sigue en carga_modulo)
.endproc

; Los módulos del templo, que se ejecutan en la ventana de la PSRAM: el de los
; enemigos (segmento OVL2, W2.OVL en el almacén) en el banco BANCO_OVL y el de
; las trampas (OVL3, W2.OVT) en el BANCO_TRA. Se copian por páginas.
.proc carga_modulo
    lda #BANCO_OVL          ; enemigos
    sta ovl_bk
    lda #<n_ovl
    ldx #>n_ovl
    jsr abre
    ldx #>(__OVL2_SIZE__ + 255)
    jsr copia_ovl
    lda #<n_ovt             ; trampas: banco BANCO_TRA
    ldx #>n_ovt
    jsr abre
    lda #BANCO_TRA
    sta ovl_bk
    ldx #>(__OVL3_SIZE__ + 255)
    jsr copia_ovl
    lda #<n_ovf             ; el final de la Serpiente: banco BANCO_FIN
    ldx #>n_ovf
    jsr abre
    lda #BANCO_FIN
    sta ovl_bk
    ldx #>(__OVL11_SIZE__ + 255)
    jsr copia_ovl
    lda #BANCO_OVL          ; (y el de los enemigos se queda en la ventana)
    sta BK_WIN_LO
    rts
.endproc

; El mundo 3: el módulo de su nivel (W3n.OVL: 1 el volcán, 2 las forjas, 3 las
; murallas) a la ventana, y a él. Se copian los 4 KB enteros (lo que sobre tras
; el módulo no se usa).
.proc carga_w3
    lda niv_num             ; el 3-5: antes, el final del General a su banco
    cmp #5
    bne @m
    lda #<n_ovg
    ldx #>n_ovg
    jsr abre
    lda #BANCO_FIN
    sta ovl_bk
    ldx #>(__OVL12_SIZE__ + 255)
    jsr copia_ovl
@m: lda #BANCO_OVL
    sta ovl_bk
    lda niv_num
    ora #'0'
    sta n_ovw+2
    lda #<n_ovw
    ldx #>n_ovw
    jsr abre
    ldx #$10
    jsr copia_ovl
    jmp W3_ENTRA
.endproc

; El 1-5: el módulo del Cazador (W1J.OVL) a la ventana.
.proc carga_jefe
    lda #BANCO_OVL
    sta ovl_bk
    lda #<n_ovj
    ldx #>n_ovj
    jsr abre
    ldx #>(__OVL7_SIZE__ + 255)
    jmp copia_ovl
.endproc

; El puerto está en el archivo; lo copia a la ventana, banco ovl_bk, X páginas.
.proc copia_ovl
    lda ovl_bk
    sta BK_WIN_LO
    lda #0
    sta BK_WIN_HI
    lda #<__OVL2_RUN__
    sta c_dst
    lda #>__OVL2_RUN__
    sta c_dst+1
    ldy #0
@b: lda PS_DATA
    sta (c_dst),y
    iny
    bne @b
    inc c_dst+1
    dex
    bne @b
    rts
.endproc

; Los del nivel (WmLn.AN1, .AN2 y .AN3: las llamas, el río; huecos 1, 2 y 0) y,
; en todos, el jade que flota (JADE.ANM, hueco 3).
.proc carga_anim_nivel
    lda #<n_jade
    ldx #>n_jade
    ldy #3
    jsr carga_anim
    jsr nombre_nivel
    ldx #0
@p: inx                     ; tras el punto, "AN1" y "AN2"
    lda n_lvl-1,x
    cmp #'.'
    bne @p
    lda #'A'
    sta n_lvl,x
    lda #'N'
    sta n_lvl+1,x
    lda #'1'
    sta n_lvl+2,x
    txa
    pha
    lda #<n_lvl
    ldx #>n_lvl
    ldy #1
    jsr carga_anim
    pla
    pha
    tax
    inc n_lvl+2,x
    lda #<n_lvl
    ldx #>n_lvl
    ldy #2
    jsr carga_anim
    pla
    tax
    inc n_lvl+2,x           ; el 3.º (AN3) va al hueco 0: las del fondo del 3-4 (W3L4.AN3)
    lda #<n_lvl
    ldx #>n_lvl
    ldy #0
    jmp carga_anim
.endproc

; Entrar en el nivel niv_num del mundo: «SELVA 1-n / CARGANDO», Wm.CHR a la
; VRAM y el nivel.
.proc carga_juego
    ldx #<txt_carga         ; «SELVA 1-n» (o «TEMPLO 2-n») y «CARGANDO»
    ldy #>txt_carga
    lda mundo
    cmp #2
    bcc @t
    beq @w2
    ldx #<txt_carga3
    ldy #>txt_carga3
    bne @t
@w2:ldx #<txt_carga2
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

; El nivel niv_num (W1Ln.LVL): niv_ps = dónde está.
.proc carga_nivel
    jsr nombre_nivel
    lda #<n_lvl
    ldx #>n_lvl
    jsr abre
    lda PS_PTR0
    sta niv_ps
    lda PS_PTR1
    sta niv_ps+1
    lda PS_PTR2
    sta niv_ps+2
    lda PS_DATA             ; 'L'
    lda PS_DATA             ; versión (4: con río)
    sta niv_ver
    rts
.endproc

; Tras morir (player.s, muerte_fin): la muerte de Yara pisa los patrones de sprite
; 232-244 (su búfer doble), que en el templo son fijos (la salpicadura de la piraña,
; el cuerpo de la Serpiente y su polvo): se vuelve a leer WmS.CHR entero.
.proc carga_spr_tras_morir
    lda mundo               ; (mundo 3: el arquero usa los del búfer de la muerte)
    cmp #1
    beq @r
    lda niv_num             ; (el 3-5 no usa esos patrones y W3S.CHR pisa los de dos poses del General)
    cmp #5
    bne @w
    lda mundo
    cmp #3
    beq @p
@w: lda #<n_spr
    ldx #>n_spr
    jsr chr_a_vram
@p: jmp chr_propio          ; (y los del nivel: en el 3-5, la brasa, la chispa y la Lanza de Obsidiana
@r: rts                     ; están en 110-117, que W3S.CHR pisa)
.endproc

; (No va entre carga_juego y carga_nivel: carga_juego sigue en carga_nivel.)
; El archivo A/X (formato de W1.CHR) a la VRAM.
.proc chr_a_vram
    jsr abre
    jmp vid_gfx
.endproc

; El puerto en el archivo A/X del almacén; si no está, pantalla de aviso.
.proc abre
    sta c_nom
    stx c_nom+1
    jsr busca
    bcs @no
    rts
@no:jmp falta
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
.ifdef RAMPAS               ; los tiles provisionales de las rampas
    lda #<n_ramp
    ldx #>n_ramp
    jmp chr_a_vram
.endif
.ifndef NIVEL_FIJO
    jsr nombre_nivel
    lda #'C'                ; "W1Ln.CHR"
    sta n_lvl+5
    lda #'H'
    sta n_lvl+6
    lda #'R'
    sta n_lvl+7
    lda #<n_lvl
    sta c_nom
    lda #>n_lvl
    sta c_nom+1
    jsr busca
    bcs @no                 ; no tiene: sólo los del mundo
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

; Copia el archivo A/X (nombre terminado en 0) del almacén a c_dst: como
; mucho c_max bytes. Si no está o no cabe, no vuelve (pantalla de aviso).
.proc lee
    sta c_nom
    stx c_nom+1
    jsr busca
    bcc copia
    jmp falta
.endproc

; El archivo c_nom deja en la PSRAM sus primeros A/X bytes (los patrones) y
; copia el resto (las tablas) a c_dst, como mucho c_max bytes. Deja en a_ofs
; la dirección de su principio en la PSRAM (con ALM_HI).
.proc tablas
    sta a_sal
    stx a_sal+1
    jsr busca
    bcs @no
    lda a_ofs+2
    clc
    adc #ALM_HI
    sta a_ofs+2
    lda a_tam               ; lo que se copia
    sec
    sbc a_sal
    sta a_tam
    lda a_tam+1
    sbc a_sal+1
    sta a_tam+1
    bcc @no
    lda a_ofs               ; desde detrás de los patrones
    clc
    adc a_sal
    sta PS_PTR0
    lda a_ofs+1
    adc a_sal+1
    sta PS_PTR1
    lda a_ofs+2
    adc #0
    sta PS_PTR2
    jmp copia
@no:jmp falta
.endproc

; Copia a_tam bytes del puerto a c_dst si caben en c_max.
.proc copia
    lda c_max               ; ¿cabe?
    cmp a_tam
    lda c_max+1
    sbc a_tam+1
    bcs @si
@no:jmp falta
@si:ldy #0
    ldx a_tam+1             ; las páginas enteras
    beq @resto
@pag:
    lda PS_DATA
    sta (c_dst),y
    iny
    bne @pag
    inc c_dst+1
    dex
    bne @pag
@resto:
    ldx a_tam               ; y lo que queda
    beq @fin
@r: lda PS_DATA
    sta (c_dst),y
    iny
    dex
    bne @r
@fin:
    rts
.endproc

; Busca el nombre (c_nom) en el directorio del almacén. C = 0: hallado, con
; su tamaño en a_tam y el puerto apuntando a sus datos; C = 1: no está.
.proc busca
    ldy #0                  ; largo del nombre, con su 0
@l: lda (c_nom),y
    beq @l0
    iny
    bne @l
@l0:iny
    sty a_lon
    lda #0
    sta PS_PTR0
    sta PS_PTR1
    lda #ALM_HI
    sta PS_PTR2
    lda PS_DATA             ; cuántos archivos
    sta c_y
@ent:
    ldy #0
    ldx #0                  ; X = diferencias
@k: lda PS_DATA             ; (los 12 bytes del nombre, siempre)
    cpy a_lon
    bcs @s
    cmp (c_nom),y
    beq @s
    inx
@s: iny
    cpy #12
    bne @k
    ldy #0
@d: lda PS_DATA             ; desplazamiento (3) y tamaño (2)
    sta a_ofs,y
    iny
    cpy #5
    bne @d
    txa
    beq @hallado
    dec c_y
    bne @ent
    sec
    rts
@hallado:
    lda a_ofs
    sta PS_PTR0
    lda a_ofs+1
    sta PS_PTR1
    lda a_ofs+2
    clc
    adc #ALM_HI
    sta PS_PTR2
    rts                     ; (C = 0)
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
    lda #0                  ; a la vista (al arrancar la pantalla está a oscuras)
    ldx #1
    jsr vid_fundido
@b: jsr input_read
    lda joy
    and #J_PAUSE
    beq @b
    lda #1                  ; sin BOOT.INI
    sta SYSFLAGS
    jmp (RESET_VEC)
.endproc

; Escribe ya los textos X/Y: fila, columna, texto, 0; $FF = fin.
.proc texto
    lda #PAL_TEXTO
    ; (sigue)
.endproc

; Igual, con la paleta A.
.proc texto_pal
    sta l_x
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
    lda l_x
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
; Paletas de la Lanza por estado (apagada, encendida, frente): la 2 es la del
; texto y la 3 no se usa (su color 3 es el de fondo).
pal_asta: .byte 1, 4, 7
pal_hoja: .byte 5, 6, 7
n_cchr: .byte "CARGA.CHR", 0
n_liana: .byte "LIANA.ANM", 0
n_jade:  .byte "JADE.ANM", 0
n_man:  .byte "MAPA.AN1", 0
n_man2: .byte "MAPA2.AN1", 0
n_sky:  .byte "W2.SKY", 0
n_sol:  .byte "W2.SOL", 0
n_ene:  .byte "W2.ENE", 0
n_ovl:  .byte "W2.OVL", 0
n_ovt:  .byte "W2.OVT", 0
n_ovf:  .byte "W2F.OVL", 0
n_ovg:  .byte "W3G.OVL", 0
n_ovw:  .byte "W3?.OVL", 0
n_ovj:  .byte "W1J.OVL", 0
n_han:  .byte "H?.AN1", 0
n_dat: .byte "OBSIDIAN.DAT", 0
n_ani: .byte "YARA.ANI", 0
n_mus: .byte "MUSICA.SND", 0
n_mus3: .byte "MUSICA3.SND", 0
n_muerte: .byte "MUERTE.ANI", 0
n_chr: .byte "W1.CHR", 0
n_spr: .byte "W1S.CHR", 0
n_menu: .byte "MENU.CHR", 0
n_menu2: .byte "MENU2.CHR", 0
n_tab:  .byte "MAP2.TAB", 0
n_hchr: .byte "H?.CHR", 0
n_sav:  .byte "OBSIDIAN.SAV", 0
.ifdef RAMPAS
n_ramp: .byte "RAMPAS.CHR", 0
t_lvl: .byte "RAMPAS.LVL", 0, 0   ; (12 bytes, como n_lvl)
.elseif .defined(PUERTAS)
t_lvl: .byte "PUERTAS.LVL", 0     ; (12 bytes, como n_lvl)
.elseif .defined(NIVEL_FIJO)
t_lvl: .byte "PRUEBA.LVL", 0, 0
.else
t_lvl: .byte "W1L?.LVL", 0, 0, 0, 0
.endif
txt_carga:
    .byte FILA_TXT, 15, "SELVA 1-", 0
    .byte FILA_TXT + 2, 15, "CARGANDO", 0, $FF
txt_carga3:
    .byte FILA_TXT, 16, "VOLCAN 3-", 0
    .byte FILA_TXT + 2, 15, "CARGANDO", 0, $FF
txt_carga2:
    .byte FILA_TXT, 15, "TEMPLO 2-", 0
txt_cargando:               ; (la del arranque, bajo la Lanza)
    .byte L_FILA0 + 4, 16, "CARGANDO", 0, $FF
txt_nocarga:
    .byte L_FILA0 + 4, 16, "        ", 0, $FF
txt_borra:
    .byte FILA_TXT + 2, 15, "        ", 0, $FF
txt_falta:
    .byte FILA_TXT + 4, 14, "FALTA", 0
    .byte FILA_TXT + 6, 12, "B: AL MONITOR", 0, $FF
