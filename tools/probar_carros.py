"""Los carros de mineral del 3-1 (make W3=1).

Uso: python tools/probar_carros.py output/w3

Carga copias del nivel con la salida junto a cada tiro (la posición de inicio
está en la cabecera del .LVL) y mira los sprites: que cada tiro (16-23) suelte
un carro (24-35) tras otro, que caigan, rueden y se hundan en la lava, que
tocarlos cueste un corazón, que se puedan saltar y que el pozo se pase.
"""
import os
import shutil
import sys
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
TMP = "build/carros"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def carga(col, fila=10):
    """El 3-1, empezando en (col, fila)."""
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L1.LVL"
    d = bytearray(open(lvl, "rb").read())
    d[4:6] = col, fila
    # sin enemigos: la lista, al final del archivo, sólo con las trampas
    n = next(n for n in range(32, 0, -1) if d[-3 * n - 1] == n)
    lista = [d[len(d) - 3 * n + 3 * i:][:3] for i in range(n)]
    lista = [e for e in lista if e[0] >= 20]
    d = d[:-3 * n - 1] + bytes([len(lista)]) + b"".join(lista)
    open(lvl, "wb").write(d)
    for n in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + n, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
    Y.carga(TMP)


def vida():
    return emu.ram(Y.DBG["y_vida"], 1)[0]


def salud():
    """(vidas, corazones): para comparar tras varios golpes."""
    return emu.ram(Y.DBG["y_vidas"], 1)[0], vida()


def carros():
    """{carro: (x en el mundo, y, tile)}: 30 el de la columna 130 y 24 los
    otros (los sprites se reparten sobre la marcha: se distinguen por sitio)."""
    r = {}
    for s in emu.vram()["sprites"]:
        if 11 <= s["n"] < 40 and s["tile"] == 53 and s["y"] < 240:
            x = s["x"] + (256 if s["flags"] & 4 else 0)
            x += Y.estado()["cam"]
            r[30 if 2000 <= x < 2212 else 24] = (x, s["y"], s["tile"])
    return r


def tiros():
    return [s for s in emu.vram()["sprites"] if 11 <= s["n"] < 40 and 126 <= s["tile"] < 128 and s["y"] < 240]


def mira(seg, salta=False, foto=None):
    """Sigue los carros seg segundos (saltando los que se acerquen)."""
    visto, fin, libre = {24: [], 30: []}, time.time() + seg, 0
    while time.time() < fin:
        c = carros()
        x = Y.estado()["x"]
        for n in visto:
            v = c.get(n)
            visto[n].append(v)
            if salta and v and 0 < v[0] + 12 - (x + 8) < 55 and time.time() > libre:
                emu.joy(["fire2"], 350)
                libre = time.time() + 0.8
        if foto and len(visto[30]) == 8:
            emu.pantalla(foto)
    return visto


def salidas(l):
    """Cuántas veces aparece un carro nuevo arriba, en el tiro."""
    return sum(1 for a, b in zip([None] + l, l) if b and b[1] < 130 and (not a or a[1] > 150))


# en el valle, sin moverse (la cámara sólo enseña un tiro entero cada vez)
for col, n, nombre in ((137, 30, "el de la columna 130"), (140, 24, "el de la columna 147")):
    carga(col, 10)
    v0 = salud()
    dice("el tiro cuelga a la vista", len(tiros()) >= 4, len(tiros()))
    l = mira(8, foto="output/w3/carro.png")[n]
    ys = [p[1] for p in l if p]
    dice(nombre + ": uno tras otro", salidas(l) >= 2, salidas(l))
    dice(nombre + ": cae, rueda y se hunde", ys and min(ys) < 110 and 184 in ys and max(ys) > 190,
         (min(ys, default=0), max(ys, default=0)))
dice("y tocarlos cuesta corazones", salud() < v0, (v0, salud()))

# el de la columna 69, en el llano
carga(52, 9)
v0 = vida()
mira(6)
dice("el de la 69 llega y golpea", vida() < v0, (v0, vida()))
carga(52, 9)
v0 = vida()
v = mira(8, salta=True)
dice("saltándolos, no", vida() == v0 and any(p and p[0] < 52 * 16 for p in v[24]), (v0, vida()))

# el pozo del valle se salta
carga(134, 8)
vidas = emu.ram(Y.DBG["y_vidas"], 1)[0]
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 137 * 16 - 6, 6)
emu.joy(["right", "fire2"], 300)
time.sleep(0.3)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 141 * 16, 6)
emu.joy_release()
e = Y.estado()
dice("el pozo se salta", e["x"] >= 140 * 16 and emu.ram(Y.DBG["y_vidas"], 1)[0] == vidas, (e["x"], e["y"] + 32))
dice("sin frames tarde", emu.ram(Y.DBG["tarde"], 1)[0] == 0, emu.ram(Y.DBG["tarde"], 1)[0])
sys.exit(0 if bien else 1)
