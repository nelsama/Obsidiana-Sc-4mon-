"""El perro sigue a Yara por la rampa del 3-1 (make W3=1).

Uso: python tools/probar_perro.py output/w3

Yara empieza en lo alto de la 2.ª rampa: el perro de abajo tiene que subir
hasta ella, y bajar detrás cuando ella baja. Capturas en output/w3/perro_*.png.
"""
import shutil
import sys
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
TMP = "build/perro"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def carga(col, fila):
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L1.LVL"
    d = bytearray(open(lvl, "rb").read())
    d[4:6] = col, fila
    open(lvl, "wb").write(d)
    for a in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + a, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5")))
    Y.carga(TMP)


def perro():
    """(x, y) del perro vivo, o None."""
    a = {k: emu.ram(Y.DBG["a_" + k], 8) for k in ("tipo", "xl", "xh", "y")}
    for i in range(8):
        if a["tipo"][i] == 2:
            return a["xl"][i] + 256 * a["xh"][i], a["y"][i]
    return None


def mira(seg, foto=None):
    ys, fin, hecha = [], time.time() + seg, False
    while time.time() < fin:
        p = perro()
        if p:
            ys.append(p)
            if foto and not hecha and p[1] <= 128:
                emu.pantalla(DIR + "/" + foto)
                hecha = True
        time.sleep(0.05)
    return ys


carga(63, 6)                        # en lo alto de la rampa
sube = mira(4, "perro_sube.png")
dice("el perro sube hasta ella", sube and min(y for _, y in sube) <= 112, min((y for _, y in sube), default=None))
dice("y sin meterse bajo la rampa", all(y <= 144 for _, y in sube), max((y for _, y in sube), default=None))
emu.joy(["right"], 0)               # ella sigue por lo alto del muro
Y.hasta(lambda e: e["x"] >= 1075, 6)
emu.joy_release()
arriba = mira(5, "perro_arriba.png")
alto = [p for p in arriba if p[0] >= 1050 and p[1] == 96]    # (el muro empieza en x 1040)
dice("pasa de la rampa a lo alto del muro", alto, alto[:1])
emu.joy(["left"], 0)                # Yara baja; el perro la sigue
Y.hasta(lambda e: e["x"] <= 880, 10)
emu.joy_release()
baja = mira(5, "perro_baja.png")
dice("y baja detrás de ella", baja and max(y for _, y in baja) == 144, baja[-1] if baja else None)
print("bien" if bien else "HAY FALLOS")
