; El Cazador, jefe del mundo 1 (1-5): su inteligencia y su frame. Módulo OVL7
; (W1J.OVL en el almacén): carga.s lo copia a la ventana de la PSRAM al entrar
; en ese nivel y actors.s salta a él (W1_JEFE, W1_FRAME en hardware.s). Estaba en
; actors.s: sólo se usa en este nivel y el programa principal está lleno.
.include "hardware.s"
.include "enemigos.inc"
.include "cazador.inc"
.import snd_play
.import a_tipo, a_est, a_xl, a_xh, a_y, a_vx, a_vy, a_t, a_ori, a_izq, a_dist, a_anim, a_vida, a_xf, a_yf, a_suelo
.import mide, mira, mueve_x, anda, pared, herido, dispara
.importzp i, dist, k0, k1, y_wx

MAX_ACT   = 8
T_PERRO   = 2
T_HUMO    = 5
A_PATRULLA = 0
A_HERIDO  = 3
A_APUNTA  = 5
J_EMBISTE = 7
J_MAREADO = 8
J_SILBA   = 9
J_DISPARO = 10
VIDA_JEFE = 8

.segment "OVL7"
    jmp jefe                ; W1_JEFE
    jmp frame_jefe          ; W1_FRAME

J_LEJOS   = 120             ; más lejos que esto se acerca a Yara
J_CERCA   = 80              ; más cerca, retrocede (la ballesta es de lejos)
J_TIRO    = 90              ; al atacar: desde aquí dispara; más cerca, embiste
.proc jefe
    lda a_est,x
    cmp #A_HERIDO
    bne @sano
    jmp herido
@sano:
    jsr segundo_perro
    jsr mide
    lda a_vida,x            ; a media vida, una vez: silba
    cmp #VIDA_JEFE / 2 + 1
    bcs @est
    lda a_dist,x
    bmi @est
    ora #$80
    sta a_dist,x
    lda #FX_SILBIDO         ; el silbido de llamar a los perros
    jsr snd_play
    lda #J_SILBA
    ldy #50
    jmp j_pon
@est:
    lda a_est,x
    cmp #A_APUNTA
    beq j_apunta
    cmp #J_EMBISTE
    bne @q
    jmp j_embiste
@q: cmp #J_MAREADO          ; (mareado, silbando o tras disparar: 8-10)
    bcc @anda
    jmp j_quieto
@anda:
    jsr mira                ; guarda la distancia, mirándola: lejos se acerca,
    lda dist                ; cerca retrocede, en medio espera
    cmp #J_LEJOS
    lda #12
    bcs @camina
    lda dist
    cmp #J_CERCA
    bcs @espera
    lda #<-12
@camina:
    jsr anda
    jsr pared
    bcs @t
    jsr mueve_x
    inc a_anim,x
    bne @t
@espera:
    lda #0
    sta a_vx,x
@t: dec a_t,x
    bne j_fin
    lda dist                ; ataca: de lejos dispara; cerca, embiste
    cmp #J_TIRO
    bcc @emb
    lda #A_APUNTA
    ldy #40
    bne j_pon
@emb:
    lda #FX_ESPADA
    jsr snd_play
    lda #J_EMBISTE
    ldy #0
    ; (sigue)
.endproc
; Pone el estado A, con a_t = Y, y quieto.
.proc j_pon
    sta a_est,x
    tya
    sta a_t,x
    lda #0
    sta a_vx,x
.endproc
j_fin:
    rts

; Apuntando: al acabar dispara (con poca vida, dos veces seguidas).
.proc j_apunta
    lda #0
    sta a_vx,x
    dec a_t,x
    bne j_fin
    jsr dispara
    tya                     ; el virote sale de la punta de la ballesta: a la
    bmi @suelta             ; altura de la culata (fila 17) y 24 px por
    lda a_y,y               ; delante (dispara lo pone en X + 4)
    clc
    adc #7
    sta a_y,y
    lda #20
    sta k0
    lda #0
    sta k1
    lda a_izq,x
    beq @s
    lda #<-12               ; (mirando a la izquierda: X - 8)
    sta k0
    lda #$FF
    sta k1
@s: lda a_xl,y
    clc
    adc k0
    sta a_xl,y
    lda a_xh,y
    adc k1
    sta a_xh,y
@suelta:
    lda #J_DISPARO          ; la ballesta disparada, un momento
    ldy #12
    jmp j_pon
.endproc

; Vuelve a caminar (un rato, hasta el próximo ataque).
.proc j_anda
    lda #A_PATRULLA
    ldy #70
    bne j_pon
.endproc

; Embiste hacia donde mira (más rápido con poca vida) hasta la empalizada.
.proc j_embiste
    lda a_vida,x
    cmp #VIDA_JEFE / 2
    lda #40
    bcs @v
    lda #56
@v: jsr anda
    jsr pared
    bcs @choca
    jsr mueve_x
    inc a_anim,x
    rts
@choca:
    lda #FX_GOLPE           ; se estrella: un golpe seco
    jsr snd_play
    lda #J_MAREADO          ; (~2,7 s: embiste de cerca y, si Yara lo salta,
    ldy #160                ; se estrella al otro lado: tiempo para cruzar)
    bne j_pon
.endproc

; Mareado, silbando o con la ballesta disparada: quieto; al acabar, a caminar
; (tras silbar, con perros; tras disparar con poca vida, otro virote).
.proc j_quieto
    lda #0
    sta a_vx,x
    dec a_t,x
    bne j_fin
    lda a_est,x
    cmp #J_SILBA
    beq @perros
    cmp #J_DISPARO
    bne j_anda
    lda a_vida,x            ; tras disparar, con poca vida: un 2.º virote
    cmp #VIDA_JEFE / 2
    bcs j_anda
    lda a_dist,x
    eor #$40
    sta a_dist,x
    and #$40
    beq j_anda
    lda #A_APUNTA
    ldy #16
    jmp j_pon
@perros:
    lda a_dist,x            ; llega el primero; el segundo, cuando caiga
    ora #$20
    sta a_dist,x
    jsr j_perro
    jmp j_anda
.endproc

; El segundo perro, cuando del primero no queda ni el humo. Conserva X.
.proc segundo_perro
    lda a_dist,x
    and #$20
    beq @r
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    cmp #T_PERRO
    beq @r
    cmp #T_HUMO
    beq @r
    dey
    bpl @l
    lda a_dist,x
    and #$DF
    sta a_dist,x
    lda #FX_PERRO
    jsr snd_play
    ldx i
    jsr j_perro
@r: rts
.endproc

; Un perro por el lado más lejos de Yara, al nivel del jefe. Conserva X.
.proc j_perro
    ldy #0                  ; Yara a la derecha: por la izquierda, mirándola
    sty k1
    lda #40
    sta k0
    lda y_wx+1
    bne @lado
    lda y_wx
    cmp #144
    bcs @lado
    inc k1                  ; Yara a la izquierda: por la derecha
    lda #248
    sta k0
@lado:
    ldy #MAX_ACT-1
@l: lda a_tipo,y
    beq @si
    dey
    bpl @l
    rts
@si:
    lda #T_PERRO
    sta a_tipo,y
    lda k0
    sta a_xl,y
    lda k1
    sta a_izq,y
    lda a_y,x
    sta a_y,y
    sta a_suelo,y
    lda #$FF
    sta a_ori,y
    lda #1
    sta a_vida,y
    lda #0
    sta a_xh,y
    sta a_est,y
    sta a_xf,y
    sta a_yf,y
    sta a_vx,y
    sta a_vy,y
    sta a_t,y
    sta a_anim,y
    rts
.endproc


; Frame del jefe según el estado; andando, alterna los pasos.
.proc frame_jefe
    ldy a_est,x
    lda jefe_tab,y
    cmp #EF_CAZ_QUIETO
    bne @r
    ldy a_vx,x
    beq @r
    lda a_anim,x
    and #8
    beq @q
    lda #EF_CAZ_CAMINA
    rts
@q: lda #EF_CAZ_QUIETO
@r: rts
.endproc


jefe_tab:  .byte EF_CAZ_QUIETO, EF_CAZ_QUIETO, EF_CAZ_QUIETO, EF_CAZ_QUIETO
           .byte EF_CAZ_QUIETO, EF_CAZ_APUNTA, EF_CAZ_QUIETO, EF_CAZ_EMBISTE
           .byte EF_CAZ_MAREADO, EF_CAZ_SILBA, EF_CAZ_DISPARA
