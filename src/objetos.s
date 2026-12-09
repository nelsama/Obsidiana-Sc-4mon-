; Objetos del nivel: jade, fruta, altares, la salida y los sellos y puertas
; (propiedades J, F, X, E; JF = sello, SJF = puerta).
;
; Yara los toca con dos puntos (cabeza y piernas, en el centro). Las puertas
; son sólidas: se mira la celda de delante, a la altura de las piernas; si
; tiene su sello, la puerta se abre de arriba abajo en 3 pasos. El jade suma
; (vida extra cada 100), la fruta cura un corazón (y deja la mata, sin bayas) y el altar se enciende y
; pasa a ser el punto de reaparición. El metatile cambia en la RAM del nivel
; (lo recogido no vuelve hasta el fin de partida) y, si su columna está en el
; anillo de la VRAM, se encolan sus 4 celdas para el VBLANK.
;
; El río (niveles de versión 4, el 1-4): Yara va detrás del fondo (SPR_PRIO)
; de pie en el puente, para que la barandilla le pase por delante, y cuando
; cae al agua, que la tapa al hundirse. Al pisar un tronco, éste se hunde
; (metatiles hundidos 1-4 px: baja a 4, aguanta y sube a 2) y Yara se dibuja otro
; tanto más abajo; al dejarlo vuelve a flotar.
.include "hardware.s"
.include "nivel.inc"
.import niv_ver
.import niv_mt, niv_pon, vq_put, snd_play, sal_inicia
.importzp y_wx, y_wy, y_est, y_izq, y_vida, y_vidas, y_resp_c, y_resp_r, cam_mt, v_lo, v_hi
.import mundo
.importzp y_suelo, y_prio, y_hunde
.export obj_init, obj_nivel, obj_frame, cambia
.exportzp o_jade, o_sellos, o_col, o_fil

VIDA_MAX = 4
E_MUERE  = 5                ; (player.s)
VIDAS_MAX = 9

.zeropage
o_jade: .res 1              ; jade en BCD (00-99)
o_col:  .res 1
o_fil:  .res 1
o_mt:   .res 1
o_n:    .res 1
o_sellos: .res 1            ; bit 0 sol, 1 luna, 2 serpiente
p_col:  .res 1              ; puerta abriéndose: columna, fila de arriba,
p_fil:  .res 1
p_paso: .res 1              ; paso (0 = ninguna; 1-3)
p_t:    .res 1              ; y frames hasta el siguiente
o_rio:  .res 1              ; 1 = nivel con río
t_col:  .res 1              ; tronco pisado: columna de su mitad izquierda (0 = ninguno)
t_t:    .res 1              ; frames desde que lo pisó
t_mt:   .res 1              ; su metatile izquierdo ahora (MT_TRONCO_I + hundimiento)
P_DOOR  = P_SOLIDO | P_JADE | P_FRUTA
.code
; Partida nueva: sin jade y (sigue) sin sellos.
.proc obj_init
    lda #0
    sta o_jade
.endproc
; Nivel nuevo: los sellos son de cada nivel.
.proc obj_nivel
    lda #0
    sta o_sellos
    sta p_paso
    sta t_col
    sta y_prio
    sta y_hunde
    sta o_rio
    lda #MT_TRONCO_I
    sta t_mt
    lda mundo               ; mundo 2: el mar (Yara se hunde por detrás)
    cmp #2
    beq @agua
    lda niv_ver             ; 4: con río
    cmp #4
    bne @r
@agua:
    inc o_rio
@r: rts
.endproc

.proc obj_frame
    lda o_rio
    beq @p
    jsr rio
@p: jsr puerta
    lda #8                  ; cabeza
    jsr mira
    lda #24                 ; piernas
    ; (sigue)
.endproc

; Mira el punto (y_wx + 8, y_wy + A).
.proc mira
    jsr celda
    bcs @no                 ; fuera por abajo
    bmi salida              ; (N de las propiedades; X = el metatile)
    lsr                     ; sólido (una puerta): nada
    bcs @no
    asl
    and #P_JADE|P_FRUTA|P_ALTAR
    beq @no
    cmp #P_JADE|P_FRUTA
    beq sello
    cmp #P_JADE
    bne @f
    jmp jade
@f: cmp #P_FRUTA
    bne @a
    jmp fruta
@a: jmp altar
@no:
    rts
.endproc

; o_col = (y_wx + 8) / 16.
.proc columna
    lda y_wx
    clc
    adc #8
    sta o_col
    lda y_wx+1
    adc #0
    lsr
    ror o_col
    lsr
    ror o_col
    lsr
    ror o_col
    lsr
    ror o_col
    rts
.endproc

; El hueco del pórtico: fin del nivel (si no está muriendo).
.proc salida
    lda y_est
    cmp #E_MUERE
    beq @r
    jmp sal_inicia
@r: rts
.endproc

; X = metatile del sello: se guarda y desaparece.
.proc sello
    txa
    sec
    sbc #MT_SELLO_SOL
    tax
    lda bits,x
    ora o_sellos
    sta o_sellos
    lda #FX_SELLO
    jsr snd_play
    jmp quita
.endproc
bits: .byte 1, 2, 4

; Puertas: abre la de delante si tiene su sello; sigue la que se está abriendo.
.proc puerta
    lda p_paso
    beq @mira
    dec p_t
    bne @fin
    lda #8
    sta p_t
    lda p_col               ; quita la fila p_fil + paso - 1
    sta o_col
    lda p_fil
    clc
    adc p_paso
    sta o_fil
    dec o_fil
    jsr quita
    inc p_paso
    lda p_paso
    cmp #4
    bcc @fin
    lda #0
    sta p_paso
@fin:
    rts
@mira:
    lda y_wy                ; fila de las piernas
    clc
    adc #24
    bcs @fin
    cmp #208
    bcs @fin
    lsr
    lsr
    lsr
    lsr
    sta o_fil
    ldx #19                 ; delante: x + 19 (derecha) o x - 3 (izquierda)
    lda y_izq
    beq @d
    ldx #<-3
@d: txa
    clc
    adc y_wx
    sta o_col
    txa                     ; (signo de X)
    and #$80
    beq @p
    lda #$FF
@p: adc y_wx+1
    bmi @fin                ; fuera por la izquierda
    lsr
    ror o_col
    lsr
    ror o_col
    lsr
    ror o_col
    lsr
    ror o_col
    jsr es_puerta
    bne @fin
    txa                     ; ¿tiene su sello? (metatile - PUERTA_SOL_L) / 2
    sec
    sbc #MT_PUERTA_SOL_L
    lsr
    tax
    lda bits,x
    and o_sellos
    beq @fin
@sube:
    dec o_fil               ; buscar la losa de arriba
    jsr es_puerta
    beq @sube
    inc o_fil
    lda o_col
    sta p_col
    lda o_fil
    sta p_fil
    lda #1
    sta p_paso
    sta p_t
    lda #FX_PUERTA
    jmp snd_play
.endproc

; ¿Es puerta el metatile (o_col, o_fil)? Z = 1 sí; X = metatile.
.proc es_puerta
    ldx o_col
    ldy o_fil
    jsr niv_mt
    tax
    lda MTT_PROP,x
    and #P_DOOR
    cmp #P_DOOR
    rts
.endproc

.proc jade
    lda #FX_JADE
    jsr snd_play
    sed                     ; +1 en BCD
    lda o_jade
    clc
    adc #1
    sta o_jade
    cld
    bcc @quita              ; ¿pasó de 99?
    lda y_vidas
    cmp #VIDAS_MAX
    bcs @quita
    inc y_vidas
    lda #FX_VIDA
    jsr snd_play
@quita:
    jmp quita
.endproc

.proc fruta
    lda #FX_FRUTA
    jsr snd_play
    lda y_vida
    cmp #VIDA_MAX
    bcs @quita
    inc y_vida
@quita:
    lda #MT_MATA            ; quedan la mata sin sus bayas
    jmp cambia
.endproc

; Altar: enciende la llama y guarda el punto de reaparición.
.proc altar
    lda #FX_ALTAR
    jsr snd_play
    lda o_col
    sta y_resp_c
    lda o_fil
    sta y_resp_r
    lda #MT_ALTAR_ON
    jmp cambia
.endproc

; El objeto desaparece: queda el aire que le toca a esa fila (como el que
; pone tools/nivel.py: troncos lejanos cada 6 columnas en las filas 2-6 y el
; muro lejano en las 7-9).
.proc quita
    lda o_fil
    cmp #2
    bcc @vacio
    cmp #10
    bcs @vacio
    cmp #7                  ; filas 7-9: el muro lejano (detrás de las puertas)
    bcc @lejos
    adc #<(MT_MURO_TOPE - 8) ; (C = 1: + 1)
    bne cambia
@lejos:
    lda o_col               ; columna mod 6 == 3: tronco lejano
@m: cmp #6
    bcc @r
    sbc #6
    bcs @m
@r: cmp #3
    bne @vacio
    lda #MT_LEJOS
    bne cambia
@vacio:
    lda #MT_VACIO
.endproc                    ; (sigue)

; Pone el metatile A en (o_col, o_fil) y lo redibuja si está en el anillo.
.proc cambia
    sta o_mt
    ldx o_col
    ldy o_fil
    jsr niv_pon
    lda o_col               ; ¿columna en cam_mt-4 .. cam_mt+24?
    sec
    sbc cam_mt
    clc
    adc #4
    cmp #29
    bcs @fin
    lda #0
    sta o_n                 ; 0: arriba-izq, 1: arriba-der, 2: abajo-izq, 3: abajo-der
@celda:
    lda o_fil               ; fila de tile = 3 + 2 * fila + (o_n >> 1)
    asl
    sta v_hi
    lda o_n
    lsr
    clc
    adc v_hi
    adc #F_JUEGO
    pha                     ; v_hi = fila >> 2; v_lo = (fila & 3) << 6 | columna
    lsr
    lsr
    sta v_hi
    pla
    and #3
    lsr
    ror
    ror
    sta v_lo
    lda o_col               ; columna de tile = (2 * col + (o_n & 1)) & 63
    asl
    sta tp                  ; (temporal)
    lda o_n
    and #1
    ora tp
    and #63
    ora v_lo
    sta v_lo
    ldy o_fil               ; tile y paleta del metatile
    ldx o_col
    jsr niv_mt
    tax
    ldy o_n
    lda tabla_lo,y
    sta tp
    lda tabla_hi,y
    sta tp+1
    txa
    tay
    lda (tp),y              ; tile
    jsr vq_put
    lda v_hi
    ora #AREA_ATTR
    sta v_hi
    ldx o_col               ; paleta: 2 bits de MTT_PAL según la esquina
    ldy o_fil
    jsr niv_mt
    tax
    lda MTT_PAL,x
    ldy o_n
    beq @p
@d: lsr
    lsr
    dey
    bne @d
@p: and #3
    jsr vq_put
    inc o_n
    lda o_n
    cmp #4
    bne @celda
@fin:
    rts
tabla_lo: .byte <MTT_TL, <MTT_TR, <MTT_BL, <MTT_BR
tabla_hi: .byte >MTT_TL, >MTT_TR, >MTT_BL, >MTT_BR
.endproc

; o_col, o_fil y X = metatile de (y_wx + 8, y_wy + A); A = sus propiedades.
; C = 1 si cae fuera del nivel por abajo.
.proc celda
    clc
    adc y_wy
    bcs @fuera
    cmp #208
    bcs @fuera
    lsr
    lsr
    lsr
    lsr
    sta o_fil
    jsr columna
    ldx o_col
    ldy o_fil
    jsr niv_mt
    tax
    lda MTT_PROP,x
    clc
    rts
@fuera:
    sec
    rts
.endproc

; El río, cada frame: prioridad de Yara y troncos.
.proc rio
    lda #0
    sta y_prio
    lda #31                 ; las piernas: en el agua, o de pie junto a la
    jsr celda               ; barandilla (grupo «detrás» de metatiles)
    bcs @tronco
    and #P_MORTAL
    bne @detras
    lda y_suelo
    beq @tronco
    cpx #N_MT
    bcc @tronco
    cpx #MT_DETRAS_FIN
    bcs @tronco
@detras:
    lda #SPR_PRIO
    sta y_prio
@tronco:
    lda y_suelo             ; ¿de pie sobre un tronco?
    beq suelta
    lda #32
    jsr celda
    bcs suelta
    txa
    sec
    sbc #MT_TRONCO_I
    cmp #MT_TRONCO4_D + 1 - MT_TRONCO_I     ; (los 5: 0-4 px)
    bcs suelta
    lsr                     ; C = 1: la mitad derecha
    bcc @i
    dec o_col
@i: lda o_col
    cmp t_col
    beq @hunde
    jsr suelta              ; el de antes vuelve a flotar
    lda o_col
    sta t_col
    lda #0
    sta t_t
@hunde:
    inc t_t
    bne @t
    dec t_t                 ; (no da la vuelta)
@t: lda #2                  ; tras la caída, se queda en 2 px
    ldx t_t
    cpx #N_CAIDA
    bcs @h
    lda caida,x
@h: sta y_hunde
    asl                     ; metatiles por parejas: + 2 * px
    adc #MT_TRONCO_I
    cmp t_mt
    bne pon_tronco
    rts
.endproc

; Hundimiento (px) frame a frame al caer en un tronco: baja hasta 4, aguanta
; y sube despacio hasta 2, donde se queda mientras Yara siga encima.
caida: .byte 0, 1, 2, 3, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3
N_CAIDA = * - caida

; Pone el tronco de t_col con los metatiles A (izquierda) y A + 1.
.proc pon_tronco
    sta t_mt
    lda t_col
    sta o_col
    lda #11
    sta o_fil
    lda t_mt
    jsr cambia
    inc o_col
    lda t_mt
    clc
    adc #1
    jmp cambia
.endproc

; Si hay un tronco pisado, vuelve a flotar.
.proc suelta
    lda #0
    sta y_hunde
    lda t_col
    beq @fin
    lda #MT_TRONCO_I
    jsr pon_tronco
    lda #0
    sta t_col
@fin:
    rts
.endproc

.zeropage
tp: .res 2
