"""Las losas que se derrumban del 3-1 (make W3=1).

Uso: python tools/probar_derrumbe.py output/w3

Yara salta hasta la primera losa (columna 36) y se queda: la losa tiembla, cae
a la lava (en sprites, con su salpicadura) y vuelve a los pocos segundos.
"""
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def mt(c, f=9):
    """El metatile del mapa (NIVEL, 13 bytes por columna)."""
    return emu.ram(0x5AB0 + c * 13 + f, 1)[0]


def vidas():
    return emu.ram(Y.DBG["y_vidas"], 1)[0]


def trozos():
    """(tile, x, y) de los sprites de la losa que cae o salpica."""
    return [(s["tile"], s["x"], s["y"]) for s in emu.vram()["sprites"]
            if 40 <= s["n"] < 48 and s["y"] < 240 and (245 <= s["tile"] < 253)]


def salta(desde, hold):
    emu.joy(["right"], 0)
    Y.hasta(lambda e: e["x"] >= desde, 15)
    emu.joy(["right", "fire2"], hold)
    time.sleep(hold / 1000)
    emu.joy(["right"], 0)
    time.sleep(0.15)
    Y.hasta(lambda e: e["suelo"], 3)
    emu.joy_release()


Y.carga(DIR)
time.sleep(5)
Y.hasta(lambda e: e["suelo"], 8)
losa = [mt(36), mt(37)]
dice("las losas, en el mapa", losa[1] == losa[0] + 1 and mt(40) == losa[0] == mt(44), losa)

salta(368, 400)             # el hueco de las columnas 24-26
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 538, 15)
emu.joy(["right", "fire2"], 150)      # y sobre la primera losa: se queda en ella
time.sleep(0.15)
emu.joy(["right"], 0)
vistos, piezas, abajo, pisada = set(), [], [], []
fin = time.time() + 3.5
suelta = False
while time.time() < fin:
    e = Y.estado()
    m = mt(36)
    vistos.add(m)
    if e["suelo"] and e["y"] + 32 == 144 and 573 <= e["x"] + 8 <= 611:
        pisada.append(e["x"])
    if e["x"] >= 572 and not suelta:        # (en el aire, soltar la para en seco)
        emu.joy_release()
        suelta = True
    if m == 0 and len(piezas) < 12:     # (leer la VRAM es lento: sólo mientras cae)
        t = trozos()
        if t:
            piezas.append(len(t))
            abajo.append(max(y for _, _, y in t))
            if len(piezas) == 1:
                emu.pantalla("output/w3/derrumbe.png")
dice("llega a la losa", pisada, pisada[:1])
dice("tiembla (la entera y la movida, alternando)", {losa[0], losa[0] + 2} <= vistos, sorted(vistos))
dice("y se quita del mapa", 0 in vistos, sorted(vistos))
dice("cae en 8 sprites", piezas and max(piezas) == 8,
     (len(piezas), abajo[:1], abajo[-1:]))
dice("Yara cae a la lava", vidas() == 2, vidas())
time.sleep(3)
dice("la losa vuelve", [mt(36), mt(37)] == losa, [mt(36), mt(37)])
dice("sin sprites de la losa", not trozos(), trozos())
dice("sin frames tarde", emu.ram(Y.DBG["tarde"], 1)[0] == 0, emu.ram(Y.DBG["tarde"], 1)[0])
sys.exit(0 if bien else 1)
