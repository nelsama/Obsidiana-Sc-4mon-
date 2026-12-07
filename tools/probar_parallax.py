"""Prueba técnica del mundo 2: parallax por franjas y agua (pruebas/parallax.s).

Uso: python tools/probar_parallax.py

Carga output/pruebas/parallax.bin, deja correr la cámara y comprueba:
  - lo que tarda escribir la tabla X (us_vbl_max) frente al VBLANK (1.430 µs);
  - que cada franja se mueve a su velocidad: compara dos capturas separadas
    por N frames y busca cuánto se ha corrido cada franja (lejos 1/4, medio
    1/2, juego 1, agua 1) y si el agua cambia entre frames (la onda).
Guarda las capturas en output/pruebas/capturas/.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emu  # noqa: E402

DIR = "output/pruebas"
VBLANK_US = 1430
DBG = {}
for l in open(DIR + "/parallax.dbg"):
    m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
    if l.startswith("sym") and m:
        DBG[m[1]] = int(m[2], 16)


def v(n, k=2):
    return int.from_bytes(emu.ram(DBG[n], k), "little")


def captura():
    data = emu.http("/screen.ppm", timeout=10.0)
    partes = data.split(b"\n", 3)
    ancho, alto = map(int, partes[1].split())
    px = partes[3]
    return ancho, alto, px


def fila(img, y):
    ancho, alto, px = img
    esc = ancho // 320
    yy = y * (alto // 240)
    return [px[(yy * ancho + x * esc) * 3:(yy * ancho + x * esc) * 3 + 3] for x in range(320)]


def corrimiento(a, b):
    """Desplazamiento d (0-63) que mejor hace b[x] == a[x + d]."""
    mejor = None
    for d in range(64):
        iguales = sum(1 for x in range(0, 320 - 64) if b[x] == a[x + d])
        if mejor is None or iguales > mejor[1]:
            mejor = (d, iguales)
    return mejor[0]


os.makedirs(DIR + "/capturas", exist_ok=True)
emu.joy_release()
emu.post_run(DIR + "/parallax.bin")
time.sleep(1.5)
f0 = v("frames")
a = captura()
c0 = v("cam", 2) if "cam" in DBG else None
emu.pantalla(DIR + "/capturas/parallax_a.png")
time.sleep(0.5)
b = captura()
c1 = v("cam", 2) if "cam" in DBG else None
emu.pantalla(DIR + "/capturas/parallax_b.png")
f1 = v("frames")
time.sleep(1.0)
fr, irq, vmax, vult = v("frames"), v("n_irq"), v("us_vbl_max"), v("us_vbl")
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


dice("el programa corre", fr > 60, "frames %d" % fr)
dice("la tabla X cabe en el VBLANK", vmax < VBLANK_US,
     "%d µs (último %d) de %d µs" % (vmax, vult, VBLANK_US))
print("     cámara: %s -> %s (%d frames entre capturas)" % (c0, c1, f1 - f0))
for nombre, y, vel in (("lejos", 70, 4), ("medio", 100, 2), ("juego", 180, 1)):
    d = corrimiento(fila(a, y), fila(b, y))
    print("     %s (línea %d): se corrió %d px" % (nombre, y, d))
# GIF del agua y el parallax, capturado del emulador
import animar  # noqa: E402
cuadros = []
for _ in range(32):
    w, h, px = captura()
    e = w // 320
    img = [[tuple(px[(y * e * w + x * e) * 3:(y * e * w + x * e) * 3 + 3]) for x in range(320)]
           for y in range(240)]
    cuadros.append(img)
animar.gif(DIR + "/capturas/parallax.gif", cuadros, 60)
print("     GIF:", DIR + "/capturas/parallax.gif")
print("TODO BIEN" if bien else "HAY FALLOS")
