"""El 3-2: las tres cuentas (y la vida que dan) y los altares (make W3=2).

Uso: python tools/probar_cierre_w3.py output/forja

La salida del nivel la prueba probar_paso3.py.
"""
import time

import emu
import yara_dbg as Y

exec(open("tools/probar_forja.py", encoding="utf-8").read().split("carga(1)\n")[0])

# cada cuenta, en su sitio
for bit, col, fila, desde in ((1, 15, 10, 12), (2, 21, 5, 25), (4, 81, 10, 77)):
    carga(desde, fila)
    ir = "right" if col > desde else "left"
    emu.joy([ir], 0)
    fin = time.time() + 6
    while time.time() < fin and not Y.v("o_sellos"):
        time.sleep(0.05)
    emu.joy_release()
    dice("la cuenta de la columna %d" % col, Y.v("o_sellos") & bit, Y.v("o_sellos"))

# las tres juntas (puestas al lado de la salida): una vida
def juntas():
    lvl = TMP + "/sd/W3L2.LVL"
    d = bytearray(open(lvl, "rb").read())
    mapa = 6 + 6 * (d[3] or 256)
    for k, (col, fila) in enumerate(((15, 10), (21, 5), (81, 10))):
        d[mapa + 13 * (3 + k) + 10] = d[mapa + 13 * col + fila]
    open(lvl, "wb").write(d)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
    Y.carga(TMP)
    time.sleep(0.5)


carga(1)
juntas()
vidas = Y.v("y_vidas")
pulsa(["right"], lambda e: e["x"] >= 7 * 16, 5)
time.sleep(0.5)
dice("las tres dan una vida", Y.v("o_sellos") == 7 and Y.v("y_vidas") == vidas + 1,
     (Y.v("o_sellos"), vidas, Y.v("y_vidas")))

# el altar de la columna 75: se enciende y allí se reaparece
carga(73)
pulsa(["right"], lambda e: e["x"] >= 77 * 16, 5)
dice("el altar guarda el sitio", Y.v("y_resp_c") == 75, Y.v("y_resp_c"))
emu.pantalla(DIR + "/cierre_altar.png")
vidas, fin = Y.v("y_vidas"), time.time() + 40
emu.joy(["left"], 0)                                # atrás, al canal de la columna 71
while time.time() < fin and Y.v("y_vidas") == vidas:
    time.sleep(0.1)
emu.joy_release()
fin = time.time() + 10
while time.time() < fin and Y.v("y_mpack"):
    time.sleep(0.1)
time.sleep(1.5)
x = Y.estado()["x"]
dice("y tras morir reaparece en él", Y.v("y_vidas") == vidas - 1 and abs(x - 75 * 16) < 24, (x, Y.v("y_vidas")))
print("bien" if bien else "HAY FALLOS")
