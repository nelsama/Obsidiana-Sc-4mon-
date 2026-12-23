; Registros de la placa y constantes comunes a todos los módulos.
.ifndef HARDWARE_S
HARDWARE_S = 1

; Versiones de prueba: medidor de tiempos en el HUD (VBL y CPU, en hex).
.if .defined(PRUEBA) .or .defined(FANTASMA) .or .defined(SIN_ENEMIGOS)
DEPURA = 1
.endif
; Nivel fijo, sin título ni mapa: las variantes de prueba (PRUEBA.LVL, salvo
; con REAL=1), PUERTAS=1 (PUERTAS.LVL) y RAMPAS=1 (RAMPAS.LVL).
.if .defined(PUERTAS) .or .defined(RAMPAS) .or ((.defined(PRUEBA) .or .defined(FANTASMA) .or .defined(SIN_ENEMIGOS)) .and .not .defined(REAL))
NIVEL_FIJO = 1
.endif

; --- Vídeo (manual v3.1, §2.1) ---
VID_ADDR_LO = $D800
VID_ADDR_HI = $D801
VID_DATA    = $D802
VID_FADE    = $D825         ; fundido: bits 3:0 nivel (0 normal, 15 del todo), bit 4 a blanco
OAM_COMMIT  = $D81D         ; copia la OAM sombra a la OAM en el próximo VBLANK
OAM_SHADOW  = $D900         ; OAM sombra: 32 sprites x 5 bytes (X, Y, TILE, FLAGS, COLL)
; La lógica escribe aquí directo (sprite n = +5n; el índice sale de x5, en video.s).
; El bit 8 de X va en FLAGS (SPR_X8); la COLL se queda en 0.
OAM_X       = OAM_SHADOW
OAM_Y       = OAM_SHADOW + 1
OAM_T       = OAM_SHADOW + 2
OAM_F       = OAM_SHADOW + 3
VID_STATUS  = $D803         ; 7 VBLANK, 6 OVERFLOW, 5 SOLID_HIT, 4 VIDEO_READY
VID_SX_LO   = $D804
VID_SX_HI   = $D805
VID_SY_LO   = $D806
VID_SY_HI   = $D807
VID_LINE0   = $D809
VID_B2X_LO  = $D80A
VID_B2X_HI  = $D80B
VID_B2Y_LO  = $D80C
VID_B2Y_HI  = $D80D
VID_LINE1   = $D80E
VID_PAL_PTR = $D813
VID_PAL_LO  = $D814
VID_PAL_HI  = $D815
VID_SETUP   = $D816
VID_SETUP_ST = $D817
VID_FONT    = $D818
LS_CTRL     = $D819          ; tabla de scroll por línea (bit 0: la X)
LS_LINE     = $D81A          ; línea de la próxima escritura
LS_LO       = $D81B
LS_HI       = $D81C          ; bits 10:8; escribe y avanza
LS_COUNT    = $D828          ; líneas que escribe cada LS_HI (1 tras el reset; 0 = 256); dejarlo en 1
ST_READY    = $10
ST_OVERFLOW = $40
AREA_ATTR   = $40
AREA_PAT0   = $80           ; patrones de fondo, plano 0 (+$20 = plano 1)
AREA_OAM    = $C0
AREA_SPAT0  = $C8           ; patrones de sprite, plano 0 (+$20 = plano 1)

; --- Entrada ---
JOY_PORT    = $C000         ; bits 0-2: TM1638; 3-7: joystick, activo en bajo
JOY_CFG     = $C002
BOTONES     = $C005         ; bit 0 = A, bit 1 = B, activos en bajo
SYSFLAGS    = $C004         ; bit 0: no ejecutar BOOT.INI al reiniciar
RESET_VEC   = $FFFC

; --- Timer (se lee por latch: escribir en TIM_LATCH) ---
TIM_USEC0   = $C038
TIM_USEC1   = $C039
TIM_LATCH   = $C03C         ; bit 1: captura los microsegundos

SID         = $D400

; --- Efectos (sound.s, tabla sfx) y pistas ---
FX_SALTO      = 0
FX_ESTOCADA   = 1
FX_LANZAR     = 2
FX_CLAVA      = 3
FX_RUEDA      = 4
FX_HERIDA     = 5
FX_MUERE      = 6
FX_JADE       = 7
FX_FRUTA      = 8
FX_ALTAR      = 9
FX_VIDA       = 10
FX_EN_HERIDO  = 11
FX_EN_MUERE   = 12
FX_FLECHA     = 13
FX_ESPADA     = 14
FX_PERRO      = 15
FX_FIN        = 16
FX_SELLO      = 17
FX_PUERTA     = 18
FX_SILBIDO    = 20              ; el Cazador llama a los perros: un silbido agudo que sube
FX_GOLPE      = 21              ; un golpe seco y pesado: el jefe recibe un impacto
FX_IMPACTO    = 19              ; la Serpiente de piedra al caer: un golpe grave y largo
FX_GRITO      = 22              ; el guacamayo de la escena final
N_FX          = 23
; Canciones (MUSICA.SND, tools/musica.py), en este orden:
PISTA_HISTORIA = 0          ; título, historia y mapa
PISTA_ALDEA   = 1           ; 1-1, la aldea en llamas
PISTA_VIAJE   = 2           ; 1-2 a 1-4, camino del campamento
PISTA_CAZADOR = 3           ; 1-5, el jefe
PISTA_VICTORIA = 4          ; fanfarria de fin de nivel (no se repite)
PISTA_SERPIENTE = 5         ; 2-5, el jefe del mundo 2
PISTA_TEMPLO_A = 6          ; 2-1 y 2-2, marcha del templo hundido
PISTA_TEMPLO_B = 7          ; 2-3 y 2-4, la persecución
PISTA_SUSPENSO = 8          ; 2-5, mientras la Serpiente sale de la poza
; Las del mundo 3 están en MUSICA3.SND (no caben juntas con las otras en MUS): snd_pista cambia de
; archivo por sí sola; allí cuentan desde 0 (número de pista - PISTA_VOLCAN_A).
PISTA_VOLCAN_A = 9          ; 3-1 y 3-2, el tiburón y el tema grave
PISTA_VOLCAN_B = 10         ; 3-3 y 3-4, el bajo cromático
PISTA_VOLCAN_JEFE = 11      ; 3-5, el General
PISTA_VOLCAN_FIN = 12       ; la animación final: el amanecer

; --- Bits de joy / joy_new (input.s) ---
J_LEFT  = $01
J_RIGHT = $02
J_UP    = $04
J_DOWN  = $08
J_FIRE  = $10
J_PAUSE = $20               ; pulsador B
J_BOT_A = $40               ; pulsador A
J_FIRE2 = $80               ; botón 2 del joystick (bit 2 de $C000, pin 35)

; --- Sprites ---
NSPR     = 48              ; (la placa tiene 48; el mundo 3 usa hasta el 47)
SPR_OFF  = 248              ; Y >= 248 apaga el sprite
FLIP_X   = $40
FLIP_Y   = $80
SPR_PRIO = $20
SCALE2X  = $10
SPR_X8   = $04              ; bit 8 de X

; --- Pantalla (PLAN.md §3) ---
F_HUD1   = 1                ; filas del HUD, banda superior fija
F_HUD2   = 2
F_JUEGO  = 3                ; primera fila del juego
F_JUEGO_FIN = 28            ; última fila del juego
LINEA_HUD = 24              ; primera línea de la banda media

; --- Paletas de fondo ---
PAL_SUELO = 0
PAL_VERDE = 1
PAL_TEXTO = 2               ; también ruinas y corazones
PAL_LEJOS = 3               ; selva lejana (el color 3 es el fondo)
PAL_ROJA  = 6               ; el mundo 3: la paleta roja de los corazones (fuego; en el 3-3 y el 3-2, una copia)
PAL_COR   = 7               ; (sólo en la tabla del HUD: «paleta de los corazones»)
PAL_HUD   = 6               ; copia de la 2 (f6 de paletas.txt) para el HUD del mundo 1: las llamas
                            ; hacen parpadear la 2 y los corazones no deben

; --- RAM del nivel (PLAN.md §3) ---
; Desde el 2026-11-30 el código llega hasta $3DFF (1,5 KB más): la lista de
; enemigos tenía 2 KB reservados y usa menos de 100 bytes, así que todo lo de
; debajo sube $600. Desde el 2026-12-01 llega hasta $3FFF (512 bytes más,
; para agacharse): los niveles miden como mucho 216 columnas (los del mundo 1,
; 180) y el mapa cabe en $5000-$5AFF. Las herramientas (tools/memoria.py)
; leen estas direcciones de aquí.
; Desde el 2026-12-05 el código llega hasta $40FF (256 bytes más: sin la caché de
; sprites en RAM el OAM se escribe directo, y los saltos de código crecieron).
; Y desde el mismo día hasta $423F (320 bytes más, para la muerte de Yara): el mapa
; pasa a 192 columnas como mucho (los niveles del mundo 1 miden 180) y NIVEL, y con
; él CARGA, suben $140. Y $80 más (hasta $42BF, para los fundidos): el mapa, a 182
; columnas como mucho.
; 2026-12-07 (mundo 2): todo lo de CARGA a ANI sube $200 y el código llega hasta
; $44BF; lo paga el hueco que YARA.ANI (4.668 B) dejaba antes de MUS (quedan 36 B).
; 2026-12-07 (fase PSRAM P3): los patrones de Yara y de su muerte viven en la
; PSRAM; en la RAM sólo quedan sus tablas (YANI, MANI). Todo lo de CARGA a
; ACT_LISTA sube $A00 y el código llega hasta $4EBF.
; 2026-12-07 (fase PSRAM P4): ya no hay búfer CARGA (gráficos, pantallas, nivel
; y tiles animados se leen de la PSRAM): el código llega hasta $59BF (desde 2026-12-12).
NIVEL    = $5AB0            ; columnas de metatiles, 13 bytes cada una (182: hasta $63ED; 2026-12-18: +$70 de código)
MTT_TL   = $6400            ; tablas de metatiles, 256 entradas cada una
MTT_TR   = $6500
MTT_BL   = $6600
MTT_BR   = $6700
MTT_PAL  = $6800            ; 2 bits por tile: AI 1:0, AD 3:2, BI 5:4, BD 7:6
MTT_PROP = $6900            ; 1 sólido, 2 sólo por arriba, 4 mortal, 8 se trepa
ACT_LISTA = $6A00           ; enemigos del nivel: n y n x (tipo, columna, fila); como mucho
                            ; 32 (97 B): hasta $6D7F
; (2026-11-30: con los 4 frames de trepar, YARA.ANI no cabía; ANI baja a
; $6200 y la música sube hasta las variables. 2026-12-01: con agacharse,
; ANI baja a $6180 y la música, 32 bytes más arriba. 2026-12-05: el índice de
; patrón pasa a 9 bits (hasta 512 patrones) y la tabla de frames gana 1 B por
; frame: la música y las variables suben $100 (las variables sobraban: 421 B)
YANI     = $6A68            ; las tablas de YARA.ANI (frames 11 B, pelo y 9.º bit:
YANI_MAX = $03E0            ; 13 B por frame); sus patrones, en la PSRAM
MANI     = $6E48            ; las tablas de MUERTE.ANI (M_TAB, registros,
MANI_MAX = $0308            ; secuencias); sus patrones, en la PSRAM
; (2026-12-09: la música del jefe 2 pide sitio: las tablas de YARA.ANI usan 988 B
; de 1280 y las de MUERTE.ANI 764 de 864; YANI_MAX y MANI_MAX bajan a lo justo y MUS sube: MUS_MAX +$180)
; (2026-12-10: la muerte retocada a mano pide una baldosa más: MANI_MAX +8 (de 768 a 776) y MUS sube 8;
; MUS_MAX baja de 2016 a 2008 B, la música ocupa 1986)
MUS      = $7150            ; MUSICA.SND, las canciones
; (2026-12-12: la música del templo (2 canciones más) pide $300: el código reservaba hasta $5DBF y
; acaba en $56AF; todo de NIVEL a MANI baja $300 y MUS_MAX sube a 2776 B)
; (y $100 más para la pista de suspenso del 2-5: el código llega hasta $59BF)
; (2026-12-17: las páginas del final piden $80 más: el código llega hasta $5A3F; de NIVEL a MUS sube $80 (las tablas MTT_*,
; alineadas a página, $100; ACT_LISTA y lo que sigue, lo justo) y MUS_MAX baja a 2800 B: la música ocupa 2779)
MUS_MAX  = $0AF0
ANI_FIN  = $7C40            ; (ahí empiezan las variables)
P_SOLIDO = $01
P_ARRIBA = $02
P_MORTAL = $04
P_TREPA  = $08
P_JADE   = $10
P_FRUTA  = $20
P_ALTAR  = $40
P_SALIDA = $80              ; hueco del pórtico: termina el nivel

; --- PSRAM (4 MB, manual de vídeo §2.8; monitor v3.7) ---
; Enemigos del mundo 2 (mundo2.s, en la ventana).
T_W2       = 8              ; desde aquí, los atiende el módulo
T_ARQUERO2 = 8
T_FLECHA2  = 9
T_FLECHA2D = 10
T_PORTADOR = 11             ; portador de antorcha
T_TEA      = 12             ; su antorcha en el aire
T_FUEGO    = 13             ; y ardiendo en el suelo
T_CARCELERO = 14            ; carcelero del látigo
T_MURCIELAGO = 15           ; bestias de las ruinas
T_PIRANA   = 16
T_CULEBRA  = 17
T_ESTAL    = 18             ; la estalactita cayendo
T_ESTAL2   = 19             ; y sus trozos (sólo se ven)
T_SERP     = 20             ; la Serpiente de piedra (actor del mundo 2; no es un tipo de la lista)
VIDA_SERP  = 6
; sus estados (a_est)
S_ACECHA   = 0
S_ATRAS    = 1
S_EMBISTE  = 2
; (el 3 es A_HERIDO en actors.s: choques lo trata aparte)
S_CLAVADA  = 4              ; aturdida: es lo único que se hiere
S_RETIRA   = 5
S_MUERE    = 6
S_DORMIDA  = 9              ; (2-5) aún no sale: la presentación (Yara entra, sube la pared...)
S_ATURDE   = 8              ; tres golpes seguidos: la cabeza cae al suelo (luego, CLAVADA)
S_SURGE    = 7              ; la aparición: sube de la poza, erguida (sólo con la vida entera)
W3_ENTRA  = $E000           ; la tabla de saltos de los módulos del mundo 3
W3_FRAME  = $E003           ; (mundo3.s, el 3-1; forja.s, el 3-2)
W3_JUEGO  = $E006
W3_HUD    = $E009
W3_ARQ    = $E00C
W3_FLECHA = $E00F
W3_ESCUDO = $E012           ; C = 1: el escudo del soldado detiene este golpe (murallas.s)
MT_PRIO0  = 240            ; metatiles 240-251: sus celdas llevan PRIO (tapan a los sprites):
MT_PRIO_N = 12             ; columnas y humo por delante de Yara (el 3-3)
W1_JEFE   = $E000           ; el módulo del Cazador (1-5, jefe1.s): su IA y su frame
W1_FRAME  = $E003
W1_FIN    = $E006           ; su caída (X = el actor vencido)
W1_FFRAME = $E009           ; y, mientras dura, cada frame
W1_FDIBUJA = $E00C
T_TRAMPA_MARTILLO = 29      ; las forjas (3-2, mundo3.s): martillo, crisol
T_TRAMPA_CHORRO = 30        ; y gancho
T_TRAMPA_GANCHO = 31
T_TRAMPA_LLAVE = 32         ; la llave de la celda (en la viga) y su reja
T_TRAMPA_REJA = 33
T_TRAMPA_FUEGO = 34             ; el puente que arde (3-3, murallas.s)
T_TRAMPA_DERRUMBE = 26      ; la losa que se derrumba (mundo 3, mundo3.s)
T_TRAMPA_CARRO_D = 28
T_TRAMPA_CARRO_I = 27       ; el carro de mineral (mundo 3): rueda a la izquierda o a la derecha
T_TRAMPA_SERP = 25          ; en la lista del nivel: nace la Serpiente (letra Q)
T_TRAMPA_ESTAL = 24
T_TRAMPA_HUNDE = 23
T_TRAMPA_PLACA = 21
T_TRAMPA_BOCA = 22
T_TRAMPA   = 20             ; desde aquí no son enemigos: son trampas (w2_trampas)
BANCO_OVL  = 8              ; banco de la ventana para el módulo ($008000)
BANCO_TRA  = 9              ; y para el de las trampas ($009000)
BANCO_FIN  = 10             ; y el del final de la Serpiente ($00A000)
SF_PIENSA  = $E000
SF_DIBUJA  = $E003
BK_WIN_LO = $C060           ; banco de la ventana $E000-$EFFF
BK_WIN_HI = $C061
PS_PTR0  = $C063            ; puntero del puerto (22 bits)
PS_PTR1  = $C064
PS_PTR2  = $C065
PS_DATA  = $C066            ; byte del puntero, y el puntero + 1
ALM_HI   = $01              ; el almacén (OBSIDIAN.DAT) en la PSRAM: $010000

; --- Colas de vídeo ---
VQ_MAX  = 64                ; celdas por frame
PQ_MAX  = 4                 ; colores por frame
.endif
