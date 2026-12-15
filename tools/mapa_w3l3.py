"""Propuesta de diseño del nivel 3-3, «Las murallas» (2026-12-13). No se usa en
el build.

Uso: python tools/mapa_w3l3.py [carpeta]
     python tools/mapa_w3l3.py --nivel niveles/w3l3.txt

Torres y puentes de cuerda sobre la lava. Comprueba las reglas de salto y el
reparto de enemigos y escribe mapa_3-3.png (4 tiras de 45 columnas).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

ANCHO = 180
# torres: (col inicial, col final incluida, fila del adarve)
TORRES = ((0, 12, 9), (24, 32, 9), (45, 52, 8), (65, 72, 9), (73, 78, 7), (97, 105, 9),
          (106, 111, 7), (125, 133, 9), (134, 140, 7), (163, 179, 9))
# puentes: (col inicial, col final, fila, ¿arde al pisarlo?)
PUENTES = ((13, 23, 10, False), (33, 44, 9, True), (53, 64, 9, False), (79, 96, 9, True),
           (112, 124, 9, False), (141, 151, 9, True), (155, 162, 9, True))
CORNISAS = ((29, 31, 7), (117, 121, 7))                 # sólo por arriba (la de 29 estaba en la 5: no se veía)
CUERDAS = ()                                            # (col, fila de arriba, de abajo): sobraba, la cornisa se salta
ENEMIGOS = (("A", 50, 8), ("E", 58, 9), ("A", 76, 7), ("E", 88, 9), ("E", 103, 9), ("A", 110, 7),
            ("E", 129, 9), ("A", 138, 7), ("E", 149, 9), ("E", 167, 9), ("A", 174, 9))
MURCIELAGOS = ((40, 7), (86, 6), (116, 6), (156, 6))
RAFAGAS = ((50, 34), (76, 60), (110, 93), (138, 118))   # (arquero, hasta qué col alcanza)
CUENTAS = ((30, 7), (92, 7), (119, 7))
ALTARES = ((68, 9), (127, 9))
JADE = ((5, 9), (6, 9), (17, 9), (18, 9), (19, 9), (37, 7), (38, 7), (48, 6), (55, 7),
        (61, 8), (62, 8), (82, 7), (83, 7), (100, 9), (108, 5), (115, 8), (116, 8), (131, 9),
        (145, 7), (146, 7), (153, 7), (158, 8), (169, 7), (170, 7))
FRUTAS = ((66, 9), (125, 9), (165, 9))
PORTICO = (176, 9)
# columnas rotas (col, fila del suelo, alto en celdas) y humo (col, fila): por delante de Yara
COLUMNAS = ((10, 9, 2), (26, 9, 3), (70, 9, 2), (98, 9, 2), (133, 9, 3), (173, 9, 3))
HUMOS = ((12, 8), (28, 8), (47, 7), (67, 7), (75, 6), (101, 7), (130, 8), (166, 8))   # sólo sobre torres (en los puentes va la soga)
TRAMOS = ((0, "1 EL PRIMER PUENTE"), (33, "2 ARDE"), (53, "3 EL ESCUDO"), (79, "4 EL PUENTE LARGO"),
          (112, "5 BAJO LAS FLECHAS"), (141, "6 LA CAIDA"))


# ------------------------------------------------------------ reglas
def superficies():
    s = {c: set() for c in range(ANCHO)}
    for t in TORRES + CORNISAS + tuple(p[:3] for p in PUENTES):
        for c in range(t[0], t[1] + 1):
            s[c].add(t[2])
    return s


def alcanzables(s):
    """Salto: hasta 3 columnas de hueco y 2 filas de subida; las cuerdas trepan."""
    vistos, cola = {(1, 9)}, [(1, 9)]
    while cola:
        c, f = cola.pop()
        nuevos = [(n, g) for d in range(1, 5) for n in (c + d, c - d)
                  for g in s.get(n, ()) if f - g <= 2]
        for col, arriba, abajo in CUERDAS:
            if f == abajo and abs(c - col) <= 1:
                nuevos += [(col + d, arriba) for d in range(-2, 3) if arriba in s.get(col + d, ())]
        for p in nuevos:
            if p not in vistos:
                vistos.add(p)
                cola.append(p)
    return vistos


def en_pantalla(cols):
    return max(sum(1 for c in cols if x <= c < x + 20) for x in range(ANCHO - 19))


def revisa():
    s = superficies()
    v = alcanzables(s)
    llega = max(c for c, _ in v)
    hueco, seguido = 0, 0
    for c in range(ANCHO):
        seguido = 0 if s[c] else seguido + 1
        hueco = max(hueco, seguido)
    gente = en_pantalla([c for _, c, _ in ENEMIGOS])
    todos = en_pantalla([c for _, c, _ in ENEMIGOS] + [c for c, _ in MURCIELAGOS])
    sueltos = [(n, c) for n, c, f in ENEMIGOS if f not in s[c]]
    faltan = [p for p in CUENTAS if not any((p[0] + d, p[1] + e) in v
                                            for d in (-1, 0, 1) for e in (0, 1, 2))]
    print("se llega hasta la columna %d de %d" % (llega, ANCHO - 1))
    print("mayor hueco: %d columnas (máximo 3)" % hueco)
    print("enemigos: %d; en una pantalla: %d de a pie (máximo 2), %d con murciélagos (máximo 3)"
          % (len(ENEMIGOS) + len(MURCIELAGOS), gente, todos))
    print("enemigos sin suelo: %s; cuentas inalcanzables: %s" % (sueltos or "ninguno", faltan or "ninguna"))
    assert llega >= PORTICO[0] and hueco <= 3 and gente <= 2 and todos <= 3 and not sueltos and not faltan


# ------------------------------------------------------------ dibujo
POR_TIRA, FILA0 = 45, 3                                 # filas 3-12
TIRA_H = 10 * 16 + 44
W = POR_TIRA * 16 + 16


def dibuja(img, t):
    c0 = t * POR_TIRA
    oy = 36 + t * TIRA_H

    def xy(c, f):
        return 8 + (c - c0) * 16, oy + (f - FILA0) * 16

    def caja(x0, y0, x1, y1, col):
        if max(8, x0) < min(W - 8, x1):
            pm.rect(img, max(8, x0), y0, min(W - 8, x1), y1, col)

    def dentro(c):
        return c0 <= c < c0 + POR_TIRA

    for k, col in enumerate((0x113, 0x124, 0x235, 0x346)):
        pm.rect(img, 8, oy + k * 40, W - 8, oy + k * 40 + 40, col)
    lava = oy + (12 - FILA0) * 16
    caja(8, lava, W - 8, oy + 160, 0xF61)
    caja(8, lava, W - 8, lava + 3, 0xFD3)
    for a, b, f in TORRES:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, oy + 160, 0x445)
                caja(x, y, x + 16, y + 3, 0x99B)
                caja(x, y + 3, x + 16, y + 6, 0x964)
                caja(x, y + 6, x + 1, oy + 160, 0x223)
    for a, b, f, arde in PUENTES:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y - 14, x + 16, y - 13, 0x964)
                for d in (0, 8):
                    caja(x + d, y, x + d + 7, y + 5, 0xC52 if arde else 0x964)
                    caja(x + d, y, x + d + 7, y + 2, 0xF93 if arde else 0xC96)
        if arde and dentro(a):                           # el fuego, desde atrás
            x, y = xy(a, f)
            for k, alto in enumerate((10, 16, 12, 18, 9, 13)):
                caja(x + k * 4, y - alto, x + k * 4 + 3, y, 0xF71)
                caja(x + k * 4 + 1, y - alto // 2, x + k * 4 + 2, y, 0xFD4)
    for a, b, f in CORNISAS:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, y + 7, 0x667)
                caja(x, y, x + 16, y + 2, 0xAAC)
    for col, arriba, abajo in CUERDAS:
        if dentro(col):
            x = xy(col, 0)[0]
            for y in range(xy(col, arriba)[1] - 8, xy(col, abajo)[1] - 4, 4):
                caja(x + 7 + (y // 4) % 2, y, x + 9 + (y // 4) % 2, y + 4, 0xC96)
    for a, hasta in RAFAGAS:                             # tres alturas de flecha
        f = next(f for n, c, f in ENEMIGOS if c == a)
        for k, dy in enumerate((-26, -16, -7)):
            for c in range(hasta + k * 2, a - 1, 3):
                if dentro(c):
                    x, y = xy(c, f)
                    caja(x + 2, y + dy, x + 12, y + dy + 1, 0xDDD)
                    caja(x, y + dy - 1, x + 3, y + dy + 2, 0xF93)
    for c, f in JADE:
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 6, y - 9, x + 10, y - 5, 0x2C7)
    for c, f in FRUTAS:
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 4, y - 10, x + 11, y - 3, 0xE33)
            caja(x + 7, y - 12, x + 9, y - 10, 0x3A2)
    for c, f in ALTARES:
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 2, y - 10, x + 14, y, 0x999)
            caja(x, y - 13, x + 16, y - 10, 0xCCC)
            caja(x + 6, y - 19, x + 10, y - 13, 0xFD4)
    nombres = {"E": 0xC43, "A": 0x94D}
    for n, c, f in ENEMIGOS:
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 1, y - 30, x + 15, y, 0x101)
            caja(x + 2, y - 29, x + 14, y - 1, nombres[n])
            if n == "E":
                caja(x - 3, y - 24, x + 2, y - 3, 0xEB5)         # el escudo, hacia Yara
            pj.etiqueta(img, x + 4, y - 27, n, 0xFFF)
    for c, f in MURCIELAGOS:
        if dentro(c):
            x, y = xy(c, f)
            for d in range(10):
                caja(x + 8 - d - 1, y + (d % 4), x + 8 - d, y + 5, 0xC35)
                caja(x + 8 + d, y + (d % 4), x + 8 + d + 1, y + 5, 0xC35)
            caja(x + 6, y + 1, x + 11, y + 8, 0x101)
    for k, (c, f) in enumerate(CUENTAS):
        if dentro(c):
            x, y = xy(c, f)
            for d in range(-7, 8):
                caja(x + 8 - (7 - abs(d)), y - 11 + d, x + 9 + (7 - abs(d)), y - 10 + d, 0x6EF)
            pj.etiqueta(img, x + 5, y - 15, str(k + 1), 0x013)
    if dentro(PORTICO[0]):
        x, y = xy(*PORTICO)
        caja(x, y - 40, x + 44, y, 0x953)
        caja(x + 4, y - 36, x + 40, y - 32, 0xEB5)
        caja(x + 14, y - 26, x + 30, y, 0x101)
    for c, s in TRAMOS:
        if dentro(c):
            x = 8 + (c - c0) * 16
            pm.rect(img, x, oy - 9, x + 2, oy + 30, 0xFD7)
            pj.etiqueta(img, min(x + 5, W - 8 - 8 * len(s)), oy - 9, s, 0xFD7)
    for c in range(c0, c0 + POR_TIRA, 10):
        pj.etiqueta(img, 8 + (c - c0) * 16, oy + 164, str(c), 0x99A)


# ------------------------------------------------------------ el nivel
CABECERA = """; 3-3, «Las murallas» (diseño aprobado el 2026-12-13, tools/mapa_w3l3.py:
; este archivo sale de él). 13 filas de metatiles; sólo se ven las 6-12.
; # torre, = puente de cuerda (sólo por arriba), % el que arde, - cornisa, | cuerda (se trepa),
; ~ lava (mata), j jade, f fruta, x altar, E pórtico, 1 2 3 cuentas, P inicio,
; a Arquero, e Escudero (sin murciélagos todavía).
"""


def escribe(ruta):
    g = [["."] * ANCHO for _ in range(13)]
    for a, b, f in TORRES:
        for c in range(a, b + 1):
            for r in range(f, 13):
                g[r][c] = "#"
    for c in range(ANCHO):
        if g[12][c] == ".":
            g[12][c] = "~"
    for a, b, f, arde in PUENTES:
        for c in range(a, b + 1):
            g[f][c] = "%" if arde else "="
    for a, b, f in CORNISAS:
        for c in range(a, b + 1):
            g[f][c] = "-"
    for col, arriba, abajo in CUERDAS:
        for r in range(arriba, abajo):
            g[r][col] = "|"
    # las cosas, encima de su superficie (en la fila 6 como mucho: es la primera
    # que se ve)
    cosas = [("j", JADE), ("f", FRUTAS), ("x", ALTARES)] + [(str(k + 1), (p,)) for k, p in enumerate(CUENTAS)]
    cosas += [("a", [(c, f) for n, c, f in ENEMIGOS if n == "A"]), ("e", [(c, f) for n, c, f in ENEMIGOS if n == "E"]),
              ("m", list(MURCIELAGOS))]
    for ch, lista in cosas:
        for c, f in lista:
            r = f if ch == "m" else max(6, f - 1)
            assert g[r][c] == ".", (ch, c, r, g[r][c])
            g[r][c] = ch
    c0, f = PORTICO
    for r in range(f - 3, f):
        for c in range(c0, c0 + 3):
            g[r][c] = "E"
    for c, f, alto in COLUMNAS:
        for r in range(f - alto, f):
            assert g[r][c] == ".", ("columna", c, r, g[r][c])
            g[r][c] = "c"
    for c, r in HUMOS:
        assert g[r][c] == "." and any(a <= c <= b for a, b, _f in TORRES), ("humo", c, r, g[r][c])
        g[r][c] = "h"
    g[8][1] = "P"
    with open(ruta, "w", encoding="utf-8", newline="\n") as s:
        s.write(CABECERA + "".join("".join(f) + "\n" for f in g))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    revisa()
    h = 36 + 4 * TIRA_H + 24
    img = [[gfx.rgb(0x101)] * W for _ in range(h)]
    pj.etiqueta(img, 8, 8, "3-3 LAS MURALLAS - 180 COLUMNAS", 0xFFF)
    for t in range(4):
        dibuja(img, t)
    pj.etiqueta(img, 8, h - 18, "E ESCUDERO A ARQUERO ROMBO: CUENTA PUENTE NARANJA: ARDE", 0xCCD)
    gfx.png(os.path.join(carpeta, "mapa_3-3.png"), img, 2)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--nivel"]:
        revisa()
        escribe(sys.argv[2])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "output/diseno_w3")
