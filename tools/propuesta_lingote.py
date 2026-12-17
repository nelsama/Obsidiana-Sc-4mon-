"""Propuesta: el lingote del gancho del 3-2 (2026-12-17). No se usa en el build.

Uso: python tools/propuesta_lingote.py carpeta
El actual parecía un caramelo (extremos retorcidos). Tres opciones de 24 x 8, con la paleta
s6 (E50 FC3 FFB) y el eslabón de la cadena (s1): A lingote trapezoidal al rojo con grietas, B con
pinchos arriba y abajo, C losa de metal con gotas de metal fundido. Escribe lingote.png.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402

S6 = (0xE50, 0xFC3, 0xFFB)
S1 = (0x211, 0x863, 0xDB6)
FONDO = 0x200
ESLABON = ["00032000", "00300200", "00300200", "00032000", "00021000", "00021000", "00021000", "00032000"]


def vacio():
    return [["0"] * 24 for _ in range(8)]


def actual():
    f = (".....3333333333333......", "3...333333333333333....3", ".32.222222222222222..23.",
         "..3322222222222222223...", ".32.222222222222222..23.", "3...111111111111111....3",
         "....111111111111111.....", "........................")
    return [list(x.replace(".", "0")) for x in f]


def trapecio():
    g = vacio()
    anchos = {1: (3, 20), 2: (2, 21), 3: (1, 22), 4: (1, 22), 5: (0, 23), 6: (0, 23)}
    for r, (a, b) in anchos.items():
        for x in range(a, b + 1):
            g[r][x] = "3" if r == 1 else ("2" if r < 5 else "1")
        g[r][a] = "1" if r > 1 else "2"
        g[r][b] = "1" if r > 1 else "2"
    for x in range(5, 19):                       # el brillo del centro y las grietas del calor
        g[2][x] = "3"
    for x, y in ((6, 3), (7, 4), (8, 4), (13, 3), (14, 4), (15, 4), (16, 3)):
        g[y][x] = "3"
    return g


def pinchos():
    g = vacio()
    for r in range(2, 6):
        for x in range(3, 21):
            g[r][x] = "3" if r == 2 else ("2" if r < 5 else "1")
        g[r][3] = g[r][20] = "1"
    for x in (6, 11, 12, 17):                    # pinchos arriba y abajo
        g[1][x] = "2"
        g[0][x] = "3"
        g[6][x] = "1"
        g[7][x] = "2"
    for y in (3, 4):                             # y a los lados
        g[y][1] = g[y][2] = "2"
        g[y][21] = g[y][22] = "2"
    g[3][0] = g[3][23] = "3"
    return g


def losa():
    g = vacio()
    for r in range(0, 5):
        for x in range(1, 23):
            g[r][x] = "3" if r == 0 else ("2" if r < 4 else "1")
        g[r][1] = "1" if r else "2"
        g[r][22] = "1" if r else "2"
    for x in range(4, 20):                       # veta de metal más caliente
        g[2][x] = "3" if x % 4 else "2"
    for x, largo in ((5, 3), (11, 2), (12, 3), (18, 2)):    # gotas de metal fundido
        for y in range(5, 5 + largo):
            g[y][x] = "2" if y < 4 + largo else "3"
    return g


def dibuja(img, g, x0, y0):
    for y, f in enumerate(g):
        for x, c in enumerate(f):
            if c != "0":
                img[y0 + y][x0 + x] = gfx.rgb(S6[int(c) - 1])


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    W, H = 4 * 28 + 4, 28
    img = [[gfx.rgb(FONDO)] * W for _ in range(H)]
    for k, g in enumerate((actual(), trapecio(), pinchos(), losa())):
        x0 = 4 + 28 * k
        for y in range(8):                       # el eslabón de la cadena, centrado
            for x in range(8):
                c = int(ESLABON[y][x])
                if c:
                    img[2 + y][x0 + 8 + x] = gfx.rgb(S1[c - 1])
        dibuja(img, g, x0, 10)
    gfx.png(os.path.join(carpeta, "lingote.png"), img, 8)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo3")
