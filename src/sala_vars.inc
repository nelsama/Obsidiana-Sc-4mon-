; Las constantes y las variables de la sala del General (sala.s y generalfin.s). Las
; variables viven fuera de los módulos, a ras de la ventana libre.
IRQ_VEC   = $077E           ; el monitor salta aquí (v3.6.0)
IRQ_CTRL  = $D81E
IRQ_LINEA = $D81F
IRQ_STAT  = $D820
IRQ_DE_LINEA = $02
N_SALA    = 22 * 64         ; celdas de la sala (filas 3-24)
X_SALIDA  = 296             ; (provisional) a partir de aquí, fin del nivel
N_LOSAS   = 20              ; las losas de la fila 11 (una por columna)
T_GRIETA  = 2               ; frames (desde que empieza) hasta la grieta,
T_ROTA    = 42              ; hasta que los trozos ceden
T_HUECO   = 54              ; y hasta que ya no hay losa
LL_GRUPO  = 16              ; celdas de cada brasero
SLOT_G    = 13              ; el General: los sprites 13-47
G_TROZO   = 8               ; patrones que sube por frame
G_LAY     = 122             ; bytes de la colocación de un búfer (2 + 4 x 30): los dos caben en un índice de 8 bits
G_PAT_A   = 18              ; sus dos búferes de 30 patrones (fuera de Yara, la lanza...)
G_PAT_B   = 63
HOME      = 270             ; la X de sus pies al descansar
E_RUEDA   = 4               ; (player.s) y muriendo
E_MUERE   = 5
E_GOLPE   = 2
AG_ABAJO  = 4
N_BARRA   = 8               ; la barra de vida del General en el HUD (columnas 22-29)
T_BARRA   = 254             ; (segmento lleno y vacío: tiles de W3L5.CHR; como hud.s)
T_BARRA_V = 255
PAL_BARRA = 6               ; la del fuego (como los corazones): roja

VARS_0 = $5F20
_v .set VARS_0                ; (y tras ella las variables del módulo: también fuera de él, a ras de la ventana libre)
f_i = _v             ; (IRQ) el próximo cambio del cielo
_v .set _v + 1
fl_t = _v             ; frames (las llamas)
_v .set _v + 1
fl_b = _v             ; el brasero que toca (0 o 16)
_v .set _v + 1
fl_o = _v             ; el cuadro (0, 32 o 64)
_v .set _v + 1
fl_y = _v
_v .set _v + 1
ls_t = _v       ; losas: 0 entera, 1.. rompiéndose, $FF rota
_v .set _v + N_LOSAS
ls_i = _v
_v .set _v + 1
g_base = _v             ; W3L5E.DAT en la PSRAM
_v .set _v + 3
g_x = _v             ; el General: X de sus pies y línea del suelo
_v .set _v + 2
g_y = _v
_v .set _v + 1
g_p = _v             ; la pose que se pide, la que se ve y la que se sube
_v .set _v + 1
g_c = _v
_v .set _v + 1
g_l = _v
_v .set _v + 1
g_b = _v             ; el búfer que se ve y el que se llena
_v .set _v + 1
g_ob = _v
_v .set _v + 1
g_k = _v             ; patrones subidos y total
_v .set _v + 1
g_np = _v
_v .set _v + 1
g_e = _v             ; la IA: estado, frames, ataques hechos, par de losas, corazones de Yara
_v .set _v + 1
g_t = _v
_v .set _v + 1
g_n = _v
_v .set _v + 1
g_par = _v
_v .set _v + 1
g_yv = _v
_v .set _v + 1
g_f = _v             ; la fase del combate (1, 2) y si la Lanza está en el suelo
_v .set _v + 1
g_ok = _v
_v .set _v + 1
g_h = _v
_v .set _v + 1
g_mi = _v             ; mira hacia la derecha (Yara está a su derecha): 0 o 1, y su FLIP_X
_v .set _v + 1
g_mf = _v
_v .set _v + 1
fl_on = _v             ; destello (frames), y las chispas: cuántos faltan y dónde
_v .set _v + 1
ch_t = _v
_v .set _v + 1
ch_x = _v
_v .set _v + 1
ch_y = _v
_v .set _v + 1
fx_s = _v             ; la máscara: variante pedida, celda por la que va
_v .set _v + 1
fx_i = _v
_v .set _v + 1
em_on = _v             ; las brasas: si ya cayeron, su sitio, y la semilla
_v .set _v + 1
em_r = _v
_v .set _v + 1
em_y = _v
_v .set _v + 5
em_x = _v             ; golpes que ha recibido el General (fase 3)
_v .set _v + 5
h_zl = _v             ; la zona de golpe
_v .set _v + 1
h_zr = _v
_v .set _v + 1
h_y0 = _v
_v .set _v + 1
h_y1 = _v
_v .set _v + 1
g_vida = _v             ; la vida del General (segmentos de la barra) y la que muestra
_v .set _v + 1
g_vm = _v
_v .set _v + 1
g_lz = _v             ; 1 = ya le dio un lanzazo (el segundo cuenta como golpe)
_v .set _v + 1
gt0 = _v             ; temporales
_v .set _v + 1
gt1 = _v
_v .set _v + 1
gt2 = _v
_v .set _v + 1
gt3 = _v
_v .set _v + 1
gt4 = _v
_v .set _v + 1
gt5 = _v
_v .set _v + 1
gt6 = _v
_v .set _v + 1
lay = $5E00                ; (fuera de la ventana: el mapa del nivel mide aquí 20 columnas, y NIVEL llega a $637F)
; la colocación de cada búfer: patrones, sprites, (dx, dy, flags, patrón)...
sal_ya = _v
_v .set _v + 1
VARS_N = _v - VARS_0
