"""El Cazador, jefe del mundo 1, en su campamento (1-5).

Uso: python tools/probar_jefe.py output

Con el juego normal y una partida guardada con el 1-4 superado (9 vidas):
- el mapa tiene el 5.º nodo, el campamento, elegido;
- guarda la distancia: apunta de lejos y embiste de cerca; mareado, tiene
  3 estrellitas girando sobre la cabeza;
- el campamento es de una pantalla (20 columnas) con el jefe, entero, y su
  barra de vida llena en el HUD; la barra baja con cada herida y queda vacía
  al vencerlo;
- mientras camina (y apuntando o embistiendo) para la estocada (no pierde
  vida) y saltan chispas de metal; sólo se le hiere mareado o silbando; al herirlo sale el destello de la herida (efectos de golpe);
- un bot que juega como una persona (al principio se queda quieta lejos y él
  dispara; después se le acerca para provocar la embestida, la salta y ataca
  cuando apunta, está mareado o silba) lo vence: por el camino apunta y dispara, embiste, se queda mareado y, a
  media vida, silba y salen dos perros;
- al vencerlo se acaba el nivel y, de vuelta en el mapa, el mundo 1 queda
  superado (progreso 5).
"""
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
T_PERRO, T_FLECHA, T_JEFE, T_CHISPA = 2, 4, 6, 7
A_APUNTA, J_EMBISTE, J_MAREADO, J_SILBA, J_DISPARO = 5, 7, 8, 9, 10


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fila(f):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in emu.vram()["tilemap"][f])


CAMPOS = ("a_tipo", "a_est", "a_xl", "a_xh", "a_vida", "a_y")


def actores():
    """Una sola lectura de la RAM para todas las tablas (los efectos duran
    0,15 s: con una lectura por tabla, el muestreo se los perdía)."""
    d0 = min(Y.DBG[n] for n in CAMPOS)
    m = emu.ram(d0, max(Y.DBG[n] for n in CAMPOS) + 8 - d0)
    t, e, xl, xh, v, yy = ([m[Y.DBG[n] - d0 + k] for k in range(8)] for n in CAMPOS)
    return [(t[k], e[k], xh[k] * 256 + xl[k], v[k], yy[k]) for k in range(8) if t[k]]


def barra():
    """Segmentos llenos de la barra del jefe (fila 2 del HUD, columnas 22-29;
    hud.s: T_BARRA = 254 lleno, 255 vacío)."""
    t = emu.vram()["tilemap"][2][22:30]
    return sum(1 for c in t if c == 254), sum(1 for c in t if c == 255)


def jefe():
    j = [a for a in actores() if a[0] == T_JEFE]
    return j[0] if j else None


sav = bytearray(32)
sav[0:6] = b"OB" + bytes([1, 4, 9, 0])
sav[31] = sum(sav[:31]) & 255
emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
Y.carga(DIR)
for t in ("down", "fire"):
    emu.joy([t], 100)
    time.sleep(0.6)
    Y.vista(10)                         # (los fundidos entre pantallas)
dice("el mapa con el campamento (1-5) elegido", "1-5  EL CAZADOR" in fila(27), fila(27).strip("."))
emu.joy(["fire"], 100)
fin = time.time() + 8
while time.time() < fin and "VIDAS" not in fila(1):
    time.sleep(0.1)
Y.vista(10)
time.sleep(0.5)
dice("el campamento: una pantalla de 20 columnas", Y.v("niv_ancho") == 20, Y.v("niv_ancho"))
j = jefe()
dice("con el Cazador entero (8)", j and j[3] == 8, j)
dice("y su barra de vida llena en el HUD (8 segmentos)", barra() == (8, 0), barra())

# --- andando hacia Yara, para la estocada (Yara sale a su encuentro: la
# primera caminata dura ~4 s y después apunta, que sí es vulnerable)
emu.joy(["right"], 0)
fin = time.time() + 3
while time.time() < fin:
    j, e = jefe(), Y.estado()
    if j and abs((j[2] + 12) - (e["x"] + 8)) < 24:
        break
    time.sleep(0.02)
emu.joy_release()
golpes, chispas = 0, set()
for _ in range(4):
    if jefe()[1] in (0, 1):
        emu.joy(["fire"], 40)
        golpes += 1
    fin = time.time() + 0.35                    # (retrocede: el golpe llega algo después)
    while time.time() < fin:
        chispas |= {a[1] for a in actores() if a[0] == T_CHISPA}
j = jefe()
dice("andando para la estocada (no pierde vida)", golpes and j and j[3] == 8, (golpes, j))
dice("y saltan chispas de metal (efecto de bloqueo)", 1 in chispas and 0 not in chispas, chispas)

# --- el combate, con un bot que esquiva y ataca a tiempo
estados, perros, virote, chispas = set(), 0, False, set()
barra_ok, barra_mal, j_ant, alto, vuelta = 0, [], 8, None, 0
est_ant, ataques = 0, []                        # (estado, distancia) al empezar cada ataque
estrellas = None                                # sprites de estrella la 1.ª vez que se marea
heridas_en = []                                 # estado en que estaba al recibir cada herida
emu.joy(["left"], 0)                            # a la izquierda de la arena: de
fin = time.time() + 4                           # lejos, él dispara
while time.time() < fin and Y.estado()["x"] > 56:
    time.sleep(0.03)
emu.joy_release()
t0 = time.time()
fin, vencido, barra_fin = t0 + 150, False, None
while time.time() < fin:
    vuelta += 1
    if vuelta % 10 == 0 and Y.v("n_fin"):
        vencido, barra_fin = True, barra()      # (en cuanto se acaba: luego, el mapa)
        break
    a = actores()
    b = [x for x in a if x[0] == T_JEFE]
    perros = max(perros, sum(1 for x in a if x[0] == T_PERRO))
    virote |= any(x[0] == T_FLECHA for x in a)
    chispas |= {x[1] for x in a if x[0] == T_CHISPA}
    if not b:
        time.sleep(0.05)
        continue
    _, est, bx, vida, by = b[0]
    for f in a:                                 # el virote recién disparado:
        if f[0] == T_FLECHA and est == J_DISPARO and alto is None:
            alto = f[4] - by                    # su altura respecto al jefe
    estados.add(est)
    if est == J_MAREADO and estrellas is None:
        time.sleep(0.1)
        estrellas = sum(1 for sp in emu.vram()["sprites"] if sp["tile"] in (126, 127) and sp["y"] < 240)
    if 0 < vida < 8 and vuelta % 15 == 0:       # (leer la pantalla es lento: la
                                                # barra, una de cada 15 vueltas)
        ll, va = barra()
        if (ll, va) == (vida, 8 - vida):
            barra_ok += 1
        elif j_ant == vida:                     # (no justo tras un golpe)
            barra_mal.append((vida, ll, va))
    j_ant = vida
    e = Y.estado()
    if est == 3 and est_ant != 3:               # (A_HERIDO: le acaban de dar)
        heridas_en.append(est_ant)
    if est in (A_APUNTA, J_EMBISTE) and est_ant in (0, 1):
        ataques.append((est, abs(e["x"] - bx)))  # (dist como en mide: |y_wx - a_xl|)
    est_ant = est
    yc = e["x"] + 8
    d = (bx + 12) - yc
    if est == J_EMBISTE and abs(d) < 70:        # salta la embestida (los virotes,
                                                # no: en el aire no corre hacia él)
        emu.joy(["fire2"], 250)
    elif time.time() - t0 < 15:                 # al principio, quieta lejos: él se
        pass                                    # acerca hasta 120 px y dispara...
    elif est in (A_APUNTA, J_MAREADO, J_SILBA):
        if abs(d) > 22:                         # (de lejos, pulsos largos: si no,
            emu.joy(["right" if d > 0 else "left"], 150 if abs(d) > 60 else 70)   # no cruza a tiempo)
        else:
            if (d > 0) == bool(e["izq"]):
                emu.joy(["right" if d > 0 else "left"], 20)
            emu.joy(["fire"], 40)
    elif est in (0, 1) and abs(d) > 50:         # ...después, se le acerca: de cerca
        emu.joy(["right" if d > 0 else "left"], 100)  # embiste (y se le salta)
    time.sleep(0.03)
emu.joy_release()
dice("apunta, dispara (la ballesta vacía), embiste, se marea y silba",
     {A_APUNTA, J_DISPARO, J_EMBISTE, J_MAREADO, J_SILBA} <= estados, sorted(estados))
dice("el virote sale a la altura de la ballesta (Y del jefe - 11)", alto == -11, alto)
dice("mareado, 3 estrellitas sobre la cabeza", estrellas == 3, estrellas)
dice("apunta de lejos (90 px o más) y embiste de cerca",
     ataques and all((d >= 86) if a == A_APUNTA else (d < 94) for a, d in ataques), ataques[:12])
dice("dispara virotes", virote)
dice("al herirlo, el destello de la herida", 0 in chispas, chispas)
dice("sólo se le hiere mareado o silbando", heridas_en and set(heridas_en) <= {J_MAREADO, J_SILBA},
     heridas_en)
dice("a media vida salen dos perros", perros == 2, perros)
dice("el bot lo vence: se acaba el nivel", vencido, "vidas %d, %d s" % (Y.v("y_vidas"), time.time() - t0))
dice("la barra baja con cada herida", barra_ok > 0 and len(barra_mal) <= 2, (barra_ok, barra_mal[:5]))
dice("vencido: la barra vacía", barra_fin == (0, 8), barra_fin)
fin = time.time() + 12
while time.time() < fin and "MUNDO 1" not in fila(1):
    time.sleep(0.2)
dice("vuelve al mapa con el mundo 1 superado (progreso 5)", "MUNDO 1" in fila(1) and Y.v("progreso") == 5,
     (fila(1).strip("."), Y.v("progreso")))
sys.exit(not bien)
