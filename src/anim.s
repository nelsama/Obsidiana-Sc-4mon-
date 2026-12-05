; Animación de Yara con doble búfer de patrones de sprite.
;
; Los patrones de todos sus frames viven en una caché en RAM (ANI, 16 B cada
; uno). En la VRAM sólo hay dos búferes de 8 patrones: 0-7 y 8-15. Al cambiar
; de frame se copian sus 8 patrones al búfer que NO se ve (sin esperar al
; VBLANK) y se pasa a usar ese; los sprites cambian su TILE en el VBLANK
; siguiente, con el OAM.
.include "hardware.s"
.include "gfx.inc"
.import vid_spat
.importzp vp
.export anim_init, anim_pon, anim_dir, anim_res
.exportzp anim_base, fr_p, anim_act
.zeropage
anim_base: .res 1           ; búfer en uso: 0 u 8
anim_act:  .res 1           ; frame que hay en él ($FF = ninguno)
fr_p:      .res 2           ; puntero al frame en frame_tabla (anim_dir)
a_i:       .res 1
a_m:       .res 1           ; 9.º bit de los índices del frame que se copia
a_p:       .res 2
.bss
anim_res:  .res 1           ; 1 = es un frame residente (sus patrones están en la VRAM)
.code
; La caché y la tabla de frames vienen de YARA.ANI (carga.s), en ANI.
frame_tabla = ANI + N_YPAT * 16
; Tras la tabla (11 B por frame) van 1 B por frame de baldosas de pelo
; (pelo_tabla) y otro con el 9.º bit de los 8 índices de patrón (bit k =
; el patrón del sprite k es el 256 o más): la caché admite 512 patrones.
alto_tabla = ANI + N_YPAT * 16 + N_FRAMES * 12
.proc anim_init
    lda #$FF
    sta anim_act
    lda #8                  ; el primer frame irá al búfer 0
    sta anim_base
    lda #0
    sta anim_res
    rts
.endproc

; fr_p = frame_tabla + A * 11 (11 bytes por frame; hay más de 23 frames).
.proc anim_dir
    sta fr_p                ; A * 11 = A * 8 + A * 2 + A
    lda #0
    sta fr_p+1
    lda fr_p
    asl
    rol fr_p+1
    asl
    rol fr_p+1
    asl
    rol fr_p+1              ; A * 8
    sta a_p
    lda fr_p
    asl                     ; A * 2 (A < 128)
    clc
    adc fr_p
    bcc @a
    inc fr_p+1
@a: clc
    adc a_p                 ; + A * 8
    bcc @b
    inc fr_p+1
@b: clc
    adc #<frame_tabla
    sta fr_p
    lda fr_p+1
    adc #>frame_tabla
    sta fr_p+1
    rts
.endproc

; A = frame (F_*). Si no es el que hay, lo copia al otro búfer y lo activa.
.proc anim_pon
    cmp anim_act
    beq @fin
    sta anim_act
    jsr anim_dir
    ldy anim_act            ; residente (alto_tabla = $FF): sus 8 índices son
    lda alto_tabla,y        ; patrones de sprite de la VRAM (155+, W1S.CHR):
    cmp #$FF                ; no hay nada que copiar, pon_yara los usa tal cual
    bne @cache
    lda #1
    sta anim_res
    rts
@cache:
    lda #0
    sta anim_res
    lda anim_base
    eor #8
    sta anim_base
    lda #0
    sta a_i
    ldy anim_act
    lda alto_tabla,y
    sta a_m
@pat:
    ldy a_i
    lda (fr_p),y            ; patrón de la caché -> vp = ANI + p * 16
    sta vp
    lsr a_m                 ; 9.º bit del índice
    lda #0
    rol
    asl vp
    rol
    asl vp
    rol
    asl vp
    rol
    asl vp
    rol
    pha                     ; (ANI no empieza en una página)
    lda vp
    clc
    adc #<ANI
    sta vp
    pla
    adc #>ANI
    sta vp+1
    lda anim_base
    clc
    adc a_i
    jsr vid_spat
    inc a_i
    lda a_i
    cmp #8
    bne @pat
@fin:
    rts
.endproc
