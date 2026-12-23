"""Propuesta: interludio entre el mundo 1 y el 2 (2026-12-06). No se usa en el build.

Uso: python tools/propuesta_interludio1.py [carpeta]

Tres páginas como las de la historia del comienzo (tools/historia.py): 40x30
tiles, ilustración arriba (filas 0-14), texto abajo, FIRE. Cada página cumple
las reglas de la placa: tiles de 8x8 con 3 colores + el fondo común, 4 paletas
de fondo por página (la 2 es la del texto, la 3 sólo tiene 2 colores) y, como
mucho, 128 tiles propios (se cuentan tras quitar los repetidos). Las
animaciones son de las dos clases que ya existen: tiles que cambian por fases
(vid_anim) y colores de paleta que cambian en VBLANK.

  1. La tablilla de bronce del Cazador en primer plano: los grabados (las
     cautivas encadenadas, la serpiente, el volcán con la máscara) se
     encienden con el fuego (un color de la paleta 1 que sube).
  2. Yara de perfil junto a la hoguera, con la tablilla; las jaulas vacías
     detrás. El fuego son tiles animados y la luz en su perfil, un color.
  3. Al atardecer, la columna de cautivas y soldados con antorchas entra en
     el templo hundido; el agua corre y las antorchas tiemblan.

Además, la tablilla como objeto del juego: sprite de 16x16 que cae girando,
rebota y brilla hasta que Yara la recoge.

Escribe interludio_1.png ... _3.png, interludio_1.gif ... _3.gif,
tablilla.gif y tablilla_hoja.png.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import historia  # noqa: E402
import menu  # noqa: E402

FONDO = 0x011
W, HI = 320, 120                     # ilustración: filas de tile 0-14
TEXTOS = [
    ["En la tablilla del Cazador, el",
     "sello de la máscara. Y grabadas",
     "en el bronce, mujeres con trenza,",
     "encadenadas. Una marca por cada una."],
    ["No era la última. Su pueblo",
     "vivía, vendido al imperio.",
     "La serpiente marcaba el camino;",
     "el volcán, su final."],
    ["Las huellas de la columna se",
     "perdían en las ruinas del templo",
     "de la Serpiente. Yara apretó la",
     "azagaya y bajó hacia el agua."],
]


class Escena:
    """Ilustración en píxeles ('0'-'3') con la paleta de cada tile."""

    def __init__(self, pal):
        self.pal = [list(p) for p in pal]
        self.g = [["0"] * W for _ in range(HI)]
        self.tp = [[0] * 40 for _ in range(HI // 8)]

    def px(self, x, y, v):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < HI:
            self.g[y][x] = v

    def paleta(self, c0, f0, c1, f1, p):
        for f in range(f0, f1):
            for c in range(c0, c1):
                self.tp[f][c] = p

    def tiles(self):
        out = []
        for f in range(HI // 8):
            for c in range(40):
                t = tuple("".join(self.g[f * 8 + y][c * 8:c * 8 + 8]) for y in range(8))
                if any(r != "00000000" for r in t):
                    out.append(t)
        return out


def imagen(esc, texto):
    img = [[gfx.rgb(FONDO)] * 320 for _ in range(240)]

    def color(p, v):
        if v == 0 or (p == 3 and v == 3):
            return gfx.rgb(FONDO)
        return gfx.rgb(esc.pal[p][v - 1])
    for y in range(HI):
        for x in range(W):
            img[y][x] = color(esc.tp[y // 8][x // 8], int(esc.g[y][x]))
    pg = historia.Pagina([[0, 0, 0], [0, 0, 0], esc.pal[2], [0, 0, 0]])
    pg.texto(texto)
    for f in range(30):
        for c in range(40):
            if not pg.p[f][c]:
                continue
            n, _ = pg.p[f][c]
            filas = menu.letra(n[1]) if n[0] == "@" else pg.T[n]
            for y in range(8):
                for x in range(8):
                    v = int(filas[y][x].replace(".", "0"))
                    if v:
                        img[f * 8 + y][c * 8 + x] = gfx.rgb(esc.pal[2][v - 1])
    return img, len(pg.T)


def cuenta(fases):
    """Tiles propios: los de la fase 0 sin repetir, y los que hacen falta de
    más para las otras fases (los que cambian, guardados por fase)."""
    base = set(fases[0].tiles())
    todos = set()
    for e in fases:
        todos |= set(e.tiles())
    return len(base), len(todos) - len(base)


def mascara_a_grabado(m, x0, y0, esc):
    """Una figura incisa: el relleno en 3 y un surco en 1 alrededor."""
    h, w = len(m), len(m[0])
    for y in range(-1, h + 1):
        for x in range(-1, w + 1):
            dentro = 0 <= y < h and 0 <= x < w and m[y][x]
            if dentro:
                esc.px(x0 + x, y0 + y, "3")
            else:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy][xx]:
                        esc.px(x0 + x, y0 + y, "1")
                        break


def mascara(w, h, f):
    return [[bool(f(x + .5, y + .5)) for x in range(w)] for y in range(h)]


def cap(x, y, a, b, r):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy) <= r


# ------------------------------------------------------------ página 1
def pagina1(brillo):
    """La tablilla. brillo: color 3 de la paleta 1 (los grabados)."""
    esc = Escena([[0x210, 0x742, 0xB84],         # 0 bronce
                  [0x210, 0x742, brillo],        # 1 grabados (el 3 se enciende)
                  [0x211, 0xA86, 0xEDB],         # 2 texto
                  [0x100, 0x311, FONDO]])        # 3 resplandor del fuego
    X0, Y0, X1, Y1 = 84, 10, 236, 114            # la placa
    # resplandor: punteado alrededor (períodos de 8: tiles repetidos)
    esc.paleta(0, 0, 40, 15, 3)
    esc.paleta(X0 // 8, Y0 // 8, (X1 + 7) // 8, (Y1 + 7) // 8, 0)
    # la placa: bisel, superficie martillada, esquinas achaflanadas, remaches
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            ch = 4                               # chaflán
            if min(x - X0, X1 - 1 - x) + min(y - Y0, Y1 - 1 - y) < ch:
                continue
            borde = min(x - X0, X1 - 1 - x, y - Y0, Y1 - 1 - y)
            if borde == 0:
                v = "1"
            elif borde < 3:
                v = "3" if (x - X0 < 3 or y - Y0 < 3) and not (X1 - 1 - x < 3 or Y1 - 1 - y < 3) else "1"
            else:
                v = "2"
                if ((x % 8) * 3 + (y % 8) * 5) % 17 == 0:
                    v = "1"
                elif ((x % 8) * 5 + (y % 8) * 3) % 23 == 0:
                    v = "3"
            esc.px(x, y, v)
    for cx, cy in ((X0 + 8, Y0 + 8), (X1 - 9, Y0 + 8), (X0 + 8, Y1 - 9), (X1 - 9, Y1 - 9)):
        for y in range(-2, 3):
            for x in range(-2, 3):
                if x * x + y * y <= 5:
                    esc.px(cx + x, cy + y, "3" if x + y < 0 else ("1" if x + y > 1 else "2"))
    # el sello de la máscara, en relieve (paleta 0): óvalo con ojos rasgados
    sx, sy = 160, Y0 + 15
    for y in range(-10, 11):
        for x in range(-8, 9):
            d = (x / 8) ** 2 + (y / 10.5) ** 2
            if d <= 1:
                v = "2"
                if d > 0.72:
                    v = "3" if x + y < 0 else "1"
                if abs(y + 1) <= 1 and 2 <= abs(x) <= 6 - abs(y + 1) * 2 + 1:
                    v = "1"                      # ojos
                if y == 5 and abs(x) <= 3:
                    v = "1"                      # boca
                if x == 0 and 1 <= y <= 3:
                    v = "1"
                esc.px(sx + x, sy + y, v)
    for x in list(range(X0 + 16, sx - 13)) + list(range(sx + 13, X1 - 16)):
        esc.px(x, sy, "1")                       # líneas a los lados del sello
        esc.px(x, sy + 1, "3")
    # las cautivas: 6 figuras de 16x24, repetidas cada 16 px (mismos tiles)
    def mujer(x, y):
        return (math.hypot(x - 8, y - 3.5) < 2.5                       # cabeza
                or cap(x, y, (5.6, 3.5), (4.2, 8), .9) or cap(x, y, (4.2, 8), (4.8, 13), .8)  # trenza
                or cap(x, y, (8, 6.5), (7.6, 13), 1.5)                     # cuerpo
                or cap(x, y, (8.4, 8.5), (12.6, 11.6), .8)                 # brazos atados
                or (12 <= y <= 17 and abs(x - 7.6) <= 1.2 + (y - 12) * 0.35)  # falda
                or cap(x, y, (7, 17), (5.6, 23), .8) or cap(x, y, (8.4, 17), (10.4, 23), .8))
    m = mascara(16, 24, mujer)
    FX0, FY = 112, 40
    esc.paleta(FX0 // 8 - 1, FY // 8 - 1, (FX0 + 16 * 6) // 8 + 1, (FY + 24) // 8, 1)
    for k in range(6):
        mascara_a_grabado(m, FX0 + k * 16, FY, esc)
        for y in range(FY - 8, FY - 3):          # una marca por cabeza
            esc.px(FX0 + k * 16 + 8, y, "1")
            esc.px(FX0 + k * 16 + 9, y, "3")
    for x in range(FX0 - 6, FX0 + 16 * 6 + 2):  # la cadena, de mano a mano
        if (x % 4) in (0, 1):
            esc.px(x, FY + 11, "1")
            esc.px(x, FY + 12, "1")
        else:
            esc.px(x, FY + 11, "3" if x % 4 == 2 else "1")
            esc.px(x, FY + 12, "1")
    # la serpiente enroscada y el volcán con la máscara, unidos por un camino
    def serp(x, y):
        dx, dy = x - 14, y - 14
        r, a = math.hypot(dx, dy), math.atan2(dy, dx)
        for vuelta in range(3):
            rr = 2.2 + (a + math.pi) / (2 * math.pi) * 4.2 + vuelta * 4.2
            if abs(r - rr) < 1.3 and rr < 13:
                return True
        return math.hypot(x - 25, y - 9) < 2.6   # la cabeza, alzada
    ms = mascara(30, 28, serp)
    SX, SY = 108, 74
    esc.paleta(SX // 8 - 1, SY // 8 - 1, (SX + 32) // 8 + 1, (SY + 30) // 8 + 1, 1)
    mascara_a_grabado(ms, SX, SY, esc)

    def volc(x, y):
        if 12 <= y <= 30 and abs(x - 18) <= 3 + (y - 12) * 0.75 and not (y < 15 and abs(x - 18) < 2):
            return True
        if y < 11 and (math.hypot(x - 14, y - 7) < 3 or math.hypot(x - 21, y - 4) < 3.5
                       or math.hypot(x - 27, y - 6) < 2.5):
            return True                          # humo
        return False
    mv = mascara(36, 32, volc)
    VX, VY = 186, 72
    esc.paleta(VX // 8 - 1, VY // 8 - 1, (VX + 38) // 8 + 1, (VY + 34) // 8 + 1, 1)
    mascara_a_grabado(mv, VX, VY, esc)
    for y in range(-3, 4):                       # la máscara, en la ladera
        for x in range(-3, 4):
            if (x / 3.3) ** 2 + (y / 3.8) ** 2 <= 1:
                esc.px(VX + 18 + x, VY + 21 + y, "1" if (abs(y) < 1 and abs(x) in (1, 2)) else "2")
    for k in range(13):                          # camino de puntos
        esc.px(SX + 34 + k * 4, SY + 14 + int(2 * math.sin(k)), "3")
        esc.px(SX + 34 + k * 4 + 1, SY + 14 + int(2 * math.sin(k)), "1")
    esc.paleta(SX // 8 + 4, SY // 8 + 1, VX // 8, SY // 8 + 3, 1)
    # grietas y una esquina rota
    rnd = random.Random(3)
    x, y = X1 - 30, Y1 - 4
    for _ in range(14):
        esc.px(x, y, "1")
        x += rnd.choice((-1, 0, 1))
        y -= 1
    return esc


# ------------------------------------------------------------ página 2
def llama(x, y, fase, alto, cx, ancho0=9.0):
    """¿Píxel de llama? y desde la base hacia arriba."""
    if y < 0 or y > alto:
        return 0
    k = y / alto
    ancho = ancho0 * (1 - k) ** 0.8 + 1.4 * math.sin(y * 0.5 + fase * 1.6)
    d = abs(x - cx - 2.2 * math.sin(y * 0.33 + fase * 1.57) * k)
    if d > ancho:
        return 0
    return 3 if d < ancho * 0.45 and k < 0.7 else (2 if d < ancho * 0.8 else 1)


def yara_busto():
    """Yara de perfil, mirando a la izquierda (al fuego). Devuelve un dibujo
    de 64x80 en '.', '1' (sombra), '2' (piel con luz), '3' (filo de luz)."""
    Wb, Hb = 64, 80
    frente = {10: 27, 12: 25, 14: 24, 16: 23.5, 17: 23, 18: 23.5, 19: 24, 20: 23.5, 21: 22.5,
              22: 21, 23: 19.5, 24: 19, 25: 20.5, 26: 22, 27: 21, 28: 22, 29: 21.5, 30: 22.5,
              31: 23, 32: 23, 33: 24, 34: 26, 35: 29}

    def fx(y):
        ks = sorted(frente)
        if y <= ks[0]:
            return frente[ks[0]]
        for a, b in zip(ks, ks[1:]):
            if a <= y <= b:
                return frente[a] + (frente[b] - frente[a]) * (y - a) / (b - a)
        return frente[ks[-1]]

    def cara(x, y):
        return 10 <= y <= 35 and fx(y) <= x <= 38 or math.hypot(x - 34, y - 19) < 11.5

    def pelo(x, y):
        if math.hypot(x - 36, y - 17.5) < 12 and not (x < 33 and y > 15) and not (x < 38 and y > 26):
            return True
        return False

    def trenza(x, y):
        for k in range(9):
            cy = 24 + k * 6
            cx = 44 + 3 * math.sin(k * 0.5) + k * 0.6
            if math.hypot((x - cx) / 1.0, (y - cy) / 1.3) < 3.3 - k * 0.12:
                return 1 + (k % 2)
        return 0

    def cuello(x, y):
        return cap(x, y, (34, 30), (36, 46), 5.2)

    def torso(x, y):
        return (cap(x, y, (37, 56), (40, 92), 15) and y >= 44) or busto(x, y)

    def busto(x, y):                             # el pecho, de perfil, saliendo hacia el fuego
        return ((x - 26) / 9.8) ** 2 + ((y - 58) / 7.6) ** 2 <= 1

    def brazo(x, y):                             # (el hombro más atrás: el brazo no tapa el pecho)
        return cap(x, y, (40, 50), (35, 70), 4.2) or cap(x, y, (35, 70), (14, 63), 3.3)

    g = [["."] * Wb for _ in range(Hb)]
    cuerpo = [[cara(x + .5, y + .5) or cuello(x + .5, y + .5) or torso(x + .5, y + .5)
               for x in range(Wb)] for y in range(Hb)]
    for y in range(Hb):                          # luz desde la izquierda
        xs = [x for x in range(Wb) if cuerpo[y][x]]
        if not xs:
            continue
        xl = xs[0]
        for x in xs:
            d = x - xl
            g[y][x] = "3" if d < 1.5 else ("2" if d < 8 + (y > 40) * 3 else "1")
    for y in range(Hb):
        for x in range(Wb):
            if pelo(x + .5, y + .5):
                g[y][x] = "1"
            t = trenza(x + .5, y + .5)
            if t and g[y][x] == ".":
                g[y][x] = "1" if t == 1 else "2"
    for y in range(Hb):                          # filo de luz en el pelo
        for x in range(1, Wb):
            if g[y][x] == "1" and g[y][x - 1] == "." and y < 30:
                g[y][x] = "2"
    for x in range(26, 44):                      # la diadema de oro
        y = int(13 + (x - 26) * 0.12)
        if g[y][x] != ".":
            g[y][x] = "3"
    g[19][26] = g[19][27] = "1"                  # ojo
    g[18][26] = "1"
    g[20][28] = "1"
    for y in range(58, 67):                      # el top de cuero (cubre la mitad de abajo del pecho)
        for x in range(Wb):
            if g[y][x] in "23" and x > 18:
                g[y][x] = "1"
    for x in range(17, 34):                      # el borde de arriba del top, con un hilo de luz
        for y in range(52, 60):
            if g[y][x] != "." and g[y + 1][x] == "1" and g[y][x] in "23" and y >= 55:
                g[y][x] = "3"
                break
    # el brazo, delante: su propia luz y un surco oscuro detrás
    bm = [[brazo(x + .5, y + .5) for x in range(Wb)] for y in range(Hb)]
    for y in range(Hb):
        xs = [x for x in range(Wb) if bm[y][x]]
        if not xs:
            continue
        for x in xs:
            d = x - xs[0]
            g[y][x] = "3" if d < 1.5 else "2"
        if xs[-1] + 1 < Wb and g[y][xs[-1] + 1] != ".":
            g[y][xs[-1] + 1] = "1"
    for y in range(64, 72):                      # brazalete
        for x in range(Wb):
            if bm[y][x] and 18 <= x <= 22:
                g[y][x] = "1" if (x + y) % 3 else "3"
    # la tablilla en las manos, inclinada hacia el fuego
    for y in range(42, 66):                      # placa de 3/4: cara, canto y grabados
        for x in range(0, 20):
            u = x - (y - 42) * 0.3                # inclinada
            if 0 <= u <= 13 and 44 <= y <= 64:
                borde = u < 1 or u > 12 or y in (44, 64)
                v = "1" if borde else "2"
                if not borde and (y in (48, 49) and int(u) % 3 == 1 or y == 54 and 2 < u < 11
                                  or y in (58, 59) and 3 < u < 6):
                    v = "3"                      # los grabados brillan con el fuego
                if y == 45 and 1 <= u <= 12:
                    v = "3"
                g[y][x] = v
    return ["".join(r) for r in g]


def pagina2(fase, luz):
    esc = Escena([[0x100, 0x842, luz],           # 0 Yara y la tablilla
                  [0x301, 0xC41, 0xFC6],         # 1 fuego y suelo con luz
                  [0x211, 0xA86, 0xEDB],         # 2 texto
                  [0x102, 0x213, FONDO]])        # 3 jaulas y selva en sombra
    # selva en silueta arriba (tiles que se repiten cada 64 px)
    for y in range(0, 40):
        for x in range(W):
            xx = x % 64
            borde = 14 + 6 * math.sin(xx / 64 * 2 * math.pi) + 3 * math.sin(xx / 64 * 2 * math.pi * 3)
            if y < borde:
                esc.px(x, y, "1")
            elif y < borde + 3 and (x + y) % 2 == 0:
                esc.px(x, y, "1")
    # las jaulas: barrotes, techo y puerta abierta (paleta 3), cuerdas cortadas
    for jx, puerta in ((8, True), (232, False), (276, True)):
        for y in range(48, 104):
            for x in range(jx, jx + 40):
                if y in (48, 49, 102, 103) or (x - jx) % 8 == 0:
                    esc.px(x, y, "2" if (x - jx) % 8 == 0 and y % 8 != 3 else "1")
        if puerta:
            for y in range(56, 102):             # la puerta, abierta en ángulo
                esc.px(jx + 40 + (y - 56) // 6, y, "2")
                esc.px(jx + 46, y, "2" if y % 8 != 3 else "1")
        for y in range(40, 52):                  # cuerda cortada que cuelga
            esc.px(jx + 20, y, "2")
    # suelo
    for y in range(104, HI):
        for x in range(W):
            k = (y - 104) / 16
            if (x + 2 * y) % 4 == 0 or (k > .4 and (x + y) % 2 == 0):
                esc.px(x, y, "1")
    esc.paleta(0, 0, 40, 15, 3)
    # la hoguera: troncos y llama (tiles que cambian por fases)
    FCX, FBY = 112, 104
    esc.paleta(10, 6, 18, 15, 1)
    for y in range(48, HI):                      # el suelo con la luz del fuego
        for x in range(80, 144):
            if y >= 104:
                d = math.hypot((x - FCX) / 30, (y - 106) / 9)
                if d < .7 and (x + y) % 2 == 0:
                    esc.px(x, y, "2")
                elif d < 1.0 and (x + y) % 2 == 0 or (x + 2 * y) % 4 == 0:
                    esc.px(x, y, "1")
                else:
                    esc.px(x, y, "0")
            else:
                esc.px(x, y, "0")
    for y in range(0, 56):
        for x in range(FCX - 20, FCX + 21):
            v = llama(x, y, fase, 52, FCX, 11)
            if v:
                esc.px(x, FBY - 4 - y, str(v))
    for a, b in (((FCX - 18, FBY - 2), (FCX + 14, FBY - 8)), ((FCX - 14, FBY - 8), (FCX + 18, FBY - 2))):
        for y in range(FBY - 12, FBY + 1):
            for x in range(FCX - 22, FCX + 23):
                if cap(x + .5, y + .5, a, b, 2.4):
                    esc.px(x, y, "1")
    rnd = random.Random(fase)
    for _ in range(6):                           # chispas
        esc.px(FCX - 14 + rnd.randrange(28), FBY - 60 + rnd.randrange(16) - fase * 3, "3")
    # Yara
    b = yara_busto()
    BX, BY = 136, 40
    esc.paleta(BX // 8, BY // 8, (BX + 64) // 8, 15, 0)
    for y, f in enumerate(b):
        for x, ch in enumerate(f):
            if BY + y < HI and ch != ".":
                esc.px(BX + x, BY + y, ch)
    # en los tiles de Yara, lo que había de jaula/suelo se borra (otra paleta)
    for y in range(BY, HI):
        for x in range(BX, BX + 64):
            if b[y - BY][x - BX] == "." if y - BY < 80 else True:
                esc.px(x, y, "0" if y < 104 else ("1" if (x + y) % 3 == 0 else "0"))
    return esc


# ------------------------------------------------------------ página 3
def pagina3(fase):
    esc = Escena([[0x102, 0xA34, 0xFB5],         # 0 cielo, siluetas y antorchas
                  [0x112, 0x335, 0x668],         # 1 (libre)
                  [0x211, 0xA86, 0xEDB],         # 2 texto
                  [0x136, 0x48B, FONDO]])        # 3 agua
    HZ = 88                                      # horizonte

    def cielo(x, y):                             # degradado con punteados de período 8
        k = y / HZ
        x8 = x % 8
        if k < 0.25:
            return "1" if (x8 + 2 * y) % 4 == 0 else "0"
        if k < 0.45:
            return "1" if (x8 + y) % 2 == 0 else "0"
        if k < 0.6:
            return "2" if (x8 + 2 * y) % 4 == 0 else "1"
        if k < 0.75:
            return "2" if (x8 + y) % 2 == 0 else "1"
        if k < 0.9:
            return "3" if (x8 + 2 * y) % 4 == 0 else "2"
        return "3" if (x8 + y) % 2 == 0 else "2"
    for y in range(HZ):
        for x in range(W):
            esc.px(x, y, cielo(x, y))
    for y in range(HZ - 30, HZ):                 # el sol que se hunde
        for x in range(40, 104):
            if math.hypot(x - 72, y - HZ) < 26 and (y % 4 != 1 or y < HZ - 14):
                esc.px(x, y, "3")
    # el templo: pirámide escalonada con la cabeza de serpiente por puerta
    TX = 214
    for y in range(28, HZ):
        esc_ = (y - 28) // 10
        ancho = 22 + esc_ * 12
        for x in range(TX - ancho, TX + ancho):
            esc.px(x, y, "1")
    for y in range(18, 28):                      # el santuario de arriba
        for x in range(TX - 12, TX + 12):
            esc.px(x, y, "1")
    for x in range(TX - 16, TX + 16, 4):         # almenas
        for y in range(14, 18):
            esc.px(x, y, "1")
            esc.px(x + 1, y, "1")
    for y in range(HZ - 28, HZ):                 # la boca: la puerta con luz
        for x in range(TX - 10, TX + 10):
            if (x - TX) ** 2 / 100 + (y - HZ) ** 2 / 784 < 1:
                esc.px(x, y, "2" if (x + y) % 2 else "3")
    for k, (x0, y0) in enumerate(((TX - 14, HZ - 34), (TX + 10, HZ - 34))):
        for y in range(4):                       # ojos de la serpiente
            for x in range(4):
                esc.px(x0 + x, y0 + y, "3" if (x + y) % 3 == 0 else "2")
    for y in range(HZ - 36, HZ - 26):            # colmillos sobre la puerta
        for x in range(TX - 12, TX + 12):
            if abs((x - TX) % 6 - 3) < (HZ - 26 - y) * 0.35:
                esc.px(x, y, "1")
    # columnas rotas y palmeras en la orilla izquierda
    for cx, alto in ((172, 22), (16, 30), (190, 14)):
        for y in range(HZ - alto, HZ):
            for x in range(cx - 3, cx + 4):
                esc.px(x, y, "1")
    for px_, alto in ((282, 52), (300, 40)):
        for y in range(HZ - alto, HZ):
            esc.px(px_ + int((HZ - y) * 0.15), y, "1")
            esc.px(px_ + 1 + int((HZ - y) * 0.15), y, "1")
        tx, ty = px_ + int(alto * 0.15), HZ - alto
        for k in range(-12, 13):
            esc.px(tx + k, ty + abs(k) // 2, "1")
            esc.px(tx + k, ty + abs(k) // 2 + 1, "1")
    # la calzada y la columna: cautivas (trenza, manos atadas) y soldados con antorcha
    CY = HZ - 1
    for x in range(30, TX):
        esc.px(x, CY, "1")
        esc.px(x, CY - 1, "1")
    figuras = ["S", "C", "C", "C", "S", "C", "C", "S"]
    for k, t in enumerate(figuras):
        x0 = 44 + k * 13
        pie = CY - 2
        paso = (k + fase // 2) % 2
        a = (1.5 if paso else -1.5)
        for y in range(pie - 18, pie + 1):
            for x in range(x0 - 4, x0 + 5):
                X, Y = x + .5, y + .5 - (pie - 18)
                cx = x0 + .5
                if t == "C":                     # silueta de mujer: hombros, pecho, cintura fina, caderas y falda
                    cuerpo = (math.hypot(X - cx, Y - 2.5) < 2.3 or cap(X, Y, (cx, 4), (cx, 5.5), 1.0)
                              or (5 <= Y < 7 and abs(X - cx) < 2.9)                      # hombros
                              or ((X - cx - 1.9) / 1.9) ** 2 + ((Y - 7.3) / 1.5) ** 2 < 1   # el pecho (mira a la derecha)
                              or (6.5 <= Y < 10 and abs(X - cx) < 1.5 + (Y < 8))        # torso y cintura
                              or (10 <= Y < 15 and abs(X - cx) < 1.5 + (Y - 10) * .75 * (Y < 12.5) + 1.9 * (Y >= 12.5) - (Y >= 14) * .4)   # caderas y falda
                              or cap(X, Y, (cx - .6, 15), (cx - .6 - a * .6, 19), .8)
                              or cap(X, Y, (cx + .6, 15), (cx + .6 + a * .6, 19), .8))
                else:
                    cuerpo = (math.hypot(X - cx, Y - 2.5) < 2.3 or cap(X, Y, (cx, 5), (cx, 11), 1.6)
                              or cap(X, Y, (cx, 11), (cx + a, 19), .9)
                              or cap(X, Y, (cx, 11), (cx - a, 19), .9))
                if cuerpo:
                    esc.px(x, y, "1")
        if t == "C":                             # trenza, manos atadas y la cuerda
            for y in range(pie - 16, pie - 9):
                esc.px(x0 - 2 - (y - pie + 16) // 4, y, "1")
            for x in range(x0 + 1, x0 + 12):
                esc.px(x, pie - 10 + (1 if 3 < x - x0 < 8 else 0), "1")
        else:                                    # yelmo con cresta, lanza y antorcha
            for x in range(x0 - 3, x0 + 4):
                esc.px(x, pie - 18, "1")
            for x in range(x0 - 2, x0 + 2):
                esc.px(x, pie - 20, "1")
                esc.px(x - 1, pie - 21, "1")
            for y in range(pie - 24, pie - 6):
                esc.px(x0 + 4, y, "1")
            fx_, fy = x0 + 4, pie - 25
            for y in range(6):
                for x in range(-2, 3):
                    v = llama(x + 2, y, fase + k, 5, 2, 1.8)
                    if v:
                        esc.px(fx_ + x, fy - y, "3" if v > 1 else "2")
    # agua: el agua del mapa (sus dos tiles, que corren de lado) con reflejos
    ag = menu.agua(("AGUA0", "AGUA1"), True)
    ph = ag[fase % len(ag)]
    for f in range(11, 15):
        for c in range(40):
            t = ph[8 * ((c + f) % 2):8 * ((c + f) % 2) + 8]
            for y in range(8):
                for x in range(8):
                    esc.px(c * 8 + x, f * 8 + y, t[y][x].replace(".", "0"))
    esc.paleta(0, 11, 40, 15, 3)
    for y in range(HZ, HZ + 3):                  # la orilla bajo la calzada, en silueta
        for x in range(0, W):
            if (x < 180 or x > 250) and y == HZ:
                pass
    return esc


# ------------------------------------------------------------ la tablilla
PAL_TAB = (0x210, 0x963, 0xEC7)


def tablilla_spr(giro, brillo):
    """16x16: giro 0 de frente, 1 inclinada, 2 de canto. brillo: -1 nada, si
    no, la columna por la que pasa el destello."""
    g = [["."] * 16 for _ in range(16)]
    ancho = (12, 8, 3)[giro]
    x0 = 8 - ancho // 2
    for y in range(2, 15):
        for x in range(x0, x0 + ancho):
            if giro == 0 and (x - x0) + (y - 2) < 2:
                continue                         # esquina rota
            borde = x in (x0, x0 + ancho - 1) or y in (2, 14)
            v = "1" if borde else "2"
            if giro == 0 and not borde:
                if y in (5, 6) and 4 <= x <= 11 and (x % 2 == 0):
                    v = "1"                      # las figuras, en miniatura
                if y == 9 and 4 <= x <= 11:
                    v = "1"
                if (y, x) in ((11, 5), (11, 6), (12, 5), (11, 10), (12, 9), (12, 10), (12, 11)):
                    v = "1"
                if y == 3 and x - x0 < ancho - 1:
                    v = "3"
            if giro == 1 and not borde and x == x0 + 1:
                v = "3"
            g[y][x] = v
    if brillo >= 0:
        for y in range(2, 15):
            x = brillo - (y - 2) // 2
            for dx in (0, 1):
                if 0 <= x + dx < 16 and g[y][x + dx] == "2":
                    g[y][x + dx] = "3"
    return ["".join(r) for r in g]


def tablilla_gif(carpeta):
    """Cae girando desde la cabeza del Cazador, rebota dos veces y brilla."""
    Wg, Hg = 128, 64
    suelo = 52
    cuadros = []
    tray = []
    y, vy, x = 8.0, -2.5, 30.0
    for k in range(40):                          # caída con dos rebotes
        tray.append((x, y, (k // 2) % 3 if vy != 0 else 0))
        vy += 0.35
        y += vy
        x += 1.2 if vy != 0 else 0
        if y >= suelo - 16:
            y = suelo - 16
            vy = -vy * 0.45 if abs(vy) > 1.2 else 0
    for k in range(32):                          # en el suelo: el destello pasa
        tray.append((x, y, 0, (k * 2) % 32 if (k * 2) % 32 < 22 else -1))
    for t in tray:
        x, y, giro = t[:3]
        br = t[3] if len(t) > 3 else -1
        img = [[gfx.rgb(0x112)] * Wg for _ in range(Hg)]
        for yy in range(suelo, Hg):
            for xx in range(Wg):
                img[yy][xx] = gfx.rgb(0x231 if yy == suelo else (0x120 if (xx + yy) % 3 else 0x231))
        s = tablilla_spr(giro, br)
        for yy in range(16):
            for xx in range(16):
                if s[yy][xx] != ".":
                    X, Y = int(x) + xx, int(y) + yy
                    if 0 <= X < Wg and 0 <= Y < Hg:
                        img[Y][X] = gfx.rgb(PAL_TAB[int(s[yy][xx]) - 1])
        cuadros.append(animar.escala(img, 4))
    animar.gif(os.path.join(carpeta, "tablilla.gif"), cuadros, 50)
    # hoja: las vistas y las fases del destello, a 8x
    vistas = [tablilla_spr(0, -1), tablilla_spr(1, -1), tablilla_spr(2, -1)] + \
             [tablilla_spr(0, b) for b in (4, 10, 16, 22)]
    pats = set()
    for v in vistas:
        for ty in (0, 8):
            for tx in (0, 8):
                pats.add(tuple(r[tx:tx + 8] for r in v[ty:ty + 8]))
    img = [[gfx.rgb(0x112)] * (len(vistas) * 20 + 4) for _ in range(24)]
    for k, v in enumerate(vistas):
        for yy in range(16):
            for xx in range(16):
                if v[yy][xx] != ".":
                    img[4 + yy][4 + k * 20 + xx] = gfx.rgb(PAL_TAB[int(v[yy][xx]) - 1])
    gfx.png(os.path.join(carpeta, "tablilla_hoja.png"), img, 8)
    return len(pats)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    rampa = [0x753, 0x753, 0x753, 0x753, 0x864, 0x975, 0xA85, 0xC95, 0xDA6, 0xEB6, 0xFC7, 0xFC7,
             0xEB6, 0xFC7, 0xFD8, 0xFC7, 0xEB6, 0xFC7]
    paginas = [
        ([pagina1(b) for b in rampa], 120, "brillo de los grabados: un color (paleta 1)"),
        ([pagina2(k % 4, (0xEA6, 0xFC7, 0xEA6, 0xD95)[k % 4]) for k in range(16)], 110,
         "fuego: tiles por fases; luz en Yara: un color"),
        ([pagina3(k % 8) for k in range(16)], 120, "agua y antorchas: tiles por fases"),
    ]
    for n, (fases, ms, nota) in enumerate(paginas, 1):
        imgs = []
        for e in fases:
            img, ntext = imagen(e, TEXTOS[n - 1])
            imgs.append(animar.escala(img, 2))
        gfx.png(os.path.join(carpeta, "interludio_%d.png" % n), imagen(fases[-1], TEXTOS[n - 1])[0], 2)
        animar.gif(os.path.join(carpeta, "interludio_%d.gif" % n), imgs, ms)
        unicos, cambian = cuenta(fases)
        print("página %d: %d tiles + %d de tildes; %d más para las fases (%s)"
              % (n, unicos, ntext, cambian, nota))
    print("tablilla: %d patrones de sprite" % tablilla_gif(carpeta))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/interludio1")
