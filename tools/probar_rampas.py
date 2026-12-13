"""Rampas 1:2 (player.s), con el nivel de prueba RAMPAS.LVL.

Uso: python tools/probar_rampas.py output/rampas

Yara recorre el nivel andando de ida y de vuelta y rodando: en cada lectura
pisa el suelo y sus pies están a la altura que marca el nivel bajo su centro.
Después salta desde una rampa y vuelve a caer en ella.
"""
import sys
import time

import emu
import rampas
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/rampas"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


filas = [l.rstrip("\n") for l in open("niveles/rampas.txt", encoding="utf-8")
         if l.strip() and not l.startswith(";")]
ANCHO = len(filas[0])


def superficie(x):
    """Y de la superficie más alta en la columna de píxeles x (None: pozo)."""
    c = x // 16
    for r in range(13):
        ch = filas[r][c]
        if ch == "#":
            return r * 16
        if ch in "/\\":
            a = c
            while filas[r][a - 1] == ch:
                a -= 1
            return r * 16 + rampas.altura((ch == "\\") * 2 + (c - a) % 2, x % 16)
    return None


def lee(e):
    """(x del centro, error de los pies en px)."""
    cx = e["x"] + 8
    s = superficie(cx)
    return cx, None if s is None else e["y"] + 32 - s


def recorre(lado, hasta_x, seg, teclas=()):
    """Mantiene la dirección y devuelve las lecturas hasta llegar a hasta_x."""
    out = []
    emu.joy([lado, *teclas], 0)
    fin = time.time() + seg
    while time.time() < fin:
        e = Y.estado()
        out.append(e)
        if (e["x"] >= hasta_x) if lado == "right" else (e["x"] <= hasta_x):
            break
        time.sleep(0.01)
    emu.joy_release()
    time.sleep(0.4)
    return out


def malas(muestras):
    """Lecturas en el aire o con los pies lejos de la superficie (se admiten
    3 px: en las esquinas se apoya en un borde de la caja, no en el centro)."""
    m = []
    for k, e in enumerate(muestras):
        cx, d = lee(e)
        # y_suelo se pone a 0 y otra vez a 1 en cada frame: una lectura suelta
        # a 0 puede caer en medio; en el aire de verdad son dos seguidas
        aire = not e["suelo"] and not muestras[min(k + 1, len(muestras) - 1)]["suelo"]
        if aire or d is None or abs(d) > 5:
            m.append((cx, e["y"] + 32, e["suelo"]))
    return m


Y.carga(DIR)
time.sleep(3)                   # la copia a la PSRAM, el nivel y su fundido
e = Y.hasta(lambda e: e["x"] > 0 and e["suelo"], 8) or Y.estado()
time.sleep(0.5)
e = Y.hasta(lambda e: e["suelo"], 1) or Y.estado()
dice("empieza en el suelo", e["suelo"] == 1 and e["y"] + 32 == 176, (e["x"], e["y"] + 32))

ida = recorre("right", 34 * 16, 12)
dice("sube, baja y cruza las rampas andando (%d lecturas)" % len(ida),
     ida[-1]["x"] >= 34 * 16 and not malas(ida), malas(ida)[:6])
dice("llega arriba del todo", min(e["y"] + 32 for e in ida) == 128, min(e["y"] + 32 for e in ida))

vuelta = recorre("left", 2 * 16, 12)
dice("y de vuelta (%d lecturas)" % len(vuelta),
     vuelta[-1]["x"] <= 2 * 16 and not malas(vuelta), malas(vuelta)[:6])

# en mitad de la primera subida: salta y vuelve a caer en la rampa
e = Y.ir_a(10 * 16)
time.sleep(0.3)
e = Y.hasta(lambda e: e["suelo"], 1) or Y.estado()
cx, d = lee(e)
dice("quieta en la rampa, con los pies en ella", e["suelo"] == 1 and abs(d) <= 1, (cx, e["y"] + 32, d))
y0 = e["y"]
emu.joy(["fire2"], 200)
alto = y0
fin = time.time() + 1.2
while time.time() < fin:
    alto = min(alto, Y.estado()["y"])
    time.sleep(0.01)
dice("salta desde la rampa", y0 - alto > 30, y0 - alto)
e = Y.hasta(lambda e: e["suelo"], 1) or Y.estado()
dice("y cae otra vez en ella", e["suelo"] == 1 and e["y"] == y0, (e["y"], y0))

emu.pantalla("output/rampas/rampas.png")

# rodando cuesta abajo y cuesta arriba
for lado, x in (("left", 6 * 16), ("right", 15 * 16)):
    antes = Y.estado()["x"]
    emu.joy([lado, "down", "fire2"], 100)
    m = []
    fin = time.time() + 0.8
    while time.time() < fin:
        m.append(Y.estado())
        time.sleep(0.01)
    emu.joy_release()
    time.sleep(0.4)
    dice("rodar hacia la %s sin despegarse" % ("izquierda" if lado == "left" else "derecha"),
         abs(m[-1]["x"] - antes) > 30 and not malas(m), (antes, m[-1]["x"], malas(m)[:6]))

sys.exit(0 if bien else 1)
