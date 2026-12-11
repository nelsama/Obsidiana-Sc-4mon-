"""La Serpiente de piedra, versión 2 (2026-12-09): más fiera (la primera se veía
robótica e infantil). Cabeza 32x24 de perfil, mirando a la izquierda, dibujada
con polígonos y sombreada por reglas; cuerpo de placas de piedra solapadas.

Caracteres: . nada, 1 oscuro, 2 medio, 3 luz, E ojo (rojo), F colmillo (hueso),
R lengua, C grieta al rojo, I interior de la boca.
"""
import math

HUD = 24


def dentro(poli, x, y):
    """¿Está el centro del píxel (x, y) dentro del polígono?"""
    px, py, n, c = x + .5, y + .5, len(poli), False
    for k in range(n):
        x0, y0 = poli[k]
        x1, y1 = poli[(k + 1) % n]
        if (y0 > py) != (y1 > py) and px < (x1 - x0) * (py - y0) / (y1 - y0) + x0:
            c = not c
    return c


def pinta(g, poli, ch):
    for y in range(len(g)):
        for x in range(len(g[0])):
            if dentro(poli, x, y):
                g[y][x] = ch


# La cabeza cerrada: cráneo bajo y largo (hocico en cuña), arco de la ceja muy
# marcado sobre el ojo, mejilla ancha y cuello grueso a la derecha.
CRANEO = [(0, 12), (1, 10), (4, 8), (8, 7), (11, 4), (16, 2), (22, 2), (27, 4), (31, 8),
          (31, 23), (23, 23), (21, 20), (14, 19), (7, 17), (2, 15)]
CUERNOS = [[(19, 3), (21, 1), (26, 0), (31, 1), (27, 3), (23, 4)],
           [(24, 4), (27, 3), (31, 4), (31, 6), (27, 6)]]
ABIERTA_SUP = [(0, 10), (1, 8), (4, 6), (8, 5), (11, 2), (16, 1), (22, 1), (27, 3), (31, 7),
               (31, 16), (24, 15), (14, 13), (7, 12), (2, 12)]
MANDIBULA = [(24, 16), (31, 16), (31, 23), (24, 23), (12, 23), (4, 23), (0, 22), (0, 20), (4, 19),
             (12, 18), (19, 17)]
INTERIOR = [(2, 12), (14, 13), (24, 15), (24, 17), (19, 17), (12, 18), (4, 19), (1, 18)]


def cabeza(boca=0, fase=0, aturdida=False):
    """boca >= 3: abierta. Devuelve 24 filas de 32 caracteres."""
    abierta = boca >= 3
    g = [["."] * 32 for _ in range(24)]
    pinta(g, ABIERTA_SUP if abierta else CRANEO, "2")
    for c in CUERNOS:
        pinta(g, c, "2")
    if abierta:
        pinta(g, INTERIOR, "I")
        pinta(g, MANDIBULA, "2")
    base = [r[:] for r in g]

    def vacio(y, x):
        return not (0 <= y < 24 and 0 <= x < 32) or base[y][x] in (".", "I")
    for y in range(24):                                  # contorno
        for x in range(32):
            if base[y][x] == "2" and any(vacio(y + dy, x + dx) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[y][x] = "1"
    out = [r[:] for r in g]
    for y in range(24):                                  # luz arriba y escamas
        for x in range(32):
            if out[y][x] != "2":
                continue
            if y > 0 and out[y - 1][x] == "1":
                g[y][x] = "3"
            elif (x // 2 + y) % 3 == 0 and x > 10 and y > 5:
                g[y][x] = "1" if (x + y) % 5 == 0 else "2"
    # ceja pesada: una cuña oscura sobre el ojo, bajando hacia el hocico
    for x in range(8, 18):
        for y in range(5 - (x - 8) // 4 + 2, 8 - (x - 8) // 4 + 2):
            if g[y][x] in "23":
                g[y][x] = "1"
    # la cuenca: un hueco oscuro, con el ojo dentro
    oy = -2 if abierta else 0
    for y in range(8 + oy, 16 + oy):
        for x in range(8, 16):
            if g[y][x] != "." and not (x in (8, 15) and y in (8 + oy, 15 + oy))                     and not (y == 8 + oy and x in (9, 14)):
                g[y][x] = "1"
    # el ojo: rendija roja
    if aturdida:
        for x in range(10, 15):
            g[11][x] = "3"
        g[12][11] = g[12][12] = "3"
    else:
        for x, y in ((10, 11), (11, 11), (12, 10), (13, 10), (14, 9), (11, 12), (12, 12), (13, 11)):
            g[y + oy][x] = "E"
        g[11 + oy][12] = "1"
    g[10][2] = "1"                                       # la fosa nasal
    g[11][3] = "1"
    if abierta:
        def punta(x0, y0, y1, ancho):                     # colmillo que baja de y0 a y1
            for y in range(y0, y1 + 1):
                w = max(1, round(ancho * (y1 - y + 1) / (y1 - y0 + 1)))
                for x in range(x0, x0 + w):
                    g[y][x] = "F"
        punta(3, 12, 18, 3)                               # los dos colmillos de arriba
        punta(10, 13, 17, 2)
        for x0, y1 in ((6, 15), (14, 16)):                # y dos dientes de abajo
            for y in range(y1, 19 if x0 == 6 else 18):
                g[y][x0] = "F"
        for x in range(5, 20):                            # la lengua sobre la mandíbula
            g[16 + (19 - x) // 6 + 1][x] = "R"
        g[18][3] = g[19][2] = g[19][4] = "R"              # y la horquilla
    else:
        for x0 in (4, 10):                                   # colmillos que asoman sobre la mandíbula
            for y in range(16, 20 if x0 == 4 else 19):
                if g[y][x0] != ".":
                    g[y][x0] = "F"
        for x in range(2, 22):                               # la comisura
            y = 14 + (x * 4) // 21 - 1
            if 0 <= y < 24 and g[y][x] in "23":
                g[y][x] = "1"
    if aturdida and not abierta:
        for y in range(15, 21):
            g[y][5] = "R"
        g[20][4] = g[20][6] = "R"
    if fase >= 1:
        for x, y in ((24, 8), (24, 9), (25, 10), (25, 11), (26, 12), (9, 14), (10, 15), (11, 15)):
            if g[y][x] in "23":
                g[y][x] = "C"
    if fase >= 2:
        for y in range(0, 7):
            for x in range(23 + y // 2, 32):
                if y < 6 - (x % 3):
                    g[y][x] = "."
        for y in range(1, 9):
            for x in range(22 + y // 2, 26):
                if g[y][x] in "123":
                    g[y][x] = "C"
    return normaliza(g)


def normaliza(g):
    """Una paleta de sprite son 3 colores por celda de 8x8."""
    for cy in range(3):
        for cx in range(4):
            celda = [(y, x) for y in range(cy * 8, cy * 8 + 8) for x in range(cx * 8, cx * 8 + 8)]
            while len({g[y][x] for y, x in celda} - {"."}) > 3:
                for y, x in celda:
                    if g[y][x] in "3I":
                        g[y][x] = "2" if g[y][x] == "3" else "1"
                if len({g[y][x] for y, x in celda} - {"."}) > 3:
                    for y, x in celda:
                        if g[y][x] == "C":
                            g[y][x] = "1"
                    break
    return g


# --- De la cabeza a sprites de 8x8 ------------------------------------------
POSES = ((0, False), (5, False), (2, True))     # reposo, ataque (boca abierta), aturdida
FLAGS_HIERRO, FLAGS_BRONCE, FLAGS_CARMESI = 0x02, 0x01, 0x08     # (FLAGS_HIERRO: ahora el cuero rojizo, la base)
PALS = {FLAGS_HIERRO: (0x101, 0x632, 0xA64), FLAGS_BRONCE: (0x101, 0x963, 0xEC7),
        FLAGS_CARMESI: (0x101, 0x612, 0xB34)}


def sprites(g):
    """Celdas de 8x8 de la cabeza g -> [(dx, dy, FLAGS, filas)]. La piedra va en
    el hierro; los colmillos, en el bronce; el ojo, la lengua y las grietas, en
    el carmesí (el oscuro es común: el contorno no cambia)."""
    out = []
    for cy in range(3):
        for cx in range(4):
            celda = [g[y][cx * 8:cx * 8 + 8] for y in range(cy * 8, cy * 8 + 8)]
            chs = {c for f in celda for c in f} - {"."}
            if not chs:
                continue
            piedra = sum(c in "23" for f in celda for c in f)
            if chs & {"F", "E"} and not chs & {"C"}:      # el ojo y los colmillos: amarillo del bronce
                fl, mapa = FLAGS_BRONCE, {"1": 1, "I": 1, "2": 2, "3": 2, "F": 3, "E": 3, "R": 2}
            elif piedra > 14:                             # mucha piedra: sin manchones de otro color
                fl, mapa = FLAGS_HIERRO, {"1": 1, "I": 1, "2": 2, "3": 3, "E": 3, "F": 3, "R": 3, "C": 1}
            elif chs & {"R", "C"}:
                fl, mapa = FLAGS_CARMESI, {"1": 1, "I": 1, "2": 2, "3": 2, "F": 2, "R": 3, "C": 3, "E": 3}
            else:
                fl, mapa = FLAGS_HIERRO, {"1": 1, "I": 1, "2": 2, "3": 3}
            filas = ["".join("0" if c == "." else str(mapa[c]) for c in f) for f in celda]
            out.append((cx * 8, cy * 8 + HUD, fl, filas))
    return out


def cuadros_script():
    """Los 9 cuadros tal como los dibuja este script: pose * 3 + fase."""
    return [sprites(cabeza(boca, fase, at)) for boca, at in POSES for fase in range(3)]


MAT = {"b": FLAGS_BRONCE, "l": FLAGS_HIERRO, "r": FLAGS_CARMESI}     # material -> FLAGS
INV_MAT = {v: k for k, v in MAT.items()}


def lee_retoque():
    """{k: {(x, y): (material, filas)}} de gfx/objetos/SERP.txt (lo crea tools/exportar_serpiente.py
    y lo retoca el editor): cuadro SERP_k de 32x24 y, en su línea `#=`, el material de cada
    baldosa de 8x8 (x,y,material). None si no existe."""
    import os
    import re
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "objetos", "SERP.txt")
    if not os.path.isfile(ruta):
        return None
    ls = [l.rstrip("\r\n") for l in open(ruta, encoding="utf-8")]
    out, i = {}, 0
    while i < len(ls):
        m = re.match(r"^parte\s+SERP_(\d+)\s+(\d+)x(\d+)\s*(#.*)?$", ls[i])
        if not m:
            i += 1
            continue
        w, h = int(m[2]), int(m[3])
        filas = [l.replace(".", "0") for l in ls[i + 1:i + 1 + h]]
        assert len(filas) == h and all(len(f) == w and set(f) <= set("0123") for f in filas), \
            "SERP.txt: bloque SERP_%s mal formado" % m[1]
        mats = {}
        for t in (m[4] or "").split("#=", 1)[-1].split():
            x, y, k = t.rstrip("!").split(",")
            mats[(int(x), int(y))] = k
        out[int(m[1])] = (filas, mats)
        i += 1 + h
    return out


def cuadros():
    """Los 9 cuadros: pose * 3 + fase. Los de gfx/objetos/SERP.txt sustituyen a los del script."""
    base = cuadros_script()
    ret = lee_retoque()
    if not ret:
        return base
    for k, (filas, mats) in ret.items():
        c = []
        for cy in range(3):
            for cx in range(4):
                celda = [f[cx * 8:cx * 8 + 8] for f in filas[cy * 8:cy * 8 + 8]]
                if any(ch != "0" for f in celda for ch in f):
                    c.append((cx * 8, cy * 8 + HUD, MAT[mats.get((cx * 8, cy * 8), "l")], celda))
        base[k] = c
    return base


# --- El cuerpo: placas de piedra solapadas (8x8, se dibujan al doble) ---------
PLACA = ("...11...",
         "..1331..",
         ".133321.",
         "13332221",
         "12322221",
         "12222211",
         ".122211.",
         "..1111..")
PLACA_B = ("...11...",
           "..1231..",
           ".123221.",
           "12322221",
           "12222221",
           "12222211",
           ".122211.",
           "..1111..")
COLA = ("........",
        "...11...",
        "..1321..",
        ".132221.",
        ".122221.",
        ".122211.",
        "..1111..",
        "........")


def cuerpo_patrones():
    """Los 3 patrones del cuerpo (8 cadenas de índices 0-3): placa clara, placa
    oscura (se alternan) y la punta de la cola (más pequeña)."""
    return [[r.replace(".", "0") for r in p] for p in (PLACA, PLACA_B, COLA)]


POLVO = (("..2332..", ".233332.", "23333332", "23333332", "23333332", "23333332", ".233332.", "..2222.."),
         ("..2..2..", ".2.33.2.", "2.3333.2", "23333332", "2.3333.2", ".2.33.2.", "..2..2..", "2..22..2"))


def polvo_patrones():
    """El polvo del impacto (8x8, al doble, en el bronce): una nube y otra más abierta y rala."""
    return [[r.replace(".", "0") for r in p] for p in POLVO]


def cuerpo_filas():
    return cuerpo_patrones()[0]
