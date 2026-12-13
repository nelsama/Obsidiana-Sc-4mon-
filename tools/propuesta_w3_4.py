"""Propuesta de arte del 3-4, «La colada» (2026-12-13). No se usa en el build.

Uso: python tools/propuesta_w3_4.py [carpeta]

El volcán entra en erupción y la lava sube. Franjas de scroll por línea:

  HUD      líneas   8-23   quieta
  cráter   líneas  24-71   cam/8  (columna de erupción y nubes de ceniza)
  ladera   líneas  72-103  cam/4  (cascadas de lava, ondas de calor)
  juego    líneas 104-231  cam    (cornisas, cadena, caldero, lava que sube)

La lava sube a pasos de 2 px (4 juegos de tiles para la cresta); las balsas de
roca que flotan son sprites; la erupción es un fundido a blanco ($D825) con
temblor. Escribe escena_3-4.png, escena_3-4b.png y escena_3-4.gif.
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
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402
import propuesta_w3_3 as t3  # noqa: E402

W, H = w3.W, w3.H
Capa, punto = w3.Capa, w3.punto

# Las 8 paletas de fondo. La 4.ª ("lejos") usa 2 colores: la entrada 15 es el
# color de fondo. El HUD usa la del bronce. "lava" late (se reescribe).
PALS = {
    "humo":   (0x311, 0x533, 0x755),
    "fuego":  (0xC31, 0xF72, 0xFD4),
    "hierro": (0x112, 0x445, 0x89A),
    "lejos":  (0x201, 0x412, 0x412),
    "roca":   (0x112, 0x324, 0x657),
    "ascua":  (0x301, 0x911, 0xF72),
    "bronce": (0x421, 0x964, 0xEB5),
    "lava":   (0xD31, 0xF81, 0xFD3),
}
CIELO = ((0, 0x100), (24, 0x200), (56, 0x601), (72, 0x913), (104, 0x411), (152, 0x512), (200, 0x822), (232, 0xA31))
BANDA = 104                                        # primera línea de la banda de juego


def fondo(y):
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1]


# ------------------------------------------------------------ capas
def crater(fase=0):
    c = Capa(512, 48)
    ho, hm, hl = PALS["humo"]
    f0, f1, f2 = PALS["fuego"]
    for x0, y0 in ((48, 8), (176, 16), (384, 8), (464, 24)):           # nubes de ceniza (la misma)
        for dx, dy, rx, ry in ((0, 4, 30, 8), (-20, 8, 18, 7), (22, 8, 20, 8), (6, -2, 18, 8)):
            c.elipse(x0 + dx, y0 + dy, rx, ry, hm)
        for dx, dy, rx, ry in ((4, -4, 12, 4), (-14, 4, 10, 3)):
            c.elipse(x0 + dx, y0 + dy, rx, ry, hl)
    cx = 264                                                           # la columna de erupción
    for y in range(48):
        ancho = 9 + (48 - y) // 6 + int(2 * math.sin(y / 3 + (fase % 2) * math.pi))
        c.rect(cx - ancho, y, cx + ancho, y + 1, f0)
        c.rect(cx - ancho // 2 - 1, y, cx + ancho // 2 + 1, y + 1, f1)
        if y > 10:
            d = int(2 * math.sin((y + (fase % 2) * 12) / 4))
            c.rect(cx - 2 + d, y, cx + 2 + d, y + 1, f2)
    for y in range(34, 48):                                            # el cono del que sale
        k = y - 34
        c.rect(cx - 18 - k * 3, y, cx + 18 + k * 3, y + 1, ho)
        c.rect(cx - 18 - k * 3, y, cx - 15 - k * 3, y + 1, hm)
    for x in range(cx - 18, cx + 18):
        c.px(x, 34, f1 if abs(x - cx) < 12 else f0)
        c.px(x, 35, f0)
    return c


def ladera(fase=0):
    c = Capa(256, 32)
    lo, lm, _ = PALS["lejos"]
    f0, f1, f2 = PALS["fuego"]
    for x in range(256):
        alto = 28 + int(2.5 * math.sin(x * math.tau / 128) + 2 * math.sin(x * math.tau / 32))
        c.rect(x, 32 - alto, x + 1, 32, lm)
        c.rect(x, 32 - alto, x + 1, 32 - alto + 2, lo)
        if x % 16 == 0:
            c.rect(x, 32 - alto + 6, x + 1, 32, lo)
    for x0 in (56, 184):                                               # cascadas de lava
        for y in range(6, 32):
            d = int(round(1.2 * math.sin((y - fase * 8) * math.tau / 32)))
            c.rect(x0 + d, y, x0 + d + 8, y + 1, f0)
            c.rect(x0 + d + 2, y, x0 + d + 6, y + 1, f1)
            if (y - fase * 8) % 16 < 6:
                c.rect(x0 + d + 3, y, x0 + d + 5, y + 1, f2)
        c.elipse(x0 + 4, 31, 14, 4, f1)
    return c


# (x0, x1, alto del piso dentro de la banda)
CORNISAS = ((0, 88, 96), (120, 168, 72), (200, 272, 56), (360, 408, 64), (440, 512, 40))


def juego(fase=0, nivel=112, vierte=False):
    """nivel: fila (en la banda) de la superficie de la lava; baja = sube."""
    c = Capa(512, 128)
    ro, rm, rl = PALS["roca"]
    a0, a1, a2 = PALS["ascua"]
    io, im, il = PALS["hierro"]
    bo, bm, bl = PALS["bronce"]
    l0, l1, l2 = PALS["lava"]
    for x0, x1, top in CORNISAS:
        for x in range(x0, x1):                                        # columnas de basalto
            u = (x - x0) % 16
            base = top + 4 + (0, 2, 3, 1)[(x - x0) // 16 % 4]
            c.rect(x, top, x + 1, 128, rm if 2 <= u < 11 else ro)
            if u == 2:
                c.rect(x, base, x + 1, 128, rl)
            if u == 11:
                c.rect(x, base, x + 1, 128, ro)
        c.rect(x0, top, x1, top + 2, rl)                               # losa pisable
        c.rect(x0, top + 2, x1, top + 7, rm)
        c.rect(x0, top + 7, x1, top + 8, ro)
        for x in range(x0 + 2, x1 - 3, 8):                             # grietas de la losa
            c.px(x + 3, top + 3, ro)
            c.px(x + 4, top + 4, ro)
            c.px(x + 4, top + 5, rl)
        c.rect(x0, top + 8, x1, top + 24, a0)                          # el corazón al rojo
        for x in range(x0, x1):
            u = (x - x0) % 16
            if u in (0, 1):
                c.rect(x, top + 8, x + 1, top + 24, ro)
            zig = (0, 1, 2, 3, 3, 2, 1, 0, 1, 2, 3, 4, 4, 3, 2, 1)[u]
            c.px(x, top + 12 + zig, a2)
            c.px(x, top + 13 + zig, a1)
            if u == 7:
                for y in range(top + 16, top + 24):
                    c.px(x + (y % 4 == 0), y, a1)
            c.px(x, top + 8, ro)
        for y in range(top + 24, 128, 16):
            for x in range(x0, x1):
                if (x - x0) % 16 in range(3, 11):
                    c.px(x, y, ro)
                    c.px(x, y + 1, rl)
    # cadena de bronce (x 312-320) para cruzar por arriba
    for y in range(0, 88):
        u = y % 8
        if u < 5:
            c.px(313, y, bl)
            c.px(314, y, bm)
            c.px(317, y, bm)
            c.px(318, y, bo)
            if u in (0, 4):
                c.rect(314, y, 318, y + 1, bl if u == 0 else bo)
        if u >= 3 or u == 0:
            c.px(315, y, bl)
            c.px(316, y, bm)
    c.rect(311, 86, 321, 90, bm)
    c.rect(311, 86, 321, 87, bl)
    # caldero que vuelca (x 376-400), colgado de dos cadenas
    for y in range(0, 16):
        if y % 4 < 3:
            c.px(378, y, il)
            c.px(397, y, il)
        c.px(379, y, io)
        c.px(398, y, io)
    c.rect(374, 16, 402, 22, im)
    c.rect(374, 16, 402, 17, il)
    for x in range(376, 401, 6):
        c.px(x, 19, il)
        c.px(x + 1, 20, io)
    for y in range(22, 38):
        k = (y - 22) // 3
        c.rect(376 + k, y, 400 - k, y + 1, bm)
        c.px(377 + k, y, bl)
        c.px(398 - k, y, bo)
        for x in range(380, 398, 6):
            if k < 4:
                c.px(x, y, bo)
    c.rect(376, 26, 400, 28, bo)
    c.rect(378, 17, 398, 19, l2 if vierte else l0)
    if vierte:
        for y in range(19, min(nivel, 64)):
            x = 400 + min(y - 19, 8) // 2 + int(round(1.3 * math.sin((y - (fase % 2) * 12) * math.tau / 24)))
            c.rect(x, y, x + 5, y + 1, l0)
            c.rect(x + 1, y, x + 4, y + 1, l1)
            c.rect(x + 2, y, x + 3, y + 1, l2)
    # la lava: arriba, líquida y blanca de calor; debajo, placas de costra negra
    # separadas por grietas incandescentes (otra paleta, desde una fila de tile)
    costra_y = (nivel + 8 + 7) // 8 * 8
    for x in range(512):
        ola = int(round(2 + 1.8 * math.sin((x + (fase % 2) * 16) * math.tau / 32)))
        c.rect(x, nivel, x + 1, min(128, nivel + ola), None)
        for y in range(nivel + ola, min(128, costra_y)):
            d = y - nivel - ola
            corriente = math.sin((x + (fase % 2) * 16) * math.tau / 32 + d * 1.3) + math.sin(x * math.tau / 16 - d * .7)
            col = l2 if d < 2 else l1
            if d >= 2 and corriente > 1.2:
                col = l2                                               # lenguas amarillas que corren
            if d >= 4 and (corriente < -1.0 or (y >= costra_y - 2 and (x + y) % 2 == 0)):
                col = l0                                               # se enfría hacia la costra
            c.px(x, y, col)
    for y in range(costra_y, 128):
        for x in range(512):
            c.px(x, y, placa(x, y - 88))
    for k, bx in enumerate((28, 92, 156, 220, 284, 348, 412, 476)):    # burbujas que revientan
        paso = (fase + (k % 2) * 2) % 4
        sup = nivel + 2
        if paso < 3:
            r_ = 2 + paso
            for dy in range(-r_, 1):
                for dx in range(-r_, r_ + 1):
                    q = math.hypot(dx, dy * 1.3)
                    if q <= r_:
                        c.px(bx + dx, sup + dy, l2 if q > r_ - 1.2 else l1)
        else:                                                          # el estallido
            for dx, dy in ((-6, -4), (-3, -7), (0, -9), (4, -6), (7, -3)):
                c.rect(bx + dx, sup + dy, bx + dx + 2, sup + dy + 2, l2)
    return c


def _semillas():
    rnd = random.Random(12)
    return [(cx * 21 + rnd.randrange(-6, 7), cy * 13 + rnd.randrange(-4, 5) + (cx % 2) * 6)
            for cx in range(3) for cy in range(2)]


SEMILLAS = _semillas()
PLACAS = {}


def placa(x, y):
    """Costra sobre lava (Voronoi de período 64x24): centro negro, borde rojo, grieta viva."""
    u, v = x % 64, y % 24
    if (u, v) not in PLACAS:
        d = sorted(math.hypot(min(abs(u - a % 64), 64 - abs(u - a % 64)),
                              min(abs(v - b % 24), 24 - abs(v - b % 24)) * 1.8) for a, b in SEMILLAS)
        borde = d[1] - d[0]
        oscuro, rojo, vivo = PALS["ascua"]
        PLACAS[u, v] = vivo if borde < 2.2 else rojo if borde < 4.5 or (d[0] < 4 and (u + v) % 3 == 0) else oscuro
    return PLACAS[u, v]


# ------------------------------------------------------------ montaje
def balsa(img, x, y):
    """Losa de roca que flota (32x8, 4 sprites)."""
    for i in range(32):
        for j in range(8):
            if (j > 5 and (i < 3 or i > 28)) or (j == 0 and (i < 2 or i > 29)):
                continue
            col = 0x657 if j < 2 else 0x324 if j < 5 else 0xC52 if j == 7 else 0x112
            if i % 11 == 6 and 1 < j < 6:
                col = 0x112
            punto(img, x + i, y + j, col)


def roca(img, x, y, k):
    """Bomba volcánica que cae (16x16, 4 sprites)."""
    for i in range(16):
        for j in range(16):
            d = math.hypot(i - 7.5, j - 7.5) + 1.2 * math.sin(i * 1.7 + j * 1.1)
            if d < 7:
                col = 0x112 if d > 5.8 else 0x324
                if (i * 3 + j * 5 + k) % 13 < 3:
                    col = 0xF72
                punto(img, x + i, y + j, col)
    for t in range(1, 14):                                             # la estela
        punto(img, x + 7 + (t % 3) - 1, y - t, 0xFD4 if t < 5 else 0xF72 if t < 10 else 0xC31)


# recorrido de Yara: (cuadro, x del mundo, piso en la banda o None = sobre la lava)
RUTA = ((0, 8, 96), (5, 48, 96), (10, 88, None), (13, 92, None), (17, 120, 72), (20, 144, 72),
        (26, 200, 56), (29, 208, 56), (37, 268, 56), (41, 302, 60), (45, 302, 40),
        (50, 356, 64), (53, 372, 64), (59, 438, 40), (63, 462, 40))


def nivel_lava(t):
    return 112 - 4 * min(8, max(0, (t - 6) // 5))


def recorrido(t):
    """(x del cuadro, pies en pantalla, animación, cuadro)."""
    for (t0, x0, p0), (t1, x1, p1) in zip(RUTA, RUTA[1:]):
        if t0 <= t < t1 or (t1 == RUTA[-1][0] and t >= t1):
            a = min(1.0, (t - t0) / (t1 - t0))
            y0 = nivel_lava(t) - 6 if p0 is None else p0
            y1 = nivel_lava(t) - 6 if p1 is None else p1
            x = int(x0 + (x1 - x0) * a)
            if x0 == 302 and x1 == 302:                                # trepa la cadena
                return x, BANDA + int(y0 + (y1 - y0) * a), "TREPAR_YARA", t
            salto = p0 != p1 or (p0 is None and x1 - x0 > 8)
            if salto:
                return x, BANDA + int(y0 + (y1 - y0) * a - 26 * math.sin(math.pi * a)), "SALTAR", min(6, 1 + int(a * 6))
            return x, BANDA + int(y0), "TRENZA_CORRER" if x1 - x0 > 8 else "TRENZA_QUIETA", t
    return RUTA[-1][1], BANDA + RUTA[-1][2], "TRENZA_CORRER", t


ERUPCION = 34


def escena(capas, t, cuenta=None):
    wx, pie, anim, k = recorrido(t)
    cam = max(0, min(wx + 12 - 120, 192))
    img = [[gfx.rgb(fondo(y))] * W for y in range(H)]
    cra, lad, jue = capas
    w3.pon_capa(img, cra[t % 4], 24, cam // 8)
    calor = lambda y: int(round(.9 * math.sin(y / 2.0 + t * 1.4)))
    w3.pon_capa(img, lad[t % 4], 72, cam // 4, calor)
    nivel = nivel_lava(t)
    vierte = t % 24 >= 10 and t % 24 < 20
    w3.pon_capa(img, jue[(t % 4, nivel, vierte)], BANDA, cam)
    sprites = 8
    for bx, fase in ((88, 0), (160, 2)):                               # las balsas
        sx = bx - cam
        if -32 < sx < W:
            balsa(img, sx, BANDA + nivel - 5 + int(round(1.5 * math.sin((t + fase) * .9))))
            sprites += 4
    sx = 248 - cam                                                     # el Lancero
    if -40 < sx < W + 20:
        pose = ("guardia", "guardia", "carga", "estocada", "estocada", "guardia")[t % 6]
        sprites += t2.figura(img, en.lancero(pose), sx, BANDA + 55, espejo=True)
    sx = 488 - cam                                                     # el Arquero
    if -30 < sx < W + 10:
        sprites += t2.figura(img, en.arquero(("tensa1", "tensa2", "tensa3", "tensa3", "suelta", "suelta")[t % 6]),
                             sx, BANDA + 39, espejo=True)
    if 12 <= t < 30:                                                   # un murciélago
        t3.murcielago(img, 300 - (t - 12) * 14, BANDA + 14 + int(16 * math.sin(t / 2.0)), t // 2 % 2)
        sprites += 4
    cuadros = t2.yara_cuadros(anim)
    for j, f in enumerate(cuadros[k % len(cuadros)]):
        for i, c in enumerate(f):
            if c != ".":
                punto(img, wx - cam + i, pie - 31 + j, t2.COLOR[c])
    if ERUPCION <= t < ERUPCION + 12:                                  # bombas que caen
        for n, (x0, t0, v) in enumerate(((70, 0, 24), (206, 6, 24))):
            y = 20 + (t - ERUPCION - t0) * v
            if t0 <= t - ERUPCION < t0 + 6 and y < BANDA + nivel - 10:
                roca(img, x0 - (t - ERUPCION) * 2, y, n * 4 + t)
                sprites += 4
    rnd = random.Random(31)                                            # pavesas
    for i in range(0 if ERUPCION <= t < ERUPCION + 12 else 4):
        bx, v, f = rnd.randrange(W), rnd.randrange(4, 9), rnd.randrange(130)
        y = 224 - (f + t * v) % 130
        punto(img, int(bx - t * 3) % W, y, 0xFD4 if y > 170 else 0xF72)
    sprites += 0 if ERUPCION <= t < ERUPCION + 12 else 4
    if cuenta is not None:
        cuenta.append(sprites)
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   JADE 73   3-4", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    d = t - ERUPCION
    if 0 <= d < 8:                                                     # temblor
        dx = (3, -3, 2, -2, 2, -1, 1, -1)[d]
        for y in range(24, 232):
            img[y] = img[y][-dx:] + img[y][:-dx]
    if 0 <= d < 3:                                                     # fundido a blanco
        a = (.9, .55, .25)[d]
        for y in range(24, 232):
            img[y] = [tuple(int(v + (255 - v) * a) // 17 * 17 for v in px) for px in img[y]]
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(PALS)
    n = 66
    cra = [crater(f) for f in range(4)]
    lad = [ladera(f) for f in range(4)]
    estados = {(t % 4, nivel_lava(t), 10 <= t % 24 < 20) for t in range(n)}
    jue = {e: juego(*e) for e in estados}
    total = set()
    print("franja    patrones  píxeles corregidos")
    for nombre, lista in (("cráter", cra), ("ladera", lad), ("juego", list(jue.values()))):
        cambiados = [c.ajusta() for c in lista]
        todos = set().union(*(c.patrones() for c in lista))
        total |= todos
        print("%-8s %5d (+%d de animación y subida)  %d" % (nombre, len(lista[0].patrones()),
                                                           len(todos) - len(lista[0].patrones()), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    capas = (cra, lad, jue)
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(n)]
    print("sprites en pantalla: máximo %d de 48 (cuadro %d)" % (max(cuenta), cuenta.index(max(cuenta))))
    gfx.png(os.path.join(carpeta, "escena_3-4.png"), escena(capas, 25), 3)
    gfx.png(os.path.join(carpeta, "escena_3-4b.png"), escena(capas, 36), 3)
    t2.gif_lzw(os.path.join(carpeta, "escena_3-4.gif"), [animar.escala(f, 2) for f in cuadros], 110)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
