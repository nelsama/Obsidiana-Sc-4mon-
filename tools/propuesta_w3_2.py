"""Propuesta de arte del 3-2, «Las forjas» (2026-12-13). No se usa en el build.

Uso: python tools/propuesta_w3_2.py [carpeta]

Interior de la fortaleza, rojo y bronce. Franjas de scroll por línea:

  HUD      líneas   8-23   quieta
  bóvedas  líneas  24-79   cam/4  (arcos de ladrillo y cadenas)
  hornos   líneas  80-127  cam/2  (bocas con fuego, tubos, ruedas)
  juego    líneas 128-231  cam    (viga, martillo, crisol, reja, canal)

Las trampas (martillo y chorro) son de fondo, como las del templo; la reja es
de fondo CON prioridad, así la cautiva (sprite) queda detrás. Se cuentan los
patrones y los sprites de la pantalla. Escribe escena_3-2.png y .gif.
"""
import math
import os
import random
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_amazonas as am  # noqa: E402
import propuesta_enemigos3 as en  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_w3 as w3  # noqa: E402

W, H = w3.W, w3.H
Capa, punto = w3.Capa, w3.punto

# Las 8 paletas de fondo. La 4.ª ("sombra") usa 2 colores: la entrada 15 es el
# color de fondo. El HUD usa la del bronce. "rojo" es el bronce al rojo: sus
# colores se reescriben para que lata; igual "metal".
PALS = {
    "pared":  (0x301, 0x512, 0x733),
    "horno":  (0x612, 0xD41, 0xFB3),
    "hierro": (0x112, 0x445, 0x89A),
    "sombra": (0x201, 0x411, 0x411),
    "bronce": (0x421, 0x964, 0xEB5),
    "rojo":   (0x811, 0xD42, 0xFA4),
    "metal":  (0xE50, 0xFA2, 0xFF9),
    "suelo":  (0x112, 0x323, 0x646),
}
CIELO = ((0, 0x100), (24, 0x100), (80, 0x200), (128, 0x301), (176, 0x511), (216, 0x822))


def fondo(y):
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1]


def ladrillos(c, x0, y0, x1, y1):
    osc, med, cla = PALS["pared"]
    c.rect(x0, y0, x1, y1, med)
    for y in range(y0, y1, 8):
        c.rect(x0, y + 7, x1, y + 8, osc)
        for x in range(x0 + (8 if (y // 8) % 2 else 0), x1, 16):
            c.rect(x + 15, y, x + 16, y + 7, osc)
            c.rect(x, y, x + 15, y + 1, cla)


# ------------------------------------------------------------ capas
def bovedas():
    c = Capa(256, 56)
    osc, med, cla = PALS["pared"]
    io, im, il = PALS["hierro"]
    ladrillos(c, 0, 0, 256, 56)
    for cx in (64, 192):                                               # arcos en sombra
        for y in range(8, 56):
            r = 40 if y >= 32 else int(math.sqrt(max(0, 40 ** 2 - ((32 - y) * 1.6) ** 2)))
            c.rect(cx - r, y, cx + r, y + 1, None)
            c.rect(cx - r - 3, y, cx - r, y + 1, cla)
            c.rect(cx + r, y, cx + r + 3, y + 1, osc)
        c.rect(cx - 4, 2, cx + 4, 10, cla)                             # clave
    for x0, largo in ((48, 40), (80, 26), (176, 30), (208, 48)):        # cadenas
        for y in range(8, largo):
            if y % 8 < 5:
                c.rect(x0 + 2, y, x0 + 3, y + 1, im)
                c.rect(x0 + 5, y, x0 + 6, y + 1, io)
            if y % 8 in (0, 4):
                c.rect(x0 + 2, y, x0 + 6, y + 1, il)
        c.rect(x0 + 1, largo, x0 + 7, largo + 2, im)                   # gancho
        c.rect(x0 + 6, largo + 2, x0 + 7, largo + 6, im)
        c.rect(x0 + 3, largo + 5, x0 + 7, largo + 6, im)
    c.rect(0, 0, 256, 3, osc)
    return c


def hornos(fase=0):
    c = Capa(256, 48)
    osc, med, cla = PALS["pared"]
    f0, f1, f2 = PALS["horno"]
    bo, bm, bl = PALS["bronce"]
    ladrillos(c, 0, 0, 256, 48)
    c.rect(0, 0, 256, 2, cla)
    for x0 in (24, 152):                                               # bocas de horno
        for y in range(8, 48):
            r = 24 if y >= 24 else int(math.sqrt(max(0, 24 ** 2 - ((24 - y) * 1.5) ** 2)))
            c.rect(x0 + 24 - r - 3, y, x0 + 24 + r + 3, y + 1, bm)
            c.rect(x0 + 24 - r, y, x0 + 24 + r, y + 1, f0)
        for x in range(x0 + 2, x0 + 46):                               # llamas
            u = (x - x0) * .45 + fase * math.tau / 4
            alto = int(14 + 7 * math.sin(u) + 4 * math.sin(u * 2.3 + fase * 2))
            borde = abs(x - x0 - 24)
            alto = max(3, alto - max(0, borde - 14))
            c.rect(x, 48 - alto, x + 1, 48, f1)
            c.rect(x, 48 - alto // 2, x + 1, 48, f2)
        for x in range(x0 + 4, x0 + 46, 8):                            # parrilla
            c.rect(x, 40, x + 2, 48, bo)
        c.rect(x0, 40, x0 + 48, 42, bo)
    for x0 in (96, 224):                                               # tubos de bronce
        for x, col in ((x0, bo), (x0 + 1, bm), (x0 + 2, bm), (x0 + 3, bl), (x0 + 4, bm), (x0 + 5, bo)):
            c.rect(x, 0, x + 1, 48, col)
        for y in (8, 32):
            c.rect(x0 - 2, y, x0 + 8, y + 4, bm)
            c.rect(x0 - 2, y, x0 + 8, y + 1, bl)
    cx, cy = 128, 26                                                   # rueda dentada
    for y in range(8, 45):
        for x in range(cx - 19, cx + 19):
            d, a = math.hypot(x + .5 - cx, y + .5 - cy), math.atan2(y + .5 - cy, x + .5 - cx)
            diente = 17 if math.cos(a * 10) > 0 else 14
            if d <= diente and (d > 9 or d < 4 or abs(math.sin(a * 2)) < .25):
                c.px(x, y, bo if d > 12 else bm)
    return c


def juego(fase=0, golpe=0, vertido=True):
    """golpe: filas de 8 px que ha bajado el martillo (0-6); vertido: cae metal."""
    c = Capa(512, 104)
    osc, med, cla = PALS["pared"]
    io, im, il = PALS["hierro"]
    bo, bm, bl = PALS["bronce"]
    ro, rm, rl = PALS["rojo"]
    m0, m1, m2 = PALS["metal"]
    so, sm, sc = PALS["suelo"]
    SUE = 80
    # viga de hierro de la que cuelga todo: por encima se camina (2.º nivel)
    for x0, x1 in ((0, 88), (112, 360), (384, 512)):
        c.rect(x0, 0, x1, 8, im)
        c.rect(x0, 0, x1, 2, il)                                       # el piso, con canto claro
        c.rect(x0, 7, x1, 8, io)
        for x in range(x0 + 3, x1 - 2, 8):
            c.px(x, 1, im)
            c.px(x + 1, 1, im)
        for x in range(x0 + 4, x1 - 4, 16):
            c.rect(x, 3, x + 2, 5, il)
            c.px(x + 2, 5, io)
        for x in (x0, x1 - 2):                                         # testas en los huecos
            if 0 < x < 510:
                c.rect(x, 0, x + 2, 8, io)
    # suelo: chapas de basalto con zócalo
    c.rect(0, SUE, 512, 104, sm)
    c.rect(0, SUE, 512, SUE + 2, sc)
    for x in range(0, 512, 32):
        c.rect(x, SUE + 2, x + 1, SUE + 16, so)
        c.rect(x + 3, SUE + 4, x + 5, SUE + 6, sc)
    c.rect(0, SUE + 16, 512, SUE + 18, so)
    # el martillo pilón (x 144-184)
    hy = 8 + golpe * 8
    for y in range(8, hy):                                             # émbolo anillado
        anillo = y % 8 < 2
        for x, col in zip(range(158, 170), (io, io if not anillo else im, im, il, il, im, im, im, im, io, io, io)):
            if anillo or 160 <= x < 168:
                c.px(x, y, col)
        if y % 8 == 2:
            c.rect(160, y, 168, y + 1, io)
    for x, a in ((136, 128), (184, 192)):                              # guías con remaches
        c.rect(x + 1, 8, x + 7, SUE, io)
        c.rect(x + 2, 8, x + 4, SUE, im)
        c.rect(x + 2, 8, x + 3, SUE, il)
        for y in range(12, SUE, 8):
            c.rect(x + 3, y, x + 6, y + 3, im)
            c.px(x + 3, y, il)
            c.px(x + 5, y + 2, io)
    # fila 1: collar de hierro
    c.rect(144, hy, 184, hy + 8, im)
    c.rect(144, hy, 184, hy + 1, il)
    c.rect(144, hy + 6, 184, hy + 8, io)
    for x in range(146, 184, 8):
        c.rect(x, hy + 2, x + 3, hy + 5, il)
        c.px(x + 2, hy + 4, io)
        c.px(x + 1, hy + 5, io)
        c.px(x + 2, hy + 5, io)
    # fila 2: bronce acanalado con la máscara del imperio
    c.rect(144, hy + 8, 184, hy + 16, bm)
    c.rect(144, hy + 8, 184, hy + 9, bl)
    c.rect(144, hy + 15, 184, hy + 16, bo)
    for x in (147, 151, 155, 171, 175, 179):
        c.rect(x, hy + 10, x + 1, hy + 14, bl)
        c.rect(x + 1, hy + 10, x + 2, hy + 14, bo)
    MASC = ("l..........l",
            "ll.llllll.ll",
            ".lllmmmmlll.",
            "..mooMMoom..",
            "..mmmllmmm..",
            "...moooom...",
            "....mmmm....")
    for y, fila in enumerate(MASC):
        for x, ch in enumerate(fila):
            if ch != ".":
                c.px(158 + x, hy + 8 + y, {"l": bl, "o": bo, "m": bm, "M": bl}[ch])
    for x in (156, 171):
        c.rect(x, hy + 9, x + 1, hy + 15, bo)
    # fila 3: la cara al rojo, agrietada y más clara donde golpea
    c.rect(144, hy + 16, 184, hy + 24, rm)
    c.rect(144, hy + 16, 184, hy + 18, ro)
    for x in range(144, 184):
        if (x * 3) % 7 < 3:
            c.px(x, hy + 18, ro)
        if (x * 5) % 11 < 4:
            c.px(x, hy + 21, rl)
        c.rect(x, hy + 22, x + 1, hy + 24, rl)
    for x0 in (150, 163, 176):                                         # grietas
        for k, dx in enumerate((0, 1, 1, 0, -1, -1)):
            c.px(x0 + dx, hy + 16 + k, ro)
            c.px(x0 + dx + 1, hy + 17 + k, rl)
    for x in (144, 183):                                               # esquinas achaflanadas
        for y in (hy, hy + 23):
            c.px(x, y, None)
    # el yunque grande: tajo de bronce remachado, marcado por los golpes
    c.rect(144, SUE - 8, 184, SUE, bm)
    c.rect(144, SUE - 8, 184, SUE - 7, bl)
    c.rect(144, SUE - 6, 184, SUE - 5, bo)
    c.rect(144, SUE - 1, 184, SUE, bo)
    for x in range(147, 184, 8):
        c.rect(x, SUE - 4, x + 2, SUE - 2, bl)
        c.rect(x + 1, SUE - 3, x + 3, SUE - 1, bo)
        c.rect(x + 5, SUE - 5, x + 6, SUE - 1, bo)
    for x in (152, 153, 161, 170, 171, 172):                           # muescas
        c.px(x, SUE - 7, bo)
    # yunque del forjador y la pieza al rojo (x 232-264)
    c.rect(232, SUE - 16, 264, SUE - 10, im)
    c.rect(232, SUE - 16, 264, SUE - 14, il)
    c.rect(240, SUE - 10, 256, SUE - 4, io)
    c.rect(234, SUE - 4, 262, SUE, im)
    c.rect(238, SUE - 19, 258, SUE - 16, rl)
    c.rect(238, SUE - 17, 258, SUE - 16, rm)
    # el crisol que vuelca (x 304-344) y el chorro
    for x0 in (308, 336):                                              # cadenas de la viga
        for y in range(8, 16):
            if y % 4 < 3:
                c.px(x0, y, il)
                c.px(x0 + 3, y, io)
            if y % 4 in (0, 2):
                c.rect(x0 + 1, y, x0 + 3, y + 1, im)
    # la boca: aro de hierro con remaches y el metal asomando
    c.rect(304, 16, 344, 24, im)
    c.rect(304, 16, 344, 17, il)
    c.rect(308, 18, 340, 21, m1 if False else io)
    for x in range(308, 340):
        ola = 1 if (x + fase * 3) % 8 < 3 else 0
        c.rect(x, 19 - ola, x + 1, 21, il if vertido and ola else im)
    for x in range(306, 344, 7):
        c.px(x, 22, il)
        c.px(x + 1, 23, io)
    c.rect(304, 23, 344, 24, io)
    # el cuerpo: duelas de bronce, dos zunchos remachados y abolladuras
    for y in range(24, 40):
        k = (y - 24) // 3
        x0, x1 = 305 + k, 343 - k
        for x in range(x0, x1):
            u = (x - x0) / max(1, x1 - x0 - 1)
            col = bl if .12 < u < .24 else bo if u > .8 or u < .05 else bm
            if (x - 304) % 9 == 0:
                col = bo
            elif (x - 304) % 9 == 1 and u < .7:
                col = bl
            elif u > .62 and (x + y) % 2 == 0:
                col = bo                                               # tramado de sombra
            c.px(x, y, col)
        if y in (26, 27, 36, 37):
            for x in range(x0, x1):
                c.px(x, y, bm if y in (26, 36) else bo)
            for x in range(x0 + 2, x1 - 1, 6):
                c.px(x, y, bl)
        c.px(x0, y, bo)
        c.px(x1 - 1, y, bo)
    for x, y in ((316, 30), (317, 31), (329, 29), (330, 29), (322, 34)):
        c.px(x, y, bo)
        c.px(x + 1, y + 1, bl)
    # el fondo, al rojo por el calor
    for y in range(40, 48):
        k = (y - 40)
        x0, x1 = 310 + k + k // 3, 338 - k - k // 3
        for x in range(x0, x1):
            u = (x - x0) / max(1, x1 - x0 - 1)
            col = ro if y >= 46 or u > .82 or u < .08 else rm
            if 42 <= y < 45 and .2 < u < .55 and (x + y) % 2 == 0:
                col = rl
            if y == 40 or (y == 43 and (x % 6) < 2):
                col = rl if y == 40 else ro
            c.px(x, y, col)
    if vertido:
        for y in range(20, SUE + 4):                                   # el chorro
            d = int(round(1.4 * math.sin((y - fase * 6) * math.tau / 24)))
            x = 342 + (min(y - 20, 12)) // 2 + d
            c.rect(x, y, x + 6, y + 1, m0)
            c.rect(x + 1, y, x + 5, y + 1, m1)
            c.rect(x + 2, y, x + 4, y + 1, m2 if (y - fase * 6) % 12 < 8 else m1)
        for k in range(6):
            r = (fase + k) % 4
            c.rect(338 + k * 4, SUE - r * 3 - 2, 340 + k * 4, SUE - r * 3, m2)
    # canal de metal fundido en el suelo (x 336-392)
    c.rect(332, SUE, 396, SUE + 14, so)
    for x in range(336, 392):
        ola = int(round(1 + math.sin((x + fase * 4) * math.tau / 16)))
        c.rect(x, SUE + 2 + ola, x + 1, SUE + 12, m1)
        c.rect(x, SUE + 2 + ola, x + 1, SUE + 4 + ola, m2)
        c.rect(x, SUE + 9, x + 1, SUE + 12, m0)
    # la cadena gruesa de bronce (x 96-104), de la viga al suelo
    for y in range(0, SUE - 4):
        u = y % 8
        if u < 5:                                                      # eslabón de frente
            c.px(97, y, bl)
            c.px(98, y, bm)
            c.px(101, y, bm)
            c.px(102, y, bo)
            if u in (0, 4):
                c.rect(98, y, 102, y + 1, bl if u == 0 else bo)
        if u >= 3 or u == 0:                                           # eslabón de canto
            c.px(99, y, bl)
            c.px(100, y, bm)
    c.rect(95, SUE - 6, 105, SUE - 3, bm)                              # contrapeso
    c.rect(95, SUE - 6, 105, SUE - 5, bl)
    c.rect(95, SUE - 4, 105, SUE - 3, bo)
    # la celda de la cautiva (x 416-472): hueco oscuro y marco
    c.rect(416, 24, 472, SUE, None)
    ladrillos(c, 408, 16, 480, 24)
    for x in (408, 472):
        ladrillos(c, x, 24, x + 8, SUE)
    # columnas del fondo de la sala
    for x0 in (48, 200, 488):
        c.rect(x0, 8, x0 + 16, SUE, so)
        c.rect(x0 + 2, 8, x0 + 4, SUE, sm)
        c.rect(x0 - 4, 8, x0 + 20, 14, sm)
        c.rect(x0 - 4, SUE - 8, x0 + 20, SUE, sm)
    return c


def reja():
    """Barrotes de la celda: fondo con prioridad, encima de los sprites."""
    c = Capa(512, 104)
    io, im, il = PALS["hierro"]
    for x in range(418, 472, 9):
        c.rect(x, 24, x + 1, 80, il)
        c.rect(x + 1, 24, x + 2, 80, im)
    for y in (32, 68):
        c.rect(416, y, 472, y + 3, im)
        c.rect(416, y, 472, y + 1, il)
    return c


# ------------------------------------------------------------ montaje
def figura(img, L, cx, pie, espejo=False):
    """Pinta un enemigo con el centro del cuerpo en cx y los pies en 'pie'."""
    if espejo:
        M = en.Lienzo()
        M.g = [f[::-1] for f in L.g]
        M.m = [f[::-1] for f in L.m]
        en.pinta(img, M, cx - (en.W - 1 - 24), pie - en.SUELO)
        return en.sprites(M)
    en.pinta(img, L, cx - 22, pie - en.SUELO)
    return en.sprites(L)


def amazona(img, datos, x, pie):
    g = am.amazona(animar.lee("gfx/yara/animaciones.txt"), datos)
    for j, f in enumerate(g):
        for i, c in enumerate(f):
            if c is not None:
                punto(img, x + i, pie - 31 + j, c)


# golpe del martillo por cuadro: quieto, tiembla (aviso), cae, aguanta, sube
MARTILLO = (0,) * 8 + (1, 0, 1, 0, 1, 0) + (3, 6, 6, 6, 6, 6) + (5, 4, 3, 2, 1, 1, 0, 0)


ANIMS = "gfx/yara/animaciones.txt+gfx/yara/piernas.txt+gfx/yara/trepar.txt"
COLOR = {"1": 0x310, "2": 0xA53, "3": 0xE86, "r": 0xC42, "4": 0x821}
YARA = {}


def yara_cuadros(nombre):
    if nombre not in YARA:
        cfg = animar.lee(ANIMS)
        for n, _, fr in cfg["anims"]:
            YARA[n] = [animar.compone(cfg, [c for c in f if not c[0].startswith("LANZA")]) for f in fr]
    return YARA[nombre]


def recorrido(t):
    """(x del cuadro en el mundo, y de los pies en pantalla, animación, cuadro)."""
    piso, viga = 208, 128
    if t < 6:                                       # por abajo hasta la cadena
        return 40 + t * 8, piso, "TRENZA_CAMINAR", t
    if t < 18:                                      # trepa
        return 88, piso - (t - 5) * 80 // 12, "TREPAR_YARA", t
    if t < 20:                                      # salta de la cadena a la viga
        a = (t - 17) / 2
        return 88 + int(18 * a), viga - int(10 * math.sin(math.pi * a)), "SALTAR", 3
    if t < 44:                                      # arriba, sobre las trampas
        return 106 + (t - 19) * 236 // 24, viga, "TRENZA_CAMINAR", t
    if t < 50:                                      # salta el hueco
        a = (t - 43) / 6
        return 342 + int(48 * a), viga - int(26 * math.sin(math.pi * a)), "SALTAR", 1 + t - 44
    return 390 + (t - 49) * 9, viga, "TRENZA_CAMINAR", t


def escena(capas, t, cuenta=None):
    wx, pie, anim, k = recorrido(t)
    cam = max(0, min(wx + 12 - 110, 220))
    img = [[gfx.rgb(fondo(y))] * W for y in range(H)]
    bov, hor, jue, rej = capas
    w3.pon_capa(img, bov, 24, cam // 4)
    w3.pon_capa(img, hor[t % len(hor)], 80, cam // 2)
    golpe, fase, vierte = MARTILLO[t % len(MARTILLO)], t % 4, t % 28 < 20
    w3.pon_capa(img, jue[(fase, golpe, vierte)], 128, cam)
    sue = 128 + 80
    sprites = 0
    # la cautiva tras la reja
    sx = 432 - cam
    if -24 < sx < W:
        amazona(img, am.AMAZONAS[0], sx, sue - 1)
        sprites += 9
    w3.pon_capa(img, rej, 128, cam) if cam + W > 416 else None
    # el forjador golpea la pieza del yunque (mira a la izquierda)
    pose = ("alza1", "alza2", "alza2", "golpe1", "golpe2", "golpe3", "golpe3")[t % 7]
    sx = 276 - cam
    if -30 < sx < W + 30:
        sprites += figura(img, en.forjador(pose), sx, sue - 1, espejo=True)
    # Yara: camina, trepa la cadena y sigue por la viga
    cuadros_ = yara_cuadros(anim)
    for j, f in enumerate(cuadros_[k % len(cuadros_)]):
        for i, c in enumerate(f):
            if c != ".":
                punto(img, wx - cam + i, pie - 32 + j, COLOR[c])
    sprites += 8
    # chispas (sprites 32-47): del yunque y del chorro
    rnd = random.Random(5 + t % 7)
    chispas = 0
    for wx, activo in ((246, pose.startswith("golpe")), (356, vierte and not pose.startswith("golpe"))):
        sx = wx - cam
        if activo and 0 <= sx < W:
            for i in range(2):
                dx, dy = rnd.randrange(-16, 17), rnd.randrange(0, 18)
                punto(img, sx + dx, sue - 14 - dy, 0xFF9)
                punto(img, sx + dx - (1 if dx > 0 else -1), sue - 13 - dy, 0xFA2)
                chispas += 1
    if cuenta is not None:
        cuenta.append(sprites + chispas)
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   JADE 41   3-2", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    return img


def gif_lzw(ruta, frames, ms):
    """Como animar.gif pero comprimido (LZW): los recorridos largos pesan poco."""
    colores = sorted({px for f in frames for fila in f for px in fila})
    assert len(colores) <= 256
    idx = {c: k for k, c in enumerate(colores)}
    h, w = len(frames[0]), len(frames[0][0])
    out = [b"GIF89a", struct.pack("<HHBBB", w, h, 0xF7, 0, 0),
           b"".join(bytes(c) for c in colores) + bytes(3 * (256 - len(colores))),
           b"!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"]
    for f in frames:
        datos = bytes(idx[px] for fila in f for px in fila)
        bits, nbits, ancho, tabla, sig = 0, 0, 9, {}, 258
        comp = bytearray()

        def emite(cod):
            nonlocal bits, nbits
            bits |= cod << nbits
            nbits += ancho
            while nbits >= 8:
                comp.append(bits & 255)
                bits >>= 8
                nbits -= 8
        emite(256)
        act = datos[0]
        for b in datos[1:]:
            clave = (act << 8) | b
            if clave in tabla:
                act = tabla[clave]
                continue
            emite(act)
            tabla[clave] = sig
            if sig >= (1 << ancho) and ancho < 12:
                ancho += 1
            sig += 1
            if sig >= 4095:
                emite(256)
                tabla, sig, ancho = {}, 258, 9
            act = b
        emite(act)
        emite(257)
        if nbits:
            comp.append(bits & 255)
        out.append(b"!\xf9\x04\x04" + struct.pack("<H", ms // 10) + b"\x00\x00")
        out.append(b"," + struct.pack("<HHHHB", 0, 0, w, h, 0) + b"\x08")
        for i in range(0, len(comp), 255):
            out.append(bytes([len(comp[i:i + 255])]) + bytes(comp[i:i + 255]))
        out.append(b"\x00")
    out.append(b";")
    with open(ruta, "wb") as fh:
        fh.write(b"".join(out))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(PALS)                            # Capa.ajusta usa las paletas de este nivel
    n = 54
    bov = bovedas()
    hor = [hornos(f) for f in range(4)]
    estados = {(t % 4, MARTILLO[t % len(MARTILLO)], t % 28 < 20) for t in range(n)}
    jue = {e: juego(*e) for e in estados}
    rej = reja()
    total = set()
    print("franja    patrones  píxeles corregidos")
    for nombre, lista in (("bóvedas", [bov]), ("hornos", hor), ("juego", list(jue.values())), ("reja", [rej])):
        cambiados = [c.ajusta() for c in lista]
        todos = set().union(*(c.patrones() for c in lista))
        total |= todos
        print("%-8s %5d (+%d de animación)  %d" % (nombre, len(lista[0].patrones()),
                                                  len(todos) - len(lista[0].patrones()), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    capas = (bov, hor, jue, rej)
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(n)]
    print("sprites en pantalla: máximo %d de 48" % max(cuenta))
    gfx.png(os.path.join(carpeta, "escena_3-2.png"), escena(capas, 34), 3)
    gfx.png(os.path.join(carpeta, "escena_3-2b.png"), escena(capas, 12), 3)
    gif_lzw(os.path.join(carpeta, "escena_3-2.gif"), [animar.escala(f, 2) for f in cuadros], 110)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
