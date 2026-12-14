"""Propuesta de diseño del nivel 3-2, «Las forjas» (2026-12-13). No se usa en
el build.

Uso: python tools/mapa_w3l2.py [carpeta]

Dos niveles: el suelo (fila 11) y la viga de hierro (fila 6), a la que sólo se
llega trepando por una cadena. Comprueba las reglas de salto y escribe
mapa_3-2.png (4 tiras de 44 columnas).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

ANCHO = 176
SUE, VIG = 11, 6
# los huecos del suelo son canales de metal fundido (3 columnas)
SUELO = ((0, 33, SUE), (37, 69, SUE), (73, 140, SUE), (144, 150, SUE), (154, 175, SUE))
VIGA = ((20, 26, VIG), (30, 44, VIG), (48, 66, VIG), (70, 88, VIG), (92, 108, VIG),
        (128, 140, VIG), (144, 158, VIG))
REPISA = ((54, 57, 3),)                                  # arriba del todo (cuenta 2)
CADENAS = ((31, VIG, SUE), (74, VIG, SUE), (94, VIG, SUE), (129, VIG, SUE), (58, 3, VIG))
MARTILLOS = (14, 44, 53, 134, 160)                       # columna izquierda; 3 de ancho
CHORROS = (64, 80, 87, 146)                              # crisol; el chorro, en col + 1
GANCHOS = ((33, 44), (48, 66), (92, 108), (144, 158))    # lingote que recorre ese tramo
ENEMIGOS = (("F", 22, SUE), ("F", 39, SUE), ("L", 40, VIG), ("F", 59, SUE), ("L", 62, VIG),
            ("F", 77, SUE), ("L", 84, VIG), ("L", 98, VIG), ("F", 101, SUE), ("F", 112, SUE),
            ("L", 136, VIG), ("F", 138, SUE), ("L", 152, VIG), ("F", 170, SUE))
LLAVE = (105, VIG)
REJA = 117                                               # cierra el paso: la celda
ALTARES = ((75, SUE), (124, SUE))
CUENTAS = ((15, 10), (81, 10), (21, VIG))        # (la de las bóvedas no cabía en pantalla)
JADE = ((5, 11), (6, 11), (7, 11), (27, 11), (28, 11), (36, 9), (35, 5), (37, 5), (46, 4),
        (51, 6), (61, 11), (68, 4), (71, 9), (78, 6), (82, 11), (90, 4), (96, 6), (100, 6),
        (131, 6), (142, 4), (149, 6), (152, 9), (156, 11), (166, 11), (167, 11))
FRUTAS = ((48, 11), (107, 11), (158, 6))
PORTICO = (172, SUE)
TRAMOS = ((0, "1 EL YUNQUE"), (28, "2 LA CADENA"), (62, "3 LOS CRISOLES"), (92, "4 LA CELDA"),
          (132, "5 TODO A LA VEZ"), (159, "6 SALIDA"))


# ------------------------------------------------------------ reglas
def superficies():
    s = {c: set() for c in range(ANCHO)}
    for a, b, f in SUELO + VIGA + REPISA:
        for c in range(a, b + 1):
            s[c].add(f)
    return s


def alcanzables(s, cadenas):
    """Salto: hasta 3 columnas de hueco y 2 filas de subida; las cadenas unen niveles."""
    vistos, cola = {(1, SUE)}, [(1, SUE)]
    while cola:
        c, f = cola.pop()
        nuevos = [(n, g) for d in range(1, 5) for n in (c + d, c - d)
                  for g in s.get(n, ()) if f - g <= 2]
        for col, arriba, abajo in cadenas:
            if f == abajo and abs(c - col) <= 1:
                nuevos += [(col + d, arriba) for d in range(-2, 3) if arriba in s.get(col + d, ())]
        for p in nuevos:
            if p not in vistos:
                vistos.add(p)
                cola.append(p)
    return vistos


def revisa():
    s = superficies()
    v = alcanzables(s, CADENAS)
    llega = max(c for c, _ in v)
    peor = max(sum(1 for _, c, _ in ENEMIGOS if x <= c < x + 20) for x in range(ANCHO - 19))
    canal = max(b[0] - a[1] - 1 for a, b in zip(SUELO, SUELO[1:]))
    sueltos = [(n, c) for n, c, f in ENEMIGOS if f not in s[c]]
    faltan = [p for p in CUENTAS + (LLAVE,) if not any((p[0] + d, p[1] + e) in v
                                                       for d in (-1, 0, 1) for e in (0, 1))]
    seguros = [t for t in VIGA[1:] if not any(t[0] <= c <= t[1] for _, c, f in ENEMIGOS if f == VIG)
               and not any(a <= t[1] and b >= t[0] for a, b in GANCHOS)]
    sin_cadena = any(f < 9 for _, f in alcanzables(s, ()))
    print("se llega hasta la columna %d de %d" % (llega, ANCHO - 1))
    print("canal más ancho: %d columnas (máximo 3)" % canal)
    print("enemigos: %d; en una pantalla: %d (máximo 3)" % (len(ENEMIGOS), peor))
    print("enemigos sin suelo: %s; llave o cuentas inalcanzables: %s" % (sueltos or "ninguno", faltan or "ninguna"))
    print("tramos de viga sin peligro: %s; viga alcanzable sin cadena: %s"
          % (seguros or "ninguno", "sí" if sin_cadena else "no"))
    assert llega >= PORTICO[0] and canal <= 3 and peor <= 3 and not sueltos and not faltan
    assert not seguros and not sin_cadena


# ------------------------------------------------------------ dibujo
POR_TIRA, FILA0 = 44, 2                                  # filas 2-12
TIRA_H = 11 * 16 + 44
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

    for k, col in enumerate((0x201, 0x301, 0x301, 0x412)):
        pm.rect(img, 8, oy + k * 44, W - 8, oy + k * 44 + 44, col)
    pm.rect(img, 8, oy + 144, W - 8, oy + 176, 0x201)
    for a, b, f in SUELO:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, oy + 176, 0x323)
                caja(x, y, x + 16, y + 3, 0x646)
                caja(x, y + 3, x + 1, oy + 176, 0x112)
    for (_, b, _), (a, _, _) in zip(SUELO, SUELO[1:]):   # los canales
        for c in range(b + 1, a):
            if dentro(c):
                x, y = xy(c, SUE)
                caja(x, y + 6, x + 16, oy + 176, 0xF61)
                caja(x, y + 6, x + 16, y + 9, 0xFF9)
    for a, b, f in VIGA:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, y + 8, 0x445)
                caja(x, y, x + 16, y + 2, 0x89A)
                caja(x + 4, y + 3, x + 6, y + 5, 0x89A)
    for a, b, f in REPISA:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, y + 6, 0x964)
                caja(x, y, x + 16, y + 2, 0xEB5)
    for col, arriba, abajo in CADENAS:
        if dentro(col):
            x, y0 = xy(col, arriba)
            for y in range(y0 - 8, xy(col, abajo)[1] - 4, 8):
                caja(x + 6, y, x + 10, y + 5, 0xEB5)
                caja(x + 7, y + 1, x + 9, y + 4, 0x421)
                caja(x + 7, y + 5, x + 9, y + 8, 0x964)
    for c in MARTILLOS:
        if dentro(c):
            x = xy(c, 0)[0]
            piso = oy + (SUE - FILA0) * 16
            techo = oy + (VIG - FILA0) * 16 + 8
            caja(x + 20, techo - 8, x + 28, techo + 14, 0x89A)
            caja(x + 2, techo + 14, x + 46, techo + 36, 0x964)
            caja(x + 2, techo + 14, x + 46, techo + 17, 0xEB5)
            caja(x + 2, techo + 30, x + 46, techo + 36, 0xD42)
            caja(x + 4, piso - 6, x + 44, piso, 0x964)
            for y in range(techo + 40, piso - 10, 5):    # flecha: cae
                caja(x + 23, y, x + 25, y + 3, 0xFFF)
    for c in CHORROS:
        if dentro(c):
            x = xy(c, 0)[0]
            piso = oy + (SUE - FILA0) * 16
            boca = oy + (VIG - FILA0) * 16 + 14
            caja(x + 2, boca, x + 30, boca + 16, 0x964)
            caja(x + 2, boca, x + 30, boca + 3, 0xEB5)
            caja(x + 22, boca + 16, x + 28, piso, 0xFA2)
            caja(x + 24, boca + 16, x + 26, piso, 0xFF9)
            caja(x + 14, piso - 3, x + 38, piso, 0xFA2)
    for a, b in GANCHOS:                                 # su recorrido y el lingote
        y = oy + (VIG - FILA0) * 16 - 26
        for c in range(a, b + 1):
            if dentro(c):
                x = xy(c, 0)[0]
                caja(x, y - 8, x + 9, y - 7, 0x89A)
        m = (a + b) // 2
        if dentro(m):
            x = xy(m, 0)[0]
            caja(x + 7, y - 8, x + 9, y, 0x89A)
            caja(x - 2, y, x + 18, y + 9, 0xD42)
            caja(x - 2, y, x + 18, y + 3, 0xFA4)
            for d in range(5):
                for lado, punta in ((1, x - 14), (-1, x + 29)):
                    caja(punta + lado * d, y + 4 - d, punta + lado * d + 1, y + 5 + d, 0xFFF)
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
    for c, f in (LLAVE,):
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 3, y - 16, x + 11, y - 8, 0xFD4)
            caja(x + 5, y - 14, x + 9, y - 10, 0x301)
            caja(x + 6, y - 8, x + 8, y - 1, 0xFD4)
            caja(x + 8, y - 4, x + 11, y - 2, 0xFD4)
    if dentro(REJA):
        x, y = xy(REJA, SUE)
        caja(x + 28, y - 30, x + 40, y, 0xC85)           # la cautiva
        caja(x + 29, y - 38, x + 39, y - 30, 0xA53)
        caja(x, y - 80, x + 56, y - 76, 0x89A)
        for d in range(0, 56, 9):
            caja(x + d, y - 76, x + d + 2, y, 0x89A)
    for k, (c, f) in enumerate(CUENTAS):
        if dentro(c):
            x, y = xy(c, f)
            for d in range(-7, 8):
                caja(x + 8 - (7 - abs(d)), y - 11 + d, x + 9 + (7 - abs(d)), y - 10 + d, 0x6EF)
            pj.etiqueta(img, x + 5, y - 15, str(k + 1), 0x013)
    nombres = {"F": 0xC43, "L": 0x47C}
    for n, c, f in ENEMIGOS:
        if dentro(c):
            x, y = xy(c, f)
            caja(x + 1, y - 30, x + 15, y, 0x101)
            caja(x + 2, y - 29, x + 14, y - 1, nombres[n])
            pj.etiqueta(img, x + 4, y - 27, n, 0xFFF)
    if dentro(PORTICO[0]):
        x, y = xy(*PORTICO)
        caja(x, y - 40, x + 44, y, 0x953)
        caja(x + 4, y - 36, x + 40, y - 32, 0xEB5)
        caja(x + 14, y - 26, x + 30, y, 0x101)
    for c, s in TRAMOS:
        if dentro(c):
            x = 8 + (c - c0) * 16
            pm.rect(img, x, oy - 9, x + 2, oy + 40, 0xFD7)
            pj.etiqueta(img, min(x + 5, W - 8 - 8 * len(s)), oy - 9, s, 0xFD7)
    for c in range(c0, c0 + POR_TIRA, 10):
        pj.etiqueta(img, 8 + (c - c0) * 16, oy + 180, str(c), 0x99A)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    revisa()
    h = 36 + 4 * TIRA_H + 24
    img = [[gfx.rgb(0x101)] * W for _ in range(h)]
    pj.etiqueta(img, 8, 8, "3-2 LAS FORJAS - 176 COLUMNAS, DOS NIVELES", 0xFFF)
    for t in range(4):
        dibuja(img, t)
    pj.etiqueta(img, 8, h - 18, "F FORJADOR L LANCERO ROMBO: CUENTA VERDE: JADE ROJO: FRUTA", 0xCCD)
    gfx.png(os.path.join(carpeta, "mapa_3-2.png"), img, 2)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/diseno_w3")
