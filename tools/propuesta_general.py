"""Propuesta: tres variantes del General, jefe del mundo 3 (2026-12-12). No se
usa en el build.

Uso: python tools/propuesta_general.py carpeta

Tamaño de juego: 32x48 (4x6 = 24 sprites de 8x8; sobran 24 de los 48) más la
Lanza. Se dibuja con formas rellenas y el sombreado sale del borde (luz arriba
a la izquierda: borde claro arriba/izquierda, oscuro abajo/derecha) y un
contorno oscuro; los detalles (ojos, dientes, manchas) se ponen a mano.
Fondo claro (vistas-fondo-claro). Escribe general_hoja.png.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

CW, CH = 40, 60
CONTORNO = 0x100


class Lienzo:
    def __init__(self):
        self.g = [[None] * CW for _ in range(CH)]

    def forma(self, celdas, pal, bisel=True):
        m = set(celdas)
        for (x, y) in m:
            if not (0 <= x < CW and 0 <= y < CH):
                continue
            c = pal[1]
            if bisel:
                if (x, y - 1) not in m or (x - 1, y) not in m:
                    c = pal[2]
                elif (x, y + 1) not in m or (x + 1, y) not in m:
                    c = pal[0]
            self.g[y][x] = c

    def punto(self, x, y, c):
        if 0 <= x < CW and 0 <= y < CH:
            self.g[y][x] = c

    def contorno(self):
        n = [fila[:] for fila in self.g]
        for y in range(CH):
            for x in range(CW):
                if self.g[y][x] is None:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < CW and 0 <= yy < CH and self.g[yy][xx] is not None:
                            n[y][x] = CONTORNO
                            break
        self.g = n


def elipse(cx, cy, rx, ry):
    return [(x, y) for y in range(int(cy - ry - 1), int(cy + ry + 2))
            for x in range(int(cx - rx - 1), int(cx + rx + 2))
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0]


def rect(x0, y0, x1, y1):
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)]


def poly(pts):
    ys = [p[1] for p in pts]
    out = []
    for y in range(min(ys), max(ys) + 1):
        xs = []
        for i in range(len(pts)):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % len(pts)]
            if ya == yb:
                continue
            if min(ya, yb) <= y + .5 < max(ya, yb):
                xs.append(xa + (y + .5 - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for a, b in zip(xs[0::2], xs[1::2]):
            out += [(x, y) for x in range(int(round(a)), int(round(b)))]
    return out


def linea(x0, y0, x1, y1, grosor=1):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    out = []
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n
        y = y0 + (y1 - y0) * k / n
        for a in range(grosor):
            for b in range(grosor):
                out.append((int(round(x)) + a, int(round(y)) + b))
    return out


BRONCE = (0x420, 0xB82, 0xFD6)
ORO = (0x630, 0xDA3, 0xFF9)
HIERRO = (0x113, 0x558, 0x9AD)
CARMESI = (0x200, 0x912, 0xD43)
CUERO = (0x210, 0x641, 0xA85)
NEGRO = (0x001, 0x224, 0x68B)          # obsidiana: reflejo frío
PIEL = (0x521, 0xB63, 0xE96)
HUESO = (0x653, 0xCB9, 0xFFD)
BRASA = 0xF62
BRASA2 = 0xFD4
JAGUAR = (0x420, 0xD82, 0xFC5)
MANCHA = 0x210
JADE = (0x041, 0x2B7, 0x8FC)


def lanza(L, x0, y0, x1, y1):
    """La Lanza de Obsidiana (asta de obsidiana y hoja ancha) de (x0,y0) a (x1,y1)."""
    L.forma(linea(x0, y0, x1, y1, 2), NEGRO, bisel=False)
    for (x, y) in linea(x0, y0, x1, y1, 1)[::3]:
        L.punto(x, y, NEGRO[2])
    dx, dy = x1 - x0, y1 - y0
    n = max(abs(dx), abs(dy))
    ux, uy = dx / n, dy / n
    px, py = -uy, ux
    pts = [(x1 - ux * 8 + px * 3, y1 - uy * 8 + py * 3), (x1 + ux * 6, y1 + uy * 6),
           (x1 - ux * 8 - px * 3, y1 - uy * 8 - py * 3), (x1 - ux * 5, y1 - uy * 5)]
    L.forma(poly([(int(round(a)), int(round(b))) for a, b in pts]), NEGRO)


def variante_a():
    """EL SOL: corpulento, máscara de bronce con corona de rayos, capa carmesí."""
    L = Lienzo()
    L.forma(poly([(24, 17), (36, 19), (38, 46), (28, 46), (26, 34)]), CARMESI)          # capa
    L.forma(rect(12, 36, 17, 47), HIERRO)                                                  # piernas
    L.forma(rect(21, 36, 26, 47), HIERRO)
    L.forma(rect(10, 45, 18, 48), BRONCE)
    L.forma(rect(20, 45, 28, 48), BRONCE)
    L.forma(poly([(10, 18), (28, 18), (27, 36), (11, 36)]), CARMESI)                       # torso
    L.forma(poly([(13, 19), (25, 19), (24, 30), (14, 30)]), BRONCE)                         # peto
    L.forma(rect(11, 32, 27, 36), ORO)                                                     # cinto
    for x in (13, 17, 21, 25):
        L.punto(x, 34, BRONCE[0])
    L.forma(poly([(11, 36), (27, 36), (28, 42), (10, 42)]), CARMESI)                       # faldón
    L.forma(elipse(8, 20, 5, 4), HIERRO)                                                   # hombreras
    L.forma(elipse(30, 20, 5, 4), HIERRO)
    for (x, y) in ((4, 17), (6, 15), (9, 14), (32, 14), (35, 15), (36, 17)):
        L.forma(rect(x, y, x + 2, y + 3), HIERRO[1:] + (HIERRO[2],))
    L.forma(poly([(4, 22), (9, 22), (8, 34), (3, 33)]), BRONCE)                            # brazos
    L.forma(poly([(29, 22), (34, 22), (35, 33), (30, 34)]), BRONCE)
    L.forma(rect(3, 33, 9, 37), CUERO)
    L.forma(rect(30, 33, 36, 37), CUERO)
    # cuello y máscara
    L.forma(rect(15, 14, 23, 19), CARMESI)
    L.forma(elipse(19, 9, 7, 8), BRONCE)
    for k, (x, h) in enumerate(((10, 6), (13, 9), (16, 11), (19, 12), (22, 11), (25, 9), (28, 6))):
        L.forma(poly([(x, 4), (x + 2, 4), (x + 1, 4 - h + 4)]), ORO)
    L.forma(rect(11, 5, 28, 7), ORO)                                                       # diadema
    L.forma(rect(13, 9, 17, 11), HIERRO[:1] * 3)                                           # ojos
    L.forma(rect(21, 9, 25, 11), HIERRO[:1] * 3)
    L.forma(rect(14, 9, 16, 11), (BRASA, BRASA, BRASA2), bisel=False)
    L.forma(rect(22, 9, 24, 11), (BRASA, BRASA, BRASA2), bisel=False)
    L.forma(rect(18, 11, 20, 15), BRONCE[:1] * 3)                                          # nariz
    L.forma(rect(14, 15, 24, 16), BRONCE[:1] * 3)                                          # boca
    for x in (15, 17, 19, 21, 23):
        L.punto(x, 16, HUESO[2])
    lanza(L, 3, 37, 11, 6)
    L.contorno()
    return L


def variante_b():
    """LA CALAVERA: alto y delgado, máscara-calavera de obsidiana, láminas de bronce."""
    L = Lienzo()
    L.forma(poly([(14, 17), (4, 22), (2, 47), (10, 47), (15, 30)]), CARMESI)               # capa rasgada
    L.forma(poly([(24, 17), (34, 22), (37, 47), (29, 47), (24, 30)]), CARMESI)
    for (x, y) in ((3, 46), (5, 45), (30, 46), (33, 45), (35, 46)):
        L.punto(x, y, 0)
    L.forma(rect(14, 36, 18, 48), HIERRO)
    L.forma(rect(21, 36, 25, 48), HIERRO)
    L.forma(rect(12, 46, 19, 48), BRONCE)
    L.forma(rect(20, 46, 27, 48), BRONCE)
    L.forma(poly([(13, 18), (26, 18), (24, 36), (15, 36)]), HIERRO)                        # torso de láminas
    for y in range(19, 34, 3):
        L.forma(rect(14 + (y - 19) // 6, y, 25 - (y - 19) // 6, y + 2), BRONCE)
    L.forma(rect(14, 34, 25, 37), ORO)
    for k in range(5):                                                                       # faldón de tiras
        L.forma(rect(14 + k * 2, 37, 15 + k * 2, 44), CUERO)
    L.forma(poly([(7, 17), (14, 16), (14, 22), (6, 23)]), NEGRO)                            # hombreras
    L.forma(poly([(25, 16), (32, 17), (33, 23), (25, 22)]), NEGRO)
    for (x, y) in ((5, 14), (8, 12), (30, 12), (33, 14)):
        L.forma(poly([(x, y + 4), (x + 3, y + 4), (x + 1, y)]), NEGRO)
    L.forma(rect(7, 23, 12, 35), BRONCE)                                                    # brazos
    L.forma(rect(27, 23, 32, 35), BRONCE)
    L.forma(rect(6, 35, 13, 39), NEGRO)
    L.forma(rect(26, 35, 33, 39), NEGRO)
    L.forma(rect(17, 14, 22, 19), HIERRO)
    L.forma(elipse(19.5, 8, 6.5, 7), NEGRO)                                                 # cráneo
    L.forma(rect(14, 12, 25, 17), NEGRO)
    L.forma(poly([(12, 3), (15, 3), (13, -1)]), NEGRO)
    L.forma(poly([(24, 3), (27, 3), (26, -1)]), NEGRO)
    L.forma(rect(14, 7, 18, 11), (0, 0, 0), bisel=False)                                    # cuencas
    L.forma(rect(21, 7, 25, 11), (0, 0, 0), bisel=False)
    L.punto(16, 9, BRASA2)
    L.punto(16, 8, BRASA)
    L.punto(23, 9, BRASA2)
    L.punto(23, 8, BRASA)
    L.forma(poly([(18, 11), (21, 11), (20, 14), (19, 14)]), (0, 0, 0), bisel=False)         # nariz
    for x in range(15, 25):                                                                  # dientes
        L.punto(x, 15, HUESO[2] if x % 2 else 0x100)
        L.punto(x, 16, HUESO[1] if x % 2 else 0x100)
    lanza(L, 36, 40, 31, 9)
    L.contorno()
    return L


def variante_c():
    """EL JAGUAR: fornido y salvaje, máscara de jaguar, piel y pinturas de guerra."""
    L = Lienzo()
    L.forma(poly([(26, 17), (37, 22), (38, 44), (30, 40), (27, 30)]), JAGUAR)                # piel a la espalda
    for (x, y) in ((30, 24), (34, 27), (31, 31), (35, 35), (32, 38)):
        L.forma(rect(x, y, x + 2, y + 2), (MANCHA,) * 3, bisel=False)
    L.forma(rect(12, 36, 17, 47), PIEL)                                                      # piernas
    L.forma(rect(21, 36, 26, 47), PIEL)
    L.forma(rect(11, 45, 18, 48), CUERO)
    L.forma(rect(20, 45, 27, 48), CUERO)
    for y in (39, 42):
        L.forma(rect(12, y, 17, y + 1), ORO, bisel=False)
        L.forma(rect(21, y, 26, y + 1), ORO, bisel=False)
    L.forma(poly([(9, 18), (29, 18), (27, 36), (11, 36)]), PIEL)                             # torso desnudo
    for (x0, y0, x1, y1) in ((13, 22, 17, 24), (21, 22, 25, 24), (14, 27, 18, 29), (20, 27, 24, 29)):
        L.forma(rect(x0, y0, x1, y1), CARMESI, bisel=False)                                   # pinturas
    L.forma(rect(18, 19, 20, 33), CARMESI, bisel=False)
    L.forma(poly([(11, 34), (27, 34), (28, 44), (10, 44)]), CARMESI)                         # paño
    L.forma(rect(11, 33, 27, 36), ORO)
    L.forma(elipse(8, 20, 5, 4), JAGUAR)                                                      # piel en hombros
    L.forma(elipse(30, 20, 5, 4), JAGUAR)
    for (x, y) in ((6, 19), (9, 21), (29, 19), (32, 21)):
        L.punto(x, y, MANCHA)
        L.punto(x + 1, y, MANCHA)
    for k in range(7):                                                                        # collar de jade
        L.punto(13 + k * 2, 19 + (3 - abs(k - 3)) // 1, JADE[2])
    L.forma(rect(4, 22, 9, 36), PIEL)                                                         # brazos
    L.forma(rect(29, 22, 34, 36), PIEL)
    L.forma(rect(3, 28, 10, 31), ORO)
    L.forma(rect(28, 28, 35, 31), ORO)
    L.forma(rect(3, 35, 10, 39), CUERO)
    L.forma(rect(28, 35, 35, 39), CUERO)
    L.forma(rect(15, 14, 23, 19), PIEL)
    L.forma(elipse(19, 9, 7, 7), ORO)                                                         # máscara de jaguar
    L.forma(poly([(11, 5), (14, 2), (16, 6)]), ORO)                                           # orejas
    L.forma(poly([(22, 6), (24, 2), (27, 5)]), ORO)
    L.punto(13, 4, MANCHA)
    L.punto(25, 4, MANCHA)
    for (x, y) in ((13, 8), (16, 5), (22, 5), (25, 8), (19, 4)):                              # manchas
        L.punto(x, y, MANCHA)
    L.forma(rect(13, 8, 17, 10), (0, 0, 0), bisel=False)                                      # ojos
    L.forma(rect(21, 8, 25, 10), (0, 0, 0), bisel=False)
    L.punto(15, 9, BRASA2)
    L.punto(23, 9, BRASA2)
    L.forma(poly([(17, 11), (22, 11), (20, 13), (19, 13)]), CARMESI, bisel=False)             # hocico
    L.forma(rect(14, 14, 25, 16), (0, 0, 0), bisel=False)                                     # boca
    for x in (14, 17, 21, 24):
        L.forma(rect(x, 14, x + 1, 18), HUESO)                                                # colmillos
    lanza(L, 36, 41, 30, 8)
    L.contorno()
    return L


MASC = (0x200, 0x753, 0xEC7)           # el bronce de la página 3 del interludio 2
MASC_OSC = (0x100, 0x432, 0x985)
RAYO = (0x200, 0x964, 0xFD9)


def variante_g(con_lanza=True):
    """EL GENERAL como en la página 3 del interludio 2: corona de cinco rayos,
    yelmo con banda, máscara de mandíbula ancha y barbilla en punta, ceño en V
    con cuencas negras y brasas, nariz, colmillos al aire, gorguera rayada,
    hombreras enormes con púas y capa carmesí."""
    L = Lienzo()
    L.forma(poly([(7, 28), (32, 28), (36, 55), (3, 55)]), CARMESI)                    # capa
    L.forma(rect(12, 47, 17, 56), HIERRO)                                              # piernas
    L.forma(rect(22, 47, 27, 56), HIERRO)
    L.forma(rect(11, 54, 18, 56), MASC_OSC)
    L.forma(rect(21, 54, 28, 56), MASC_OSC)
    L.forma(poly([(10, 29), (29, 29), (28, 48), (11, 48)]), MASC_OSC)                    # torso rayado
    for y in (31, 34, 37, 40):
        L.forma(rect(11, y, 28, y + 1), MASC, bisel=False)
    L.forma(rect(10, 45, 29, 48), CARMESI)
    L.forma(rect(10, 43, 29, 45), MASC)
    L.forma(rect(14, 27, 25, 31), MASC_OSC)                                            # gorguera
    for x in (15, 17, 19, 21, 23):
        L.punto(x, 29, MASC[0])
    for cx in (7, 32):                                                                 # hombreras
        L.forma(elipse(cx, 27, 6, 5), MASC_OSC)
        L.forma(rect(cx - 5, 28, cx + 5, 29), MASC, bisel=False)
    for (x, y) in ((3, 21), (6, 19), (9, 20)):                                         # púas
        L.forma(poly([(x, y + 4), (x + 3, y + 4), (x + 1, y)]), MASC_OSC)
    for (x, y) in ((29, 20), (32, 19), (35, 21)):
        L.forma(poly([(x, y + 4), (x + 3, y + 4), (x + 1, y)]), MASC_OSC)
    L.forma(rect(3, 32, 8, 50), MASC_OSC)                                              # brazos
    L.forma(rect(31, 32, 36, 50), MASC_OSC)
    L.forma(rect(3, 47, 8, 51), CUERO)
    L.forma(rect(31, 47, 36, 51), CUERO)
    # corona de cinco rayos que salen de detrás del yelmo
    for (ex, ey) in ((4, 9), (9, 2), (19, 0), (30, 2), (35, 9)):
        L.forma(poly([(19 - 3, 14), (19 + 3, 14), (ex + 1, ey)]), RAYO)
    L.forma(elipse(19.5, 12, 11, 6), MASC)                                             # yelmo
    L.forma(rect(8, 12, 31, 15), MASC_OSC)                                             # banda
    L.forma(rect(8, 14, 31, 15), MASC, bisel=False)
    # máscara: mandíbula ancha y cuadrada, barbilla en punta
    L.forma(poly([(9, 15), (30, 15), (31, 20), (30, 25), (26, 29), (19, 32), (13, 29), (9, 25), (8, 20)]), MASC)
    for s_ in (-1, 1):
        for i in range(10):                                                            # ceño en V
            x = 19 + s_ * (1 + i)
            y = 20 - int(i * .45)
            L.punto(x, y - 2, MASC[0])
            L.punto(x, y - 1, MASC[0])
            L.punto(x, y, MASC[2])
        for i in range(2, 10):                                                         # cuencas negras
            x = 19 + s_ * (1 + i)
            y = 20 - int(i * .45)
            L.punto(x, y + 1, 0x100)
            L.punto(x, y + 2, 0x100)
        L.punto(19 + s_ * 6, 21, BRASA)                                                # brasas
        L.punto(19 + s_ * 6, 20, BRASA2)
        L.punto(19 + s_ * 7, 21, BRASA)
    for y in range(20, 26):                                                            # nariz
        L.punto(18, y, MASC[0])
        L.punto(20, y, MASC[0])
    L.forma(rect(18, 21, 21, 22), MASC[2:] * 3, bisel=False)
    L.forma(rect(12, 26, 28, 29), (0x100,) * 3, bisel=False)                           # boca
    for x in range(13, 28):                                                            # colmillos
        L.punto(x, 26, HUESO[2] if x % 2 else HUESO[1])
        if x % 3 == 0:
            L.punto(x, 28, HUESO[2])
    for x in (13, 26):
        L.punto(x, 27, HUESO[2])
    if con_lanza:
        L.forma(rect(3, 33, 8, 36), CUERO)
        lanza(L, 4, 55, 7, 12)
    L.contorno()
    return L


OROG = (0x420, 0xC90, 0xFE6)           # oro: contorno oscuro, medio, luz
ACERO = (0x111, 0x444, 0x999)
ROJO_ = (0x200, 0x813, 0xC33)
MADERA = (0x210, 0x531, 0x863)
TEZ = (0x621, 0xE95, 0xFDB)


def variante_h(con_lanza=True):
    """EL GENERAL (diseño elegido por el usuario el 2026-12-12, reducido): yelmo
    dorado con cuernos y moño oscuro, máscara dorada de rejilla con orejas en
    punta, hombreras de acero con borde de oro, peto y faldón rojos, cinto con
    hebilla, grebas de acero con rodilleras, postura abierta. Lleva la Lanza en
    una mano y la otra abierta con un resplandor (fase 3)."""
    L = Lienzo()
    # piernas abiertas
    L.forma(poly([(12, 37), (19, 37), (16, 55), (8, 55)]), ACERO)
    L.forma(poly([(21, 37), (28, 37), (33, 55), (25, 55)]), ACERO)
    L.forma(poly([(6, 53), (16, 53), (17, 56), (5, 56)]), OROG)
    L.forma(poly([(24, 53), (34, 53), (35, 56), (23, 56)]), OROG)
    L.forma(rect(12, 38, 19, 44), ACERO)                                                # muslos
    L.forma(rect(21, 38, 28, 44), ACERO)
    L.forma(rect(12, 38, 19, 39), OROG, bisel=False)
    L.forma(rect(21, 38, 28, 39), OROG, bisel=False)
    L.forma(elipse(13, 47, 3, 3), OROG)                                                   # rodilleras
    L.forma(elipse(13, 47, 1.7, 1.7), ACERO)
    L.forma(elipse(29, 47, 3, 3), OROG)
    L.forma(elipse(29, 47, 1.7, 1.7), ACERO)
    # tronco
    L.forma(poly([(12, 22), (28, 22), (27, 35), (13, 35)]), ROJO_)                       # peto
    L.forma(rect(19, 23, 21, 34), OROG, bisel=False)
    L.forma(rect(13, 27, 27, 28), OROG, bisel=False)
    L.forma(rect(11, 34, 29, 38), ROJO_)                                                  # cinto
    L.forma(rect(11, 34, 29, 35), OROG, bisel=False)
    L.forma(rect(18, 34, 22, 38), OROG)                                                   # hebilla
    L.forma(poly([(17, 38), (23, 38), (22, 48), (21, 46), (19, 49), (18, 45)]), ROJO_)   # faldón rasgado
    # brazos y manos
    L.forma(poly([(8, 25), (13, 25), (10, 36), (5, 35)]), ACERO)                          # brazo de la lanza
    L.forma(rect(2, 33, 8, 38), TEZ)
    L.forma(poly([(27, 25), (32, 25), (38, 31), (34, 35)]), ACERO)                        # brazo libre
    L.forma(poly([(34, 30), (39, 28), (40, 34), (36, 37)]), TEZ)
    L.forma(rect(36, 31, 39, 34), (0xF90, 0xFC3, 0xFF8), bisel=False)                    # resplandor
    # hombreras: acero con anillo de oro
    for cx in (9, 31):
        L.forma(elipse(cx, 24, 5, 4), OROG)
        L.forma(elipse(cx, 24, 3.4, 2.5), ACERO)
    # cuello / gorguera
    L.forma(rect(16, 20, 24, 24), ACERO)
    # yelmo y máscara
    L.forma(elipse(20, 3, 4, 2), (0x111, 0x333, 0x666))                                    # moño
    L.forma(poly([(15, 10), (17, 12), (13, 6), (11, 2), (12, 7)]), OROG)                   # cuernos
    L.forma(poly([(25, 12), (23, 10), (28, 7), (29, 2), (27, 6)]), OROG)
    L.forma(elipse(20, 10, 6.5, 4), OROG)
    L.forma(poly([(14, 11), (26, 11), (26, 17), (23, 22), (17, 22), (14, 17)]), OROG)     # máscara
    L.forma(poly([(12, 13), (14, 12), (14, 17)]), OROG)                                    # orejas
    L.forma(poly([(28, 13), (26, 12), (26, 17)]), OROG)
    L.forma(rect(15, 13, 19, 15), (0x100,) * 3, bisel=False)                              # ojos
    L.forma(rect(21, 13, 25, 15), (0x100,) * 3, bisel=False)
    L.punto(17, 14, 0xFD8)
    L.punto(23, 14, 0xFD8)
    for y in range(15, 20):                                                                # nariz y rejilla
        L.punto(20, y, OROG[0])
    L.forma(rect(16, 18, 25, 19), OROG[:1] * 3, bisel=False)
    L.forma(rect(17, 20, 24, 21), OROG[:1] * 3, bisel=False)
    if con_lanza:
        L.forma(rect(3, 10, 6, 56), MADERA)                                               # asta
        L.forma(rect(1, 32, 8, 33), OROG, bisel=False)
        L.forma(poly([(2, 4), (6, 0), (7, 8), (6, 14), (3, 15), (1, 9)]), NEGRO)          # hoja de obsidiana
        for y in (3, 6, 9, 12):
            L.punto(3, y, NEGRO[2])
        L.forma(rect(2, 33, 8, 38), TEZ)
    L.contorno()
    return L


CABEZA = (
    "......kkkk......",
    ".....kkkkkk.....",
    ".L....kkkk....L.",
    ".LL..GggggG..LL.",
    "..LG.gLLLLg.GL..",
    "..LGGgLGGLgGGL..",
    "...GGgGLLGgGG...",
    "..GGGggggggGGG..",
    ".LGGggGGGGggGGL.",
    ".LGGeeeGGeeeGGL.",
    "..GGGyeGGeyGGG..",
    "..GGGGGgGGgGGG..",
    "...GgggggggGG...",
    "....GGGGGGGG....",
    ".....GGGGGG.....",
    "......GGGG......",
)


def cabeza_k(L, x0, y0):
    """La cabeza a mano (16x16): moño, cuernos de media luna, yelmo con banda y
    joya, máscara de rejilla con ojos y orejas."""
    col = {"k": 0x445, "G": OROG[1], "g": OROG[0], "L": OROG[2],
           "e": 0x100, "y": 0xFD8}
    for y, fila in enumerate(CABEZA):
        assert len(fila) == 16, fila
        for x, ch in enumerate(fila):
            if ch != ".":
                L.punto(x0 + x, y0 + y, col[ch])


def variante_k(con_lanza=True):
    """EL GENERAL a 32x48 (24 sprites): el diseño del usuario, reducido y pulido."""
    L = Lienzo()
    D = 2
    def R(x0, y0, x1, y1):
        return rect(x0 + D, y0, x1 + D, y1)
    def P(pts):
        return poly([(a + D, b) for a, b in pts])
    def E(cx, cy, rx, ry):
        return elipse(cx + D, cy, rx, ry)
    # piernas abiertas y botas
    L.forma(P([(11, 33), (18, 33), (15, 49), (7, 49)]), ACERO)
    L.forma(P([(19, 33), (26, 33), (30, 49), (22, 49)]), ACERO)
    L.forma(P([(5, 48), (16, 48), (17, 51), (4, 51)]), OROG)
    L.forma(P([(21, 48), (32, 48), (33, 51), (20, 51)]), OROG)
    L.forma(R(11, 34, 18, 35), OROG, bisel=False)
    L.forma(R(19, 34, 26, 35), OROG, bisel=False)
    for cx in (12, 26):                                                                  # rodilleras
        L.forma(E(cx, 42, 3, 3), OROG)
        L.forma(E(cx, 42, 1.4, 1.4), ACERO)
    # tronco
    L.forma(P([(11, 19), (25, 19), (24, 31), (12, 31)]), ROJO_)
    L.forma(R(17, 20, 19, 30), OROG, bisel=False)
    L.forma(R(12, 24, 24, 25), OROG, bisel=False)
    L.forma(R(11, 30, 25, 34), ROJO_)
    L.forma(R(11, 30, 25, 31), OROG, bisel=False)
    L.forma(R(16, 30, 20, 34), OROG)                                                     # hebilla
    L.forma(P([(15, 34), (21, 34), (20, 44), (18.5, 41), (17.5, 44)]), ROJO_)            # faldón rasgado
    # brazos y manos
    L.forma(P([(6, 22), (11, 22), (9, 32), (4, 31)]), ACERO)
    L.forma(P([(25, 22), (30, 22), (34, 27), (31, 30)]), ACERO)
    L.forma(P([(31, 26), (35, 25), (36, 31), (32, 32)]), TEZ)
    L.forma(R(33, 28, 35, 30), (0xF90, 0xFC3, 0xFF8), bisel=False)                      # resplandor
    # hombreras
    for cx in (8, 28):
        L.forma(E(cx, 21, 4.6, 3.6), OROG)
        L.forma(E(cx, 21, 2.8, 2), ACERO)
    L.forma(R(14, 17, 22, 20), ACERO)
    cabeza_k(L, 10 + D, 2)
    if con_lanza:
        L.forma(R(2, 9, 4, 51), MADERA)
        L.forma(R(0, 30, 6, 31), OROG, bisel=False)
        L.forma(P([(1, 4), (4, 0), (6, 6), (5, 13), (2, 14), (0, 8)]), NEGRO)
        for y in (3, 6, 9):
            L.punto(2 + D, y, NEGRO[2])
        L.forma(R(1, 30, 6, 34), TEZ)
    L.contorno()
    return L


def pinta(img, L, x0, y0, z=1, fondo=0xBCC, espejo=False):
    for y in range(CH):
        for x in range(CW):
            c = L.g[y][x]
            if c is None:
                continue
            xx = x0 + ((CW - 1 - x) if espejo else x) * z
            for dy in range(z):
                for dx in range(z):
                    pm.pon_libre(img, xx + dx, y0 + y * z + dy, c)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    img = pm.lienzo(260, 210, 0xBCC)
    pj.etiqueta(img, 4, 4, "EL GENERAL 32X48 (24 SPRITES)", 0x000)
    for i, con in enumerate((True, False)):
        L = variante_k(con)
        x0 = 4 + i * 128
        pinta(img, L, x0 + 40, 18, 1)                       # tamaño de juego
        pj.yara_dibuja(img, x0 + 8, 18 + 60 - 32 - 2, "QUIETA1_L")
        pinta(img, L, x0, 84, 2)                             # x2
    gfx.png(os.path.join(carpeta, "general_hoja.png"), img, 4)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_general")
