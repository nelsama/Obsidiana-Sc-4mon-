; Sonido (SID): música a tres voces y efectos (2026-11-30).
;
; Las canciones están en MUSICA.SND (cargado en MUS al arrancar), hechas con
; tools/musica.py; el formato está explicado en tools/sid_motor.py, que tiene
; además un modelo de este motor frame a frame (con él se hacen los WAV).
; Cualquier cambio aquí se repite allí.
;
; Música: cada voz lee una lista de órdenes (patrón, transporte) y sus
; patrones de eventos (nota, duración, instrumento, acorde, soltar, esperar,
; golpe de percusión), un paso cada m_fp frames. Cada frame, cada voz corta
; el gate a los g frames (así la música suena a la mitad que los efectos),
; arpegia el acorde, hace el vibrato y mueve el ancho de pulso. El corte del
; filtro va y viene entre dos valores.
;
; Efectos: dos a la vez, los de Yara (slot 0) y los de los enemigos (slot 1).
; Cada canción dice qué voz toma cada slot; mientras dura el efecto la
; música de esa voz sigue su camino sin escribir en el SID, y vuelve a sonar
; con su nota siguiente.
.include "hardware.s"
.import carga_musica
.export snd_init, snd_play, snd_frame, snd_pista
.exportzp snd_vol

.rodata
.include "musica.inc"
.assert MUSICA_TAM <= MUS_MAX, error, "MUSICA.SND no cabe en MUS"

O_VUELVE  = $FF
O_TERMINA = $FE

.zeropage
snd_vol: .res 1             ; volumen general
; Punteros de paso: la página cero del juego está llena, y $F0-$F3 son de la
; ROM API del monitor, que sólo los usa durante sus llamadas (carga.s): aquí
; sólo valen dentro de cada rutina de sonido.
m_p     = $F0               ; lectura de cabeceras, órdenes y patrones
m_i     = $F2               ; instrumento (o la tabla de patrones)

.bss
s_row:  .res 13             ; la fila del efecto que empieza (snd_play)
pista:  .res 1              ; $FF = sin música
mus_set: .res 1             ; el archivo que hay en MUS: 0 MUSICA.SND, 1 MUSICA3.SND (mundo 3)
m_fp:   .res 1              ; frames por paso
m_tic:  .res 1              ; frames hasta el siguiente paso
m_frm:  .res 1              ; frames (vibrato)
voz_fx: .res 2              ; voz que toma cada slot de efectos
f_res:  .res 1              ; resonancia << 4
c_lo:   .res 1              ; corte del filtro: mínimo, máximo,
c_hi:   .res 1
c_div:  .res 1              ; frames por unidad (0 = quieto)
corte:  .res 1
c_dir:  .res 1
c_t:    .res 1
ins_l:  .res 1              ; instrumentos de la canción
ins_h:  .res 1
tab_l:  .res 1              ; tabla de patrones de la canción
tab_h:  .res 1
; voces de la música
v_ini_l: .res 3             ; principio de la lista de órdenes
v_ini_h: .res 3
v_ord_l: .res 3             ; orden siguiente
v_ord_h: .res 3
v_pat_l: .res 3             ; evento siguiente
v_pat_h: .res 3
v_esp:  .res 3              ; pasos hasta el evento siguiente
v_fin:  .res 3              ; la voz terminó la canción
v_dur:  .res 3
v_ins:  .res 3
v_aco:  .res 3
v_tra:  .res 3
v_not:  .res 3
v_act:  .res 3              ; instrumento de la nota que suena
v_gol:  .res 3              ; es un golpe de percusión
v_acn:  .res 3              ; acorde de la nota que suena
v_k:    .res 3              ; nota del arpegio
v_kt:   .res 3              ; frames hasta la siguiente
v_gt:   .res 3              ; frames hasta cortar el gate
v_ctl:  .res 3
v_pwl:  .res 3
v_pwh:  .res 3
v_pws:  .res 3
v_on:   .res 3              ; suena una nota de la música
v_rob:  .res 3              ; la voz la tiene un efecto
; efectos (slot 0 Yara, 1 enemigos)
e_dur:  .res 2
e_pri:  .res 2
e_voz:  .res 2
e_ctl:  .res 2
e_fl:   .res 2
e_fh:   .res 2
e_dl:   .res 2
e_dh:   .res 2
e_sl:   .res 2              ; desplazamiento acumulado
e_sh:   .res 2
e_aco:  .res 2
e_af:   .res 2
e_kt:   .res 2
e_k:    .res 2
e_not:  .res 2
s_x:    .res 1
s_y:    .res 1
s_v:    .res 1
s_t:    .res 1
s_o:    .res 1
s_c:    .res 1
s_r:    .res 1
t_l:    .res 1
t_h:    .res 1
u_l:    .res 1
u_h:    .res 1
fx_n:   .res N_FX           ; veces que sonó cada efecto (para las pruebas)

.code
.proc snd_init
    lda #0
    ldx #$18
@l: sta SID,x
    dex
    bpl @l
    sta e_dur
    sta e_dur+1
    sta m_frm
    ldx #2
@v: sta v_on,x
    sta v_rob,x
    dex
    bpl @v
    ldx #N_FX-1
@n: sta fx_n,x
    dex
    bpl @n
    sta voz_fx
    lda #1
    sta voz_fx+1
    lda #$FF
    sta pista
    lda #0
    sta mus_set             ; (carga_yara leyó MUSICA.SND)
    lda #$0F
    sta snd_vol
    rts
.endproc

; A = efecto (FX_*). Conserva X e Y. Uno más importante no se corta por otro
; menor (a igual prioridad, el nuevo reemplaza al viejo).
.proc snd_play
    stx s_x
    sty s_y
    sta s_v
    lda #<sfx               ; m_p = sfx + A * 13 (16 bits: con 20 efectos o más,
    sta m_p                 ; A * 13 ya no cabe en un byte) y la fila, a s_row
    lda #>sfx
    sta m_p+1
    ldx s_v
    beq @cp
@m: lda m_p
    clc
    adc #13
    sta m_p
    bcc @n
    inc m_p+1
@n: dex
    bne @m
@cp:ldy #12
@c: lda (m_p),y
    sta s_row,y
    dey
    bpl @c
    ldx s_row               ; slot
    lda e_dur,x
    beq @si
    lda s_row+1
    cmp e_pri,x
    bcs @prio
    jmp @no
@prio:
    lda e_voz,x             ; la canción cambió de voz: suelta la vieja
    cmp voz_fx,x
    beq @si
    jsr fin_fx
@si:
    ldx s_v
    inc fx_n,x
    ldx s_row
    stx s_t
    lda s_row+1
    sta e_pri,x
    lda voz_fx,x
    sta e_voz,x
    lda s_row+2
    sta e_ctl,x
    lda s_row+5
    sta e_fl,x
    lda s_row+6
    sta e_fh,x
    lda s_row+7
    sta e_dl,x
    lda s_row+8
    sta e_dh,x
    lda s_row+9
    sta e_dur,x
    lda s_row+12
    sta e_not,x
    lda #0
    sta e_sl,x
    sta e_sh,x
    sta e_k,x
    lda s_row+11
    lsr
    lsr
    lsr
    lsr
    sta e_aco,x
    lda s_row+11
    and #15
    sta e_af,x
    sta e_kt,x
    lda e_voz,x
    tax
    lda #1
    sta v_rob,x
    lda voz_off,x
    tax
    lda #0                  ; cierra el gate y lo vuelve a abrir
    sta SID+4,x
    lda s_row+3
    sta SID+5,x
    lda s_row+4
    sta SID+6,x
    lda s_row+10
    asl
    asl
    asl
    asl
    sta SID+2,x
    lda s_row+10
    lsr
    lsr
    lsr
    lsr
    sta SID+3,x
    ldx s_t
    jsr frec_fx
    ldx s_t
    ldy e_voz,x
    lda voz_off,y
    tay
    lda e_ctl,x
    sta SID+4,y
@no:
    ldx s_x
    ldy s_y
    rts
.endproc

; Frecuencia del efecto X: la nota del arpegio (o la fija) más el
; desplazamiento acumulado.
.proc frec_fx
    lda e_aco,x
    beq @fija
    tay
    lda aco_ini,y
    clc
    adc e_k,x
    tay
    lda aco_off,y
    clc
    adc e_not,x
    tay
    lda nota_l,y
    sta t_l
    lda nota_h,y
    sta t_h
    jmp @suma
@fija:
    lda e_fl,x
    sta t_l
    lda e_fh,x
    sta t_h
@suma:
    ldy e_voz,x
    lda voz_off,y
    tay
    lda t_l
    clc
    adc e_sl,x
    sta SID,y
    lda t_h
    adc e_sh,x
    sta SID+1,y
    rts
.endproc

; Termina el efecto X: suelta la nota y devuelve la voz a la música (que
; vuelve con su nota siguiente). Conserva X e Y.
.proc fin_fx
    sty s_c
    ldy e_voz,x
    lda #0
    sta v_rob,y
    sta v_on,y
    sta e_dur,x
    lda voz_off,y
    tay
    lda e_ctl,x
    and #$FE
    sta SID+4,y
    ldy s_c
    rts
.endproc

; A = pista (PISTA_*, o $FF para callar). Si ya suena, no hace nada.
.proc snd_pista
    cmp pista
    bne @cambia
    rts
@cambia:
    sta pista
    ldx #2                  ; suelta lo que sonara (salvo los efectos)
@c: lda v_rob,x
    bne @n
    ldy voz_off,x
    lda #0
    sta SID+4,y
@n: lda #0
    sta v_on,x
    dex
    bpl @c
    lda pista
    bpl @hay
    lda #0
    sta SID+$17
    sta voz_fx
    lda #1
    sta voz_fx+1
    rts
@hay:
    ldx #0                  ; ¿de qué archivo es? (las del mundo 3, de MUSICA3.SND, cuentan desde 0)
    cmp #PISTA_VOLCAN_A
    bcc @set
    inx
    sbc #PISTA_VOLCAN_A
@set:
    cpx mus_set
    beq @ya
    pha                     ; se cambia el archivo de MUS (las voces están sueltas)
    stx mus_set
    txa
    jsr carga_musica
    pla
@ya:
    asl                     ; la cabecera
    tay
    lda MUS+1,y
    sta m_p
    lda MUS+2,y
    sta m_p+1
    ldy #0
    lda (m_p),y
    sta m_fp
    iny
    lda (m_p),y
    sta voz_fx
    iny
    lda (m_p),y
    sta voz_fx+1
    iny
    lda (m_p),y
    sta f_res
    iny
    lda (m_p),y
    sta c_lo
    sta corte
    iny
    lda (m_p),y
    sta c_hi
    iny
    lda (m_p),y
    sta c_div
    sta c_t
    ldx #0                  ; órdenes (y = 7)
@o: iny
    lda (m_p),y
    sta v_ini_l,x
    sta v_ord_l,x
    iny
    lda (m_p),y
    sta v_ini_h,x
    sta v_ord_h,x
    lda #1
    sta v_esp,x
    sta v_dur,x
    lda #0
    sta v_fin,x
    sta v_ins,x
    sta v_aco,x
    inx
    cpx #3
    bne @o
    iny                     ; instrumentos y tabla de patrones (y = 13)
    lda (m_p),y
    sta ins_l
    iny
    lda (m_p),y
    sta ins_h
    iny
    lda (m_p),y
    sta tab_l
    iny
    lda (m_p),y
    sta tab_h
    lda #1
    sta m_tic
    sta c_dir
    lda #0
    sta SID+$15
    ldx #2
@p: jsr sig_patron
    dex
    bpl @p
    rts
.endproc

; Voz X: el patrón de la orden siguiente (o vuelve al principio, o termina).
.proc sig_patron
@l: lda v_ord_l,x
    sta m_p
    lda v_ord_h,x
    sta m_p+1
    ldy #0
    lda (m_p),y
    cmp #O_VUELVE
    bne @t
    lda v_ini_l,x
    sta v_ord_l,x
    lda v_ini_h,x
    sta v_ord_h,x
    jmp @l
@t: cmp #O_TERMINA
    bne @p
    lda #1
    sta v_fin,x
    rts
@p: asl
    tay
    lda tab_l
    sta m_i
    lda tab_h
    sta m_i+1
    lda (m_i),y
    sta v_pat_l,x
    iny
    lda (m_i),y
    sta v_pat_h,x
    ldy #1
    lda (m_p),y
    sta v_tra,x
    lda v_ord_l,x
    clc
    adc #2
    sta v_ord_l,x
    bcc @r
    inc v_ord_h,x
@r: rts
.endproc

; m_i = instrumento A (11 bytes cada uno).
.proc ins_dir
    sta s_t
    asl
    asl
    asl
    clc
    adc s_t
    adc s_t
    adc s_t
    clc
    adc ins_l
    sta m_i
    lda ins_h
    adc #0
    sta m_i+1
    rts
.endproc

; Una vez por frame.
.proc snd_frame
    lda snd_vol
    ora #$10                ; paso bajo
    sta SID+$18
    ldx #1                  ; --- efectos
@v: lda e_dur,x
    beq @sig
    dec e_dur,x
    bne @sigue
    jsr fin_fx
    jmp @sig
@sigue:
    lda e_sl,x
    clc
    adc e_dl,x
    sta e_sl,x
    lda e_sh,x
    adc e_dh,x
    sta e_sh,x
    lda e_aco,x
    beq @fr
    dec e_kt,x
    bne @fr
    lda e_af,x
    sta e_kt,x
    inc e_k,x
    ldy e_aco,x
    lda aco_ini,y
    clc
    adc e_k,x
    tay
    lda aco_off,y
    cmp #$FF
    bne @fr
    lda #0
    sta e_k,x
@fr:
    jsr frec_fx
@sig:
    dex
    bpl @v
    lda pista               ; --- música
    bpl @musica
    jmp @fin
@musica:
    ldx #2
@fv:
    jsr frame_voz
    dex
    bpl @fv
    dec m_tic
    bne @filtro
    lda m_fp
    sta m_tic
    ldx #2
@ev:
    lda v_fin,x
    bne @ev2
    dec v_esp,x
    bne @ev2
    jsr eventos
@ev2:
    dex
    bpl @ev
@filtro:
    lda #0                  ; voces que pasan por el filtro
    sta s_r
    ldx #2
@rt:
    lda v_on,x
    beq @rt2
    lda v_rob,x
    bne @rt2
    lda v_act,x
    jsr ins_dir
    ldy #8
    lda (m_i),y
    lsr
    bcc @rt2
    lda bit_voz,x
    ora s_r
    sta s_r
@rt2:
    dex
    bpl @rt
    lda c_div               ; el corte va y viene
    beq @pon
    dec c_t
    bne @pon
    sta c_t
    lda corte
    clc
    adc c_dir
    sta corte
    cmp c_hi
    bcc @c2
    lda #$FF
    sta c_dir
    bne @pon
@c2:
    cmp c_lo
    beq @c3
    bcs @pon
@c3:
    lda #1
    sta c_dir
@pon:
    lda corte
    sta SID+$16
    lda f_res
    ora s_r
    sta SID+$17
@fin:
    inc m_frm
    rts
.endproc

; Voz X, cada frame: corta el gate, arpegia, vibrato y ancho de pulso.
.proc frame_voz
    lda v_on,x
    beq @nada
    lda v_rob,x
    beq @suena
@nada:
    rts
@suena:
    lda v_act,x
    jsr ins_dir
    lda v_gt,x
    beq @arp
    dec v_gt,x
    bne @arp
    lda v_ctl,x
    and #$FE
    sta v_ctl,x
    ldy voz_off,x
    sta SID+4,y
@arp:
    lda v_gol,x             ; golpe: la entrada siguiente de su tabla, si hay
    beq @aco
    jsr tabla_golpe
    lda v_k,x
    asl
    tay
    iny
    iny
    lda (m_p),y
    beq @f
    inc v_k,x
    bne @f
@aco:
    lda v_acn,x
    beq @f
    dec v_kt,x
    bne @f
    ldy #8
    lda (m_i),y
    lsr
    lsr
    lsr
    lsr
    sta v_kt,x
    inc v_k,x
    ldy v_acn,x
    lda aco_ini,y
    clc
    adc v_k,x
    tay
    lda aco_off,y
    cmp #$FF
    bne @f
    lda #0
    sta v_k,x
@f: jsr pon_frec
    lda v_pws,x
    beq @r
    ldy #0                  ; pw += pws (con signo)
    cmp #$80
    bcc @mas
    dey
@mas:
    clc
    adc v_pwl,x
    sta v_pwl,x
    tya
    adc v_pwh,x
    sta v_pwh,x
    lda v_pws,x             ; rebota en los extremos
    bmi @neg
    lda v_pwh,x
    cmp #$0E
    bcc @pw
    bcs @inv
@neg:
    lda v_pwh,x
    cmp #2
    bcs @pw
@inv:
    lda v_pws,x
    eor #$FF
    clc
    adc #1
    sta v_pws,x
@pw:
    ldy voz_off,x
    lda v_pwl,x
    sta SID+2,y
    lda v_pwh,x
    sta SID+3,y
@r: rts
.endproc

; Frecuencia de la voz X (m_i = su instrumento): el golpe (onda y tono de
; su tabla, entrada v_k), o la nota del arpegio con el vibrato.
.proc pon_frec
    lda v_gol,x
    beq @nota
    jsr tabla_golpe
    lda v_k,x
    asl
    tay
    lda (m_p),y
    and #$FE
    sta t_l
    lda v_ctl,x
    and #1
    ora t_l
    sty s_c
    ldy voz_off,x
    sta SID+4,y
    ldy s_c
    iny
    lda (m_p),y
    sta t_h
    lda #0
    sta t_l
    jmp @pon
@nota:
    ldy v_acn,x
    lda aco_ini,y
    clc
    adc v_k,x
    tay
    lda aco_off,y
    clc
    adc v_not,x
    tay
    lda nota_l,y
    sta t_l
    lda nota_h,y
    sta t_h
    ldy #7                  ; vibrato: f += (f >> n) * lfo
    lda (m_i),y
    beq @pon
    sta s_c
    lda t_l
    sta u_l
    lda t_h
    sta u_h
@sh:
    lsr u_h
    ror u_l
    dec s_c
    bne @sh
    lda m_frm
    lsr
    and #7
    tay
    lda lfo,y
    beq @pon
    bmi @resta
    cmp #2
    bne @s1
    asl u_l
    rol u_h
@s1:
    lda t_l
    clc
    adc u_l
    sta t_l
    lda t_h
    adc u_h
    sta t_h
    jmp @pon
@resta:
    cmp #$FE
    bne @r1
    asl u_l
    rol u_h
@r1:
    lda t_l
    sec
    sbc u_l
    sta t_l
    lda t_h
    sbc u_h
    sta t_h
@pon:
    ldy voz_off,x
    lda t_l
    sta SID,y
    lda t_h
    sta SID+1,y
    rts
.endproc

; m_p = la tabla del golpe (m_i = su instrumento): (onda, frecuencia alta)
; por frame, hasta un 0.
.proc tabla_golpe
    ldy #9
    lda (m_i),y
    sta m_p
    iny
    lda (m_i),y
    sta m_p+1
    rts
.endproc

; Voz X: los eventos del paso (hasta uno que espere).
.proc eventos
@l: lda v_pat_l,x
    sta m_p
    lda v_pat_h,x
    sta m_p+1
    ldy #0
    lda (m_p),y
    inc v_pat_l,x
    bne @lee
    inc v_pat_h,x
@lee:
    cmp #$FF                ; fin del patrón
    bne @1
    jsr sig_patron
    lda v_fin,x
    beq @l
    rts
@1: cmp #$60                ; nota
    bcs @2
    clc
    adc v_tra,x
    sta v_not,x
    lda v_ins,x
    ldy #0
    jsr nota_on
    jmp espera
@2: cmp #$80                ; duración
    bcs @3
    sec                     ; (bcs no saltó: C = 0)
    sbc #$5F
    sta v_dur,x
    jmp @l
@3: cmp #$90                ; instrumento
    bcs @4
    and #15
    sta v_ins,x
    jmp @l
@4: cmp #$A0                ; acorde
    bcs @5
    and #15
    sta v_aco,x
    jmp @l
@5: bne @6                  ; soltar
    lda v_on,x
    beq @s0
    lda v_rob,x
    bne @s0
    lda v_act,x
    jsr ins_dir
    ldy #3
    lda (m_i),y
    ldy voz_off,x
    sta SID+6,y
    lda v_ctl,x
    and #$FE
    sta SID+4,y
@s0:
    lda #0
    sta v_gt,x
    jmp espera
@6: cmp #$C0                ; $A1 esperar; $C0+ golpe
    bcc espera
    and #15
    ldy #1
    jsr nota_on
    ; (sigue)
.endproc

.proc espera
    lda v_dur,x
    sta v_esp,x
    rts
.endproc

; Voz X: nota con el instrumento A (Y = 1: golpe de percusión).
.proc nota_on
    sta v_act,x
    tya
    sta v_gol,x
    beq @n
    lda #0
    beq @a
@n: lda v_aco,x
@a: sta v_acn,x
    lda #0
    sta v_k,x
    lda v_act,x
    jsr ins_dir
    ldy #8
    lda (m_i),y
    lsr
    lsr
    lsr
    lsr
    sta v_kt,x
    ldy #4
    lda (m_i),y
    sta v_gt,x
    ldy #0
    lda (m_i),y
    sta v_ctl,x
    ldy #5
    lda (m_i),y
    pha
    asl
    asl
    asl
    asl
    sta v_pwl,x
    pla
    lsr
    lsr
    lsr
    lsr
    sta v_pwh,x
    ldy #6
    lda (m_i),y
    sta v_pws,x
    lda #1
    sta v_on,x
    lda v_rob,x
    bne @r
    lda voz_off,x
    sta s_o
    tay
    lda v_ctl,x
    and #$FE
    sta SID+4,y
    ldy #1
    lda (m_i),y
    ldy s_o
    sta SID+5,y
    ldy #2
    lda (m_i),y
    ldy s_o
    sta SID+6,y
    jsr pon_frec
    ldy s_o
    lda v_pwl,x
    sta SID+2,y
    lda v_pwh,x
    sta SID+3,y
    lda v_ctl,x
    sta SID+4,y
@r: rts
.endproc

.rodata
voz_off: .byte 0, 7, 14
bit_voz: .byte 1, 2, 4
lfo:     .byte 0, 1, 2, 1, 0, $FF, $FE, $FF
