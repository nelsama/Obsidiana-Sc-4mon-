"""Propuesta de arte del 3-1, «Las rampas» (2026-12-13). No se usa en el build.

Uso: python tools/propuesta_w3.py [carpeta]

Atardecer en la falda del volcán. Cuatro franjas de scroll por línea (no se
solapan: cada una es un trozo de pantalla con su velocidad):

  HUD       líneas   8-23   quieta
  nubes     líneas  24-55   cam/8
  volcán    líneas  56-111  cam/4  (con la fortaleza)
  murallas  líneas 112-143  cam/2
  juego     líneas 144-231  cam    (rampas, columnas de basalto y lava)

El cielo es el color de fondo de la placa, cambiado por IRQ de línea cada 4
líneas (degradado sin gastar tiles). Cada celda de 8x8 se ajusta a UNA de las
paletas de fondo, como en el hardware, y se cuentan los patrones distintos.
Escribe escena_3-1.png, escena_3-1.gif y capas_3-1.png.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_enemigos3 as en  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402

W, H = 320, 240

# Las 8 paletas de fondo (3 colores; transparente = color de fondo). El HUD usa
# la del bronce. La 3.ª de "monte" no se usa: en la placa la entrada 15 (color 3
# de la paleta 3) es el color de fondo, el que cambia la IRQ.
PALS = {
    "nube":   (0x526, 0x947, 0xFA6),
    "monte":  (0x213, 0x425, 0x425),
    "fuego":  (0x213, 0xE52, 0xFC4),     # coladas y ventanas sobre la piedra lejana
    "muro":   (0x211, 0x433, 0x865),
    "bronce": (0x311, 0x953, 0xEB5),
    "roca":   (0x112, 0x335, 0x768),
    "madera": (0x210, 0x631, 0xB74),
    "lava":   (0x912, 0xF61, 0xFD3),
}
CIELO = ((0, 0x214), (32, 0x315), (44, 0x426), (60, 0x637), (76, 0x947), (92, 0xC55),
         (104, 0xE73), (120, 0xF94), (136, 0xC64), (144, 0x422), (160, 0x422), (184, 0x633), (200, 0x933), (216, 0xC42))


def cielo(y):
    """El color de fondo en la línea y: entre paradas, a saltos de 4 líneas."""
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1] if y >= CIELO[-1][0] else CIELO[0][1]


class Capa:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [[None] * w for _ in range(h)]

    def px(self, x, y, c):
        if 0 <= y < self.h:
            self.g[y][x % self.w] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.px(x, y, c)

    def elipse(self, cx, cy, rx, ry, c):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                    self.px(x, y, c)

    def ajusta(self):
        """Cada celda de 8x8 a la paleta que menos la cambia. Devuelve píxeles cambiados."""
        def dist(a, b):
            return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))
        cambiados = 0
        self.pal = {}
        for ty in range(self.h // 8):
            for tx in range(self.w // 8):
                pix = [(x, y) for y in range(ty * 8, ty * 8 + 8) for x in range(tx * 8, tx * 8 + 8)
                       if self.g[y][x] is not None]
                if not pix:
                    continue
                mejor = min(PALS, key=lambda n: sum(min(dist(self.g[y][x], c) for c in PALS[n]) for x, y in pix))
                self.pal[ty, tx] = mejor
                for x, y in pix:
                    c = min(PALS[mejor], key=lambda q: dist(self.g[y][x], q))
                    cambiados += c != self.g[y][x]
                    self.g[y][x] = c
        return cambiados

    def patrones(self):
        vistos = set()
        for ty in range(self.h // 8):
            for tx in range(self.w // 8):
                n = self.pal.get((ty, tx))
                if n:
                    vistos.add(tuple(0 if self.g[y][x] is None else PALS[n].index(self.g[y][x]) + 1
                                     for y in range(ty * 8, ty * 8 + 8) for x in range(tx * 8, tx * 8 + 8)))
        return vistos


# ------------------------------------------------------------ capas
def nubes():
    c = Capa(256, 32)
    a, b, l = PALS["nube"]
    for cx, cy, r in ((40, 12, 1.0), (150, 22, .7), (214, 8, .55)):
        trozos = ((0, 0, 30, 5), (-14, -3, 14, 5), (10, -4, 18, 6), (28, 1, 16, 3), (-30, 2, 14, 3))
        for dx, dy, rx, ry in trozos:
            c.elipse(cx + dx * r, cy + dy * r, rx * r, ry * r + .5, a)
        for x in range(c.w):
            col = [y for y in range(c.h) if c.g[y][x] == a and abs((x - cx + 128) % 256 - 128) < 46 * r]
            if col:
                abajo = max(col)
                c.px(x, abajo, l)
                if abajo - 1 in col:
                    c.px(x, abajo - 1, b)
                if abajo - 2 in col:
                    c.px(x, abajo - 2, b)
    for x0, y0, n in ((96, 6, 26), (250, 26, 30), (120, 29, 18)):      # jirones
        c.rect(x0, y0, x0 + n, y0 + 1, b)
        c.rect(x0 + 6, y0 + 1, x0 + n + 8, y0 + 2, a)
    return c


def volcan():
    c = Capa(512, 56)
    osc, med, _ = PALS["monte"]
    _, roja, amar = PALS["fuego"]
    rnd = random.Random(7)
    # sierra lejana (período 128: repite patrones)
    for x in range(c.w):
        u = x % 128
        alto = 14 + (8 - abs(u - 40) // 5 if abs(u - 40) < 40 else 0) + (6 if 88 < u < 112 else 0)
        c.rect(x, c.h - alto, x + 1, c.h, med)
    # el volcán: cono con cráter
    cx = 176
    for y in range(8, c.h):
        k = y - 8
        izq = cx - 14 - int(k * 2.1) - (k % 7 == 0)
        der = cx + 14 + int(k * 2.3) + (k % 9 == 0)
        c.rect(izq, y, der, y + 1, osc)
        c.rect(izq, y, izq + 3, y + 1, med)
    for dx in range(-14, 15):                                          # labio del cráter
        c.px(cx + dx, 8 + (abs(dx) < 9) + (abs(dx) < 4), amar if abs(dx) < 9 else roja)
    for x0, deriva, largo in ((cx - 6, -1.3, 36), (cx + 3, .5, 22), (cx + 9, 1.5, 44)):
        x = x0
        for i in range(largo):
            x += deriva + math.sin(i / 3) * .7
            c.px(int(x), 10 + i, amar if i < 8 else roja)
            c.px(int(x) + 1, 10 + i, roja)
    for dx, dy, r in ((0, 2, 10), (-12, -1, 8), (-24, 1, 6), (-33, -2, 5)):   # humo
        c.elipse(cx + dx, 4 + dy, r, r * .55, med)
    # la fortaleza en la ladera derecha: torres, almenas y ventanas encendidas
    for x0, ancho, alto in ((262, 14, 30), (276, 30, 18), (306, 18, 38), (324, 34, 22), (358, 14, 30)):
        y0 = c.h - alto
        c.rect(x0, y0, x0 + ancho, c.h, osc)
        for x in range(x0, x0 + ancho, 4):
            c.rect(x, y0 - 3, x + 2, y0, osc)
        c.rect(x0, y0, x0 + 1, c.h, med)
        for y in range(y0 + 5, c.h - 4, 9):
            for x in range(x0 + 4, x0 + ancho - 3, 8):
                if rnd.random() < .6:
                    c.rect(x, y, x + 2, y + 3, roja)
                    c.px(x, y, amar)
    for k in range(10):                                                # aguja de la torre mayor
        c.rect(315 - k // 2, 6 + k, 316 + k // 2, 7 + k, osc)
    c.rect(315, 2, 316, 7, osc)
    c.rect(316, 2, 322, 5, roja)
    return c


def murallas(fase=0):
    c = Capa(256, 32)
    osc, med, cla = PALS["muro"]
    bo, bm, bl = PALS["bronce"]
    c.rect(0, 12, 256, 32, med)
    for x in range(0, 256, 16):                                        # almenas
        c.rect(x, 6, x + 10, 12, med)
        c.rect(x, 6, x + 10, 7, cla)
        c.rect(x + 9, 7, x + 10, 12, osc)
    c.rect(0, 12, 256, 13, cla)
    for y in range(18, 32, 7):                                         # hiladas
        c.rect(0, y, 256, y + 1, osc)
        for x in range((y % 2) * 8, 256, 16):
            c.rect(x, y - 5, x + 1, y, osc)
    for x0 in (48, 176):                                               # torreón con la máscara
        c.rect(x0, 8, x0 + 32, 32, med)
        c.rect(x0, 8, x0 + 1, 32, cla)
        c.rect(x0 + 31, 8, x0 + 32, 32, osc)
        c.rect(x0, 8, x0 + 32, 10, bm)
        for k in range(8):
            c.rect(x0 + 16 - k * 2 - 1, k, x0 + 16 + k * 2 + 1, k + 1, bm if k % 3 else bl)
        c.rect(x0 + 8, 10, x0 + 24, 32, bo)
        c.elipse(x0 + 16, 20, 6, 8, bm)
        for k, (dx, dy) in enumerate(((5, 15), (6, 14), (7, 13), (7, 12), (6, 11))):   # cuernos
            c.rect(x0 + 15 - dx, dy, x0 + 17 - dx, dy + 1, bl)
            c.rect(x0 + 15 + dx, dy, x0 + 17 + dx, dy + 1, bl)
        c.rect(x0 + 11, 16, x0 + 21, 17, bl)
        c.rect(x0 + 12, 18, x0 + 15, 20, bo)
        c.rect(x0 + 17, 18, x0 + 20, 20, bo)
        c.px(x0 + 13, 19, bl)
        c.px(x0 + 18, 19, bl)
        c.rect(x0 + 15, 18, x0 + 17, 23, bl)
        c.rect(x0 + 12, 25, x0 + 20, 26, bo)
        c.rect(x0 + 15, 13, x0 + 17, 15, bl)
    _, f1, f2 = PALS["lava"]
    for x0 in (20, 116, 148, 244):                                     # braseros
        c.rect(x0 - 4, 8, x0 + 4, 10, bl)
        c.rect(x0 - 3, 10, x0 + 3, 12, bm)
        c.rect(x0 - 2, 12, x0 + 2, 16, bo)
        for i in range(7):
            ancho = (1, 2, 3, 3, 2, 1, 1)[i]
            dx = ((fase + i) % 3) - 1 if i > 2 else 0
            c.rect(x0 - ancho + dx, 7 - i, x0 + ancho + dx, 8 - i, f2 if i < 2 else f1)
    # cimientos: la muralla se pierde en la sombra (el color de fondo sigue)
    for x in range(256):
        c.rect(x, 27 + (x // 8 * 5 % 3), x + 1, 32, osc)
    return c


LAVA_Y = 72
RAMPAS = ((96, 16, 176, 56), (352, 56, 432, 16))                       # (x0, y0, x1, y1)
COLUMNAS = ((0, 96, 16), (176, 224, 56), (288, 352, 56), (432, 512, 16))
DERRUMBE = (240, 40)                                                   # plataforma que cae (32x16)


def juego(fase=0):
    """La banda de juego (88 líneas): columnas de basalto, rampas con raíl y lava."""
    c = Capa(512, 88)
    osc, med, cla = PALS["roca"]
    mo, mm, ml = PALS["madera"]
    l0, l1, l2 = PALS["lava"]

    def columna(x0, x1, top):
        for x in range(x0, x1):
            u = x % 16
            c.rect(x, top, x + 1, LAVA_Y, med if 2 <= u < 10 else osc)
            if u == 2:
                c.rect(x, top + 6, x + 1, LAVA_Y, cla)
        c.rect(x0, top, x1, top + 2, cla)                              # losa de arriba, pisable
        c.rect(x0, top + 2, x1, top + 6, med)
        c.rect(x0, top + 6, x1, top + 7, osc)
        for x in range(x0, x1, 16):
            c.rect(x, top + 2, x + 1, top + 6, osc)
        for x in range(x0, x1):                                        # la lava ilumina el pie
            c.px(x, LAVA_Y - 1, l1)
            if x % 16 in range(2, 10):
                c.px(x, LAVA_Y - 2, l0)
                c.px(x, LAVA_Y - 4, l0 if x % 2 else med)
    for x0, x1, top in COLUMNAS:
        columna(x0, x1, top)
    for x0, y0, x1, y1 in RAMPAS:                                      # rampas 1:2 sobre caballetes
        for x in range(x0, x1):
            y = int(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
            c.rect(x, y, x + 1, y + 2, PALS["madera"][2])              # raíl
            c.rect(x, y + 2, x + 1, y + 6, mm if x % 8 < 6 else mo)    # tablones
            c.rect(x, y + 6, x + 1, y + 8, mo)
        for px_ in range(x0 + 16, x1, 32):                             # caballetes
            top = int(y0 + (y1 - y0) * (px_ - x0) / (x1 - x0)) + 8
            c.rect(px_, top, px_ + 3, LAVA_Y, mm)
            c.rect(px_, top, px_ + 1, LAVA_Y, ml)
            for k in range(0, LAVA_Y - top - 6, 1):
                c.px(px_ + 3 + k % 26, top + 4 + (k % 26), mo)
    # lava: cresta de costra que ondula, vetas y burbujas
    for x in range(c.w):
        ola = int(round(1.5 + 1.5 * math.sin((x + fase * 8) * math.tau / 32)))
        c.rect(x, LAVA_Y, x + 1, LAVA_Y + ola, None)
        c.rect(x, LAVA_Y + ola, x + 1, LAVA_Y + ola + 2, l2)
        c.rect(x, LAVA_Y + ola + 2, x + 1, 88, l1)
        for y in range(LAVA_Y + 5, 88):
            if math.sin((x + fase * 8) * math.tau / 32 + y * .9) > .72:
                c.px(x, y, l0)
    return c


def plataforma(img, x, y, temblor):
    """La losa que se derrumba: piedra agrietada con zuncho de bronce (fondo)."""
    osc, med, cla = PALS["roca"]
    bm, l1 = PALS["bronce"][1], PALS["lava"][1]
    for dy in range(14):
        for dx in range(32):
            corte = dy > 9 and (dx < dy - 9 or dx > 40 - dy - 1)
            if corte:
                continue
            c = cla if dy < 2 else med if dy < 9 else osc
            if dy in (4, 5):
                c = bm
            if dy == 13:
                c = l1
            if dx == 10 + (dy % 5) // 2 or (dy > 6 and dx == 22 - (dy - 7) // 2):
                c = osc
            punto(img, x + dx + temblor, y + dy, c)


# ------------------------------------------------------------ montaje
def punto(img, x, y, v):
    if 0 <= x < W and 0 <= y < H:
        img[y][x] = gfx.rgb(v)


def pon_capa(img, capa, y0, cam, onda=None):
    for y in range(capa.h):
        dx = cam + (onda(y0 + y) if onda else 0)
        for x in range(W):
            c = capa.g[y][(x + dx) % capa.w]
            if c is not None:
                img[y0 + y][x] = gfx.rgb(c)


CARRO = """
.......1331.........
....13322233311.....
..1332223332223331..
.111111111111111111.
.122222222222222221.
.123223223223223221.
..1222222222222221..
..1221222222221221..
...11111111111111...
....1331....1331....
...132231..132231...
....1331....1331....
"""
CARRO_PAL = ((0x100, 0x631, 0xB74), (0x100, 0xF61, 0xFD3), (0x100, 0x567, 0xBCD))


def carro(img, x, y_de, pendiente):
    """El carro de mineral: 24x16 px largos (6 sprites), sigue la rampa."""
    filas = CARRO.strip("\n").split("\n")
    for j, f in enumerate(filas):
        pal = CARRO_PAL[1] if j < 3 else CARRO_PAL[2] if j > 8 else CARRO_PAL[0]
        for i, ch in enumerate(f):
            if ch != ".":
                punto(img, x + i, y_de(x + i) - len(filas) + j + 1, pal[int(ch) - 1])


def yara_cuadro():
    datos = ("YARA", (0xA53, 0xE86), (0x821, 0xC42, 0xC42), (0x310, 0x310), "TRENZA", ())
    return en.am.amazona(animar.lee("gfx/yara/animaciones.txt"), datos)


def yara(img, x, y):
    for j, f in enumerate(yara_cuadro()):
        for i, c in enumerate(f):
            if c is not None:
                punto(img, x + i, y + j, c)


def escena(capas, t, n):
    cam = 24 + t * 4
    img = [[gfx.rgb(cielo(y))] * W for y in range(H)]
    nub, vol, mur, jue = capas
    pon_capa(img, nub, 24, cam // 8)
    pon_capa(img, vol, 56, cam // 4)
    pon_capa(img, mur[t % len(mur)], 112, cam // 2)
    calor = lambda y: int(round(1.2 * math.sin(y / 2.0 + t * 1.3))) if y >= 144 + LAVA_Y + 4 else 0
    pon_capa(img, jue[t % len(jue)], 144, cam, calor)
    # plataforma que se derrumba: tiembla y cae
    k = t - n // 2
    temblor = (1 if t % 2 else -1) if -8 < k <= 0 else 0
    caida = max(0, k) ** 2
    px_ = DERRUMBE[0] - cam
    if 144 + DERRUMBE[1] + caida < 144 + LAVA_Y:
        plataforma(img, px_, 144 + DERRUMBE[1] + caida, temblor)
    elif k < 12:
        for i in range(7):
            punto(img, px_ + 4 + i * 4, 144 + LAVA_Y - 3 - (i * 5 % 7) + k % 3, 0xFD3)
            punto(img, px_ + 5 + i * 4, 144 + LAVA_Y - 2 - (i * 5 % 7) + k % 3, 0xF61)
    # el carro baja la primera rampa
    x0, y0, x1, y1 = RAMPAS[0]
    xc = x0 - cam + (t * 7) % (x1 - x0 - 8)

    def alto_rampa(sx):
        wx = max(x0, min(x1, sx + cam))
        return 144 + int(y0 + (y1 - y0) * (wx - x0) / (x1 - x0)) - 1
    carro(img, xc, alto_rampa, .5)
    if k <= 0:
        wx, pie = DERRUMBE[0] + 4, DERRUMBE[1] + temblor * 0
    else:                                            # salta a la columna siguiente
        a = min(1.0, k / 10)
        wx = DERRUMBE[0] + 4 + (300 - DERRUMBE[0] - 4) * a
        pie = DERRUMBE[1] + (56 - DERRUMBE[1]) * a - 28 * math.sin(math.pi * a)
    yara(img, int(wx) - cam, int(144 + pie) - 31)
    # brasas (sprites 32-47)
    rnd = random.Random(11)
    for i in range(16):
        bx, v, f = rnd.randrange(W), rnd.randrange(3, 8), rnd.randrange(160)
        y = 226 - (f + t * v) % 170
        x = int(bx + 6 * math.sin((t + i) / 3) - t * 2) % W
        punto(img, x, y, 0xFD3 if y > 150 else 0xF61)
        punto(img, x, y + 1, 0xF61 if y > 110 else 0x912)
    # HUD y márgenes
    for y in range(0, 24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   JADE 27   3-1", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    nub, vol = nubes(), volcan()
    mur = [murallas(f) for f in range(3)]
    jue = [juego(f) for f in range(4)]
    total = set()
    print("franja      patrones  píxeles corregidos por paleta")
    for nombre, lista in (("nubes", [nub]), ("volcán", [vol]), ("murallas", mur), ("juego", jue)):
        cambiados = [c.ajusta() for c in lista]
        base = lista[0].patrones()
        todos = set().union(*(c.patrones() for c in lista))
        total |= todos
        print("%-10s %5d (+%d de animación)  %d" % (nombre, len(base), len(todos) - len(base), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    capas = (nub, vol, mur, jue)
    n = 28
    gfx.png(os.path.join(carpeta, "escena_3-1.png"), escena(capas, 8, n), 3)
    animar.gif(os.path.join(carpeta, "escena_3-1.gif"), [animar.escala(escena(capas, t, n), 2) for t in range(n)], 110)
    # las franjas por separado
    filas = (("NUBES CAM/8", nub, 24), ("VOLCAN CAM/4", vol, 56), ("MURALLAS CAM/2", mur[0], 112), ("JUEGO CAM", jue[0], 144))
    alto = sum(c.h + 12 for _, c, _ in filas) + 4
    hoja = [[gfx.rgb(0x000)] * 520 for _ in range(alto)]
    y = 2
    for nombre, c, y0 in filas:
        pj.etiqueta(hoja, 4, y, nombre, 0xFFF)
        y += 10
        for j in range(c.h):
            fondo = gfx.rgb(cielo(y0 + j))
            for x in range(c.w):
                hoja[y + j][4 + x] = fondo if c.g[j][x] is None else gfx.rgb(c.g[j][x])
        y += c.h + 2
    gfx.png(os.path.join(carpeta, "capas_3-1.png"), hoja, 2)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
