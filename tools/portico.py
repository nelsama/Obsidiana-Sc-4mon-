"""Dibuja el pórtico de salida (48x48, paleta f2) y lo escribe como bloque
T_PORTAL de gfx/fondo/tiles.txt (6x6 tiles). Uso: python tools/portico.py [vista.png]
"""
import sys

W = H = 48
g = [["." for _ in range(W)] for _ in range(H)]


def pon(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        g[y][x] = c


def rect(x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            pon(x, y, c)


# Dintel: dos hiladas de piedra con un panel central y el ojo de obsidiana
rect(0, 0, 47, 13, "2")
rect(0, 0, 47, 0, "1")
rect(0, 1, 47, 1, "3")
rect(0, 7, 47, 7, "1")                  # junta entre hiladas
for x in (9, 38):
    rect(x, 2, x, 6, "1")
for x in (4, 43):
    rect(x, 8, x, 12, "1")
rect(0, 12, 47, 13, "1")                # sombra bajo el dintel
rect(0, 0, 0, 13, "1")
rect(47, 0, 47, 13, "1")
rect(14, 2, 33, 11, "1")                # panel
rect(15, 3, 32, 10, "2")
rect(15, 3, 32, 3, "3")
OJO = ["....111111....",
       "..1133333311..",
       ".133311113331.",
       "13331131113331",
       ".133311113331.",
       "..1133333311..",
       "....111111...."]
for j, f in enumerate(OJO):
    for i, c in enumerate(f):
        if c != ".":
            pon(17 + i, 4 + j, c)
for x in (2, 45):                       # remaches del dintel
    pon(x, 4, "3")
    pon(x, 10, "3")

# Pilares
for x0 in (2, 34):
    rect(x0, 14, x0 + 11, 43, "2")
    rect(x0, 14, x0, 43, "1")
    rect(x0 + 1, 14, x0 + 1, 43, "3")
    rect(x0 + 11, 14, x0 + 11, 43, "1")
    for k, y in enumerate((21, 29, 37)):
        rect(x0 + 1, y, x0 + 10, y, "1")
        jx = x0 + (5 if k % 2 == 0 else 8)
        rect(jx, y - 7 if y > 21 else 14, jx, y - 1, "1")
    for y in (17, 25, 33, 40):          # grabados
        pon(x0 + 7, y, "3")
        pon(x0 + 6, y + 1, "3")
        pon(x0 + 8, y + 1, "3")
# Hueco: oscuridad y escalones que bajan
rect(14, 14, 33, 47, "1")
rect(18, 36, 29, 36, "2")
rect(16, 40, 31, 40, "2")
rect(14, 44, 33, 44, "2")
rect(14, 45, 33, 45, "3")
# Basas de los pilares
for x0 in (0, 34):
    rect(x0, 44, x0 + 13, 47, "2")
    rect(x0, 44, x0 + 13, 44, "3")
    rect(x0, 47, x0 + 13, 47, "1")
    rect(x0, 44, x0, 47, "1")
    rect(x0 + 13, 44, x0 + 13, 47, "1")

bloque = ["b T_PORTAL 178 6x6 p=222222"] + ["".join(f) for f in g]
ruta = "gfx/fondo/tiles.txt"
s = open(ruta, encoding="utf-8").read()
cab = "# Pórtico de salida (f2), 48x48. Lo genera tools/portico.py.\n"
if "b T_PORTAL" in s:
    i = s.index(cab)
    j = s.index("\n\n", i)
    s = s[:i] + cab + "\n".join(bloque) + s[j:]
else:
    i = s.index("# ======================= HUD")
    s = s[:i] + cab + "\n".join(bloque) + "\n\n" + s[i:]
open(ruta, "w", encoding="utf-8").write(s)

if len(sys.argv) > 1:
    sys.path.insert(0, "tools")
    from gfx import png
    pal = {".": (0, 17, 17), "1": (51, 0, 17), "2": (170, 68, 51), "3": (238, 221, 187)}
    png(sys.argv[1], [[pal[c] for c in f] for f in g], 6)
