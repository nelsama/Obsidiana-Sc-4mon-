"""Las cuentas, los enemigos y la salida del 3-1 (make W3=1).

Uso: python tools/probar_cuentas.py output/w3

Carga copias del nivel: las tres cuentas puestas junto a la salida de Yara (una
vida), cada cuenta en su sitio, y los enemigos tramo a tramo.
"""
import os
import shutil
import sys
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
TMP = "build/cuentas"
MT_SELLO = 37
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def carga(col, fila=10, pon=()):
    """El 3-1 empezando en (col, fila); pon: (col, fila, metatile)."""
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L1.LVL"
    d = bytearray(open(lvl, "rb").read())
    ancho = d[2]
    d[4:6] = col, fila
    n = next(n for n in range(32, 0, -1) if d[-3 * n - 1] == n)
    mapa = len(d) - 3 * n - 1 - 13 * ancho
    for c, f, mt in pon:
        d[mapa + 13 * c + f] = mt
    open(lvl, "wb").write(d)
    for a in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + a, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
    Y.carga(TMP)


def byte(n):
    return emu.ram(Y.DBG[n], 1)[0]


def activos():
    """Tipos de los actores vivos."""
    return [t for t in emu.ram(Y.DBG["a_tipo"], 8) if t]


def anda(hasta_x, seg=6, lado="right"):
    emu.joy([lado], 0)
    Y.hasta(lambda e: e["x"] >= hasta_x if lado == "right" else e["x"] <= hasta_x, seg)
    emu.joy_release()


# las tres cuentas seguidas: una vida
carga(1, 10, [(c, 10, MT_SELLO + k) for k, c in enumerate((3, 5, 7))])
v0 = byte("y_vidas")
anda(9 * 16)
dice("se cogen las tres", byte("o_sellos") == 7, byte("o_sellos"))
dice("y dan una vida", byte("y_vidas") == v0 + 1, (v0, byte("y_vidas")))
time.sleep(1)
dice("una sola vez", byte("y_vidas") == v0 + 1, byte("y_vidas"))

# cada una en su sitio
for col, fila, bit, nombre in ((24, 10, 1, "la del saliente tras la 1.ª rampa"), (74, 10, 2, "la del saliente tras el carro"),
                               (158, 10, 4, "la de la losa baja")):
    carga(col, fila)
    time.sleep(0.3)
    dice(nombre + " se coge", byte("o_sellos") & bit, byte("o_sellos"))

# desde el saliente se vuelve arriba
carga(24, 10)
emu.joy(["right", "fire2"], 450)
time.sleep(0.45)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 27 * 16 and e["suelo"], 4)
emu.joy_release()
time.sleep(0.8)
e = Y.estado()
dice("del saliente se sale", e["x"] >= 26 * 16 and e["suelo"] and e["y"] + 32 <= 160, (e["x"], e["y"] + 32))

# los enemigos, tramo a tramo
NOMBRE = {1: "soldado", 2: "perro", 3: "arquero"}
for col, fila, quiero in ((12, 10, {1}), (48, 10, {2, 3}), (80, 8, {1}), (100, 10, {1, 2}), (141, 10, {3}), (163, 9, {1})):
    carga(col, fila)
    time.sleep(1)
    t = set(activos())
    spr = [s for s in emu.vram()["sprites"] if 11 <= s["n"] < 40 and s["y"] < 240]
    dice("enemigos desde la columna %d" % col, quiero <= t and spr, (sorted(str(NOMBRE.get(x, x)) for x in t), len(spr)))
    emu.pantalla("output/w3/ene_%03d.png" % col)

# la salida: el pórtico acaba el nivel
carga(168, 9)
anda(172 * 16 + 4, 8)
fin = time.time() + 20
visto = False
while time.time() < fin and not visto:
    visto = byte("n_fin") != 0
    time.sleep(0.05)
dice("el pórtico acaba el nivel", visto, byte("n_fin"))
dice("sin frames tarde", byte("tarde") == 0, byte("tarde"))
sys.exit(0 if bien else 1)
