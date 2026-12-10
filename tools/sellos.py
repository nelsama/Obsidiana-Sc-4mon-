"""Dibuja los sellos de piedra, la losa de las puertas y los iconos del HUD y
los escribe en gfx/fondo/tiles.txt (reemplaza cada bloque por su nombre).

  T_SELLOS      3 sellos de 16x16 (sol, luna, serpiente): un disco con el
                símbolo tallado. Bloque de 6x2 tiles: el sello k ocupa las
                columnas 2k y 2k+1. La paleta la pone el metatile (sol f2
                cornalina, luna f0 ámbar, serpiente f1 jade). También son el
                medallón de su puerta.
  T_LOSA        losa de la puerta, 16x16: arriba y abajo del medallón; la
                misma para las tres puertas, con la paleta de su sello.
  T_SELLO_HUD   iconos de 8x8: hueco vacío (anillo en el tono medio: el oscuro
                de la tierra no se ve sobre el negro), sol, luna, serpiente.

Uso: python tools/sellos.py
"""
import math
import re

GLIFOS = {
    "sol":  ["1..1..1", ".1.1.1.", "..111..", "1111111", "..111..", ".1.1.1.", "1..1..1"],
    "luna": ["..1111.", ".11....", "11.....", "11.....", "11.....", ".11....", "..1111."],
    "serp": ["...11.1", "..1..11", "..1....", "...11..", ".....1.", "1....1.", ".1111.."],
}
MINI = {"sol": [(3, 2), (4, 2), (2, 3), (3, 3), (4, 3), (5, 3), (2, 4), (3, 4), (4, 4),
                (5, 4), (3, 5), (4, 5)],
        "luna": [(3, 2), (4, 2), (2, 3), (2, 4), (3, 5), (4, 5)],
        "serp": [(4, 2), (5, 2), (3, 3), (4, 4), (3, 5)]}


def disco(glifo, r=7.4, n=16):
    g = [["."] * n for _ in range(n)]
    c = (n - 1) / 2
    for y in range(n):
        for x in range(n):
            d = math.hypot(x - c, y - c)
            if d <= r:
                g[y][x] = "1" if d > r - 1 else ("3" if d > r - 2.2 and x + y < n - 2 else "2")
    o = (n - 7) // 2
    for y, f in enumerate(GLIFOS[glifo]):
        for x, ch in enumerate(f):
            if ch == "1":
                g[o + y][o + x] = "1"
    return ["".join(f) for f in g]


def losa():
    g = [["2"] * 16 for _ in range(16)]
    for y in range(16):
        g[y][0] = g[y][15] = "1"
        g[y][1] = "3"
    for x in range(16):
        g[0][x] = "1"
        if 0 < x < 15:
            g[1][x] = "3"
    g[8][8] = "1"
    return ["".join(f) for f in g]


def mini(glifo):
    g = [["."] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d <= 3.7:
                g[y][x] = ("1" if d > 2.8 else "2") if glifo else ("2" if d > 2.8 else ".")
    for x, y in MINI.get(glifo, []):
        g[y][x] = "3"
    return ["".join(f) for f in g]


def pon(s, cab, filas):
    nombre = cab.split()[1]
    bloque = cab + "\n" + "\n".join(filas)
    m = re.search(r"^b %s .*?(?=\n\n|\n#|\nb )" % nombre, s, re.S | re.M)
    if m:
        return s[:m.start()] + bloque + s[m.end():]
    i = s.index("# ======================= HUD")
    return s[:i] + bloque + "\n\n" + s[i:]


sellos = [disco(k) for k in ("sol", "luna", "serp")]
bloques = [
    ("b T_SELLOS 234 6x2 p=22", ["".join(s[y] for s in sellos) for y in range(16)]),
    ("b T_LOSA 246 2x2 p=22", losa()),
    ("b T_SELLO_HUD 250 4x1 p=2", ["".join(m[y] for m in (mini(None), mini("sol"), mini("luna"),
                                                            mini("serp"))) for y in range(8)]),
]
ruta = "gfx/fondo/tiles.txt"
s = open(ruta, encoding="utf-8").read()
if "# Sellos de piedra" not in s:
    i = s.index("# ======================= HUD")
    s = s[:i] + "# Sellos de piedra, losa de las puertas e iconos del HUD: tools/sellos.py.\n" + s[i:]
for cab, filas in bloques:
    s = pon(s, cab, filas)
open(ruta, "w", encoding="utf-8").write(s)
