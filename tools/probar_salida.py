"""Fin del nivel: el pórtico de salida (salida.s).

Uso: python tools/probar_salida.py output
Usa la variante FANTASMA (output/fantasma): sin gravedad ni paredes, Yara
recorre el nivel por la fila de inicio y llega al hueco del pórtico.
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


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def foto(n):
    for _ in range(3):
        try:
            open("%s/capturas/%s.png" % (DIR, n), "wb").write(
                emu.http("/screen.png?scale=2", timeout=20))
            return
        except OSError:
            time.sleep(0.3)


def texto(fila):
    t = emu.vram()["tilemap"][fila]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


Y.carga(DIR + "/fantasma")
pc = [c for c in range(96) if emu.ram(NIVEL + c * 13 + 9, 1)[0] == MT["PORTAL_11"]]
dice("el pórtico está al final del nivel", pc == [93], pc)

emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["x"] >= 90 * 16, 30, 0.05)
dice("llega al final del nivel", e is not None, Y.estado()["x"])
emu.joy_release()
time.sleep(0.3)
foto("salida_portico")
vidas, jade = Y.v("y_vidas"), Y.v("o_jade")
dice("aún no termina antes del hueco", Y.v("n_fin") == 0, Y.v("n_fin"))
emu.joy(["right"], 0)
ok = Y.hasta(lambda e: Y.v("n_fin") > 0, 6, 0.02)
emu.joy_release()
dice("al entrar en el hueco empieza el fin del nivel", ok is not None, Y.v("n_fin"))
x0 = Y.estado()["x"]                    # (enseguida: la secuencia dura ~4 s)
emu.joy(["left"], 0)
time.sleep(0.4)
emu.joy_release()
dice("los mandos no la mueven", Y.estado()["x"] == x0, (x0, Y.estado()["x"]))
dice("suena la fanfarria", Y.v("pista") == 1, Y.v("pista"))
dice("Yara ya no se ve", Y.v("y_oculta") == 1 and all(
    s["y"] >= 240 for s in emu.vram()["sprites"] if s["n"] < 8), Y.v("y_oculta"))
t = "".join(texto(9))
dice("sale el mensaje", "SELVA SUPERADA" in t, t.strip("."))
foto("salida_mensaje")                  # (la captura puede tardar segundos)
# (al principio, o algo antes si el soldado del nivel de prueba ya la empujó:
# la captura de arriba puede tardar segundos)
ok = Y.hasta(lambda e: Y.v("n_fin") == 0, 8, 0.05)
time.sleep(0.5)
e = Y.estado()
dice("vuelve a empezar el nivel", ok is not None and e["x"] <= Y.v("niv_ini_c") * 16 and e["cam"] == 0 and Y.v("y_oculta") == 0, e)
dice("con la música de la selva", Y.v("pista") == 0, Y.v("pista"))
dice("conserva vidas y jade", (Y.v("y_vidas"), Y.v("o_jade")) == (vidas, jade),
     (Y.v("y_vidas"), Y.v("o_jade")))
dice("el mensaje ya no está", "SELVA SUPERADA" not in texto(9))
sys.exit(not bien)
