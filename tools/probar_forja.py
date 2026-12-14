"""El 3-2: el nivel en pantalla, la cadena hasta la viga, el canal de metal
fundido y las trampas (martillo, chorro y gancho) (make W3=2).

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
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5")))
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
e = pulsa(["right"], lambda e: e["x"] >= 500)    # (más allá ronda el gancho)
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


def corazones():
    return Y.v("y_vida")


def vigila(seg, foto=None, cada=0.45):
    """Deja a Yara quieta: ¿cuántos golpes recibe? Con foto, una captura cada
    tanto (foto_0.png, foto_1.png...)."""
    golpes, antes, t0, n = 0, corazones(), time.time(), 0
    while time.time() - t0 < seg:
        h = corazones()
        if h < antes:
            golpes += 1
        antes = h
        if foto and time.time() - t0 > n * cada:
            emu.pantalla(DIR + "/%s_%d.png" % (foto, n))
            n += 1
        time.sleep(0.03)
    return golpes


# el martillo de las columnas 14-17: la cabeza de x 232 a 272
carga(15)
Y.ir_a(15 * 16, 6, 6)
g = vigila(7, "forja_martillo")
dice("el martillo aplasta al que está debajo", g >= 1, g)

carga(20)
g = vigila(5)
dice("y no al que está al lado", g == 0, g)

# el chorro del crisol de la columna 64 (cae en la 65)
carga(65)
g = vigila(7, "forja_chorro")
dice("el chorro quema", g >= 1, g)

# el gancho de la viga (columnas 48-66)
carga(52, 5)
e = Y.estado()
dice("en la viga", 40 <= e["y"] <= 64, (e["x"], e["y"]))    # (el lingote puede haberle dado ya)
g = vigila(8, "forja_gancho")
dice("el lingote golpea de pie", g >= 1, g)
carga(52, 5)
emu.joy(["down"], 0)
time.sleep(0.3)
g = vigila(8, "forja_agachada", 0.9)
emu.joy_release()
dice("y agachada pasa por encima", g == 0, g)

# dos trampas y un gancho a la vista, corriendo: ningún frame tarde
carga(40)
emu.joy(["right"], 0)
time.sleep(1.5)
emu.joy(["left"], 0)
time.sleep(1.5)
emu.joy_release()
time.sleep(3)
tarde = Y.v("tarde")
dice("sin frames tarde", tarde == 0, tarde)
print("bien" if bien else "HAY FALLOS")
