"""Corte vertical: jade, fruta y altares.

Uso: python tools/probar_objetos.py output
(jade y altar en output/sinenemigos; la fruta, en el juego normal, porque
hace falta que un soldado la hiera primero)
"""
import re
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
NIVEL = memoria.NIVEL
bien = True
MT = {}
for l in open("build/nivel.inc"):
    m = re.match(r"MT_(\w+) = (\d+)", l)
    if m:
        MT[m[1]] = int(m[2])
T = {}
for l in open("build/gfx.inc"):
    m = re.match(r"(T_\w+) = (\d+)", l)
    if m:
        T[m[1]] = int(m[2])


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def mt(c, r):
    return emu.ram(NIVEL + c * 13 + r, 1)[0]


def celda(c, r, h=0, v=0):
    """Tile en la VRAM de la esquina (h, v) del metatile (c, r)."""
    return emu.vram()["tilemap"][3 + 2 * r + v][(2 * c + h) & 63]


def espera(cond, seg, paso=0.05):
    fin = time.time() + seg
    while time.time() < fin:
        r = cond()
        if r:
            return r
        time.sleep(paso)
    return None


def foto(n):
    for _ in range(3):
        try:
            open("%s/capturas/%s.png" % (DIR, n), "wb").write(emu.http("/screen.png?scale=2", timeout=20))
            return
        except OSError:
            time.sleep(0.3)


# ------------------------------------------------ jade y altar (sin enemigos)
Y.carga(DIR + "/sinenemigos")
dice("empieza sin jade", Y.v("o_jade") == 0 and emu.vram()["texto"][1][8:10] == "00",
     emu.vram()["texto"][1][6:12])
dice("los 3 primeros jades están en el nivel", [mt(c, 10) for c in (10, 11, 12)] == [MT["JADE"]] * 3)
dice("y en la VRAM", celda(10, 10) == T["T_JADE_G"], celda(10, 10))
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 13 * 16, 6)
emu.joy_release()
time.sleep(0.3)
dice("recoge 3 jades", Y.v("o_jade") == 0x03, hex(Y.v("o_jade")))
dice("el HUD cuenta 03", emu.vram()["texto"][1][8:10] == "03", emu.vram()["texto"][1][6:12])
dice("desaparecen del nivel", [mt(c, 10) for c in (10, 11, 12)] == [MT["VACIO"]] * 3)
dice("y de la pantalla", [celda(c, 10, h, v) for c in (10, 11, 12) for h in (0, 1) for v in (0, 1)] == [0] * 12)

emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 28 * 16 - 4, 8)
emu.joy_release()
time.sleep(0.3)
dice("toca el altar: punto de reaparición", (Y.v("y_resp_c"), Y.v("y_resp_r")) == (28, 10),
     (Y.v("y_resp_c"), Y.v("y_resp_r")))
dice("el altar se enciende", mt(28, 10) == MT["ALTAR_ON"] and celda(28, 10) == T["T_ALTAR_ON"],
     (mt(28, 10), celda(28, 10)))
foto("objetos_altar")
emu.joy(["right"], 0)
e = espera(lambda: Y.estado()["y"] > 170, 6)
dice("cae en el pozo", e is not None, Y.estado())
e = espera(lambda: abs(Y.estado()["x"] - 28 * 16) <= 4 and Y.estado()["y"] == 144, 5)
emu.joy_release()
dice("reaparece en el altar", e is not None, Y.estado())
dice("lo recogido sigue recogido", [mt(c, 10) for c in (10, 11, 12)] == [MT["VACIO"]] * 3
     and Y.v("o_jade") == 0x03, hex(Y.v("o_jade")))

# saltar el pozo recogiendo los jades del aire
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 34 * 16 - 24, 4, 0.01)
emu.joy(["right", "fire2"], 0)
espera(lambda: Y.estado()["x"] > 38 * 16 and Y.estado()["suelo"], 4)
emu.joy_release()
time.sleep(0.2)
dice("saltando el pozo recoge jade del aire", Y.v("o_jade") > 0x03, hex(Y.v("o_jade")))

# ------------------------------------------------ fruta (con enemigos)
Y.carga(DIR + "/prueba")
e = espera(lambda: Y.v("y_vida") < 4, 15, 0.1)
dice("un soldado la hiere", e is not None, Y.v("y_vida"))
v0 = Y.v("y_vida")
emu.joy(["left"], 0)
e = espera(lambda: Y.v("y_vida") > v0, 6, 0.05)
emu.joy_release()
dice("la fruta cura un corazón", e is not None and Y.v("y_vida") == v0 + 1, (v0, Y.v("y_vida")))
dice("y queda la mata, sin sus bayas", mt(4, 10) == MT["MATA"], mt(4, 10))
sys.exit(not bien)
