"""El 3-1 en el emulador (make W3=1).

Uso: python tools/probar_w3.py output/w3

El cielo por IRQ, las franjas del parallax, la primera rampa, la caída a la lava
y, tras el fin de partida, el nivel cargado de nuevo.
"""
import sys
import time

import emu
import propuesta_w3 as pw
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/w3"
FOTO = "output/w3/w3.png"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def byte(nombre):
    return emu.ram(Y.DBG[nombre], 1)[0]


def fondo(y):
    """El color de la pantalla en (2, y) de la pantalla."""
    import zlib
    import struct
    emu.pantalla(FOTO)
    d = open(FOTO, "rb").read()
    i, idat = 8, b""
    while i < len(d):
        n = struct.unpack(">I", d[i:i + 4])[0]
        if d[i + 4:i + 8] == b"IDAT":
            idat += d[i + 8:i + 8 + n]
        if d[i + 4:i + 8] == b"IHDR":
            w, _h, _bd, ct = struct.unpack(">IIBB", d[i + 8:i + 18])
        i += 12 + n
    r, bpp = zlib.decompress(idat), {2: 3, 6: 4}[ct]
    paso, antes = w * bpp, bytearray(w * bpp)
    for fila in range(y + 1):
        f, linea = r[fila * (paso + 1)], bytearray(r[fila * (paso + 1) + 1:(fila + 1) * (paso + 1)])
        for x in range(paso):
            a = linea[x - bpp] if x >= bpp else 0
            b, c = antes[x], antes[x - bpp] if x >= bpp else 0
            if f == 1:
                linea[x] = (linea[x] + a) & 255
            elif f == 2:
                linea[x] = (linea[x] + b) & 255
            elif f == 3:
                linea[x] = (linea[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                linea[x] = (linea[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        antes = linea
    return tuple(antes[2 * bpp:2 * bpp + 3])


def cielo_bien():
    malas = []
    for y in (52, 140, 150, 170, 190):
        v = pw.cielo(y)
        debe = tuple(((v >> s) & 15) * 17 for s in (8, 4, 0))
        hay = fondo(y)
        if max(abs(a - b) for a, b in zip(hay, debe)) > 8:
            malas.append((y, hay, debe))
    return malas


Y.carga(DIR)
time.sleep(6)                   # la copia a la PSRAM, el nivel y su fundido
e = Y.hasta(lambda e: e["suelo"], 8) or Y.estado()
dice("empieza en el suelo", e["suelo"] == 1 and e["y"] + 32 == 176, (e["x"], e["y"] + 32))
dice("tres vidas", byte("y_vidas") == 3, byte("y_vidas"))
dice("el cielo, línea a línea", not cielo_bien(), cielo_bien()[:3])
dice("el HUD sobre negro", fondo(2) == (0, 0, 0), fondo(2))

alto, vidas = 999, []
emu.joy(["right"], 0)
fin = time.time() + 12
while time.time() < fin and byte("y_vidas") == 3:
    e = Y.estado()
    if e["x"] < 24 * 16 and e["suelo"]:     # (el soldado la hace saltar)
        alto = min(alto, e["y"] + 32)
    time.sleep(0.02)
emu.joy_release()
dice("sube la primera rampa hasta el rellano", alto == 128, alto)
dice("la lava quita una vida", byte("y_vidas") == 2, byte("y_vidas"))

fin = time.time() + 60
recargado = False
while time.time() < fin and not recargado:
    antes = byte("y_vidas")
    emu.joy(["right"], 0)
    while time.time() < fin and byte("y_vidas") == antes:
        time.sleep(0.05)
    emu.joy_release()
    recargado = byte("y_vidas") == 3 and antes <= 1       # (al acabar pasa por 0)
dice("fin de partida y vuelta a empezar", recargado, byte("y_vidas"))
time.sleep(4)
e = Y.hasta(lambda e: e["suelo"], 8) or Y.estado()
dice("el nivel cargado de nuevo", e["suelo"] == 1 and e["x"] < 64, (e["x"], e["y"] + 32))
dice("y el cielo sigue", not cielo_bien(), cielo_bien()[:3])
dice("sin frames tarde", byte("tarde") == 0, byte("tarde"))

sys.exit(0 if bien else 1)
