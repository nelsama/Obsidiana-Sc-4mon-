"""El 3-2: el nivel en pantalla, la cadena hasta la viga, el canal de metal
fundido, las trampas (martillo, chorro y gancho) y la celda (make W3=2). El
nivel se carga sin sus enemigos (ésos, en probar_enemigos_w3.py).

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


def carga(col, fila=10, enemigos=False):
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L2.LVL"
    d = bytearray(open(lvl, "rb").read())
    d[4:6] = col, fila
    if not enemigos:                    # la lista, tras los metatiles y el mapa
        k = 6 + 6 * (d[3] or 256) + 13 * d[2]
        n = d[k]
        lista = [d[k + 1 + 3 * i:k + 4 + 3 * i] for i in range(n)]
        quedan = [e for e in lista if e[0] != 1]
        d[k:k + 1 + 3 * n] = bytes([len(quedan)]) + b"".join(quedan)
    open(lvl, "wb").write(d)
    for a in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + a, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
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
e = pulsa(["right"], lambda e: e["x"] >= 480)    # (más allá ronda el gancho)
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

# saltando bajo el martillo levantado: la plancha quema
carga(15)
Y.ir_a(15 * 16, 6, 6)
arriba, t0 = [], time.time()
while time.time() - t0 < 14 and not arriba:
    antes = corazones()
    emu.joy(["fire2"], 300)
    for _ in range(25):
        h, y = corazones(), Y.estado()["y"]
        if h < antes and y < 132:
            arriba.append(y)
        antes = h
        time.sleep(0.02)
    emu.joy_release()
    time.sleep(0.5)
dice("saltando contra la plancha caliente, quema", arriba, arriba)

# el chorro del crisol de la columna 64 (cae bajo su centro, x 1044)
carga(65)
Y.ir_a(64 * 16 + 12, 4, 6)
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

# tras morir con su animación (el martillo de la columna 44 le quita los
# corazones) se vuelven a leer los sprites del mundo: el lingote sigue siéndolo
# (fotos antes y al reaparecer, con el gancho de la viga a la vista)
carga(45)
time.sleep(0.5)
emu.pantalla(DIR + "/forja_lingote_antes.png")
vidas, murio, fin = Y.v("y_vidas"), False, time.time() + 30
while time.time() < fin and not murio:
    murio = bool(Y.v("y_mpack"))
    time.sleep(0.05)
fin = time.time() + 10
while time.time() < fin and Y.v("y_mpack"):
    time.sleep(0.1)
time.sleep(1.0)
emu.pantalla(DIR + "/forja_lingote_despues.png")
dice("muere (con su animación) y reaparece", murio and Y.v("y_vidas") == vidas - 1 and not Y.v("y_mpack"),
     (murio, vidas, Y.v("y_vidas")))

# la celda (columna 117): sin la llave, la reja no deja pasar, ni saltando
carga(112)
time.sleep(0.5)
emu.joy(["right"], 0)
time.sleep(2.5)
emu.joy(["right", "fire2"], 0)
time.sleep(0.6)
emu.joy(["right"], 0)
time.sleep(1.0)
emu.joy_release()
e = Y.estado()
dice("la reja cierra el paso", e["x"] < 117 * 16 - 10, e["x"])
fila0 = "".join(chr(c) if 32 <= c < 127 else "." for c in emu.vram()["tilemap"][0])
dice("sin llave, la cautiva dice dónde está", "EN LA VIGA" in fila0, fila0.strip(". "))
emu.pantalla(DIR + "/forja_reja.png")

# la llave está en la viga (columna 105): con ella, la reja sube
carga(102, 5)
time.sleep(0.5)
emu.pantalla(DIR + "/forja_llave.png")
emu.joy(["right"], 0)                   # la coge, sigue y cae por el final de la viga
e = Y.hasta(lambda e: e["x"] >= 110 * 16 and e["suelo"] and e["y"] == 144, 8)
emu.joy_release()
dice("coge la llave y baja", e, e and (e["x"], e["y"]))
emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["x"] >= 116 * 16 - 20, 6)
emu.joy_release()
emu.pantalla(DIR + "/forja_llega.png")          # con la llave: aún cerrada
time.sleep(2.0)
emu.pantalla(DIR + "/forja_celda.png")

# la escena: entra y se queda quieta mientras ella habla, aunque se pulse
emu.joy(["right"], 0)
time.sleep(1.2)
x1 = Y.estado()["x"]
emu.pantalla(DIR + "/forja_habla.png")
time.sleep(1.0)
x2 = Y.estado()["x"]
fila0 = "".join(chr(c) if 32 <= c < 127 else "." for c in emu.vram()["tilemap"][0])
dice("Yara se queda quieta mientras la cautiva habla", x1 == x2 and x1 < 117 * 16 + 4, (x1, x2))
dice("la cautiva da la pista", "NO HUYAS" in fila0, fila0.strip(". "))
# al recuperar el control sigue andando y se abrazan
fin = time.time() + 6
while time.time() < fin and not Y.v("y_oculta"):
    time.sleep(0.05)
dice("se abrazan", Y.v("y_oculta"))
time.sleep(0.4)
emu.pantalla(DIR + "/forja_abrazo.png")
emu.joy_release()
fin = time.time() + 6
while time.time() < fin and Y.v("y_oculta"):
    time.sleep(0.05)
time.sleep(0.5)
emu.pantalla(DIR + "/forja_huye.png")
time.sleep(1.5)
emu.pantalla(DIR + "/forja_sola.png")
emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["x"] >= 121 * 16, 8)
emu.joy_release()
dice("y pasa por la celda", e, Y.estado()["x"])

# desde la viga, ABAJO sobre una cadena (columna 94) baja hasta el suelo
carga(97, 5)
time.sleep(0.5)
emu.joy(["left"], 0)
e = Y.hasta(lambda e: e["x"] <= 94 * 16 + 10, 5)
emu.joy_release()
time.sleep(0.4)
emu.joy(["down"], 0)
time.sleep(0.15)
emu.pantalla(DIR + "/forja_descuelga.png")
e = Y.hasta(lambda e: e["suelo"] and e["y"] == 144 and e["est"] == 0, 6)
emu.joy_release()
dice("desde la viga baja por la cadena", e, Y.estado())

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
