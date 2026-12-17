"""Propuesta de diseño del nivel 3-4, «La colada» (2026-12-13). No se usa en el
build.

Uso: python tools/mapa_w3l4.py [carpeta]

Cornisas sobre el río de lava, balsas y dos tramos en los que la lava sube.
Comprueba las reglas de salto, que las subidas dejen paso y el reparto de
enemigos, y escribe mapa_3-4.png (4 tiras de 45 columnas).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

ANCHO = 180
# cornisas de basalto: (col inicial, col final incluida, fila)
SUELO = ((0, 14, 10), (17, 23, 9), (26, 30, 10), (41, 42, 11), (53, 58, 10), (60, 66, 10),
         (69, 73, 9), (76, 79, 8), (82, 85, 7), (88, 95, 7), (98, 108, 9), (111, 118, 10),
         (121, 129, 9), (130, 135, 10), (138, 141, 9), (144, 148, 8), (151, 153, 7),
         (156, 160, 6), (162, 179, 7))
REPISAS = ((80, 82, 6), (113, 115, 7))                  # sólo por arriba (la de 80 estaba en la 4: la cuenta no se veía)
CADENAS = ((83, 6, 7), (116, 7, 10))                    # (col, fila de la repisa a la que llega, fila del suelo)
# La cadena se dibuja desde 2 filas más arriba que su repisa: al trepar, la cabeza llega al final de la
# cadena y los pies quedan 30 px más abajo; así los pies quedan a la altura de la repisa y Yara pasa a ella
# (2026-12-17: con la cadena acabando en la fila de la repisa no podía subir).
BALSAS = ((33, 34, 11), (37, 38, 11), (45, 46, 11), (49, 50, 11))   # balsas fijas y hundibles (2 cols; 2026-12-16)
RIO = (29, 54)                                          # donde la lava descansa en la línea 205 (las balsas flotan sobre ella)
# la lava sube: (col que la dispara, col donde acaba, fila al final)
SUBIDAS = ((60, 90, 8), (135, 163, 7))
# tras la primera subida la lava BAJA a su fondo entre las columnas 90 y 95: antes seguía alta
# (fila 8) hasta la 95 y quemaba a Yara al caer sobre la copa de la 99 (2026-12-17)
BAJADA = (90, 95)
LAVA = 12
CALDEROS = (105, 112, 123)                              # columna del chorro (el caldero cuelga sobre ella y la anterior; la 112, junto a la repisa de la cuenta)
ENEMIGOS = (("S", 9, 10), ("P", 19, 9), ("S", 28, 10), ("A", 42, 11), ("L", 56, 10),
            ("E", 71, 9), ("S", 90, 7), ("P", 93, 7), ("L", 102, 9), ("L", 115, 10),
            ("E", 126, 9), ("P", 133, 10), ("P", 158, 6), ("E", 168, 7), ("E", 174, 7))
MURCIELAGOS = ((36, 7), (48, 8), (78, 5), (148, 5))
ALTARES = ((55, 10), (99, 9), (128, 9))
CUENTAS = ((36, 9), (80, 6), (113, 7))                  # (col, fila de la repisa o del suelo: la cuenta, encima)
JADE = ((5, 10), (6, 10), (20, 8), (21, 8), (33, 9), (39, 9), (45, 9), (50, 9), (62, 9),
        (71, 7), (77, 6), (84, 5), (92, 6), (101, 7), (109, 8), (120, 7), (132, 8),
        (140, 7), (146, 6), (152, 5), (165, 6), (166, 6))
FRUTAS = ((24, 8), (94, 6), (124, 8), (159, 5))
PORTICO = (176, 7)
TRAMOS = ((0, "1 LA ORILLA"), (31, "2 LAS BALSAS"), (60, "3 LA LAVA SUBE"), (98, "4 LOS CALDEROS"),
          (135, "5 LA ULTIMA SUBIDA"), (162, "6 SALIDA"))


# ------------------------------------------------------------ reglas
def superficies():
    s = {c: set() for c in range(ANCHO)}
    for a, b, f in SUELO + REPISAS + BALSAS:
        for c in range(a, b + 1):
            s[c].add(f)
    return s


def alcanzables(s):
    """Salto: hasta 3 columnas de hueco y 2 filas de subida; las cadenas trepan."""
    vistos, cola = {(1, 10)}, [(1, 10)]
    while cola:
        c, f = cola.pop()
        nuevos = [(n, g) for d in range(1, 5) for n in (c + d, c - d)
                  for g in s.get(n, ()) if f - g <= 2]
        for col, arriba, abajo in CADENAS:
            if f == abajo and abs(c - col) <= 1:
                nuevos += [(col + d, arriba) for d in range(-2, 3) if arriba in s.get(col + d, ())]
        for p in nuevos:
            if p not in vistos:
                vistos.add(p)
                cola.append(p)
    return vistos


def lava(c):
    """Fila de la lava cuando Yara va por la columna c (subiendo a su paso)."""
    for a, b, fin in SUBIDAS:
        if a <= c <= b:
            return LAVA - (LAVA - fin) * (c - a) / (b - a)
    if BAJADA[0] < c < BAJADA[1]:
        return SUBIDAS[0][2] + (LAVA - SUBIDAS[0][2]) * (c - BAJADA[0]) / (BAJADA[1] - BAJADA[0])
    return LAVA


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
    ahogadas = []                       # en una subida: tramos sin nada por encima de la lava
    for a, b, _ in SUBIDAS:
        secas = [c for c in range(a, b + 1) if any(f <= lava(c) - 1 for f in s[c])]
        ahogadas += [(x, y) for x, y in zip(secas, secas[1:]) if y - x > 4]
    gente = en_pantalla([c for n, c, _ in ENEMIGOS if n != "P"])
    todos = en_pantalla([c for _, c, _ in ENEMIGOS] + [c for c, _ in MURCIELAGOS])
    sueltos = [(n, c) for n, c, f in ENEMIGOS if f not in s[c]]
    faltan = [p for p in CUENTAS if not any((p[0] + d, p[1] + e) in v
                                            for d in (-1, 0, 1) for e in (0, 1, 2))]
    print("se llega hasta la columna %d de %d" % (llega, ANCHO - 1))
    print("mayor hueco sin apoyo: %d columnas (máximo 3)" % hueco)
    print("cortes en las subidas de lava: %s" % (ahogadas or "ninguno"))
    print("enemigos: %d; en una pantalla: %d grandes (máximo 2), %d en total (máximo 3)"
          % (len(ENEMIGOS) + len(MURCIELAGOS), gente, todos))
    print("enemigos sin suelo: %s; cuentas inalcanzables: %s" % (sueltos or "ninguno", faltan or "ninguna"))
    assert llega >= PORTICO[0] and hueco <= 3 and gente <= 2 and todos <= 3
    assert not sueltos and not faltan and not ahogadas


# ------------------------------------------------------------ dibujo
POR_TIRA, FILA0 = 45, 2                                 # filas 2-12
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

    for k, col in enumerate((0x211, 0x311, 0x421, 0x521)):
        pm.rect(img, 8, oy + k * 44, W - 8, oy + k * 44 + 44, col)
    nivel = oy + (LAVA - FILA0) * 16
    caja(8, nivel, W - 8, oy + 176, 0xF61)
    caja(8, nivel, W - 8, nivel + 3, 0xFD3)
    for a, b, f in SUELO:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, nivel + 4, 0x334)
                caja(x, y, x + 16, y + 3, 0x987)
                caja(x, y + 3, x + 1, nivel + 4, 0x112)
    for a, b, fin in SUBIDAS:                            # hasta dónde sube la lava
        for x in range((a - c0) * 16, (b - c0 + 1) * 16):
            if 0 <= x < W - 16 and x % 12 < 7:
                f = lava(c0 + x / 16)
                y = oy + int((f - FILA0) * 16)
                pm.rect(img, 8 + x, y, 9 + x, y + 3, 0xFD3)
        if dentro(a):
            pj.etiqueta(img, xy(a, 0)[0] + 6, oy + 6, "SUBE LA LAVA", 0xFD3)
    for a, b, f in REPISAS:
        for c in range(a, b + 1):
            if dentro(c):
                x, y = xy(c, f)
                caja(x, y, x + 16, y + 7, 0x667)
                caja(x, y, x + 16, y + 2, 0xAAC)
    for col, arriba, abajo in CADENAS:
        if dentro(col):
            x = xy(col, 0)[0]
            for y in range(xy(col, arriba)[1] - 8, xy(col, abajo)[1] - 4, 8):
                caja(x + 6, y, x + 10, y + 5, 0xEB5)
                caja(x + 7, y + 1, x + 9, y + 4, 0x421)
                caja(x + 7, y + 5, x + 9, y + 8, 0x964)
    for a, b, f in BALSAS:
        for c in range(a, b + 1):                        # recorrido
            if dentro(c):
                x, y = xy(c, f)
                if c % 2:
                    caja(x + 2, y + 3, x + 12, y + 4, 0xFFF)
        m = (a + b) // 2
        if dentro(m):
            x, y = xy(m, f)
            caja(x, y, x + 32, y + 9, 0x213)
            caja(x, y, x + 32, y + 3, 0x879)
    for c in CALDEROS:
        if dentro(c):
            x = xy(c, 0)[0]
            piso = next(xy(c, f)[1] for a, b, f in SUELO if a <= c <= b)
            caja(x - 8, oy + 50, x + 24, oy + 68, 0x964)
            caja(x - 8, oy + 50, x + 24, oy + 53, 0xEB5)
            caja(x + 5, oy + 68, x + 11, piso, 0xFA2)
            caja(x + 7, oy + 68, x + 9, piso, 0xFF9)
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
    nombres = {"S": 0xC43, "P": 0xC73, "A": 0x94D, "L": 0x47C, "F": 0xA34, "E": 0x796}
    for n, c, f in ENEMIGOS:
        if dentro(c):
            x, y = xy(c, f)
            alto = 14 if n == "P" else 30
            caja(x + 1, y - alto, x + 15, y, 0x101)
            caja(x + 2, y - alto + 1, x + 14, y - 1, nombres[n])
            pj.etiqueta(img, x + 4, y - alto + 3, n, 0xFFF)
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
        pj.etiqueta(img, 8 + (c - c0) * 16, oy + 180, str(c), 0x99A)


# ------------------------------------------------------------ el nivel
CABECERA = """; 3-4, «La colada» (diseño aprobado el 2026-12-13, tools/mapa_w3l4.py: este
; archivo sale de él). 13 filas de metatiles; sólo se ven las 4-12.
; # basalto (cornisa y columna), - repisa (sólo por arriba), | cadena (se trepa),
; ~ lava (mata), j jade, f fruta, x altar, E pórtico, 1 2 3 cuentas, P inicio.
; b balsa hundible (suelo invisible; el módulo pone el sprite y la quita al hundirse).
; Fase 1: sin enemigos ni calderos (se añaden en las fases siguientes).
"""


def suelo_de(c):
    """La fila de la superficie del suelo en la columna c."""
    return next(f for a, b, f in SUELO if a <= c <= b)


def escribe(ruta):
    g = [["."] * ANCHO for _ in range(13)]
    for a, b, f in SUELO:
        for c in range(a, b + 1):
            for r in range(f, 12):
                g[r][c] = "#"
    for c in range(ANCHO):
        g[12][c] = "~"
    for a, b, f in REPISAS:
        for c in range(a, b + 1):
            g[f][c] = "-"
    for a, b, f in BALSAS:              # (suelo invisible que el módulo quita al hundirse)
        for c in range(a, b + 1):
            g[f][c] = "b"
    for col, arriba, abajo in CADENAS:
        for r in range(max(4, arriba - 2), abajo):
            g[r][col] = "|"
    for k, c, f in ENEMIGOS:            # (el Forjador no está: sus puestos son de Lancero y Escudero)
        assert g[f - 1][c] == ".", (k, c, f)
        g[f - 1][c] = k.lower()
    for c, f in MURCIELAGOS:            # colgados en el aire (la fila es la del propio murciélago)
        assert g[f][c] == ".", ("m", c, f)
        g[f][c] = "m"
    cosas = [("j", JADE), ("f", FRUTAS), ("x", ALTARES)] + [(str(k + 1), (p,)) for k, p in enumerate(CUENTAS)]
    for ch, lista in cosas:
        for c, f in lista:
            r = max(4, f - 1)
            assert g[r][c] == ".", (ch, c, r, g[r][c])
            g[r][c] = ch
    for c in CALDEROS:                  # cadenas (fila 4) y caldero (fila 5); el chorro lo pone el módulo
        for r, par in ((4, "uv"), (5, "wy")):
            for k in (0, 1):
                assert g[r][c - 1 + k] == ".", (c, r, g[r][c - 1 + k])
                g[r][c - 1 + k] = par[k]
    c0, f = PORTICO
    for r in range(f - 3, f):
        for c in range(c0, c0 + 3):
            g[r][c] = "E"
    g[9][1] = "P"
    with open(ruta, "w", encoding="utf-8", newline="\n") as s:
        s.write(CABECERA + "".join("".join(f) + "\n" for f in g))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    revisa()
    h = 36 + 4 * TIRA_H + 36
    img = [[gfx.rgb(0x101)] * W for _ in range(h)]
    pj.etiqueta(img, 8, 8, "3-4 LA COLADA - 180 COLUMNAS", 0xFFF)
    for t in range(4):
        dibuja(img, t)
    pj.etiqueta(img, 8, h - 30, "S SOLDADO P PERRO A ARQUERO L LANCERO F FORJADOR E ESCUDERO", 0xCCD)
    pj.etiqueta(img, 8, h - 18, "ROMBO: CUENTA VERDE: JADE ROJO: FRUTA TRAZOS: ALTURA DE LA LAVA", 0xCCD)
    gfx.png(os.path.join(carpeta, "mapa_3-4.png"), img, 2)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--nivel"]:
        revisa()
        escribe(sys.argv[2])
        sys.exit()
    main(sys.argv[1] if len(sys.argv) > 1 else "output/diseno_w3")
