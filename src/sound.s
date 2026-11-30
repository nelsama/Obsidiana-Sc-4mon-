; Sonido (SID). Adaptado de DeathCanyon/src/sound.s.
;
; Voz 1: efectos de Yara. Voz 2: ritmo de la música (bajo y tambores), que
; cede la voz a los efectos de los enemigos mientras suenan. Voz 3: melodía.
;
; El SID no tiene volumen por voz: la música se baja cortando el gate en pleno
; ataque, antes de que la envolvente llegue al máximo (MUS_AD y MUS_GATE en la
; melodía; la tabla tambor en el ritmo). Más ataque o menos gate = más bajo.
;
; Pistas: 64 pasos. Cada paso, una nota de la melodía (o silencio) y un golpe
; del ritmo (patrón de 8 pasos sobre un acorde que cambia cada 8 pasos).
.include "hardware.s"
.export snd_init, snd_play, snd_frame, snd_pista
.exportzp snd_vol
SFX_TAM  = 10
MUS_AD   = $80              ; melodía: ataque 100 ms
MUS_SR   = $F8              ; suelta en 300 ms
MUS_GATE = 3                ; frames de gate (~50 % del máximo)
R_NADA   = $80              ; ritmo: silencio
R_TAK    = $81              ; tambor agudo
R_BUM    = $82              ; tambor grave
.zeropage
snd_vol: .res 1             ; volumen general (0 = mudo)
.bss
v_dur:  .res 2              ; frames que le quedan al efecto de cada voz
v_pri:  .res 2
v_fl:   .res 2
v_fh:   .res 2
v_dl:   .res 2              ; cambio de frecuencia por frame
v_dh:   .res 2
v_ctl:  .res 2
pista:  .res 1              ; $FF = sin música
m_paso: .res 1              ; 0-63
m_tic:  .res 1              ; frames hasta el siguiente paso
m_gate: .res 1              ; frames hasta soltar la nota de la melodía
r_gate: .res 1              ; ídem, voz del ritmo
r_ctl:  .res 1              ; forma de onda de la nota del ritmo
s_x:    .res 1
s_y:    .res 1
s_v:    .res 1
s_t:    .res 1
fx_n:   .res N_FX           ; veces que sonó cada efecto (para las pruebas)
.code
.proc snd_init
    lda #0
    ldx #$18
@l: sta SID,x
    dex
    bpl @l
    sta v_dur
    sta v_dur+1
    sta m_paso
    sta m_gate
    sta r_gate
    ldx #N_FX-1
@n: sta fx_n,x
    dex
    bpl @n
    lda #1
    sta m_tic
    lda #$FF
    sta pista
    lda #$0F
    sta snd_vol
    sta SID+$18
    lda #$08                ; pulso al 50 %
    sta SID+3
    sta SID+7+3
    lda #$04                ; melodía al 25 %, más fina
    sta SID+14+3
    lda #MUS_AD
    sta SID+14+5
    lda #MUS_SR
    sta SID+14+6
    rts
.endproc

; A = efecto (FX_*). Conserva X e Y. Uno más importante no se corta por otro
; menor (a igual prioridad, el nuevo reemplaza al viejo).
.proc snd_play
    stx s_x
    sty s_y
    sta s_v
    tax
    ldy sfx_off,x
    ldx sfx,y               ; voz
    lda v_dur,x
    beq @si
    lda sfx+1,y
    cmp v_pri,x
    bcc @no
@si:
    stx s_t
    ldx s_v
    inc fx_n,x
    ldx s_t
    lda sfx+1,y
    sta v_pri,x
    lda sfx+2,y
    sta v_ctl,x
    lda sfx+5,y
    sta v_fl,x
    lda sfx+6,y
    sta v_fh,x
    lda sfx+7,y
    sta v_dl,x
    lda sfx+8,y
    sta v_dh,x
    lda sfx+9,y
    sta v_dur,x
    stx s_v
    lda voz_off,x
    tax
    lda #0                  ; cierra el gate y lo vuelve a abrir
    sta SID+4,x
    lda sfx+3,y
    sta SID+5,x
    lda sfx+4,y
    sta SID+6,x
    lda sfx+5,y
    sta SID,x
    lda sfx+6,y
    sta SID+1,x
    ldy s_v
    lda v_ctl,y
    sta SID+4,x
@no:
    ldx s_x
    ldy s_y
    rts
.endproc

; A = pista (o $FF para callar). Si ya suena, no hace nada.
.proc snd_pista
    cmp pista
    beq @r
    sta pista
    lda #0
    sta m_paso
    lda #1
    sta m_tic
    lda #$40                ; suelta lo que sonara
    sta SID+14+4
    lda v_dur+1
    bne @r
    lda #0
    sta SID+7+4
@r: rts
.endproc

; Una vez por frame.
.proc snd_frame
    lda snd_vol
    sta SID+$18
    bne @suena
    rts
@suena:
    ldx #1                  ; --- efectos
@v: lda v_dur,x
    beq @sig
    ldy voz_off,x
    dec v_dur,x
    bne @sigue
    lda v_ctl,x             ; fin: suelta la nota
    and #$FE
    sta SID+4,y
    jmp @sig
@sigue:
    lda v_fl,x
    clc
    adc v_dl,x
    sta v_fl,x
    sta SID,y
    lda v_fh,x
    adc v_dh,x
    sta v_fh,x
    sta SID+1,y
@sig:
    dex
    bpl @v
    ldx pista               ; --- música
    bmi @fin
    lda m_gate              ; suelta la melodía a los MUS_GATE frames
    beq @g2
    dec m_gate
    bne @g2
    lda #$40
    sta SID+14+4
@g2:
    lda r_gate              ; y el ritmo a los suyos
    beq @tic
    dec r_gate
    bne @tic
    lda v_dur+1             ; (la voz 2 puede ser de un efecto)
    bne @tic
    lda r_ctl
    and #$FE
    sta SID+7+4
@tic:
    dec m_tic
    beq paso
@fin:
    rts
.endproc

; Un paso de la pista X.
.proc paso
    lda p_tempo,x
    sta m_tic
    lda p_mel,x             ; melodía: p_mel * 64 + paso
    asl
    asl
    asl
    asl
    asl
    asl
    ora m_paso
    tay
    lda melodias,y
    bmi ritmo
    clc
    adc p_raiz,x
    clc
    adc p_alto,x
    tay
    lda nota_l,y
    sta SID+14
    lda nota_h,y
    sta SID+14+1
    lda #$40
    sta SID+14+4
    lda #$41
    sta SID+14+4
    lda #MUS_GATE
    sta m_gate
    ; (sigue)
.endproc

.proc ritmo
    lda v_dur+1             ; la voz 2 está en un efecto
    bne @nada
    lda p_rit,x             ; golpe: p_rit * 8 + (paso & 7)
    asl
    asl
    asl
    sta s_v
    lda m_paso
    and #7
    ora s_v
    tay
    lda ritmos,y
    cmp #R_NADA
    bne @golpe
@nada:
    jmp avanza
@golpe:
    bcc @bajo
    sbc #R_TAK              ; tambor: 0 agudo, 1 grave
    asl
    asl
    tay
    lda #0
    sta SID+7+4
    sta SID+7
    lda tambor,y
    sta SID+7+5
    lda tambor+1,y
    sta SID+7+6
    lda tambor+2,y
    sta SID+7+1
    lda tambor+3,y
    sta r_gate
    lda #$81                ; ruido
    bne @suena
@bajo:
    sta s_v                 ; intervalo sobre el acorde
    lda p_acor,x            ; acorde: p_acor * 8 + (paso >> 3)
    asl
    asl
    asl
    sta s_y
    lda m_paso
    lsr
    lsr
    lsr
    ora s_y
    tay
    lda acordes,y           ; (con signo: la suma da la vuelta)
    clc
    adc s_v
    clc
    adc p_raiz,x
    clc
    adc #12                 ; bajo desde La de 110 Hz
    tay
    lda #0
    sta SID+7+4
    lda #$60                ; ataque 68 ms, 2 frames: ~50 %
    sta SID+7+5
    lda #$08                ; suelta en 300 ms
    sta SID+7+6
    lda nota_l,y
    sta SID+7
    lda nota_h,y
    sta SID+7+1
    lda #2
    sta r_gate
    lda #$11                ; triángulo
@suena:
    sta r_ctl
    sta SID+7+4
    ; (sigue)
.endproc

.proc avanza
    inc m_paso
    lda m_paso
    and #63
    sta m_paso
    rts
.endproc

.rodata
voz_off: .byte 0, 7
sfx_off:
.repeat N_FX, I
    .byte I*SFX_TAM
.endrepeat
.macro FX voz, pri, ctl, ad, sr, frec, delta, dur
    .byte voz, pri, ctl, ad, sr
    .word frec, (delta) & $FFFF
    .byte dur
.endmacro
; voz, prioridad, onda ($11 triángulo, $21 sierra, $41 pulso, $81 ruido),
; AD, SR, frecuencia, cambio por frame, frames. En el orden de FX_*.
sfx:
    FX 0, 2, $41, $08, $00, $1000,  $0120, 10   ; salto
    FX 0, 1, $81, $06, $00, $6000, -$0700,  7   ; estocada
    FX 0, 2, $81, $08, $00, $1800,  $0300, 10   ; lanzar
    FX 0, 3, $81, $05, $00, $0C00,  $0000,  4   ; la lanza se clava
    FX 0, 1, $81, $4A, $00, $0700,  $0000, 14   ; rodar
    FX 0, 5, $21, $09, $00, $2000, -$0180, 16   ; herida
    FX 0, 7, $21, $0B, $A0, $1C00, -$0040, 80   ; muerte
    FX 0, 3, $11, $09, $00, $3000,  $0500,  7   ; jade
    FX 0, 4, $11, $0A, $00, $1800,  $0180, 24   ; fruta
    FX 0, 6, $41, $0A, $A0, $1000,  $0120, 34   ; altar
    FX 0, 7, $11, $0A, $A0, $2000,  $0200, 40   ; vida extra
    FX 1, 3, $81, $08, $00, $3000, -$0300,  8   ; enemigo herido
    FX 1, 4, $81, $09, $00, $1400, -$00C0, 18   ; enemigo vencido
    FX 1, 1, $21, $07, $00, $1600, -$0140,  9   ; flecha
    FX 1, 2, $81, $06, $00, $5000, -$0500,  6   ; estocada del soldado
    FX 1, 2, $21, $07, $00, $0C00,  $0280,  6   ; el perro salta
    FX 0, 7, $21, $0A, $A0, $1400, -$0060, 45   ; fin de partida
    FX 0, 6, $11, $0A, $A0, $1400,  $0280, 30   ; sello
    FX 0, 6, $81, $0B, $00, $0500, -$0008, 40   ; la puerta se hunde

; Tambores: AD, SR, frecuencia alta, frames de gate.
tambor:
    .byte $40, $05, $30, 1  ; agudo (tak): ataque 38 ms, 1 frame: ~45 %
    .byte $40, $08, $07, 1  ; grave (bum)

; Pistas (PISTA_*): frames por paso, raíz, melodía, octava de la melodía,
; ritmo y acordes.
;        selva victoria
p_tempo: .byte  9,  6
p_raiz:  .byte  0,  0
p_mel:   .byte  0,  1
p_alto:  .byte 24, 24       ; La de 220 Hz
p_rit:   .byte  0,  1
p_acor:  .byte  0,  1

; Ritmos de 8 pasos: intervalo del bajo, R_TAK, R_BUM o R_NADA.
ritmos:
    ; selva: bum . tak bajo | quinta bajo tak tak
    .byte R_BUM, R_NADA, R_TAK, 0,  7, 12, R_TAK, R_TAK
    ; victoria: bajo en cada tiempo y redoble al final
    .byte 0, R_NADA, R_TAK, R_NADA,  7, R_NADA, R_TAK, R_TAK

; Acordes: raíz (semitonos desde la raíz de la pista) de cada 8 pasos.
acordes:
    ; selva: lam lam sol lam | fa sol lam lam
    .byte 0, 0, <-2, 0,  <-4, <-2, 0, 0
    ; victoria: lam fa sol LA (mayor por la melodía)
    .byte 0, <-4, <-2, 0,  0, 0, 0, 0

; Melodías de 64 pasos: semitonos desde la octava de la pista, o $80.
N = $80
melodias:
    ; selva (la menor pentatónica, con el si del acorde de sol)
    .byte 12,N,10,12,  15,N,12,N,   10,N,7,N,    5,7,N,N
    .byte 10,N,7,10,   14,N,10,N,   12,N,N,N,    7,N,3,N
    .byte 8,N,12,15,   17,N,15,12,  14,N,12,10,  7,N,10,N
    .byte 12,15,17,19, 17,15,12,N,  7,N,10,N,    12,N,N,N
    ; victoria: arpegio que sube y cierra en la mayor (máx. 23: la tabla llega a 47)
    .byte 0,3,7,12,    N,N,15,N,    8,12,15,20,  N,N,19,N
    .byte 10,14,17,22, N,N,21,N,    19,N,16,N,   12,N,N,N
    .byte N,N,N,N,     N,N,N,N,     N,N,N,N,     N,N,N,N
    .byte N,N,N,N,     N,N,N,N,     N,N,N,N,     N,N,N,N

; Desde La de 55 Hz, por semitonos, con el SID a 964.286 Hz
nota_l: .byte <957,<1014,<1074,<1138,<1206,<1277,<1353,<1434,<1519,<1609,<1705,<1806,<1914,<2028,<2148,<2276,<2411,<2555,<2707,<2868,<3038,<3219,<3410,<3613,<3828,<4055,<4296,<4552,<4823,<5109,<5413,<5735,<6076,<6437,<6820,<7226,<7655,<8111,<8593,<9104,<9645,<10219,<10826,<11470,<12152,<12875,<13640,<14451
nota_h: .byte >957,>1014,>1074,>1138,>1206,>1277,>1353,>1434,>1519,>1609,>1705,>1806,>1914,>2028,>2148,>2276,>2411,>2555,>2707,>2868,>3038,>3219,>3410,>3613,>3828,>4055,>4296,>4552,>4823,>5109,>5413,>5735,>6076,>6437,>6820,>7226,>7655,>8111,>8593,>9104,>9645,>10219,>10826,>11470,>12152,>12875,>13640,>14451
