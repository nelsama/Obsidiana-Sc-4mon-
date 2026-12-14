"""Propuesta de diseño del nivel 3-1, «Las rampas» (2026-12-13). No se usa en
el build.

Uso: python tools/mapa_w3l1.py [carpeta]

El nivel es una lista de piezas en columnas de 16 px. La fila es la de la cara
de arriba (8 = alto, línea 152; 11 = bajo, línea 200); la lava está en la 12.
Comprueba las reglas de salto y escribe mapa_3-1.png (4 tiras de 44 columnas).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

ANCHO = 176
# tramos de suelo: (col inicial, col final incluida, fila)
SUELO = ((0, 23, 11), (27, 34, 9), (47, 58, 11), (65, 72, 8), (76, 90, 9), (95, 118, 11),
         (125, 130, 8), (137, 137, 11), (140, 140, 11), (147, 154, 8), (167, 175, 10))
# rampas 1:2: (col inicial, col final, fila a la izquierda, fila a la derecha)
RAMPAS = ((12, 17, 11, 8), (59, 64, 11, 8), (91, 94, 9, 11), (119, 124, 11, 8),
          (131, 136, 8, 11), (141, 146, 11, 8))
ALTO = ((18, 23, 8),)                                       # el rellano tras la 1.ª rampa
CORNISAS = ((50, 55, 8), (93, 99, 8), (102, 107, 8), (110, 116, 8))   # sólo por arriba
LOSAS = ((36, 9), (40, 9), (44, 9), (157, 8), (161, 9), (157, 11), (164, 10))   # 2 cols
ENEMIGOS = (("S", 21, 8), ("S", 31, 9), ("A", 54, 8), ("A", 71, 8), ("S", 80, 9), ("S", 86, 9),
            ("P", 101, 11), ("S", 105, 8), ("P", 114, 11), ("P", 140, 11), ("A", 150, 8),
            ("S", 170, 10))
CARROS = ((69, 8, -1), (130, 8, 1), (147, 8, -1))           # salen de aquí cuesta abajo
LANZA = (75, 10)                                            # pared donde se clava para la cuenta 2
TABLON = 16                                                 # tablón roto de la 1.ª rampa
ALTARES = ((88, 9), (149, 8))
CUENTAS = ((16, 11), (74, 10), (158, 11))                   # los 3 trofeos ocultos
JADE = ((4, 11), (5, 11), (6, 11), (25, 8), (37, 8), (41, 8), (45, 8), (61, 9), (62, 9),
        (52, 7), (53, 7), (78, 8), (96, 7), (97, 7), (104, 7), (112, 7), (113, 7), (108, 10),
        (109, 10), (134, 9), (143, 9), (158, 7), (162, 8), (165, 9))
FRUTAS = ((34, 9), (113, 7), (153, 8))
PORTICO = (172, 10)
TRAMOS = ((0, "1 APRENDER LA RAMPA"), (27, "2 LOSAS Y FLECHAS"), (59, "3 EL PRIMER CARRO"),
          (91, "4 ARRIBA O ABAJO"), (125, "5 CARROS CRUZADOS"), (151, "6 LA HUIDA"))


# ------------------------------------------------------------ reglas
def superficies():
    """Columna -> filas que se pisan (losas y rampas incluidas)."""
    s = {c: set() for c in range(ANCHO)}
    for a, b, f in SUELO + ALTO + CORNISAS:
        for c in range(a, b + 1):
            s[c].add(float(f))
    for a, b, f0, f1 in RAMPAS:
        for c in range(a, b + 1):
            s[c].add(f0 + (f1 - f0) * (c - a + .5) / (b - a + 1))
    for c, f in LOSAS:
        s[c].add(float(f))
        s[c + 1].add(float(f))
    return s


def revisa():
    s = superficies()
    vistos, cola = {(1, 11.0)}, [(1, 11.0)]
    while cola:                                             # salto: 3 cols de hueco, 2 filas
        c, f = cola.pop()
        for d in range(1, 5):
            for n in (c + d, c - d):
                for g in s.get(n, ()):
                    if f - g <= 2.0 and (n, g) not in vistos:
                        vistos.add((n, g))
                        cola.append((n, g))
    llega = max(c for c, _ in vistos)
    peor = max(sum(1 for _, c, _ in ENEMIGOS if x <= c < x + 20) for x in range(ANCHO - 19))
    hueco, seguido = 0, 0
    for c in range(ANCHO):
        seguido = 0 if s[c] else seguido + 1
        hueco = max(hueco, seguido)
    sueltos = [(n, c) for n, c, f in ENEMIGOS if float(f) not in s[c]]
    faltan = [(c, f) for c, f in CUENTAS if not any(abs(f - g) <= 2 for d in (-2, -1, 0, 1, 2)
                                                    for g in s.get(c + d, ()))]
    print("se llega hasta la columna %d de %d" % (llega, ANCHO - 1))
    print("mayor hueco: %d columnas (máximo 3)" % hueco)
    print("enemigos: %d; en una pantalla: %d (máximo 3)" % (len(ENEMIGOS), peor))
    print("enemigos sin suelo: %s; cuentas sin apoyo cercano: %s" % (sueltos or "ninguno", faltan or "ninguna"))
    assert llega >= PORTICO[0] and hueco <= 3 and peor <= 3 and not sueltos


# ------------------------------------------------------------ dibujo
POR_TIRA, FILA0 = 44, 6                                     # filas 6-12
TIRA_H = 7 * 16 + 46
W = POR_TIRA * 16 + 16


def dibuja(img, t):
    c0 = t * POR_TIRA
    oy = 36 + t * TIRA_H

    def xy(c, f):
        return 8 + (c - c0) * 16, oy + int((f - FILA0) * 16)

    def caja(x0, y0, x1, y1, col):
        pm.rect(img, max(8, x0), y0, min(W - 8, x1), y1, col)

    def dentro(c, ancho=1):
        return c0 <= c < c0 + POR_TIRA

    x0, y0 = 8, oy
    for k, col in enumerate((0x312, 0x412, 0x513, 0x623, 0x723)):
        pm.rect(img, x0, y0 + k * 20, W - 8, min(y0 + 112, y0 + k * 20 + 20), col)
    for x in range(8, W - 8):                               # la lava
        pm.rect(img, x, oy + 100 + (x % 16 > 7), x + 1, oy + 104 + (x % 16 > 7), 0xFD3)
        pm.rect(img, x, oy + 104 + (x % 16 > 7), x + 1, oy + 112, 0xF61)
    for a, b, f in SUELO + ALTO:                            # basalto
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, oy + 100, 0x335)
                caja(x, y, x + 16, y + 3, 0x768)
                caja(x, y + 3, x + 1, oy + 100, 0x112)
    for a, b, f0, f1 in RAMPAS:                             # rampas con raíl
        n = (b - a + 1) * 16
        for i in range(n):
            c = a + i // 16
            if dentro(c):
                x = xy(c, f0)[0] + i % 16
                y = oy + int((f0 - FILA0) * 16 + (f1 - f0) * 16 * i / n)
                pm.rect(img, x, y, x + 1, y + 2, 0xB74)
                pm.rect(img, x, y + 2, x + 1, y + 7, 0x631 if i % 8 < 6 else 0x210)
                if i % 32 == 16:
                    pm.rect(img, x, y + 7, x + 2, oy + 100, 0x631)
    for a, b, f in CORNISAS:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, y + 8, 0x435)
                caja(x, y, x + 16, y + 2, 0xA8B)
    for c, f in LOSAS:                                      # las que se derrumban
        if dentro(c):
            x, y = xy(c, f)
            caja(x, y, x + 32, y + 9, 0x657)
            caja(x, y + 3, x + 32, y + 5, 0x953)
            for d in (9, 10, 11, 20, 21, 22):
                caja(x + d, y + d % 3, x + d + 1, y + 6 + d % 3, 0x112)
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
    for k, (c, f) in enumerate(CUENTAS):                    # los trofeos
        if dentro(c):
            x, y = xy(c, f)
            for d in range(-7, 8):
                caja(x + 8 - (7 - abs(d)), y - 11 + d, x + 9 + (7 - abs(d)), y - 10 + d, 0x6EF)
            pj.etiqueta(img, x + 5, y - 15, str(k + 1), 0x013)
    nombres = {"S": 0xC43, "P": 0xC73, "A": 0x94D}
    for n, c, f in ENEMIGOS:
        if dentro(c):
            x, y = xy(c, f)
            alto = 14 if n == "P" else 30
            caja(x + 1, y - alto, x + 15, y, 0x101)
            caja(x + 2, y - alto + 1, x + 14, y - 1, nombres[n])
            pj.etiqueta(img, x + 4, y - alto + 3, n, 0xFFF)
    if dentro(TABLON):                                      # el tablón roto
        x = xy(TABLON, 11)[0]
        pm.rect(img, x + 2, oy + 46, x + 14, oy + 58, 0x623)
        pj.etiqueta(img, x + 4, oy + 40, "!", 0x6EF)
    if dentro(LANZA[0]):
        x, y = xy(*LANZA)
        caja(x - 13, y - 1, x + 2, y + 1, 0xB74)
        caja(x - 16, y - 2, x - 11, y + 2, 0x6AC)
    for c, f, sentido in CARROS:
        if dentro(c):
            x, y = xy(c, f)
            caja(x - 4, y - 16, x + 18, y - 5, 0x89A)
            caja(x - 2, y - 19, x + 16, y - 16, 0xF61)
            for r in (0, 14):
                caja(x - 2 + r, y - 5, x + 3 + r, y, 0x123)
            punta = x - 16 if sentido < 0 else x + 30
            for d in range(6):                              # flecha: hacia donde rueda
                caja(punta - sentido * d, y - 11 - d, punta - sentido * d + 1, y - 10 + d, 0xFFF)
            caja(min(punta, punta - sentido * 11), y - 11, max(punta, punta - sentido * 11), y - 10, 0xFFF)
    if dentro(PORTICO[0]):
        x, y = xy(*PORTICO)
        caja(x, y - 40, x + 44, y, 0x953)
        caja(x + 4, y - 36, x + 40, y - 32, 0xEB5)
        caja(x + 14, y - 26, x + 30, y, 0x101)
    for c, s in TRAMOS:
        if dentro(c):
            x = 8 + (c - c0) * 16
            pm.rect(img, x, oy - 11, x + 2, oy + 100, 0xFD7)
            pj.etiqueta(img, min(x + 5, W - 8 - 8 * len(s)), oy - 11, s, 0xFD7)
    for c in range(c0, c0 + POR_TIRA, 10):
        pj.etiqueta(img, 8 + (c - c0) * 16, oy + 116, str(c), 0x99A)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    revisa()
    h = 36 + 4 * TIRA_H + 24
    img = [[gfx.rgb(0x101)] * W for _ in range(h)]
    pj.etiqueta(img, 8, 8, "3-1 LAS RAMPAS - 176 COLUMNAS", 0xFFF)
    for t in range(4):
        dibuja(img, t)
    pj.etiqueta(img, 8, h - 18, "S SOLDADO P PERRO A ARQUERO ROMBO: CUENTA VERDE: JADE ROJO: FRUTA",
                0xCCD)
    gfx.png(os.path.join(carpeta, "mapa_3-1.png"), img, 2)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/diseno_w3")
