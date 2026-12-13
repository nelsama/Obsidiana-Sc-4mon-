"""Propuesta de arte del 3-3, «Las murallas» (2026-12-13). No se usa en el build.

Uso: python tools/propuesta_w3_3.py [carpeta]

Noche sobre la fortaleza asediada, lava abajo. Franjas de scroll por línea:

  HUD      líneas   8-23   quieta
  cielo    líneas  24-95   cam/8  (luna, estrellas, humo, resplandor)
  ciudad   líneas  96-135  cam/4  (torres y tejados ardiendo)
  juego    líneas 136-231  cam    (torres, puentes de cuerda, lava)

Columnas rotas y humo del primer plano son fondo CON prioridad: tapan a Yara.
Escribe escena_3-3.png, escena_3-3b.png y escena_3-3.gif.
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

W, H = w3.W, w3.H
Capa, punto = w3.Capa, w3.punto

# Las 8 paletas de fondo. La 4.ª ("lejos") usa 2 colores: la entrada 15 es el
# color de fondo. El HUD usa la del bronce.
PALS = {
    "cielo":  (0x67A, 0xBCE, 0xFFF),
    "humo":   (0x223, 0x335, 0x557),
    "fuego":  (0xB21, 0xF71, 0xFD4),
    "lejos":  (0x102, 0x214, 0x214),
    "muro":   (0x223, 0x446, 0x779),
    "bronce": (0x421, 0x964, 0xEB5),
    "madera": (0x210, 0x532, 0x975),
    "sombra": (0x101, 0x213, 0x435),
}
CIELO = ((0, 0x001), (24, 0x001), (56, 0x103), (80, 0x215), (100, 0x426), (120, 0x635),
         (136, 0x213), (184, 0x313), (200, 0x622), (216, 0xB31))


def fondo(y):
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1]


# ------------------------------------------------------------ capas
def cielo():
    c = Capa(512, 72)
    a, b, l = PALS["cielo"]
    ho, hm, hl = PALS["humo"]
    rnd = random.Random(4)
    estrellas = [(rnd.randrange(8), rnd.randrange(8)) for _ in range(3)]
    for k in range(46):                                                # 3 tiles de estrellas, repetidos
        dx, dy = estrellas[k % 3]
        x, y = rnd.randrange(64) * 8 + dx, rnd.randrange(6) * 8 + dy
        c.px(x, y, l if k % 7 == 0 else b)
    cx, cy = 200, 22                                                   # la luna, con cráteres
    c.elipse(cx, cy, 15, 15, b)
    c.elipse(cx - 2, cy - 2, 12, 12, l)
    for dx, dy, r in ((-5, -3, 3.5), (4, 4, 2.5), (6, -6, 1.8), (-3, 7, 1.6)):
        c.elipse(cx + dx, cy + dy, r, r, b)
        c.elipse(cx + dx + .6, cy + dy + .6, r * .5, r * .5, a)
    for x0, y0, n in ((40, 44, 1.0), (168, 36, 1.0), (304, 52, 1.0), (440, 28, 1.0)):   # humo (la misma)
        for dx, dy, rx, ry in ((0, 0, 30, 7), (-18, 4, 18, 6), (20, 3, 22, 7), (4, -5, 16, 7), (40, 7, 14, 4)):
            c.elipse(x0 + dx * n, y0 + dy * n, rx * n, ry * n, hm)
        for dx, dy, rx, ry in ((4, -7, 11, 4), (-10, -1, 12, 3)):
            c.elipse(x0 + dx * n, y0 + dy * n, rx * n, ry * n, hl)
    return c


def ciudad(fase=0):
    c = Capa(256, 40)
    lo, lm, _ = PALS["lejos"]
    f0, f1, f2 = PALS["fuego"]
    rnd = random.Random(9)
    x = 0
    tejados = []
    while x < 256:
        ancho = rnd.choice((16, 24, 32))
        alto = rnd.choice((16, 24, 30))
        y0 = 40 - alto
        ancho = min(ancho, 256 - x)
        c.rect(x, y0, x + ancho, 40, lm)
        c.rect(x, y0, x + 2, 40, lo)
        if rnd.random() < .5:                                          # tejado en punta
            for k in range(8):
                c.rect(x + ancho // 2 - k, y0 - 8 + k, x + ancho // 2 + k, y0 - 7 + k, lo)
        else:                                                          # almenas
            for i in range(x, x + ancho - 3, 8):
                c.rect(i, y0 - 4, i + 4, y0, lm)
        for wy in range(y0 + 6, 36, 10):
            for wx in range(x + 5, x + ancho - 4, 9):
                if rnd.random() < .4:
                    c.rect(wx, wy, wx + 2, wy + 4, f1)
                    c.px(wx, wy, f2)
        tejados.append((x, x + ancho, y0))
        x += ancho
    for x0 in (40, 168):                                               # incendios
        base = next(y for a, b, y in tejados if a <= x0 < b) + 1
        for i in range(-10, 11):
            alto = int(10 - abs(i) * .7 + 3 * math.sin(i * 1.3 + fase * math.tau / 4))
            c.rect(x0 + i, base - max(0, alto), x0 + i + 1, base, f0 if abs(i) > 5 else f1)
            c.rect(x0 + i, base - max(0, alto // 2), x0 + i + 1, base, f2 if abs(i) < 4 else f1)
    return c


TORRES = ((0, 80, 32), (232, 312, 32), (440, 512, 16))                 # (x0, x1, altura del piso)
PUENTES = ((80, 232, 40), (312, 440, 40))                              # (x0, x1, altura en los extremos)


def cubierta(x):
    """Altura (en la banda) del tablón del puente en x, con su comba."""
    for x0, x1, y in PUENTES:
        if x0 <= x < x1:
            medio = (x - x0) // 8 * 8 + 4
            return y + 4 * int(round(3.5 * math.sin(math.pi * medio / (x1 - x0))))
    return None


def juego(fase=0, roto=0):
    """roto: tablones caídos del 2.º puente, desde la izquierda (0-6)."""
    c = Capa(512, 96)
    mo, mm, ml = PALS["muro"]
    so, sm, sl = PALS["sombra"]
    wo, wm, wl = PALS["madera"]
    bo, bm, bl = PALS["bronce"]
    f0, f1, f2 = PALS["fuego"]
    LAVA = 80
    for x0, x1, top in TORRES:
        c.rect(x0, top, x1, 96, mm)
        for y in range(top + 8, 96, 8):                                # sillares
            c.rect(x0, y - 1, x1, y, mo)
            for x in range(x0 + (8 if (y // 8) % 2 else 0), x1, 16):
                c.rect(x, y - 8, x + 1, y - 1, mo)
                c.rect(x + 1, y - 8, x + 15, y - 7, ml)
        c.rect(x0, top, x1, top + 2, ml)                               # adarve pisable
        c.rect(x0, top + 2, x1, top + 6, bm)                           # zuncho de bronce
        c.rect(x0, top + 2, x1, top + 3, bl)
        for x in range(x0 + 4, x1 - 2, 8):
            c.rect(x, top + 4, x + 2, top + 5, bo)
        c.rect(x0, top + 6, x0 + 3, 96, mo)
        c.rect(x1 - 3, top + 6, x1, 96, so)
        cx = (x0 + x1) // 2
        for y in range(top + 16, top + 32):                            # saetera iluminada
            r = 4 if y > top + 19 else y - top - 15
            c.rect(cx - r, y, cx + r, y + 1, so)
        c.rect(cx - 1, top + 20, cx + 1, top + 29, f1)
        c.px(cx - 1, top + 20, f2)
    for n, (x0, x1, y0) in enumerate(PUENTES):
        for x in range(x0, x1):
            y = cubierta(x)
            tabla = (x - x0) // 8
            caido = n == 1 and tabla < roto
            baranda = y - 18
            if not caido:
                if (x - x0) % 8 < 7:                                   # tablones
                    c.rect(x, y, x + 1, y + 1, wl)
                    c.rect(x, y + 1, x + 1, y + 4, wm)
                    c.rect(x, y + 4, x + 1, y + 5, wo)
                c.px(x, y + 6, wm)                                     # soga de abajo
                c.px(x, baranda, wl)                                   # baranda
                c.px(x, baranda + 1, wo)
                if (x - x0) % 16 == 3:
                    c.rect(x, baranda, x + 1, y, wm)
        if n == 1:                                                     # fuego que avanza
            borde = x0 + roto * 8
            for k in range(3):
                bx = borde + k * 8 + 4
                by = cubierta(bx)
                if by is None:
                    continue
                for i in range(-4, 5):
                    alto = int(11 - abs(i) * 1.8 - (k == 2) * 4 + 3 * math.sin(i + fase * math.tau / 4))
                    if alto > 0:
                        c.rect(bx + i, by - alto, bx + i + 1, by, f0 if abs(i) > 2 else f1)
                        c.rect(bx + i, by - alto // 2, bx + i + 1, by, f2 if abs(i) < 2 else f1)
    for x in range(c.w):                                               # lava
        ola = int(round(1.5 + 1.5 * math.sin((x + fase * 8) * math.tau / 32)))
        if any(x0 <= x < x1 for x0, x1, _ in TORRES):
            continue
        c.rect(x, LAVA + ola, x + 1, LAVA + ola + 2, f2)
        c.rect(x, LAVA + ola + 2, x + 1, 96, f1)
        for y in range(LAVA + 6, 96):
            if math.sin((x + fase * 8) * math.tau / 32 + y * .9) > .7:
                c.px(x, y, f0)
    return c


def delante():
    """Primer plano con prioridad: columnas rotas y jirones de humo."""
    c = Capa(512, 96)
    so, sm, sl = PALS["sombra"]
    ho, hm, hl = PALS["humo"]
    for x0, top in ((144, 8), (384, 24)):
        c.rect(x0, top + 6, x0 + 16, 96, so)
        c.rect(x0 + 3, top + 6, x0 + 5, 96, sm)
        c.rect(x0 + 4, top + 8, x0 + 5, 96, sl)
        for i, dx in enumerate((0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15)):   # rotura
            c.rect(x0 + dx, top + (3, 1, 0, 2, 4, 5, 6, 4, 3, 1, 2, 4, 6, 5, 3, 4)[i], x0 + dx + 1, top + 8, so)
        for y in range(top + 12, 96, 8):                               # tambores de piedra
            c.rect(x0, y, x0 + 16, y + 1, sm)
            c.rect(x0 + 6, y + 2, x0 + 14, y + 3, sm)
            c.rect(x0 + 1, y + 1, x0 + 3, y + 7, sl)
            c.px(x0 + 10, y + 4, sl)
            c.px(x0 + 11, y + 5, sl)
        c.rect(x0 - 4, 72, x0 + 20, 76, sm)
        c.rect(x0 - 4, 72, x0 + 20, 73, sl)
    for cx, cy in ((56, 80), (272, 72), (328, 80), (472, 80)):
        rnd = random.Random(2)                                         # el mismo dibujo: mismos patrones
        for _ in range(9):
            x, y, r = cx + rnd.randrange(-30, 31), cy + rnd.randrange(-5, 7), rnd.randrange(5, 11)
            for yy in range(int(y - r * .6), int(y + r * .6) + 1):
                for xx in range(x - r, x + r + 1):
                    d = ((xx - x) / r) ** 2 + ((yy - y) / (r * .6)) ** 2
                    if d < 1 and (xx + yy) % 2 == 0:                   # tramado: deja ver
                        c.px(xx, yy, hl if d < .25 and yy < y else hm)
    return c


# ------------------------------------------------------------ montaje
MURCIELAGO = (
    (".3..........3...", ".33........33...", ".233......332...", "..2333113332....", "...22311322.....",
     "......1111......", ".......11.......", "................"),
    ("................", "................", ".....3113.......", "...2331133322...", "..233.1111.332..",
     ".33....11....33.", ".3............3.", "................"),
)


def murcielago(img, x, y, k):
    for j, f in enumerate(MURCIELAGO[k]):
        for i, ch in enumerate(f):
            if ch != ".":
                punto(img, x + i, y + j, {"1": 0x101, "2": 0x523, "3": 0x956}[ch])


def flecha(img, x, y, dx, dy):
    """Flecha incendiaria que vuela hacia la izquierda."""
    for i in range(11):
        punto(img, x + i, y - int(i * dy / dx), 0x975)
        punto(img, x + i, y - int(i * dy / dx) + 1, 0x210)
    for ex, ey, col in ((-1, 0, 0xFD4), (-2, 0, 0xFD4), (-1, -1, 0xF71), (-3, 0, 0xF71),
                        (-2, 1, 0xF71), (-4, -1, 0xB21), (1, -2, 0xB21), (-1, 2, 0xB21)):
        punto(img, x + ex, y + ey, col)


BANDA = 136


def recorrido(t):
    """(x del cuadro de Yara en el mundo, y de sus pies, animación, cuadro)."""
    if t < 5:                                       # por la primera torre
        return 24 + t * 8, BANDA + 32, "TRENZA_CORRER", t
    if t < 21:                                      # cruza el puente
        wx = 64 + (t - 5) * 9
        y = cubierta(wx + 12)
        return wx, BANDA + (y if y is not None else 32 if wx < 100 else 40), "TRENZA_CORRER", t
    if t < 31:                                      # salta por encima del Escudero
        a = (t - 20) / 10
        return int(208 + 124 * a), int(BANDA + 40 - 8 * a - 56 * math.sin(math.pi * a)), "SALTAR", min(6, 1 + (t - 21) // 2)
    wx = 332 + (t - 30) * 8                         # el puente en llamas
    y = cubierta(wx + 12)
    return wx, BANDA + (y if y is not None else 40), "TRENZA_CORRER", t


def escena(capas, t, cuenta=None):
    wx, pie, anim, k = recorrido(t)
    cam = max(0, min(wx + 12 - 100, 192))
    img = [[gfx.rgb(fondo(y))] * W for y in range(H)]
    cie, ciu, jue, dlt = capas
    w3.pon_capa(img, cie, 24, cam // 8)
    w3.pon_capa(img, ciu[t % 4], 96, cam // 4)
    roto = max(0, min(6, (t - 32) // 2))
    w3.pon_capa(img, jue[(t % 4, roto)], BANDA, cam)
    sprites = 8
    # el Escudero guarda la segunda torre
    sx = 268 - cam
    if -30 < sx < W + 30:
        pose = "estocada" if 20 <= t < 25 else "bloquea"
        sprites += t2.figura(img, en.escudero(pose), sx, BANDA + 31, espejo=True)
    # el Arquero en la torre alta: tensa, dispara, vuelve a tensar
    sx = 468 - cam
    if -30 < sx < W + 30:
        pose = ("tensa1", "tensa2", "tensa3", "tensa3", "suelta", "suelta")[t % 6]
        sprites += t2.figura(img, en.arquero(pose), sx, BANDA + 15, espejo=True)
    # flechas en vuelo (una desde la torre, otra de fuera de la pantalla)
    for t0, x0, y0 in ((4, 320, BANDA + 14), (16, 320, BANDA + 22), (28, 320, BANDA - 4), (40, 320, BANDA + 6)):
        if 0 <= t - t0 < 12:
            flecha(img, x0 - (t - t0) * 30, y0 + (t - t0) * 3, 30, 3)
            sprites += 2
    # un murciélago en el aire, en onda
    if 8 <= t < 34:
        murcielago(img, 330 - (t - 8) * 13, BANDA - 16 + int(14 * math.sin(t / 2.2)), t // 2 % 2)
        sprites += 4
    cuadros = t2.yara_cuadros(anim)
    for j, f in enumerate(cuadros[k % len(cuadros)]):
        for i, c in enumerate(f):
            if c != ".":
                punto(img, wx - cam + i, pie - 31 + j, t2.COLOR[c])
    w3.pon_capa(img, dlt, BANDA, cam)                                  # prioridad: tapa a Yara
    rnd = random.Random(21)                                            # pavesas
    for i in range(4):
        bx, v, f = rnd.randrange(W), rnd.randrange(3, 7), rnd.randrange(90)
        y = 222 - (f + t * v) % 90
        punto(img, int(bx - t * 3) % W, y, 0xFD4 if y > 170 else 0xF71)
    sprites += 4
    if cuenta is not None:
        cuenta.append(sprites)
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   JADE 58   3-3", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(PALS)
    n = 46
    cie, dlt = cielo(), delante()
    ciu = [ciudad(f) for f in range(4)]
    jue = {e: juego(*e) for e in {(t % 4, max(0, min(6, (t - 32) // 2))) for t in range(n)}}
    total = set()
    print("franja    patrones  píxeles corregidos")
    for nombre, lista in (("cielo", [cie]), ("ciudad", ciu), ("juego", list(jue.values())), ("delante", [dlt])):
        cambiados = [c.ajusta() for c in lista]
        todos = set().union(*(c.patrones() for c in lista))
        total |= todos
        print("%-8s %5d (+%d de animación)  %d" % (nombre, len(lista[0].patrones()),
                                                  len(todos) - len(lista[0].patrones()), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    capas = (cie, ciu, jue, dlt)
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(n)]
    print("sprites en pantalla: máximo %d de 48" % max(cuenta))
    gfx.png(os.path.join(carpeta, "escena_3-3.png"), escena(capas, 16), 3)
    gfx.png(os.path.join(carpeta, "escena_3-3b.png"), escena(capas, 39), 3)
    t2.gif_lzw(os.path.join(carpeta, "escena_3-3.gif"), [animar.escala(f, 2) for f in cuadros], 110)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
