; El Cazador, jefe del mundo 1 (1-5): su inteligencia y su frame. Módulo OVL7
; (W1J.OVL en el almacén): carga.s lo copia a la ventana de la PSRAM al entrar
; en ese nivel y actors.s salta a él (W1_JEFE, W1_FRAME en hardware.s). Estaba en
; actors.s: sólo se usa en este nivel y el programa principal está lleno.
.include "hardware.s"
.include "enemigos.inc"
.include "cazador.inc"
.import snd_play, snd_pista, sal_inicia, vid_fade, vid_tiembla, vq_put, x5, t_on
.importzp y_wy, y_suelo, y_oculta, y_vidas, o_jade, v_lo, v_hi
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
    jmp fin_inicia          ; W1_FIN
    jmp fin_frame           ; W1_FFRAME
    jmp fin_dibuja          ; W1_FDIBUJA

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

; ---------------------------------------------------------------------------
; Su final (aprobado el 2026-12-19): sale despedido (la capucha y la ballesta
; vuelan), cae de rodillas y de bruces; su bolsa salta, tiembla y revienta en
; cinco gemas de jade, y suelta la tablilla. Al recoger la tablilla: las gemas
; que queden, UNA VIDA y el fin del nivel. El nivel es de una pantalla: todo
; en coordenadas de pantalla (cam_x = 0).
N_OBJ     = 8               ; 0 la capucha, 1 la ballesta, 2-6 las gemas, 7 la bolsa
O_GEMA    = 2
O_BOLSA   = 7
T_VUELO   = 36              ; hasta aquí, por el aire
T_TUMBA   = 70              ; de rodillas hasta aquí
T_BOLSA   = 84              ; sale la bolsa
T_REVIENTA = 114
T_TABLA   = 122             ; y la tablilla
T_COGE    = 150             ; las gemas ya se pueden coger
TAB_SPR   = 16 * 5          ; la tablilla: sprites 16-19 (delante de todo lo suyo)
SPR_INI   = 20              ; y lo demás, del 20 al 47

.proc fin_inicia
    ldy #MAX_ACT-1          ; fuera los perros y los virotes
@l: cpy i
    beq @n
    lda #0
    sta a_tipo,y
@n: dey
    bpl @l
    lda a_xl,x
    sta m_x
    lda a_xh,x
    sta m_x+1
    lda a_y,x
    sta m_ay
    clc
    adc #56                 ; el suelo en pantalla (su caja: Y + 24, 32 de alto)
    sta m_suelo
    lda a_izq,x
    sta m_flip
    ldy #1                  ; dir: hacia el lado contrario de Yara
    lda y_wx
    cmp m_x
    lda y_wx+1
    sbc m_x+1
    bcc @d
    ldy #$FF
@d: sty m_dir
    lda #0
    sta mu_t
    sta m_txt
    sta tab_est
    ldx #N_OBJ-1
@o: sta o_on,x
    dex
    bpl @o
    lda #1
    sta t_on
    ldx #0                  ; la capucha, hacia Yara
    lda #32
    ldy #8
    jsr nace
    lda #<$0120
    ldy #>$0120
    jsr vel_x_atras
    lda #<-$0380
    sta o_vyl
    lda #>-$0380
    sta o_vyh
    inx                     ; la ballesta, hacia el otro lado
    lda #24
    ldy #8
    jsr nace
    lda #<$0160
    ldy #>$0160
    jsr vel_x_adelante
    lda #<-$0400
    sta o_vyl+1
    lda #>-$0400
    sta o_vyh+1
    lda #$FF                ; calla la música del jefe
    jmp snd_pista
.endproc

; El objeto X nace sobre el cuerpo, A px por encima del suelo; descansa a Y px.
.proc nace
    sta k0
    sty k1
    lda m_suelo
    sec
    sbc k0
    sta o_y,x
    lda m_suelo
    sec
    sbc k1
    sta o_suelo,x
    lda m_x
    clc
    adc #6
    sta o_xl,x
    lda m_x+1
    adc #0
    sta o_xh,x
    lda #0
    sta o_xf,x
    sta o_yf,x
    sta o_vxl,x
    sta o_vxh,x
    sta o_vyl,x
    sta o_vyh,x
    lda #1
    sta o_on,x
    rts
.endproc

; o_vx,x = +A/Y hacia m_dir (adelante) o al contrario (atrás).
.proc vel_x_atras
    sta o_vxl,x
    tya
    sta o_vxh,x
    lda m_dir
    bpl niega_vx
    rts
.endproc
.proc vel_x_adelante
    sta o_vxl,x
    tya
    sta o_vxh,x
    lda m_dir
    bmi niega_vx
    rts
.endproc
.proc niega_vx
    lda #0
    sec
    sbc o_vxl,x
    sta o_vxl,x
    lda #0
    sbc o_vxh,x
    sta o_vxh,x
    rts
.endproc

; Gravedad, rebote y los lados de la empalizada.
.proc fisica
    lda o_on,x
    cmp #1
    beq @m
    rts
@m: lda o_vyl,x
    clc
    adc #$40
    sta o_vyl,x
    bcc @y
    inc o_vyh,x
@y: lda o_yf,x
    clc
    adc o_vyl,x
    sta o_yf,x
    lda o_y,x
    adc o_vyh,x
    sta o_y,x
    ldy #0
    lda o_vxh,x
    bpl @s
    dey
@s: sty k0
    lda o_xf,x
    clc
    adc o_vxl,x
    sta o_xf,x
    lda o_xl,x
    adc o_vxh,x
    sta o_xl,x
    lda o_xh,x
    adc k0
    sta o_xh,x
    bne @alto
    lda o_xl,x
    cmp #36
    bcs @suelo
    lda #36
    bne @tope
@alto:
    lda o_xl,x
    cmp #<276
    bcc @suelo
    lda #<276
@tope:
    sta o_xl,x
    lda #0
    sta o_vxl,x
    sta o_vxh,x
@suelo:
    lda o_vyh,x
    bmi @r
    lda o_y,x
    cmp o_suelo,x
    bcc @r
    lda o_suelo,x
    sta o_y,x
    lda o_vyh,x
    cmp #2
    bcs @bota
    lda #2                  ; quieto
    sta o_on,x
@r: rts
@bota:                      ; vy = -vy / 2, vx = vx / 2
    lsr o_vyh,x
    ror o_vyl,x
    lda #0
    sec
    sbc o_vyl,x
    sta o_vyl,x
    lda #0
    sbc o_vyh,x
    sta o_vyh,x
    lda o_vxh,x
    cmp #$80
    ror o_vxh,x
    ror o_vxl,x
    rts
.endproc

.proc fin_frame
    lda mu_t
    cmp #255
    beq @f
    inc mu_t
@f: ldx #N_OBJ-1
@p: jsr fisica
    dex
    bpl @p
    lda mu_t
    cmp #T_VUELO
    bcs @e1
    lda m_dir               ; el cuerpo, despedido (sin salirse del claro)
    bmi @izq
    lda m_x+1
    bne @alto
    inc m_x
    bne @e1
    inc m_x+1
    rts
@alto:
    lda m_x
    cmp #<264
    bcs @e1
    inc m_x
    rts
@izq:
    lda m_x+1
    bne @baja
    lda m_x
    cmp #41
    bcc @e1
@baja:
    lda m_x
    bne @b
    dec m_x+1
@b: dec m_x
    rts
@e1:lda mu_t
    cmp #T_VUELO
    bne @e2
    lda #FX_GOLPE
    jmp snd_play
@e2:cmp #T_TUMBA
    bne @e3
    lda #14
    jsr vid_tiembla
    lda #FX_IMPACTO
    jmp snd_play
@e3:cmp #T_BOLSA
    bcc @r
    bne @e4
    ldx #O_BOLSA            ; la bolsa salta del cinto (y va sola, sin física)
    lda #16
    ldy #15
    jsr nace
    lda #3
    sta o_on+O_BOLSA
@r: rts
@e4:cmp #T_BOLSA+17
    bcs @e5
    dec o_y+O_BOLSA
    dec o_y+O_BOLSA
    rts
@e5:cmp #T_REVIENTA
    bne @e6
    jmp revienta
@e6:cmp #T_TABLA
    bne @e7
    jsr tab_inicia
@e7:lda mu_t
    cmp #T_COGE
    bcc @t
    jsr gemas_coge
@t: lda tab_est
    beq @r
    jmp tab_frame
.endproc

.proc revienta
    lda #1                  ; la bolsa, rota, cae
    sta o_on+O_BOLSA
    ldx #O_GEMA
@g: lda o_y+O_BOLSA
    sta o_y,x
    lda o_xl+O_BOLSA
    sta o_xl,x
    lda o_xh+O_BOLSA
    sta o_xh,x
    lda m_suelo
    sec
    sbc #11
    sta o_suelo,x
    lda #0
    sta o_xf,x
    sta o_yf,x
    lda gem_vxl-O_GEMA,x
    ldy gem_vxh-O_GEMA,x
    jsr vel_x_atras         ; (casi todas hacia Yara)
    lda gem_vyl-O_GEMA,x
    sta o_vyl,x
    lda gem_vyh-O_GEMA,x
    sta o_vyh,x
    lda #1
    sta o_on,x
    inx
    cpx #O_GEMA+5
    bne @g
    lda #FX_GOLPE
    jsr snd_play
    lda #$1F                ; otro destello
    ldx #1
    ldy #1
    jmp vid_fade
.endproc

gem_vxl: .byte <$0250, <$0180, <$00A0, <-$0100, <-$01C0
gem_vxh: .byte >$0250, >$0180, >$00A0, >-$0100, >-$01C0
gem_vyl: .byte <-$0300, <-$0480, <-$0380, <-$0440, <-$0280
gem_vyh: .byte >-$0300, >-$0480, >-$0380, >-$0440, >-$0280

; Yara recoge las gemas que toca.
.proc gemas_coge
    ldx #O_GEMA+4
@l: lda o_on,x
    beq @n
    lda y_wx                ; -10 <= (y_wx + 4) - x <= 10
    clc
    adc #14
    sta k0
    lda y_wx+1
    adc #0
    sta k1
    lda k0
    sec
    sbc o_xl,x
    sta k0
    lda k1
    sbc o_xh,x
    bne @n
    lda k0
    cmp #21
    bcs @n
    lda y_wy                ; a su altura
    clc
    adc #56
    sec
    sbc o_y,x
    cmp #40
    bcs @n
    jsr coge_una
@n: dex
    cpx #O_GEMA
    bcs @l
    rts
.endproc

; La gema X: un jade (cada 100, una vida). Conserva X.
.proc coge_una
    lda #0
    sta o_on,x
    sed
    lda o_jade
    clc
    adc #1
    sta o_jade
    cld
    bcc @s
    jsr una_vida
@s: stx mk
    lda #FX_JADE
    jsr snd_play
    ldx mk
    rts
.endproc

.proc una_vida
    lda y_vidas
    cmp #9
    bcs @r
    inc y_vidas
@r: rts
.endproc

; La tablilla de bronce: salta de él, rebota donde cayó y brilla; pasado un
; momento, Yara la recoge al pisarla y acaba el nivel.
.proc tab_inicia
    lda m_x
    clc
    adc #4
    sta tab_x
    lda m_x+1
    adc #0
    sta tab_x+1
    lda m_ay
    sta t_y                 ; sale a la altura de la cabeza
    clc
    adc #17                 ; su Y en el suelo (la caja del jefe, 32 de alto)
    sta t_suelo
    lda #0
    sta t_yf
    sta t_cnt
    lda #<($10000 - $280)
    sta t_vy
    lda #>($10000 - $280)
    sta t_vy+1
    lda #1
    sta tab_est
    rts
.endproc

.proc tab_frame
    inc t_cnt
    lda tab_est
    cmp #2
    bcc @cae
    jmp tab_coge
@cae:
    lda m_dir               ; sale hacia Yara, lejos del cuerpo
    bmi @der
    lda tab_x+1
    bne @baja
    lda tab_x
    cmp #41
    bcc @g
@baja:
    lda tab_x
    bne @b
    dec tab_x+1
@b: dec tab_x
    jmp @g
@der:
    lda tab_x+1
    bne @alto
    inc tab_x
    bne @g
    inc tab_x+1
    bne @g
@alto:
    lda tab_x
    cmp #<264
    bcs @g
    inc tab_x
@g: lda t_vy                ; gravedad
    clc
    adc #$50
    sta t_vy
    bcc @y
    inc t_vy+1
@y: lda t_yf
    clc
    adc t_vy
    sta t_yf
    lda t_y
    adc t_vy+1
    sta t_y
    lda t_vy+1
    bmi @r
    lda t_y
    cmp t_suelo
    bcc @r
    lda t_suelo
    sta t_y
    lda #0
    sta t_yf
    lsr t_vy+1              ; rebota con la mitad
    ror t_vy
    lda #0
    sec
    sbc t_vy
    sta t_vy
    lda #0
    sbc t_vy+1
    sta t_vy+1
    cmp #$FF                ; menos de 1 px/frame: se queda
    bne @r
    lda #2
    sta tab_est
    lda #0
    sta t_cnt
    lda #FX_JADE
    jmp snd_play
@r: rts
.endproc

; La tablilla en el suelo: Yara la recoge al pisarla.
.proc tab_coge
    cmp #3                  ; (A = tab_est) que se vea antes de poder cogerla
    beq @lista
    lda t_cnt
    cmp #120                ; (2 s en el suelo: da tiempo a ver las gemas)
    bcc @r
    inc tab_est
@lista:
    lda y_suelo
    beq @r
    lda y_wy                ; Yara a su altura (de pie: y_wy + 16 = t_y - 1)
    clc
    adc #20
    sec
    sbc t_y
    cmp #9
    bcs @r
    lda y_wx                ; y encima: -9 <= y_wx - tab_x <= 9
    sec
    sbc tab_x
    tax
    lda y_wx+1
    sbc tab_x+1
    beq @der
    cmp #$FF
    bne @r
    cpx #<-9
    bcs @coge
    rts
@der:
    cpx #10
    bcs @r
@coge:
    lda #0
    sta tab_est
    ldx #O_GEMA+4           ; las gemas que quedaran son suyas
@g: lda o_on,x
    beq @n
    jsr coge_una
@n: dex
    cpx #O_GEMA
    bcs @g
    jsr una_vida            ; y una vida
    lda #FX_VIDA
    jsr snd_play
    lda #1
    sta m_txt
    jsr sal_inicia          ; la fanfarria y la frase del 1-5
    lda #0
    sta y_oculta            ; (a la vista: no entra en ningún pórtico)
@r: rts
.endproc

; En la OAM sombra, después de act_dibuja.
.proc fin_dibuja
    lda #SPR_INI
    sta m_s
    lda m_flip              ; los objetos sueltos (delante del cuerpo)
    sta m_fl
    ldx #O_GEMA+4
@g: stx mk
    lda o_on,x
    beq @ng
    lda #8
    jsr obj_pos
    lda #<mu_gema
    ldy #>mu_gema
    jsr dib
@ng:ldx mk
    dex
    cpx #O_GEMA
    bcs @g
    lda o_on+O_BOLSA
    beq @cap
    ldx #O_BOLSA
    lda #16
    jsr obj_pos
    lda mu_t
    cmp #T_REVIENTA
    bcs @rota
    cmp #T_BOLSA+17
    bcc @bolsa
    and #1                  ; tiembla antes de reventar
    asl
    clc
    adc m_dx
    sta m_dx
    bcc @bolsa
    inc m_dx+1
@bolsa:
    lda #<mu_bolsa
    ldy #>mu_bolsa
    jsr dib
    jmp @cap
@rota:
    lda #<mu_rota
    ldy #>mu_rota
    jsr dib
@cap:
    ldx #0
    lda #24
    jsr obj_pos
    lda #<mu_capucha
    ldy #>mu_capucha
    jsr dib
    ldx #1
    lda #16
    jsr obj_pos
    lda #<mu_ballesta
    ldy #>mu_ballesta
    jsr dib
    lda #24                 ; el cuerpo
    sta m_w
    lda m_x
    sta m_dx
    lda m_x+1
    sta m_dx+1
    lda mu_t
    cmp #T_VUELO
    bcs @rod
    lsr
    tax
    lda m_suelo
    sec
    sbc #32
    sec
    sbc arco,x
    sta m_dy
    lda #<mu_vuelo
    ldy #>mu_vuelo
    jsr dib
    jmp @tab
@rod:
    cmp #T_TUMBA
    bcs @tum
    lda m_suelo
    sec
    sbc #32
    sta m_dy
    lda #<mu_rodillas
    ldy #>mu_rodillas
    jsr dib
    jmp @tab
@tum:
    lda m_suelo
    sec
    sbc #16
    sta m_dy
    lda #<mu_tumbado
    ldy #>mu_tumbado
    jsr dib
@tab:
    ldx m_s                 ; apaga los suyos que sobren
@off:
    cpx #NSPR
    bcs @t
    ldy x5,x
    lda #SPR_OFF
    sta OAM_Y,y
    inx
    bne @off
@t: jsr tab_dibuja
    jmp texto
.endproc

arco: .byte 0, 5, 10, 14, 18, 22, 24, 26, 28, 28, 26, 24, 22, 18, 14, 10, 5, 0

; m_dx/m_dy = el objeto X; A = el ancho de su dibujo (para el espejo).
.proc obj_pos
    sta m_w
    lda o_xl,x
    sta m_dx
    lda o_xh,x
    sta m_dx+1
    lda o_y,x
    sta m_dy
    rts
.endproc

; La lista A/Y en (m_dx, m_dy), con espejo si m_fl.
.proc dib
    sta @l0+1                ; (la lista, escrita en las cuatro lecturas: el módulo
    sty @l0+2                ; está en RAM y en la página cero no queda sitio)
    sta @l1+1
    sty @l1+2
    sta @l2+1
    sty @l2+2
    sta @l3+1
    sty @l3+2
    ldy #0
@s:
@l0: lda $FFFF,y
    cmp #$80
    beq @r
    ldx m_s
    cpx #NSPR
    bcs @r
    inx
    stx m_s
    dex
    sta k0                  ; dx
    lda m_fl
    beq @d
    lda m_w
    sec
    sbc #8
    sec
    sbc k0
    sta k0
@d: lda x5,x
    tax
    lda m_dx
    clc
    adc k0
    sta OAM_X,x
    lda m_dx+1
    adc #0
    and #1
    asl
    asl
    sta k1                  ; el bit 8 de X
    iny
@l1: lda $FFFF,y
    clc
    adc m_dy
    sta OAM_Y,x
    iny
@l2: lda $FFFF,y
    ora k1
    sta k1
    lda m_fl
    beq @f
    lda k1
    eor #FLIP_X
    sta k1
@f: lda k1
    sta OAM_F,x
    iny
@l3: lda $FFFF,y
    sta OAM_T,x
    iny
    bne @s
@r: rts
.endproc

; La tablilla, sprites 16-19.
.proc tab_dibuja
    lda tab_est
    bne @hay
    ldx #3*5                ; no hay: apagados
    lda #SPR_OFF
@a: sta OAM_Y+TAB_SPR,x
    dex
    dex
    dex
    dex
    dex
    bpl @a
    rts
@hay:
    cmp #2
    bcs @q
    lda t_cnt               ; cayendo, gira: cuadros 0, 1, 2, 1
    lsr
    lsr
    and #3
    cmp #3
    bne @f
    lda #1
    bne @f
@q: lda t_cnt               ; en el suelo, un destello cada ~1 s
    and #63
    lsr
    lsr
    lsr
    tax
    lda destello,x
@f: asl
    asl
    tay                     ; Y = cuadro * 4 + trozo (bit 0 columna, 1 fila)
    ldx #0                  ; trozo * 5
@s: lda tab_pat,y
    sta OAM_T+TAB_SPR,x
    tya
    and #1
    beq @c
    lda #8
@c: clc
    adc tab_x
    sta OAM_X+TAB_SPR,x
    lda tab_x+1
    adc #0
    and #1
    asl
    asl
    ora #1                  ; paleta s1 (bronce) y el bit 8 de X
    sta OAM_F+TAB_SPR,x
    tya
    and #2
    asl
    asl
    clc
    adc t_y
    adc #24
    sta OAM_Y+TAB_SPR,x
    iny
    txa
    clc
    adc #5
    tax
    cpx #20
    bne @s
    rts
.endproc

tab_pat: TAB_FRAMES
destello: .byte 3, 4, 0, 0, 0, 0, 0, 0

; «1 VIDA MAS» bajo la frase, una letra por frame (la fuente del campamento
; no tiene el «+»).
TXT_FILA = 11
TXT_COL  = 14
.proc texto
    ldx m_txt
    beq @r
    cpx #12
    bcs @r
    inc m_txt
    txa
    clc
    adc #TXT_COL - 1
    ora #(TXT_FILA & 3) << 6
    sta v_lo
    lda #TXT_FILA >> 2
    sta v_hi
    stx mk
    lda txt_vidas-1,x
    jsr vq_put
    lda #(TXT_FILA >> 2) | AREA_ATTR
    sta v_hi
    lda #PAL_TEXTO
    jmp vq_put
@r: rts
.endproc
txt_vidas: .byte "1 VIDA MAS "

MUERTE_LISTAS

; (El estado va con el módulo: fin_inicia lo pone a cero.)
mu_t:     .res 1
m_x:     .res 2             ; el cuerpo
m_ay:    .res 1             ; la Y del actor
m_suelo: .res 1
m_flip:  .res 1
m_dir:   .res 1             ; 1 o $FF: lejos de Yara
m_txt:   .res 1
m_s:     .res 1             ; siguiente sprite
m_fl:    .res 1
m_w:     .res 1
m_dx:    .res 2
m_dy:    .res 1
mk:      .res 1
o_on:    .res N_OBJ         ; 0 no hay, 1 en movimiento, 2 quieto, 3 (la bolsa) en el aire
o_xf:    .res N_OBJ
o_xl:    .res N_OBJ
o_xh:    .res N_OBJ
o_yf:    .res N_OBJ
o_y:     .res N_OBJ
o_vxl:   .res N_OBJ
o_vxh:   .res N_OBJ
o_vyl:   .res N_OBJ
o_vyh:   .res N_OBJ
o_suelo: .res N_OBJ
tab_est:   .res 1             ; la tablilla: 0 no hay, 1 cayendo, 2 en el suelo, 3 se puede coger
tab_x:     .res 2
t_yf:    .res 1             ; su Y (fracción y entero) y su velocidad (8.8)
t_y:     .res 1
t_vy:    .res 2
t_suelo: .res 1
t_cnt:   .res 1
