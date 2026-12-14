"""El 3-2, fase 1: el nivel en pantalla, la cadena hasta la viga y el canal
de metal fundido (make W3=2).

Uso: python tools/probar_forja.py output/forja

Yara empieza junto a la primera cadena (columna 31). Capturas en
output/forja/forja_*.png.
"""
import shutil
import sys
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/forja"
TMP = "build/forja"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def carga(col, fila=10):
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L2.LVL"
    d = bytearray(open(lvl, "rb").read())
    d[4:6] = col, fila
    open(lvl, "wb").write(d)
    for a in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + a, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4")))
    Y.carga(TMP)
    time.sleep(0.5)


def pulsa(teclas, cond, seg=4):
    emu.joy(teclas, 0)
    e = Y.hasta(cond, seg)
    emu.joy_release()
    return e


carga(1)
emu.pantalla(DIR + "/forja_inicio.png")
e = Y.estado()
dice("empieza de pie en el suelo", e["y"] == 144 and e["suelo"], (e["x"], e["y"]))

carga(29)
pulsa(["right"], lambda e: e["x"] >= 488)
Y.ir_a(492, 3, 8)
e = Y.estado()
dice("llega al pie de la cadena", abs(e["x"] - 492) <= 6, e["x"])
e = pulsa(["up"], lambda e: e["est"] != 0, 2)
trepa = Y.estado()["est"]
emu.joy(["up"], 0)
Y.hasta(lambda e: e["y"] <= 112, 4)
emu.joy_release()
emu.pantalla(DIR + "/forja_trepa.png")
e = pulsa(["up"], lambda e: e["est"] == 0, 5)
time.sleep(0.4)
e = Y.estado()
dice("trepa hasta quedar de pie en la viga", trepa != 0 and e["y"] == 64 and e["suelo"] and e["est"] == 0,
     (trepa, e["y"], e["suelo"], e["est"]))
emu.pantalla(DIR + "/forja_viga.png")
e = pulsa(["right"], lambda e: e["x"] >= 580)
time.sleep(0.3)
e = Y.estado()
dice("camina por la viga", e["y"] == 64 and e["suelo"], (e["x"], e["y"]))
emu.pantalla(DIR + "/forja_arriba.png")

carga(31)                               # el canal de las columnas 34-36
vidas = Y.v("y_vidas")
pulsa(["right"], lambda e: e["x"] >= 34 * 16, 4)
time.sleep(3.0)
emu.pantalla(DIR + "/forja_canal.png")
dice("el metal fundido mata", Y.v("y_vidas") < vidas, (vidas, Y.v("y_vidas")))
print("bien" if bien else "HAY FALLOS")
