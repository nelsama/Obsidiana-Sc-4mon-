"""Fase 2: motor base. Uso: python tools/probar_motor.py output/sinenemigos

Comprueba arranque, HUD, banda fija, scroll, espejo y animación de Yara,
pausa del vídeo dentro del VBLANK, tiempos y salida al monitor.
"""
import re
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
DBG = {}
VBLANK_US = 1430            # 45 líneas de 31,78 µs
FRAME_US = 16683            # 59,94 Hz
OBJ_VBL_US = 1274           # objetivo del plan: 4.300 ciclos


def carga():
    DBG.clear()
    for l in open(DIR + "/obsidian.dbg"):
        m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
        if l.startswith("sym") and m:
            DBG[m[1]] = int(m[2], 16)
    Y.carga(DIR)            # (espera a que acabe la pantalla de carga)


def v(n, k=1):
    return int.from_bytes(emu.ram(DBG[n], k), "little")


bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def foto(n):
    emu.pantalla("%s/capturas/%s.png" % (DIR, n))


def recorte(png, y0, y1):
    """Filas y0..y1-1 de la captura PPM (para comparar zonas)."""
    data = emu.http("/screen.ppm", timeout=10.0)
    partes = data.split(b"\n", 3)
    ancho = int(partes[1].split()[0])
    px = partes[3]
    return px[y0 * ancho * 3:y1 * ancho * 3]


def yara_spr():
    """Sprites 0-7 (Yara), por número. Espera si está parpadeando."""
    for _ in range(20):
        s = sorted((x for x in emu.vram()["sprites"] if x["n"] < 8), key=lambda x: x["n"])
        if len(s) == 8:
            return s
        time.sleep(0.05)
    return s


import os
os.makedirs(DIR + "/capturas", exist_ok=True)
carga()
foto("arranque")

f0 = v("frames", 2)
time.sleep(0.5)
f1 = v("frames", 2)
dice("el bucle corre (hay 32 KB)", f1 > f0, "%d -> %d frames" % (f0, f1))

vr = emu.vram()
texto = vr["texto"]
dice("HUD fila 1", "VIDAS 3" in texto[1] and "VBL" in texto[1], texto[1])
dice("HUD fila 2", "SELVA 1-1" in texto[2] and "CPU" in texto[2], texto[2])
dice("corazones en el HUD (4 llenos)", vr["tilemap"][1][1:5] == [150] * 4, vr["tilemap"][1][1:5])
dice("pasto en la fila 25", set(vr["tilemap"][25][:40]) == {140, 141})
spr = yara_spr()
X0, Y0 = spr[0]["x"], spr[0]["y"]
B0 = spr[0]["tile"] & 8           # búfer de patrones en uso (0 u 8)
dice("Yara son 8 sprites 2x4",
     [(s["x"] - X0, s["y"] - Y0, s["tile"]) for s in spr] ==
     [((i & 1) * 8, (i >> 1) * 8, B0 + i) for i in range(8)], (X0, Y0, B0))

# Banda del HUD fija mientras la de juego se desplaza.
hud0, juego0 = recorte(None, 0, 24), recorte(None, 24, 232)
emu.joy(["right"], 0)
time.sleep(1.6)                 # primero cruza la zona muerta de la cámara
emu.joy_release()
time.sleep(0.2)
sx = v("sc_x", 2)
hud1, juego1 = recorte(None, 0, 24), recorte(None, 24, 232)
foto("scroll")
dice("la derecha mueve la cámara", sx > 0, "sc_x = %d" % sx)
dice("la zona de juego cambia", juego0 != juego1)
# El HUD sólo cambia en los dígitos de medida (columnas 35-38) y en los
# corazones (1-4), el jade (8-9) y las vidas (20), si cambian mientras tanto.
d = [i for i in range(len(hud0)) if hud0[i] != hud1[i]]
cols = {(i // 3) % 320 // 8 for i in d}
dice("el HUD no se desplaza", cols <= {1, 2, 3, 4, 8, 9, 20, 35, 36, 37, 38}, sorted(cols))

# Espejo: mirando a la izquierda las columnas se intercambian.
emu.joy(["left"], 150)
time.sleep(0.4)
spr = yara_spr()
dice("mirar a la izquierda activa FLIP_X",
     all(s["flags"] & 0x40 for s in spr) and v("y_izq") == 1)
X0 = min(s["x"] for s in spr)
dice("y las columnas se intercambian",
     all(s["x"] == X0 + (1 - (s["n"] & 1)) * 8 for s in spr),
     [s["x"] for s in spr[:2]])
emu.joy(["right"], 150)
time.sleep(0.4)
spr = yara_spr()
dice("vuelve a mirar a la derecha", all(s["flags"] & 0x40 == 0 for s in spr))

# Animación: correr alterna frames (el resto, en probar_yara.py).
vistos = set()
emu.joy(["right"], 0)
for _ in range(12):
    time.sleep(0.07)
    vistos.add(v("y_frame"))
emu.joy_release()
dice("correr anima (al menos 3 frames)", len(vistos) >= 3, sorted(vistos))
time.sleep(0.5)
pal = []
for _ in range(20):                 # (si parpadea tras un golpe, esperar a verla)
    pal = [(s["flags"] & 3) | ((s["flags"] & 8) >> 1) for s in emu.vram()["sprites"] if s["n"] < 8]
    if len(pal) == 8:
        break
    time.sleep(0.05)
# (desde el 2026-12-01 es pelirroja: las baldosas de pelo van con la paleta 5)
dice("Yara usa la paleta de sprite 0 y la del pelo (5)", set(pal) == {0, 5}, pal)

# Tiempos (máximos desde el arranque).
emu.joy(["right"], 0)
time.sleep(1.5)
emu.joy_release()
cpu, vbl = v("us_cpu_max", 2), v("us_vbl_max", 2)
dice("vídeo siempre dentro del VBLANK", v("tarde") == 0, "tarde = %d" % v("tarde"))
dice("volcado bajo el objetivo (%d µs)" % OBJ_VBL_US, vbl <= OBJ_VBL_US,
     "%d µs = %d ciclos" % (vbl, vbl * 3375 // 1000))
dice("frame completo bajo 16,7 ms", cpu < FRAME_US,
     "%d µs (%d %%)" % (cpu, cpu * 100 // FRAME_US))

# A + B a la vez vuelve al monitor.
emu.http("/btn?press=a,b&hold=300")
time.sleep(1.0)
f0 = v("frames", 2)
time.sleep(0.3)
dice("A + B vuelve al monitor", v("frames", 2) == f0)
sys.exit(not bien)
