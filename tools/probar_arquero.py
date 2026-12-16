"""El Arquero de las murallas en el 3-1 (make W3=1).

Uso: python tools/probar_arquero.py output/w3

Carga una copia del 3-1 que empieza a la izquierda de cada arquero y mira sus
tres cuadros, los patrones en la VRAM, la paleta carmesí, la flecha y el daño.
Deja capturas en output/w3/arquero_*.png.
"""
import os
import re
import sys
import shutil
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
TMP = "build/arquero"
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



T_ARQUERO, T_FLECHA = 3, 4


def actores():
    n = 8
    d = {k: emu.ram(Y.DBG["a_" + k], n) for k in ("tipo", "est", "t", "izq")}
    return [{k: d[k][i] for k in d} for i in range(n) if d["tipo"][i]]


inc = open("build/volcan.inc").read()
datos = [int(v) for v in re.search(r"ARQ_CUADROS\n  \.byte (\S+)", inc)[1].split(",")]
pats = {datos[i + 3 + 4 * k] for i in (int(re.search(r"AQ_%s = (\d+)" % n, inc)[1])
                                       for n in ("ESPERA", "TENSA", "SUELTA")) for k in range(datos[i]) for _ in [0]}

carga(50, 6)                  # el arquero de la columna 54, en su plataforma
time.sleep(1.5)
vistos, flecha, fotos = set(), 0, set()
fin = time.time() + 12
while time.time() < fin and len(fotos) < 4:
    a = actores()
    arq = [x for x in a if x["tipo"] == T_ARQUERO]
    fl = any(x["tipo"] == T_FLECHA for x in a)
    cual = None
    if arq:
        x = arq[0]
        cual = "tensa" if x["est"] == 5 else "suelta" if x["t"] >= 88 and x["est"] == 0 else "espera"
    if fl:
        flecha += 1
        cual = "flecha" if "flecha" not in fotos else cual
    if cual and cual not in fotos:
        emu.pantalla(DIR + "/arquero_%s.png" % cual)
        fotos.add(cual)
        s = [p for p in emu.vram()["sprites"] if p["y"] < 240 and p["tile"] in pats]
        print("    %-7s %2d sprites del arquero, paletas %s" % (cual, len(s), (sorted({str(p.get("flags", p.get("pal"))) for p in s}))))
dice("espera, tensa, suelta y la flecha", fotos >= {"espera", "tensa", "suelta", "flecha"}, sorted(fotos))
# quieta ante él, las flechas la matan: durante la muerte, el arquero en espera
fin, visto = time.time() + 40, False
while time.time() < fin and not visto:
    if emu.ram(Y.DBG["y_mpack"], 1)[0]:
        time.sleep(0.6)
        emu.pantalla(DIR + "/arquero_muerte.png")
        arq = [x for x in actores() if x["tipo"] == T_ARQUERO]
        # (sólo los de su sitio: Yara, muriendo, dibuja con los patrones 232-244)
        yx = Y.estado()
        yx = yx["x"] - yx["cam"]
        s = [p["tile"] for p in emu.vram()["sprites"] if p["y"] < 240 and p["tile"] in pats
             and not -24 <= p["x"] - yx <= 40]
        dice("muriendo Yara, sólo patrones que la muerte no pisa", arq and s and not any(233 <= t <= 244 for t in s), sorted(set(s)))
        visto = True
    time.sleep(0.1)
dice("Yara muere ante el arquero", visto)
print("bien" if bien else "HAY FALLOS")
