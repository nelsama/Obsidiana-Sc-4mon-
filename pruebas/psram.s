; Prueba técnica P1 (2026-12-07): la PSRAM de 4 MB desde ensamblador. No es
; parte del juego; se compila con `make psram` y la corre tools/probar_psram.py.
;
; 1. Versión de la ROM API ($BF8D >= $33: hay ps_load).
; 2. ps_load (ROM API $BFA0): YARA.ANI -> PSRAM $010000 y W1L1.LVL -> $012000,
;    con su tiempo en µs (24 bits: una carga pasa de los 65 ms).
; 3. El mismo YARA.ANI leído con R_OPEN/R_READ en buf_a, para comparar:
;    - por el puerto (PS_PTR/PS_DATA) a buf_b: tiempo y diferencias;
;    - por la ventana ($E000, banco $10): diferencias en sus 4 KB.
; 4. 8 patrones de sprite (128 B, un frame de Yara) de la PSRAM a la VRAM
;    por el puerto: tiempo (hoy anim_pon los copia de la RAM).
; 5. Escribir 256 B por el puerto en $013000 y leerlos por la ventana.
; Resultados en variables (los lee la herramienta por el .dbg); al acabar,
; listo = $A5. Pulsar A o B vuelve al monitor.

.include "../src/hardware.s"

R_OPEN    = $BF06             ; nombre en $F4
R_READ    = $BF09             ; búfer en $F0, largo en $F2
R_CLOSE   = $BF0C
R_SIZE    = $BF0F
PS_LOAD   = $BFA0             ; puntero a ps_load_t en A/X
API_VER   = $BF8D

VENTANA   = $E000
TIM_USEC2 = $C03A

BUF_A     = $3000             ; YARA.ANI leído de la SD
BUF_B     = $5000             ; YARA.ANI copiado de la PSRAM
ANI_TAM   = 4668

.zeropage
p0:      .res 2
p1:      .res 2
n:       .res 2

.bss
listo:     .res 1
ver:       .res 1
e_ani:     .res 1             ; errores de ps_load (0 = bien)
e_lvl:     .res 1
t_ani:     .res 3             ; µs
t_lvl:     .res 3
n_ani:     .res 4             ; bytes copiados (de ps_load_t)
n_lvl:     .res 4
t_puerto:  .res 3             ; 4668 B de la PSRAM a la RAM
dif_puerto:.res 2
dif_vent:  .res 2
t_vram:    .res 3             ; 128 B de la PSRAM a la VRAM
dif_esc:   .res 2
us_ini:    .res 3
us_fin:    .res 3

.code
inicio:
    sei
    cld
    lda #0
    sta listo
    lda API_VER
    sta ver
    cmp #$33
    bcs @hay
    jmp fin                 ; sin ps_load: listo = 0, ver dice por qué
@hay:
    ; --- 2. ps_load ---
    jsr mide_ini
    lda #<blq_ani
    ldx #>blq_ani
    jsr PS_LOAD
    sta e_ani
    jsr mide_fin
    ldx #2
@c1:lda us_fin,x
    sta t_ani,x
    dex
    bpl @c1
    ldx #3
@c2:lda blq_ani+6,x
    sta n_ani,x
    dex
    bpl @c2
    jsr mide_ini
    lda #<blq_lvl
    ldx #>blq_lvl
    jsr PS_LOAD
    sta e_lvl
    jsr mide_fin
    ldx #2
@c3:lda us_fin,x
    sta t_lvl,x
    dex
    bpl @c3
    ldx #3
@c4:lda blq_lvl+6,x
    sta n_lvl,x
    dex
    bpl @c4
    ; --- 3. el mismo archivo con R_READ, para comparar ---
    lda #<nom_ani
    sta $F4
    lda #>nom_ani
    sta $F5
    jsr R_OPEN
    lda #<BUF_A
    sta $F0
    lda #>BUF_A
    sta $F1
    lda #<ANI_TAM
    sta $F2
    lda #>ANI_TAM
    sta $F3
    jsr R_READ
    jsr R_CLOSE
    ; por el puerto: PSRAM $010000 -> BUF_B
    jsr mide_ini
    lda #$00
    sta PS_PTR0
    sta PS_PTR1
    lda #$01
    sta PS_PTR2
    lda #<BUF_B
    sta p1
    lda #>BUF_B
    sta p1+1
    lda #<ANI_TAM
    sta n
    lda #>ANI_TAM
    sta n+1
    ldy #0
@pb:lda PS_DATA
    sta (p1),y
    iny
    bne @p2
    inc p1+1
@p2:lda n
    bne @p3
    dec n+1
@p3:dec n
    lda n
    ora n+1
    bne @pb
    jsr mide_fin
    ldx #2
@c5:lda us_fin,x
    sta t_puerto,x
    dex
    bpl @c5
    lda #<BUF_B
    sta p1
    lda #>BUF_B
    sta p1+1
    lda #<ANI_TAM
    ldx #>ANI_TAM
    jsr compara
    sta dif_puerto
    stx dif_puerto+1
    ; por la ventana: banco $10 ($010000) en $E000, 4096 B
    lda #$10
    sta BK_WIN_LO
    lda #0
    sta BK_WIN_HI
    lda #<VENTANA
    sta p1
    lda #>VENTANA
    sta p1+1
    lda #<4096
    ldx #>4096
    jsr compara
    sta dif_vent
    stx dif_vent+1
    ; --- 4. 8 patrones de sprite (0-7) de la PSRAM a la VRAM ---
    jsr mide_ini
    lda #$00                ; el primer frame de la caché (YARA.ANI empieza
    sta PS_PTR0             ; por los patrones)
    sta PS_PTR1
    lda #$01
    sta PS_PTR2
    jsr spat8
    jsr mide_fin
    ldx #2
@c6:lda us_fin,x
    sta t_vram,x
    dex
    bpl @c6
    ; --- 5. escribir por el puerto, leer por la ventana ---
    lda #$00
    sta PS_PTR0
    lda #$30
    sta PS_PTR1
    lda #$01
    sta PS_PTR2             ; $013000
    ldx #0
@e: txa
    eor #$5A
    sta PS_DATA
    inx
    bne @e
    lda #$13                ; banco $13: $013000
    sta BK_WIN_LO
    lda #0
    sta dif_esc
    sta dif_esc+1
    ldx #0
@l: txa
    eor #$5A
    cmp VENTANA,x
    beq @ok
    inc dif_esc
@ok:inx
    bne @l
    lda #$08                ; la ventana como tras el reset
    sta BK_WIN_LO
    lda #$A5
    sta listo
fin:
@b: lda BOTONES             ; A o B: volver al monitor
    and #$03
    cmp #$03
    beq @b
    rts

; Compara BUF_A con (p1) en A/X bytes: A/X = cuántos difieren.
compara:
    sta n
    stx n+1
    lda #<BUF_A
    sta p0
    lda #>BUF_A
    sta p0+1
    lda #0
    sta us_fin              ; (contador, se reutiliza)
    sta us_fin+1
    ldy #0
@b: lda (p0),y
    cmp (p1),y
    beq @i
    inc us_fin
    bne @i
    inc us_fin+1
@i: iny
    bne @n
    inc p0+1
    inc p1+1
@n: lda n
    bne @d
    dec n+1
@d: dec n
    lda n
    ora n+1
    bne @b
    lda us_fin
    ldx us_fin+1
    rts

; 8 patrones (0-7, 16 B cada uno: 8 filas del plano 0 y 8 del 1) del puerto
; a la VRAM de sprites, como vid_spat pero leyendo PS_DATA.
spat8:
    ldx #0                  ; patrón * 8 + fila (0-63)
@p: ldy #8                  ; plano 0: 8 filas
@f0:stx VID_ADDR_LO
    lda #AREA_SPAT0
    sta VID_ADDR_HI
    lda PS_DATA
    sta VID_DATA
    inx
    dey
    bne @f0
    txa
    sec
    sbc #8
    tax
    ldy #8                  ; plano 1
@f1:stx VID_ADDR_LO
    lda #AREA_SPAT0 + $20
    sta VID_ADDR_HI
    lda PS_DATA
    sta VID_DATA
    inx
    dey
    bne @f1
    cpx #64
    bne @p
    rts

; µs (24 bits) al empezar y lo que ha pasado al acabar (en us_fin).
mide_ini:
    lda #$02
    sta TIM_LATCH
    lda TIM_USEC0
    sta us_ini
    lda TIM_USEC1
    sta us_ini+1
    lda TIM_USEC2
    sta us_ini+2
    rts
mide_fin:
    lda #$02
    sta TIM_LATCH
    lda TIM_USEC0
    sec
    sbc us_ini
    sta us_fin
    lda TIM_USEC1
    sbc us_ini+1
    sta us_fin+1
    lda TIM_USEC2
    sbc us_ini+2
    sta us_fin+2
    rts

.rodata
nom_ani: .byte "YARA.ANI", 0
nom_lvl: .byte "W1L1.LVL", 0

; (en RODATA, que está en RAM: ps_load escribe en ellos)
; ps_load_t: nombre, desplazamiento, bytes (0 = todo; al volver, copiados),
; dirección de la PSRAM, tamaño (al volver)
blq_ani: .word nom_ani
         .dword 0, 0, $010000, 0
blq_lvl: .word nom_lvl
         .dword 0, 0, $012000, 0
