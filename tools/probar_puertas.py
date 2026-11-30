"""Sellos y puertas (objetos.s), con el nivel corto PUERTAS.LVL.

Uso: python tools/probar_puertas.py output/puertas

Yara empieza en la col 3; el sello del Sol está en la 7, su puerta en la 10
y la de la Luna (sin su sello) en la 14, con un perro detrás.
"""
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/puertas"
NIVEL = memoria.NIVEL
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def mt(c, r):
    return emu.ram(NIVEL + c * 13 + r, 1)[0]


def hud():
    return emu.vram()["tilemap"][2][17:20]


MT = {}
for l in open("build/nivel.inc"):
    if l.startswith("MT_"):
        n, v = l.split(" = ")
        MT[n[3:]] = int(v)
T_SELLO_HUD = [int(l.split(" = ")[1]) for l in open("build/gfx.inc")
               if l.startswith("T_SELLO_HUD ")][0]

Y.carga(DIR)
fin = time.time() + 5
while time.time() < fin and Y.v("niv_ancho") != 30:
    time.sleep(0.1)
time.sleep(0.5)
dice("empieza sin sellos", Y.v("o_sellos") == 0 and hud() == [T_SELLO_HUD] * 3, hud())
dice("puertas cerradas", (mt(10, 8), mt(10, 9), mt(10, 10)) ==
     (MT["PUERTA_SOL_L"], MT["PUERTA_SOL_M"], MT["PUERTA_SOL_L"]))
emu.joy(["right"], 0)
ok = Y.hasta(lambda e: Y.v("o_sellos") == 1, 4, 0.05)
dice("recoge el sello del Sol", ok is not None, Y.v("o_sellos"))
dice("y desaparece", mt(7, 10) == MT["VACIO"], mt(7, 10))
ok = Y.hasta(lambda e: Y.v("p_paso") > 0, 4, 0.05)
dice("al llegar a su puerta, se abre", ok is not None)
dice("con sonido", emu.ram(Y.DBG["fx_n"] + 18, 1)[0] == 1)
Y.hasta(lambda e: e["x"] > 12 * 16, 4, 0.05)
time.sleep(1.5)
emu.joy_release()
e = Y.estado()
dice("la del Sol queda abierta (muro lejano en las filas 8-9)",
     (mt(10, 8), mt(10, 9), mt(10, 10)) == (MT["MURO"], MT["MURO_PIE"], MT["VACIO"]))
dice("Yara la cruza", e["x"] > 11 * 16, e["x"])
dice("la de la Luna, sin su sello, la para", e["x"] + 12 < 14 * 16, e["x"])
dice("el HUD muestra el sello del Sol", hud() == [T_SELLO_HUD + 1, T_SELLO_HUD, T_SELLO_HUD], hud())

# El perro de detrás de la puerta de la Luna la ve, corre y salta: no debe
# atravesar la puerta (antes saltaba a través de lo sólido).
saltos, minx = set(), 9999
fin = time.time() + 4
while time.time() < fin:
    r = emu.ram(Y.DBG["a_tipo"], 8), emu.ram(Y.DBG["a_est"], 8), emu.ram(Y.DBG["a_xl"], 8), emu.ram(Y.DBG["a_xh"], 8)
    for k in range(8):
        if r[0][k] == 2:                        # perro
            saltos.add(r[1][k])
            minx = min(minx, r[2][k] + 256 * r[3][k])
    time.sleep(0.03)
dice("el perro salta hacia ella", 4 in saltos, sorted(saltos))
dice("y no atraviesa la puerta", minx >= 15 * 16, minx)
dice("ni la hiere", Y.v("y_vida") == 4, Y.v("y_vida"))
sys.exit(not bien)
