"""Genera tiles de la selva que conviene dibujar con reglas y no a mano, y
los escribe en gfx/fondo/tiles.txt (reemplaza cada bloque por su nombre):

  T_COPA_B      borde inferior de la copa, 64x16 (8x2 tiles, 4 metatiles que se
                alternan por columna): racimos de hojas que cuelgan a
                distintas alturas, para que no se note la repetición.
  T_LEJOS       tronco lejano, 16x8, se repite hacia abajo.
  T_LEJOS_ALTO  arranque de la copa del tronco lejano, 16x16: se abre en
                ramas que suben hasta la copa.

Uso: python tools/selva.py
"""
import random
import re

random.seed(7)
TEX = ["2112332112332211", "1332233223221132", "3221122332113322",
       "2213221121233221", "2123312112322312", "1233221223211233",
       "2322113332123321", "3211233221232112"]   # el relleno de T_COPA


def copa_borde():
    W, H = 64, 16
    hondo = [7] * W                       # filas con hojas en cada columna
    for cx, d, a in ((4, 15, 2), (14, 10, 4), (24, 13, 2), (33, 9, 5),
                     (44, 16, 2), (53, 11, 3), (60, 9, 2)):
        for x in range(cx - a - 2, cx + a + 3):
            k = abs(x - cx)
            v = d if k <= a else d - 2 * (k - a)
            hondo[x % W] = max(hondo[x % W], v)
    for x, d in ((9, 12), (19, 11), (29, 14), (39, 12), (49, 13)):
        hondo[x] = max(hondo[x], d)       # hojas sueltas
    g = []
    for y in range(H):
        f = ""
        for x in range(W):
            if y >= hondo[x]:
                f += "."
            elif y == hondo[x] - 1:
                # punta de la hoja: verde medio (el oscuro no se ve sobre la
                # noche de la selva)
                f += "2" if (x + y) % 4 else "1"
            elif y == hondo[x] - 2 and (x * 7 + y) % 3 == 0:
                f += "3"                  # brillo
            else:
                c = TEX[y % 8][x % 16]    # lo que cuelga, más claro
                if y >= 6 and c == "1" and (x + 2 * y) % 3:
                    c = "2"
                f += c
        g.append(f)
    return "b T_COPA_B 214 8x2 p=11", g


TRONCO = ["..211112111121..",
          "..211121111121..",
          "..212111111211..",
          "..211111211211..",
          "..211112111121..",
          "..212111112111..",
          "..211121111211..",
          "..211111211121.."]


def lejos():
    # 1 = 122, 2 = 233 (más claro, el canto con luz); el fondo es más oscuro.
    return "b T_LEJOS 138 2x1 p=3", TRONCO


def lejos_alto():
    g = ["21.....12.....12",
         ".21....21....21.",
         "..21...21...21..",
         "..21..121..21...",
         "...21.121.211...",
         "...2112111211...",
         "....211121111...",
         "...2111211111...",
         "..21111211121..."] + TRONCO[1:]
    return "b T_LEJOS_ALTO 230 2x2 p=33", g


def pon(s, cab, filas):
    nombre = cab.split()[1]
    bloque = cab + "\n" + "\n".join(filas)
    m = re.search(r"^b %s .*?(?=\n\n|\n#|\nb )" % nombre, s, re.S | re.M)
    if m:
        return s[:m.start()] + bloque + s[m.end():]
    i = s.index("\n# Pasto")
    return s[:i] + "\n" + bloque + "\n" + s[i:]


ruta = "gfx/fondo/tiles.txt"
s = open(ruta, encoding="utf-8").read()
for cab, filas in (copa_borde(), lejos(), lejos_alto()):
    assert all(len(f) == len(filas[0]) for f in filas), cab
    s = pon(s, cab, filas)
open(ruta, "w", encoding="utf-8").write(s)
