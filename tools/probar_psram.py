"""Prueba técnica P1 de la PSRAM (pruebas/psram.s, `make psram`).

Uso: python tools/probar_psram.py

Carga output/pruebas/psram.bin (sube antes output/sd a la SD del emulador),
espera a que acabe (listo = $A5) y comprueba:
  - la ROM API tiene ps_load (versión >= $33);
  - ps_load copia YARA.ANI y W1L1.LVL enteros, sin error, y su velocidad;
  - lo que hay en la PSRAM es igual a lo leído con R_READ, por el puerto y
    por la ventana de $E000;
  - escribir por el puerto y leer por la ventana;
  - cuánto cuesta copiar 4.668 B a la RAM y 8 patrones de sprite a la VRAM.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402

DIR = "output/pruebas"
DBG = {}
for l in open(DIR + "/psram.dbg"):
    m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
    if l.startswith("sym") and m:
        DBG[m[1]] = int(m[2], 16)


def v(n, k=1):
    return int.from_bytes(emu.ram(DBG[n], k), "little")


bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


emu.joy_release()
emu.post_run(DIR + "/psram.bin")
fin = time.time() + 30
while time.time() < fin and v("listo") != 0xA5:
    time.sleep(0.3)
tam_ani = os.path.getsize("output/sd/YARA.ANI")
tam_lvl = os.path.getsize("output/sd/W1L1.LVL")
dice("terminó", v("listo") == 0xA5, "(listo = $%02X)" % v("listo"))
dice("ROM API con ps_load", v("ver") >= 0x33, "(versión $%02X)" % v("ver"))
t_ani, t_lvl = v("t_ani", 3), v("t_lvl", 3)
dice("ps_load YARA.ANI", v("e_ani") == 0 and v("n_ani", 4) == tam_ani,
     "(error %d, %d de %d B, %.1f ms, %.1f KB/s)"
     % (v("e_ani"), v("n_ani", 4), tam_ani, t_ani / 1000, tam_ani / max(t_ani, 1) * 1e6 / 1024))
dice("ps_load W1L1.LVL", v("e_lvl") == 0 and v("n_lvl", 4) == tam_lvl,
     "(error %d, %d de %d B, %.1f ms, %.1f KB/s)"
     % (v("e_lvl"), v("n_lvl", 4), tam_lvl, t_lvl / 1000, tam_lvl / max(t_lvl, 1) * 1e6 / 1024))
t_p = v("t_puerto", 3)
dice("puerto = R_READ", v("dif_puerto", 2) == 0,
     "(%d diferencias; %d B en %.2f ms = %.0f ciclos/B)"
     % (v("dif_puerto", 2), tam_ani, t_p / 1000, t_p * 3.375 / tam_ani))
dice("ventana = R_READ", v("dif_vent", 2) == 0, "(%d diferencias en 4 KB)" % v("dif_vent", 2))
dice("escribir por el puerto, leer por la ventana", v("dif_esc", 2) == 0,
     "(%d diferencias en 256 B)" % v("dif_esc", 2))
t_v = v("t_vram", 3)
print("     8 patrones PSRAM -> VRAM: %d µs (%.0f ciclos)" % (t_v, t_v * 3.375))
print("TODO BIEN" if bien else "HAY FALLOS")
sys.exit(0 if bien else 1)
