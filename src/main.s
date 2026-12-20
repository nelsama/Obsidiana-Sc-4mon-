; Obsidiana - arranque, título -> mapa -> nivel (fase 7a) y bucle de frame.
; Las variantes de prueba (NIVEL_FIJO) van directas a su nivel.
.include "hardware.s"
.include "gfx.inc"
.import vid_fade_ini, vid_fade, vid_negro, vid_sol
.import vid_init, vid_frame, vid_flush, spr_prepara, vid_celda
.import input_init, input_read
.import jug_partida, jug_nivel, jug_frame, jug_dibuja, anim_init
.import act_init, act_reinicia, act_frame, act_dibuja
.import obj_init, obj_nivel, obj_frame
.import carga_w3, carga_jefe
.import carga_yara, carga_juego, carga_liana, carga_anim_nivel, carga_fondo, titulo, mapa, historia, sav_guarda, sav, mundo
.import sal_init, sal_frame, tab_frame, tab_dibuja, interludio, interludio2, final
.import hud_init, hud_frame, pon_celda
.import snd_init, snd_frame, snd_play, snd_pista
.import niv_carga, cam_init, cam_sigue, niv_tapa
.importzp sc_x, tarde, v_lo, v_hi, joy, joy_new, c_fila, c_col, c_pal
.importzp y_wx, cam_cols, y_reaparece, n_fin, niv_num, progreso, p_visto, y_vidas, o_jade, N_NIV_W1, y_resp_c
.exportzp us_cpu_max, us_vbl_max, frames, no_cuenta
.export cine_on, cine_joy, g_fin
.bss
g_fin:    .res 1            ; 1 = vencido el General: poner su final
cine_on:  .res 1            ; 1 = lo que se pulsa lo manda el juego (presentación del 2-5)
cine_joy: .res 1            ; y esto es lo que «pulsa»
.zeropage
llegando:  .res 1           ; 1 = Yara llega caminando (2-1)
frames:     .res 2
us_ini:     .res 2          ; µs al empezar el VBLANK
us_cpu:     .res 2          ; µs usados en el último frame (VBLANK + lógica)
us_cpu_max: .res 2
us_vbl:     .res 2          ; µs del volcado en el VBLANK
us_vbl_max: .res 2
t0:         .res 1
no_cuenta:  .res 1          ; 1 = este frame no cuenta para el máximo
.code
reset:
    sei
    cld
    ldx #$FF
    txs
    lda #$A5                ; ¿llega la RAM hasta $7FFF? (hardware de 32 KB)
    sta $7FFF
    cmp $7FFF
    bne sin_ram
    lda #$5A
    sta $7FFF
    cmp $7FFF
    beq con_ram
sin_ram:
    jsr vid_init
    ldx #0
@a: lda txt_ram,x
    beq parado
    stx t0
    lda #10
    sta c_fila
    txa
    clc
    adc #9
    sta c_col
    lda #PAL_TEXTO
    sta c_pal
    lda txt_ram,x
    jsr pon_celda
    ldx t0
    inx
    bne @a
parado:
    jmp parado

con_ram:
    jsr vid_fade_ini        ; (a oscuras: cada pantalla se hace a escondidas y se funde)
    jsr vid_init
    jsr snd_init
    jsr input_init
    jsr carga_yara          ; la caché de Yara, para todo el juego
    lda #0
    sta frames
    sta frames+1
    lda #1                  ; el mundo 1 (TEMPLO=1: el 2)
.ifdef TEMPLO
    lda #2
.endif
.ifdef W3
    lda #3
.endif
    sta mundo
.ifdef DEPURA
    jsr borra_max
.endif
.if .defined(NIVEL_FIJO) .or .defined(TEMPLO) .or .defined(W3)
    ; Variantes de prueba (TEMPLO=1: directa al 2-1, con sus archivos): directas al nivel. Superado, otra vez con las
    ; mismas vidas y jade; fin de partida, partida nueva.
    lda #1
.ifdef NIV_W2
    lda #NIV_W2             ; NIV=n: directa al nivel 2-n (TEMPLO=1 NIV=2 -> el 2-2)
.endif
.ifdef JEFE2
    lda #5                  ; JEFE2=1: directa al santuario de la Serpiente (2-5)
.endif
.ifdef NIV_W3
    lda #NIV_W3             ; W3=2: directa al 3-2; W3=3, al 3-3
.endif
    sta niv_num
@nueva_p:
    jsr partida_nueva
@prueba:
    jsr jugar
    bcc @nueva_p
.if .defined(TEMPLO) .and (.not .defined(NIV_W2)) .and (.not .defined(JEFE2))
    ; TEMPLO=1 a secas: el mundo 2 entero, del 2-1 al 2-5 y vuelta al 2-1
    inc niv_num
    lda niv_num
    cmp #6
    bcc @prueba
    lda #1
    sta niv_num
.endif
    bcs @prueba             ; (C = 1: superado)
    bcc @nueva_p
.else
@titulo:
    lda #1
    sta mundo
    jsr titulo              ; A = 0 nueva partida, 1 continuar, 2 salir
    beq @nueva
    cmp #1
    beq @continua
    lda #0                  ; salir: reinicio con BOOT.INI (autoarranque)
    sta SYSFLAGS
    jmp (RESET_VEC)
@continua:
    jsr partida_nueva       ; la guardada (sav, leída en el título)
    lda sav+3
    sta progreso
    sta p_visto             ; (su camino, ya dibujado)
    lda sav+4               ; las vidas guardadas, pero al continuar siempre 3 como mínimo
    cmp #3
    bcs @vidas
    lda #3
@vidas:
    sta y_vidas
    lda sav+5
    sta o_jade
    lda progreso            ; el mundo 1 superado: al templo (sin mapa aún); con
    cmp #N_NIV_W1+5         ; el 2-5, al volcán
    bcc @sin_w3
    jmp @volcan
@sin_w3:
    cmp #N_NIV_W1+1         ; el 2-n superado, al siguiente
    bcs @sigue_w2
    cmp #N_NIV_W1
    bcs @templo
    jmp @mapa
@nueva:
    jsr historia            ; la historia del comienzo
    jsr partida_nueva
    lda #0
    sta progreso
    sta p_visto
@mapa:
    jsr mapa                ; niv_num = el elegido
    lda niv_num
    beq @sigue_w2           ; 0: al mapa del mundo 2
    jsr jugar
    bcc @titulo             ; fin de partida
    lda niv_num             ; superado: abre el siguiente
    cmp progreso
    bcc @guarda
    sta progreso
@guarda:
    jsr sav_guarda          ; y se guarda la partida
    lda niv_num
    cmp #N_NIV_W1
    bne @mapa
    jsr interludio          ; vencido el Cazador: la tablilla, y al templo
@templo:
    lda #2
    sta mundo
    lda #0
    sta p_visto             ; (el camino del mapa del mundo 2, aún sin tramos)
    lda #1
    sta niv_num
    jsr jugar               ; el 2-1: se llega caminando, sin mapa
    bcs @gano1
    jmp @titulo             ; (fin de partida: al título)
@gano1:
    lda #N_NIV_W1+1         ; (progreso: 6 = 2-1 superado ... 10 = 2-5 superado)
    jsr gana
    jmp @mapa2
@sigue_w2:                  ; progreso = N_NIV_W1 + n: el 2-n está superado
    lda #2
    sta mundo
    lda progreso
    sec
    sbc #N_NIV_W1
    sta p_visto             ; (su camino, ya dibujado)
@mapa2:
    jsr mapa                ; niv_num = el 2-n elegido
    lda niv_num
    bne @a2
    lda #1                  ; 0: de vuelta al mapa del mundo 1 (todo su camino a la vista)
    sta mundo
    lda #N_NIV_W1
    sta p_visto
    jmp @mapa
@a2:bpl @j2                 ; $FF: al mapa del volcán (el 2-5 ya superado)
    jmp @volcan
@j2:
    jsr jugar
    bcs @gano2
    jmp @titulo             ; (fin de partida: al título)
@gano2:
    lda niv_num
    clc
    adc #N_NIV_W1
    jsr gana
    lda niv_num
    cmp #5
    bne @mapa2
    jsr interludio2         ; vencida la Serpiente: la señal, el volcán y el General
@volcan:                    ; el mapa del volcán: el 3-1 a el 3-5 (MAP3.TAB)
    lda #3                  ; (progreso: 10 = nada del mundo 3, 11 = el 3-1
    sta mundo               ; superado, 12 = el 3-2, 13 = el 3-3, 14 = el 3-4, 15 = el 3-5)
    lda progreso
    sec
    sbc #N_NIV_W1+5
    bcs @p3
    lda #0
@p3:cmp #5
    bcc @p4
    lda #4
@p4:sta p_visto             ; (su camino, ya dibujado)
@mapa3:
    jsr mapa                ; niv_num = el 3-n elegido
    lda niv_num
    bne @j3
    lda #2                  ; 0: de vuelta al mapa del mundo 2 (todo su camino a la vista)
    sta mundo
    lda #5
    sta p_visto
    jmp @mapa2
@j3:jsr jugar
    bcc @al_titulo
    lda niv_num
    clc
    adc #N_NIV_W1+5
    jsr gana
    lda niv_num
    cmp #5
    bne @mapa3              ; (superados el 3-1 a el 3-4, de vuelta al mapa)
    jsr final               ; vencido el General: las cuatro páginas del final
    lda #6                  ; y la animación final (su módulo: W36.OVL)
    sta niv_num
    jsr carga_w3
@al_titulo:
    jmp @titulo
.endif

; A = el progreso que se alcanza: si pasa el que había, se anota y se guarda la
; partida (como al superar un nivel del mundo 1).
.proc gana
    cmp progreso
    bcc @r
    sta progreso
    jmp sav_guarda
@r: rts
.endproc

; El sol del templo (sprites 30-31), salvo en la arena de la Serpiente (2-5):
; ahí esos sprites son el polvo del impacto (trampas.s).
.proc sol_nivel
    lda mundo
    cmp #3                  ; (el volcán: sus losas)
    bne @w2
    jsr W3_JUEGO
    jmp fin_general
@w2:
    cmp #2
    bne @sol
    lda niv_num
    cmp #5
    bne @sol
    rts
@sol:
    jmp vid_sol
.endproc

; Vencido el General (sala.s): su final toma la ventana. La IRQ del cielo vive
; en ella, así que se cambia con las interrupciones cortadas.
.proc fin_general
    lda g_fin
    cmp #1
    bne @r
    inc g_fin
    php
    sei
    lda #BANCO_FIN
    sta BK_WIN_LO
    jsr W3_ENTRA
    plp
@r: rts
.endproc

; Partida nueva: sin jade ni sellos, vidas a tope.
.proc partida_nueva
    jsr obj_init
    jmp jug_partida
.endproc

; Juega el nivel niv_num: lo carga de la SD y vuelve con C = 1 si Yara sale
; por el pórtico o C = 0 si se acaba la partida.
.proc jugar
    jsr vid_init
    jsr carga_juego         ; «SELVA 1-n / CARGANDO», Wm.CHR y el nivel
    lda mundo               ; las lianas se mecen (sólo en la selva: en los
    cmp #1                  ; otros mundos esos tiles son otra cosa)
    bne @sin_liana
    jsr carga_liana
@sin_liana:
    lda mundo
    cmp #2
    bne @sin_fondo
    jsr carga_fondo         ; el templo: cielo, tabla de scroll y sol
@sin_fondo:
    lda mundo
    cmp #3
    bne @sin_volcan
    jsr carga_w3            ; el volcán: su módulo, el fondo y la IRQ
@sin_volcan:
    jsr carga_anim_nivel    ; las llamas del 1-1, el agua del río... si tiene
    lda #PISTA_VIAJE        ; la música del nivel: la aldea, el camino o el jefe
    ldx mundo               ; (el mundo 2: la del templo, A en el 2-1/2-2 y B en el 2-3/2-4, y en el 2-5 la del jefe)
    cpx #1
    bne @m2
    ldx niv_num
    cpx #1
    bne @no_aldea
    lda #PISTA_ALDEA
@no_aldea:
    cpx #N_NIV_W1
    bne @musica
    jsr carga_jefe          ; el Cazador: su módulo
    lda #PISTA_CAZADOR
    bne @musica
@m2:
    cpx #3
    bne @m2b
    lda niv_num             ; mundo 3: 3-1 y 3-2, el tiburón; 3-3 y 3-4, el bajo cromático; 3-5, el General
    cmp #3
    bcc @v_a
    cmp #5
    bcs @v_jefe
    lda #PISTA_VOLCAN_B
    bne @musica
@v_a:
    lda #PISTA_VOLCAN_A
    bne @musica
@v_jefe:
    lda #PISTA_VOLCAN_JEFE
    bne @musica
@m2b:
    lda niv_num             ; mundo 2: el 2-5 es el de la Serpiente
    cmp #5
    bne @viaje
    lda #PISTA_SUSPENSO     ; la espera; cuando sale la Serpiente, la del jefe
    bne @musica
@viaje:
    cmp #3                  ; 2-1 y 2-2: la marcha; 2-3 y 2-4: la persecución
    bcs @templo_b
    lda #PISTA_TEMPLO_A
    bne @musica
@templo_b:
    lda #PISTA_TEMPLO_B
@musica:
    jsr snd_pista
    lda #0                  ; el agua tapa a los sprites sólo en el 2-5 (la Serpiente sale de ella)
    ldx mundo
    cpx #2
    bne @nt
    ldx niv_num
    cpx #5
    bne @nt
    lda #1
@nt:sta niv_tapa
    jsr niv_carga
    jsr hud_init
    lda mundo
    cmp #3
    bne @hud
    jsr W3_HUD
@hud:
    lda #0
    sta no_cuenta
    jsr anim_init
    jsr act_init
    jsr obj_nivel
    jsr sal_init
    jsr jug_nivel
    lda y_wx
    ldx y_wx+1
    jsr cam_init
    jsr jug_dibuja
    jsr sol_nivel
    ldx #0                  ; la llegada al templo (2-1): Yara entra caminando
    lda mundo
    cmp #2
    bne @llega
    lda niv_num
    cmp #1
    bne @llega
    inx
@llega:
    stx llegando
    lda #0
    sta cine_on
    sta g_fin
    jsr spr_prepara
    lda #0                  ; el nivel sale del negro
    ldx #2
    ldy #0
    jsr vid_fade
    ; (sigue en el bucle)
.endproc

bucle:
    jsr vid_frame
.ifdef DEPURA                   ; medición de tiempos: sólo en las pruebas
    jsr lee_us
    stx us_ini
    sta us_ini+1
.endif
    jsr vid_flush
.ifdef DEPURA
    jsr lee_us              ; tiempo del volcado
    jsr resta_ini
    stx us_vbl
    sta us_vbl+1
    ldx #us_vbl-us_cpu      ; actualizar máximo
    jsr maximo
.endif
    jsr snd_frame
    inc frames
    bne @lee
    inc frames+1
@lee:
    jsr input_read
    lda joy                 ; A + B a la vez: salir
    and #J_PAUSE|J_BOT_A
    cmp #J_PAUSE|J_BOT_A
    bne @sigue
    lda #0                  ; reinicio con BOOT.INI (autoarranque)
    sta SYSFLAGS
    jmp (RESET_VEC)
@sigue:
    lda cine_on             ; presentación del jefe: el juego maneja a Yara
    beq @sin_cine
    lda cine_joy
    sta joy
    lda #0
    sta joy_new
    jmp @manda
@sin_cine:
    lda llegando            ; entra sola hasta la columna 3
    beq @manda
    lda #J_RIGHT
    sta joy
    lda #0
    sta joy_new
    lda y_wx+1
    bne @fin_llega
    lda y_wx
    cmp #3*16
    bcc @manda
@fin_llega:
    lda #3                  ; al morir reaparece ahí, no en el borde
    sta y_resp_c
    lda #0
    sta llegando
@manda:
    lda n_fin               ; fin del nivel en curso: todo quieto
    bne @fin_nivel
    jsr jug_frame
    jsr obj_frame
    jsr act_frame
    jsr tab_frame
    lda y_reaparece         ; perdió una vida (1) o la partida (2)
    beq @camara
    cmp #2
    bne @vida
    lda #FX_FIN             ; fin de partida
    jsr snd_play
    jsr vid_negro             ; la pantalla se apaga (y suena la fanfarria)
    clc
    rts
@fin_nivel:
    jsr sal_frame           ; Z = 1: se acabó la secuencia
    bne @camara
    jsr vid_negro
    sec                     ; nivel superado
    rts
@vida:
    lda #0
@reinicia:
    jsr act_reinicia
    lda #0
    sta y_reaparece
@camara:
    lda y_wx
    ldx y_wx+1
    jsr cam_sigue
    jsr jug_dibuja
    jsr act_dibuja
    jsr tab_dibuja
    jsr sol_nivel           ; (mundo 2)
    jsr hud_frame
    jsr spr_prepara
.ifdef DEPURA
    jsr lee_us              ; tiempo total del frame
    jsr resta_ini
    stx us_cpu
    sta us_cpu+1
    lda no_cuenta           ; recarga del nivel (fin de partida)
    bne @no_max
    lda cam_cols            ; un salto de cámara (reaparecer) redibuja toda la
    cmp #3                  ; ventana: ese frame no cuenta para el máximo
    bcs @no_max
    ldx #0
    jsr maximo
@no_max:
.endif
    lda #0
    sta no_cuenta
    jmp bucle

.ifdef DEPURA

; Lee los µs del timer (latch): X = bajo, A = alto.
.proc lee_us
    lda #$02
    sta TIM_LATCH
    ldx TIM_USEC0
    lda TIM_USEC1
    rts
.endproc

; X/A -= us_ini.
.proc resta_ini
    sta t0
    txa
    sec
    sbc us_ini
    tax
    lda t0
    sbc us_ini+1
    rts
.endproc

; X = 0 (us_cpu) o us_vbl-us_cpu: si el valor supera su máximo, lo copia.
.proc maximo
    lda us_cpu_max,x        ; us_*_max va 2 bytes detrás de us_*
    cmp us_cpu,x
    lda us_cpu_max+1,x
    sbc us_cpu+1,x
    bcs @no
    lda us_cpu,x
    sta us_cpu_max,x
    lda us_cpu+1,x
    sta us_cpu_max+1,x
@no:
    rts
.endproc

.proc borra_max
    lda #0
    sta us_cpu_max
    sta us_cpu_max+1
    sta us_vbl_max
    sta us_vbl_max+1
    rts
.endproc
.endif

.rodata
txt_ram: .byte "NECESITA 32 KB DE RAM",0
