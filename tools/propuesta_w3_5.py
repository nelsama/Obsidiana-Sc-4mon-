"""Propuesta de arte del 3-5, «La sala de la máscara», con las tres fases del
combate con el General (2026-12-13). No se usa en el build.

Uso: python tools/propuesta_w3_5.py [carpeta]

Pantalla fija, sin scroll. La sala es fondo: la máscara gigante (la del
General, mascara_oro), columnas, braseros, estandartes y un suelo de losas
sobre lava que se derrumban. El General va por esqueleto (general_rig).

  Fase 1  sin Lanza: el General está protegido; el suelo se derrumba.
  Fase 2  Yara desvía la estocada más fuerte; la Lanza cae y corre a por ella.
  Fase 3  con la obsidiana: tres golpes rompen armadura y máscara.

Escribe escena_3-5_f1.png, _f2.png, _f3.png y escena_3-5.gif.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import general_rig as gr  # noqa: E402
import gfx  # noqa: E402
import propuesta_interludio2 as i2  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402

W, H = w3.W, w3.H
Capa, punto = w3.Capa, w3.punto

# Las 8 paletas de fondo. La 4.ª ("sombra") usa 2 colores: la entrada 15 es el
# color de fondo. El HUD usa la del oro.
PALS = {
    "muro":   (0x201, 0x312, 0x524),
    "fuego":  (0xC31, 0xF72, 0xFD4),
    "rojo":   (0x400, 0x812, 0xC33),
    "sombra": (0x101, 0x212, 0x212),
    "oro":    (0x630, 0xB82, 0xFD5),
    "piedra": (0x212, 0x434, 0x768),
    "lava":   (0x301, 0x911, 0xF72),
    "hierro": (0x112, 0x445, 0x89A),
}
CIELO = ((0, 0x101), (64, 0x101), (128, 0x202), (176, 0x412), (200, 0x822), (232, 0xA31))
PISO = 200                                      # la cara de arriba de las losas


def fondo(y):
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1]


# ------------------------------------------------------------ la sala
class Calco:
    """Recoge lo que mascara_oro pinta ('0'..'3')."""
    def __init__(self):
        self.p = {}

    def px(self, x, y, v):
        self.p[int(x), int(y)] = v


def sala(fase_fuego=0, rota=0, ojos=False):
    """rota: 0 entera, 1 y 2 agrietada, 3 partida en dos."""
    c = Capa(320, 176)                          # líneas 24-199
    so, sm, sl = PALS["muro"]
    oro = PALS["oro"]
    r0, r1, r2 = PALS["rojo"]
    io, im, il = PALS["hierro"]
    f0, f1, f2 = PALS["fuego"]
    o0, o1 = PALS["sombra"][:2]
    for y in range(0, 176, 16):                                        # sillares grandes
        for x in range(0, 320, 32):
            dx = 16 if (y // 16) % 2 else 0
            c.rect(x + dx, y, x + dx + 31, y + 15, sm)
            c.rect(x + dx, y, x + dx + 31, y + 1, sl)
            c.rect(x + dx, y + 15, x + dx + 32, y + 16, so)
            c.rect(x + dx + 31, y, x + dx + 32, y + 16, so)
    # el nicho de la máscara: arco con dovelas
    for y in range(0, 144):
        r = 64 if y >= 64 else int(math.sqrt(max(0, 64 ** 2 - (64 - y) ** 2)))
        c.rect(160 - r - 6, y, 160 + r + 6, y + 1, sl if y % 16 else so)
        c.rect(160 - r, y, 160 + r, y + 1, None)      # hueco: color de fondo
    calco = Calco()
    i2.mascara_oro(calco, 160, 24, 1.0)
    for (x, y), v in calco.p.items():
        dx = 0
        if rota == 3:                                                  # partida: cada mitad cae a un lado
            dx = -8 if x < 160 + (3 if (y // 6) % 2 else -3) else 8
        if v != "0":
            c.px(x + dx, y - 8, oro[int(v) - 1])
        else:
            c.px(x + dx, y - 8, None)
    if ojos and rota < 3:                                              # los ojos se encienden
        for s in (-1, 1):
            for i in range(8):
                c.rect(160 + s * (8 + i), 79 - i // 2 - 1, 160 + s * (8 + i) + 1, 79 - i // 2 + 2, f1 if i % 3 else f2)
    if rota:                                                           # grietas
        rnd = random.Random(6)
        for k in range(2 if rota == 1 else 5):
            x, y = 160 + rnd.randrange(-22, 23), 30 + rnd.randrange(0, 30)
            for i in range(26):
                x += rnd.choice((-1, 0, 1, 1 if k % 2 else -1))
                y += 1
                c.px(x, y, o0)
                c.px(x + 1, y, oro[2])
    for x0 in (32, 264):                                               # columnas con brasero
        c.rect(x0, 40, x0 + 24, 176, o1)
        c.rect(x0 + 3, 40, x0 + 7, 176, sm)
        c.rect(x0 + 10, 40, x0 + 14, 176, sm)
        c.rect(x0 + 3, 40, x0 + 4, 176, sl)
        for y in range(64, 176, 32):        # (los salientes, a 16 + 32k líneas de la losa: son repisas del juego, 2026-12-17)
            c.rect(x0 - 2, y, x0 + 26, y + 5, oro[1])
            c.rect(x0 - 2, y, x0 + 26, y + 1, oro[2])
            c.rect(x0 - 2, y + 4, x0 + 26, y + 5, oro[0])
        c.rect(x0 - 4, 32, x0 + 28, 40, oro[1])                        # el cuenco
        c.rect(x0 - 4, 32, x0 + 28, 34, oro[2])
        c.rect(x0 + 2, 38, x0 + 22, 40, oro[0])
        for i in range(-12, 13):                                       # las llamas
            alto = int(22 - abs(i) * 1.5 + 5 * math.sin(i * .9 + fase_fuego * math.tau / 4))
            if alto > 0:
                c.rect(x0 + 12 + i, 32 - alto, x0 + 13 + i, 32, f0 if abs(i) > 7 else f1)
                c.rect(x0 + 12 + i, 32 - alto // 2, x0 + 13 + i, 32, f2 if abs(i) < 5 else f1)
    for x0 in (64, 232):                                               # estandartes
        c.rect(x0 - 2, 16, x0 + 26, 19, oro[1])
        for y in range(19, 104):
            onda = int(round(math.sin((y + x0) / 9)))
            fin = 104 - abs((y % 1))
            c.rect(x0 + onda, y, x0 + 24 + onda, y + 1, r1)
            c.rect(x0 + onda, y, x0 + 3 + onda, y + 1, r2)
            c.rect(x0 + 21 + onda, y, x0 + 24 + onda, y + 1, r0)
        for i in range(12):                                            # punta del paño
            c.rect(x0 + i, 104 + i, x0 + 24 - i, 105 + i, r1 if i % 4 else r0)
        for dy in range(-9, 10):                                       # el sol del imperio
            for dx in range(-9, 10):
                d = math.hypot(dx, dy)
                if d < 5 or (7 < d < 9.5 and (dx == 0 or dy == 0 or abs(abs(dx) - abs(dy)) < 2)):
                    c.px(x0 + 12 + dx, 56 + dy, oro[2] if d < 3 else oro[1])
    for x0 in (4, 300):                                                # ventanas a la erupción
        for y in range(56, 144):
            r = 8 if y >= 68 else int(math.sqrt(max(0, 64 - ((68 - y) * .66) ** 2)))
            c.rect(x0 + 8 - r, y, x0 + 8 + r, y + 1, f0 if y < 96 else f1 if y < 128 else f2)
        for x in (x0 + 4, x0 + 11):
            c.rect(x, 58, x + 1, 144, io)
        c.rect(x0, 100, x0 + 16, 102, io)
    return c


def suelo(fase=0, caidas=(), grietas=(), clavada=None):
    """Líneas 200-231: 20 losas de 16x16 sobre la lava."""
    c = Capa(320, 32)
    po, pm_, pl = PALS["piedra"]
    oro = PALS["oro"]
    l0, l1, l2 = PALS["lava"]
    f0, f1, f2 = PALS["fuego"]
    for x in range(320):                                               # la lava de abajo
        ola = int(round(1.5 + 1.5 * math.sin((x + fase * 8) * math.tau / 32)))
        c.rect(x, 16 + ola, x + 1, 18 + ola, f2)
        c.rect(x, 18 + ola, x + 1, 24, f1)
        for y in range(24, 32):
            u, v = (x + 5) % 32, y - 24
            d = math.hypot(min(u, 32 - u), (v - 4) * 2.2)
            c.px(x, y, l2 if d > 13 else l1 if d > 10 else l0)
    for i in range(20):
        if i in caidas:
            continue
        x = i * 16
        c.rect(x, 0, x + 16, 16, pm_)
        c.rect(x, 0, x + 16, 2, pl)
        c.rect(x, 3, x + 16, 5, oro[1])
        c.rect(x, 3, x + 16, 4, oro[2])
        c.rect(x + 15, 5, x + 16, 16, po)
        c.rect(x, 15, x + 16, 16, po)
        c.rect(x + 4, 8, x + 11, 12, po)
        c.rect(x + 5, 9, x + 10, 11, pm_)
        if i in grietas:
            for k, (dx, dy) in enumerate(((7, 1), (8, 3), (7, 5), (6, 7), (8, 9), (9, 11), (8, 13), (9, 15))):
                c.rect(x + dx, dy, x + dx + 1, dy + 2, po)
                c.px(x + dx + 1, dy, f1 if k % 2 else pl)
    return c


# ------------------------------------------------------------ figuras
def general(img, p, cx, mirar=-1, hundido=0):
    """Pinta al General (pose p) con el centro en cx. Devuelve sus sprites."""
    im, _ = gr.pose_img(p)
    g = [f[::-1] for f in im.g] if mirar < 0 else im.g
    x0 = cx - ((gr.W - 1 - gr.CX) if mirar < 0 else gr.CX)
    y0 = PISO - 1 - gr.SUELO + hundido
    for y in range(gr.H):
        for x in range(gr.W):
            if g[y][x] is not None:
                punto(img, x0 + x, y0 + y, g[y][x])
    mejor = 999                                                        # sprites por franjas de 8
    for oy in range(8):
        n = 0
        for b in range(oy - 8, gr.H, 8):
            fin = -1
            for x in range(gr.W):
                if x > fin and any(g[y][x] is not None for y in range(max(0, b), min(gr.H, b + 8))):
                    n, fin = n + 1, x + 7
        mejor = min(mejor, n)
    return mejor


def yara(img, x, pie, anim, k, mirar=1):
    cuadros = t2.yara_cuadros(anim)
    for j, f in enumerate(cuadros[k % len(cuadros)]):
        fila = f if mirar > 0 else f[::-1]
        for i, c in enumerate(fila):
            if c != ".":
                punto(img, x + i, pie - 31 + j, t2.COLOR[c])


def lanza(img, x, y, ang, brillo=False):
    """La Lanza de Obsidiana: 44 px, centrada en (x, y); ang 0 = hacia la derecha."""
    dx, dy = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
    nx, ny = -dy, dx
    for i in range(-22, 14):
        punto(img, int(round(x + dx * i)), int(round(y + dy * i)), 0x643)
        punto(img, int(round(x + dx * i + nx)), int(round(y + dy * i + ny)), 0x210)
    for i in range(12):                                                # la hoja
        ancho = (1, 2, 3, 3, 3, 3, 2, 2, 2, 1, 1, 0)[i]
        for w_ in range(-ancho, ancho + 1):
            col = 0xCDF if w_ == -ancho else 0x68B if w_ < 0 else 0x224
            punto(img, int(round(x + dx * (13 + i) + nx * w_)), int(round(y + dy * (13 + i) + ny * w_)), col)
    for i, col in ((11, 0xEC6), (12, 0xEC6)):
        for w_ in (-2, -1, 0, 1, 2):
            punto(img, int(round(x + dx * i + nx * w_)), int(round(y + dy * i + ny * w_)), col)
    if brillo:
        for i in (16, 22, 27):
            punto(img, int(x + dx * i + nx * 5), int(y + dy * i + ny * 5), 0xCDF)


def chispas(img, x, y, t, n=10, r=14):
    rnd = random.Random(t * 7 + x)
    for _ in range(n):
        a, d = rnd.uniform(0, math.tau), rnd.uniform(3, r)
        px_, py_ = int(x + math.cos(a) * d), int(y + math.sin(a) * d)
        punto(img, px_, py_, 0xFFF)
        punto(img, int(x + math.cos(a) * d * .7), int(y + math.sin(a) * d * .7), 0xFD4)


# ------------------------------------------------------------ el combate
def corre(k):
    """Zancada del General desarmado."""
    a = gr.pose(torso=18, cabeza=-8, mA=40, eA=-20, mB=-30, eB=-50, uA=-30, fA=40, uB=50, fB=130)
    b = gr.pose(torso=20, cabeza=-8, mA=-28, eA=-55, mB=44, eB=-6, uA=55, fA=135, uB=-28, fB=45)
    return gr.interpola(a, b, (.0, .5, 1.0, .5)[k % 4])


def mezcla(a, b, t, lanza_=None):
    p = gr.interpola(gr.POSES[a], gr.POSES[b], max(0.0, min(1.0, t)))
    if lanza_ is not None and p.get("lanza") is None:
        p = dict(p, lanza=lanza_)
    return p


def estado(t):
    """Todo lo que pasa en el cuadro t."""
    e = dict(fase=1, caidas=set(), grietas=set(), rota=0, vida=3, flash=0.0, temblor=0, ojos=False,
             gx=238, gp=mezcla("guardia", "respira", (t % 8) / 8), mira=-1, hundido=0,
             yx=64, yp=PISO, ya=("TRENZA_QUIETA", t // 2), ym=1, lanza=None, suelta=None, chispa=None, azagaya=None)
    if t < 26:                                        # FASE 1
        if t < 6:
            e["gp"] = mezcla("guardia", "carga", t / 5)
            e["ojos"] = t > 2
        elif t < 11:                                  # estocada: Yara salta por encima
            e["gp"], e["gx"] = mezcla("carga", "estocada", (t - 6) / 2), 238 - (t - 6) * 16
            a = (t - 6) / 5
            e["yx"], e["yp"], e["ya"] = int(64 + 40 * a), int(PISO - 56 * math.sin(math.pi * a)), ("SALTAR", t - 5)
        elif t < 18:                                  # patada voladora de vuelta: rueda bajo él
            a = (t - 11) / 6
            k = ("patada_1", "patada_2", "patada_2", "patada_2", "patada_3", "patada_3", "desarmado")[t - 11]
            e["gp"] = dict(gr.POSES[k], lanza=110)
            e["gx"] = int(174 - 70 * a)
            e["yx"], e["ya"] = int(104 + 96 * a), ("TRENZA_CORRER", t)
            e["mira"] = -1
        else:                                         # el barrido rompe el suelo; Yara salta
            e["gx"], e["yx"], e["ym"], e["mira"] = 92, 204, -1, 1
            e["gp"] = mezcla("barrido_1", "barrido_3", (t - 18) / 5)
            if t >= 21:
                a = (t - 21) / 5
                e["yx"], e["yp"], e["ya"] = int(204 - 50 * a), int(PISO - 34 * math.sin(math.pi * a)), ("SALTAR", t - 20)
                e["temblor"] = 1
        e["grietas"] = {i for i, t0 in ((10, 9), (11, 9), (4, 14), (5, 14), (13, 18), (14, 18)) if t0 <= t < t0 + 5}
        e["caidas"] = {i for i, t0 in ((10, 14), (11, 14), (4, 19), (5, 19), (13, 23), (14, 23)) if t >= t0}
        return e
    e["caidas"] = {10, 11, 4, 5, 13, 14}
    if t < 52:                                        # FASE 2
        e["fase"] = 2
        e["yx"], e["gx"] = 134, 244
        if t < 32:
            e["gp"], e["ojos"] = mezcla("guardia", "carga", (t - 26) / 4), True
        elif t < 34:
            e["gp"], e["gx"] = mezcla("carga", "estocada", (t - 31) / 2), 244 - (t - 31) * 28
            e["azagaya"] = (134 + 12, PISO - 16, 20 + (t - 32) * 20)
        elif t < 40:                                  # el choque: la Lanza sale volando
            a = (t - 34) / 5
            e["gp"], e["gx"] = mezcla("estocada", "desarmado", a * 2), 188 + int(14 * a)
            e["gp"] = dict(e["gp"], lanza=None)
            e["yx"] = 134 - int(10 * min(1, a * 2))
            if t == 34:
                e["flash"], e["chispa"] = .85, (166, PISO - 22)
            if t == 35:
                e["flash"], e["chispa"] = .35, (166, PISO - 22)
            e["suelta"] = (int(166 - 130 * a), int(PISO - 24 - 90 * math.sin(math.pi * a) + 8 * a), 20 + a * 250)
        else:                                         # Yara corre a por ella
            a = min(1.0, (t - 40) / 10)
            e["yx"], e["ya"], e["ym"] = int(124 - 86 * a), ("TRENZA_CORRER", t), -1
            if 4 <= t - 40 <= 8:                      # salta el hueco
                b = (t - 44) / 4
                e["yp"], e["ya"] = int(PISO - 30 * math.sin(math.pi * b)), ("SALTAR", t - 42)
            e["gx"], e["gp"] = int(202 - 100 * a), corre(t)
            e["suelta"] = (36, PISO - 10, 270)
        return e
    e["fase"], e["ojos"] = 3, False
    e["yx"], e["gx"], e["gp"] = 40, 108, mezcla("desarmado", "puno", 0)
    if t < 56:                                        # la empuña: destello
        e["gp"] = corre(t) if t < 53 else gr.POSES["desarmado"]
        e["flash"] = .7 if t == 52 else .3 if t == 53 else 0
        e["lanza"] = (e["yx"] + 6, PISO - 22, 90, True)
        return e
    golpes = (58, 66, 76)
    dados = sum(1 for g in golpes if t >= g)
    e["vida"], e["rota"] = 3 - dados, dados
    ultimo = max((g for g in golpes if t >= g), default=None)
    proximo = next((g for g in golpes if t < g), None)
    e["yx"] = 52
    e["lanza"] = (e["yx"] + 8, PISO - 17, 4, True)
    e["gx"] = 118 + dados * 10
    if proximo is not None and proximo - t <= 2:      # Yara embiste
        e["yx"] = 52 + (3 - (proximo - t)) * 10
        e["lanza"] = (e["yx"] + 14, PISO - 17, 2, True)
    if ultimo is not None and t - ultimo < 4:         # el golpe
        e["yx"] = 80 - (t - ultimo) * 8
        e["lanza"] = (e["yx"] + 22, PISO - 18, 0, True)
        e["gp"] = mezcla("aturdido", "desarmado", (t - ultimo) / 4)
        e["gx"] = 118 + dados * 10 - 8 + (t - ultimo) * 2
        e["chispa"] = (e["gx"] - 8, PISO - 34)
        e["flash"] = (.8, .3, 0, 0)[t - ultimo] if dados == 3 else (.4, 0, 0, 0)[t - ultimo]
        e["temblor"] = 1
    elif dados < 3:
        e["gp"] = mezcla("desarmado", "puno", ((t % 6) / 5) if (proximo or 0) - t > 2 else 0)
        e["ojos"] = True
    if dados == 3 and t - ultimo >= 4:                # cae de rodillas; la máscara, partida
        e["gp"], e["hundido"] = gr.POSES["aturdido"], min(14, (t - ultimo - 3) * 3)
        e["gx"] = 148
        e["lanza"] = (e["yx"] + 8, PISO - 24, 70, True)
    return e


N = 90


def escena(capas, t, cuenta=None):
    salas, suelos = capas
    e = estado(t)
    img = [[gfx.rgb(fondo(y))] * W for y in range(H)]
    w3.pon_capa(img, salas[(t % 4, e["rota"], e["ojos"])], 24, 0)
    w3.pon_capa(img, suelos[(t % 4, frozenset(e["caidas"]), frozenset(e["grietas"]))], PISO, 0)
    for i in (10, 11, 4, 5, 13, 14):                                   # losas que caen (sprites)
        t0 = {10: 14, 11: 14, 4: 19, 5: 19, 13: 23, 14: 23}[i]
        if 0 <= t - t0 < 3:
            y = PISO + (t - t0 + 1) * 6
            for x in range(i * 16 + 1, i * 16 + 15):
                for k in range(8):
                    punto(img, x, y + k, 0x768 if k < 2 else 0x434)
    sprites = general(img, e["gp"], e["gx"], e["mira"], e["hundido"])
    yara(img, e["yx"], e["yp"] - 1, e["ya"][0], e["ya"][1], e["ym"])
    sprites += 8
    if e["azagaya"]:                                                   # la azagaya que desvía
        x, y, ang = e["azagaya"]
        for i in range(0, 26):
            punto(img, x + int(i * math.cos(math.radians(ang))), y - int(i * math.sin(math.radians(ang))),
                  0xCDF if i > 21 else 0x975)
        sprites += 3
    if e["lanza"]:
        x, y, ang, brillo = e["lanza"]
        lanza(img, x, y, ang, brillo)
        sprites += 6
    if e["suelta"]:
        x, y, ang = e["suelta"]
        lanza(img, x, y, ang, brillo=t % 4 < 2)
        if t < 40:
            sprites += 6                                               # clavada ya es fondo
    if e["chispa"]:
        chispas(img, e["chispa"][0], e["chispa"][1], t)
        sprites += 4
    if cuenta is not None:
        cuenta.append(sprites)
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   FASE %d" % e["fase"], 0xFD7)
    pj.etiqueta(img, 200, 12, "GENERAL", 0xF72)
    for k in range(3):                                                 # su vida
        for y in range(12, 19):
            for x in range(262 + k * 14, 274 + k * 14):
                img[y][x] = gfx.rgb(0xC33 if k < e["vida"] else 0x322)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    if e["temblor"]:
        d = 2 if t % 2 else -2
        for y in range(24, 232):
            img[y] = img[y][-d:] + img[y][:-d]
    if e["flash"]:
        a = e["flash"]
        for y in range(24, 232):
            img[y] = [tuple(int(v + (255 - v) * a) // 17 * 17 for v in px) for px in img[y]]
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(PALS)
    est = [estado(t) for t in range(N)]
    salas = {k: sala(*k) for k in {(t % 4, e["rota"], e["ojos"]) for t, e in enumerate(est)}}
    suelos = {k: suelo(*k) for k in {(t % 4, frozenset(e["caidas"]), frozenset(e["grietas"])) for t, e in enumerate(est)}}
    total = set()
    print("parte   patrones  píxeles corregidos")
    for nombre, d in (("sala", salas), ("suelo", suelos)):
        lista = list(d.values())
        cambiados = [c.ajusta() for c in lista]
        base = d[min(d, key=repr)].patrones()
        todos = set().union(*(c.patrones() for c in lista))
        total |= todos
        print("%-7s %5d (+%d de animación y estados)  %d" % (nombre, len(base), len(todos) - len(base), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    capas = (salas, suelos)
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(N)]
    print("sprites en pantalla: máximo %d de 48 (cuadro %d)" % (max(cuenta), cuenta.index(max(cuenta))))
    for f, t in ((1, 13), (2, 36), (3, 66)):
        gfx.png(os.path.join(carpeta, "escena_3-5_f%d.png" % f), escena(capas, t), 3)
    t2.gif_lzw(os.path.join(carpeta, "escena_3-5.gif"), [animar.escala(f, 2) for f in cuadros], 110)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
