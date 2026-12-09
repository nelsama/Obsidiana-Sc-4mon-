"""La Serpiente de piedra (jefe del mundo 2) para el juego.

La cabeza (32x24, mirando a la izquierda) y el segmento del cuerpo son los de
tools/propuesta_jefe2.py (arte aprobado), sin sus dependencias de dibujo.
cuadros() da los 9 cuadros de la cabeza (3 poses x 3 fases de daño) como
sprites de 8x8: (dx, dy, FLAGS, filas), con las paletas de sprite de la escolta.
"""
import math

HUD = 24
POSES = ((0, False), (5, False), (2, True))     # reposo, ataque (boca abierta), aturdida
FLAGS_HIERRO, FLAGS_BRONCE, FLAGS_CARMESI = 0x0B, 0x01, 0x08


# --- La cabeza: 32x24, de perfil, mirando a la izquierda ---------------------
# Se construye a partir de la silueta (rangos de x por fila) y se sombrea con
# reglas: contorno oscuro, luz en el borde de arriba, escamas en la mejilla y
# el cuello. Caracteres: 1 oscuro, 2 medio, 3 luz, E ojo, F colmillo, R lengua,
# C grieta al rojo, I interior de la boca.
SUPERIOR = {3: (14, 23), 4: (10, 26), 5: (7, 28), 6: (4, 29), 7: (2, 30), 8: (1, 31),
            9: (0, 31), 10: (0, 31)}
CERRADA = {11: (0, 31), 12: (1, 31), 13: (2, 31), 14: (3, 31), 15: (4, 31),
           16: (5, 31), 17: (6, 31)}
ABIERTA = {11: (0, 31)}
MAND = {18: (4, 25), 19: (5, 27), 20: (7, 29), 21: (10, 30), 22: (14, 31)}
CUERNO = [(x, 2) for x in range(20, 26)] + [(x, 1) for x in range(23, 29)] + [(x, 0) for x in range(26, 31)]
GRIETA_A = [(22, 5), (22, 6), (23, 7), (23, 8), (24, 9), (24, 10), (25, 11)]
GRIETA_B = [(6, 8), (7, 9), (8, 9), (9, 10)]


def cabeza(boca=0, fase=0, aturdida=False):
    """32x24 caracteres. boca >= 3: abierta (con colmillos y lengua)."""
    abierta = boca >= 3
    g = [["."] * 32 for _ in range(24)]

    def fila(y, x0, x1, ch="2"):
        for x in range(x0, x1 + 1):
            g[y][x] = ch
    for y, (x0, x1) in SUPERIOR.items():
        fila(y, x0, x1)
    for x, y in CUERNO:
        g[y][x] = "2"
    for y, (x0, x1) in (ABIERTA if abierta else CERRADA).items():
        fila(y, x0, x1)
    for y in range(12 if abierta else 18, 24):          # cuello hacia el cuerpo
        fila(y, 22, 31)
    if abierta:
        for y in range(12, 18):                         # interior de la boca
            fila(y, 1, 21, "I")
        for y, (x0, x1) in MAND.items():
            fila(y, x0, x1)
    base = [r[:] for r in g]

    def vacio(y, x):
        return not (0 <= y < 24 and 0 <= x < 32) or base[y][x] in (".",)
    for y in range(24):                                 # contorno y luz
        for x in range(32):
            if base[y][x] != "2":
                continue
            if any(vacio(y + dy, x + dx) or base[y + dy][x + dx] == "I"
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[y][x] = "1"
    out = [r[:] for r in g]
    for y in range(24):
        for x in range(32):
            if out[y][x] != "2":
                continue
            if y > 0 and out[y - 1][x] in ("1", ".") and (y < 12 or abierta):
                g[y][x] = "3"
            elif y > 1 and out[y - 2][x] == "." and y < 9:
                g[y][x] = "3"
            elif x >= 16 and y >= 6 and y % 2 == 0 and (x + y) % 4 == 0:
                g[y][x] = "3"                           # escamas
    for x in range(9, 15):                              # ceja
        if g[5][x] in "23":
            g[5][x] = "1"
    if aturdida:
        for k in (11, 12, 13):
            g[6][k] = "1"
        g[7][12] = "1"
    else:
        for y in (6, 7):                                # el ojo: jade con pupila de rendija
            g[y][11], g[y][12], g[y][13] = "E", "1", "E"
    if g[9][2] in "23":
        g[9][2] = "1"                                   # fosa nasal
    if abierta:
        for y, xs in ((11, (5, 6, 7)), (12, (5, 6)), (13, (5, 6)), (14, (5, 6)), (15, (5,)), (16, (4,))):
            for x in xs:
                g[y][x] = "F"
        for y, xs in ((11, (11, 12, 13)), (12, (11, 12)), (13, (11, 12)), (14, (11,)), (15, (10,))):
            for x in xs:
                g[y][x] = "F"
        for k in range(10):                             # lengua bífida que sale hacia abajo
            g[17 + k // 3][10 - k] = "R"
        for x, y in ((0, 21), (1, 21), (0, 19), (0, 20), (2, 21), (3, 21), (2, 22), (3, 22)):
            g[y][x] = "R"
    elif aturdida:
        for y in range(12, 19):                         # lengua colgando
            g[y][2] = "R"
        g[19][1] = g[19][3] = "R"
    if fase >= 1:
        for x, y in GRIETA_A + GRIETA_B:
            if g[y][x] in "23":
                g[y][x] = "C"
    if fase >= 2:                                       # rota: falta un trozo del cráneo
        for y in range(0, 8):
            for x in range(22 + y // 2, 32):
                if y < 7 - (x % 3):
                    g[y][x] = "."
        for y in range(1, 9):
            for x in range(21 + y // 2, 25):
                if g[y][x] in "123":
                    g[y][x] = "C"
    return normaliza(g)


def normaliza(g):
    """Una paleta de sprite son 3 colores por celda de 8x8: si hay más, las
    luces se pasan al tono medio (el ojo y los colmillos mandan)."""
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


# --- Segmento de cuerpo: 8x8 al doble --------------------------------------
def segmento():
    g = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d <= 3.9:
                luz = (x - 3.5) * -.6 + (y - 3.5) * -.8
                g[y][x] = 1 if d > 3.2 else (3 if luz > 1.6 else (1 if luz < -1.8 else 2))
    for y in range(8):                                  # banda de oro del segmento
        if g[y][3]:
            g[y][3] = 6
    return g



def sprites(g):
    """Celdas de 8x8 de la cabeza g (24x32 caracteres) -> [(dx, dy, FLAGS, filas)].
    La piedra va en el hierro; el ojo y los colmillos, en el bronce; la lengua y
    las grietas al rojo, en el carmesí (el oscuro es común: el contorno no cambia)."""
    out = []
    for cy in range(3):
        for cx in range(4):
            celda = [g[y][cx * 8:cx * 8 + 8] for y in range(cy * 8, cy * 8 + 8)]
            chs = {c for f in celda for c in f} - {"."}
            if not chs:
                continue
            if chs & {"R", "C"}:
                fl, mapa = FLAGS_CARMESI, {"1": 1, "I": 1, "2": 2, "3": 2, "F": 2, "R": 3, "C": 3, "E": 3}
            elif chs & {"E", "F"}:
                fl, mapa = FLAGS_BRONCE, {"1": 1, "I": 1, "2": 2, "3": 2, "F": 3, "E": 3}
            else:
                fl, mapa = FLAGS_HIERRO, {"1": 1, "I": 1, "2": 2, "3": 3}
            filas = ["".join("0" if c == "." else str(mapa[c]) for c in f) for f in celda]
            out.append((cx * 8, cy * 8 + HUD, fl, filas))
    return out


def cuadros():
    """Los 9 cuadros: pose * 3 + fase."""
    return [sprites(cabeza(boca, fase, at)) for boca, at in POSES for fase in range(3)]


def cuerpo_filas():
    """El segmento de cuerpo (8x8, hierro): 8 cadenas de índices 0-3 (la banda
    de oro de la propuesta no cabe en la paleta: queda oscura)."""
    g = segmento()
    return ["".join(str({6: 2}.get(v, v)) for v in f) for f in g]
