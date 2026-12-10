"""Propuesta: las trampas del templo hundido (mundo 2, 2026-12-06). No se usa en el build.

Uso: python tools/trampas2.py [carpeta]

Cada trampa es fondo (metatiles de 16x16 con variantes que se cambian, como
los troncos del río del mundo 1 en objetos.s) más sprites para lo que vuela o
cae. Paletas de fondo del mundo 2 (tools/propuesta_mundo2.py: piedra, oro,
agua); los sprites usan las de la escolta (bronce para el dardo, hierro para
la piedra que cae): ninguna paleta nueva.

Todas avisan antes de herir (se pueden leer y esquivar):

  1 Losa de presión + boca de dardos (2x2 metatiles en la pared): al pisar la
    losa se hunde 2 px y su glifo se enciende; los ojos de la serpiente pasan
    a la paleta del oro y parpadean (aviso, 30 frames); abre la mandíbula y
    escupe un dardo (sprite 16x8) a la altura del pecho. Se esquiva agachada.
  2 Losa que se hunde (2 metatiles sobre el agua): al pisarla se agrieta y
    suelta polvo (20 frames); cuando Yara sale, baja 4, 8, 12 px hasta quedar
    bajo el agua con burbujas (180 frames) y vuelve a subir.
  3 Colmillos de piedra (2 metatiles en el suelo): ciclo fijo; asoman las
    puntas con polvo (aviso, 20), salen 16 px (40), bajan (90).
  4 Estalactita (1x2 metatiles en el techo): al pasar Yara debajo tiembla y
    suelta gotas y piedrecitas (aviso, 24); cae acelerando como sprite 16x32 y
    se rompe en tres trozos con polvo; en el techo queda el muñón.

Escribe trampas_estados.png (cada estado ampliado, con su duración, sobre
fondo claro) y un GIF por trampa con Yara en su sitio.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_finales as pf  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

PIE = pm.PAL["piedra"]                          # 0x012 0x245 0x79A
ORO = pm.PAL["oro"]                             # 0x210 0x962 0xFD7
AGU = pm.PAL["agua"]
MUS = pm.PAL["musgo"]
MUR = (0x011, 0x123, 0x234)                     # el muro del fondo, en sombra
BRONCE = (0x101, 0x963, 0xEC7)                  # sprite: el dardo
HIERRO = (0x101, 0x567, 0xACD)                  # sprite: la piedra que cae, el polvo
NEGRO = 0x001
FONDO = 0xBCC                                   # vistas: fondo claro
W, H = 192, 120
SUELO = 88


class Img(list):
    def pon(self, x, y, v):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= y < len(self) and 0 <= x < len(self[0]):
            self[y][x] = gfx.rgb(v)

    def rect(self, x0, y0, x1, y1, v):
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                self.pon(x, y, v)


def lienzo(w=W, h=H, v=NEGRO):
    return Img([[gfx.rgb(v)] * w for _ in range(h)])


def texto(img, x, y, s, v=0xEDB):
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for i, c in enumerate(f):
                if c != ".":
                    img.pon(x + k * 8 + i, y + r, v)


def solido(img, x0, y0, w, h, dentro, pal, textura=None):
    """Rellena la forma dentro(x, y) con luz de arriba a la izquierda:
    contorno oscuro, borde de luz arriba/izquierda, cuerpo medio."""
    def d(x, y):
        return 0 <= x < w and 0 <= y < h and dentro(x, y)
    for y in range(h):
        for x in range(w):
            if not d(x, y):
                continue
            if not (d(x - 1, y) and d(x + 1, y) and d(x, y - 1) and d(x, y + 1)):
                v = pal[0]
            elif not (d(x - 1, y - 1) and d(x - 2, y) and d(x, y - 2)) or not d(x - 1, y - 2):
                v = pal[2]
            else:
                v = pal[1]
                if textura and textura(x, y):
                    v = pal[0]
            img.pon(x0 + x, y0 + y, v)


def poligono(pts):
    def dentro(px, py):
        px, py = px + .5, py + .5
        r = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
                r = not r
        return r
    return dentro


def yara(img, x, y_pies, frame):
    pf.yara(img, int(x), int(y_pies) - 32, frame)


def polvo(img, x, y, k, n=6, semilla=1, pal=HIERRO):
    rnd = random.Random(semilla)
    for j in range(n):
        vx, vy = rnd.uniform(-1.6, 1.6), rnd.uniform(-1.8, -.4)
        px, py = x + vx * k * 1.6, y + vy * k * 1.4 + .25 * k * k
        img.pon(px, py, pal[2 if j % 3 else 1])
        if j % 2 and k < 3:
            img.pon(px + 1, py, pal[1])


# ---------------------------------------------------------------- decorado
def muro(img, x0=0, x1=None, y1=SUELO):
    x1 = len(img[0]) if x1 is None else x1
    for y in range(0, y1):
        for x in range(x0, x1):
            fila = y // 8
            junta = y % 8 == 7 or (x + (fila % 2) * 8) % 16 == 15
            v = MUR[0] if junta else (MUR[2] if y % 8 == 0 else MUR[1])
            if (x * 7 + y * 13) % 31 == 0 and not junta:
                v = MUR[0]
            img.pon(x, y, v)


def piso(img, x0, x1, y=SUELO, musgo=True):
    for x in range(x0, x1, 16):
        for k in range(0, len(img) - y, 16):
            pm.sillar(img, x, y + k, musgo=(musgo and k == 0), seed=(x // 16) * 7 + k)


def techo(img):
    for x in range(0, len(img[0]), 16):
        pm.sillar(img, x, 0, seed=x + 9)


# ================================================================ 1 boca de dardos
def boca(img, x, y, estado):
    """Cabeza de serpiente tallada (32x32, 2x2 metatiles) que sale de la pared y
    mira a la izquierda. estado: reposo, aviso (el tile del ojo pasa a la
    paleta del oro), dispara (la mandíbula baja 2 px: otra variante)."""
    abre = 2 if estado == "dispara" else 0
    # cuello: sillares de la pared a la derecha
    pm.sillar(img, x + 22, y, w=10, h=16, seed=31)
    pm.sillar(img, x + 22, y + 16, w=10, h=16, seed=32)
    sup = poligono([(1, 17), (2, 13), (6, 9), (11, 6), (18, 4), (25, 4), (28, 6), (28, 19), (6, 19)])
    inf = poligono([(5, 21 + abre), (10, 21 + abre), (28, 21), (28, 28), (18, 28), (10, 26 + abre)])

    def escamas(px, py):
        return py > 7 and (px + 2 * py) % 6 == 0 and (px - py) % 4 == 0
    solido(img, x, y, 32, 32, sup, PIE, escamas)
    solido(img, x, y, 32, 32, inf, PIE, lambda px, py: px > 14 and (px + py) % 5 == 0)
    img.rect(x + 3, y + 19, x + 27, y + 21 + abre, NEGRO)              # la boca
    for cx in (6, 10):                                                  # colmillos
        img.pon(x + cx, y + 19, PIE[2])
        img.pon(x + cx, y + 20, PIE[2])
        img.pon(x + cx, y + 21, PIE[1])
    img.pon(x + 8, y + 21 + abre, PIE[2])
    img.pon(x + 8, y + 20 + abre, PIE[2])
    img.rect(x + 4, y + 13, x + 6, y + 14, PIE[0])                      # narina
    for k in range(10):                                                 # labio: línea de luz
        img.pon(x + 8 + k * 2, y + 18, PIE[1])
    # el ojo: tile (16..23, 8..15). La ceja hace sombra; la pupila es una raja
    ojo = ORO if estado != "reposo" else PIE
    tile = [[img[y + 8 + r][x + 16 + c] for c in range(8)] for r in range(8)]
    for r in range(8):
        for c in range(8):
            for k in range(3):
                if tile[r][c] == gfx.rgb(PIE[k]):
                    img.pon(x + 16 + c, y + 8 + r, ojo[k])
    for c in range(-1, 9):                                             # ceja
        img.pon(x + 15 + c, y + 7 + (c > 6), PIE[2])
        img.pon(x + 15 + c, y + 8 + (c > 6), PIE[0])
    for r, (a, b) in enumerate(((2, 6), (1, 7), (1, 7), (2, 6))):
        img.rect(x + 16 + a, y + 10 + r, x + 16 + b, y + 11 + r, ojo[1] if estado == "reposo" else ojo[2])
    img.rect(x + 19, y + 10, x + 21, y + 14, ojo[0])                  # pupila
    if estado != "reposo":
        img.pon(x + 18, y + 10, 0xFFF if False else ojo[2])
        img.pon(x + 17, y + 11, ojo[2])


def losa_presion(img, x, y, pisada):
    """Losa de 16 px a ras del suelo con el glifo de la serpiente; pisada, baja
    2 px y el glifo se enciende (su tile pasa a la paleta del oro)."""
    d = 2 if pisada else 0
    o = ORO if pisada else PIE
    img.rect(x, y, x + 16, y + 6, NEGRO)
    img.rect(x + 1, y + d, x + 15, y + 8, o[1])
    img.rect(x + 1, y + d, x + 15, y + 1 + d, o[2])
    img.rect(x + 1, y + d, x + 2, y + 8, o[2])
    img.rect(x + 14, y + d, x + 15, y + 8, o[0])
    img.rect(x + 1, y + 7, x + 15, y + 8, o[0])
    glifo = ((3, 4), (4, 3), (5, 3), (6, 4), (7, 5), (8, 5), (9, 4), (10, 3), (11, 3), (12, 4))
    for gx, gy in glifo:
        img.pon(x + gx, y + gy + d, o[2] if pisada else o[0])
    img.pon(x + 2, y + 4 + d, o[0] if not pisada else o[2])            # la cabeza del glifo
    img.pon(x + 2, y + 3 + d, o[0] if not pisada else o[2])


def dardo(img, x, y):
    """Sprite 16x8 (bronce), va a la izquierda: punta de hoja, asta, plumas."""
    img.pon(x, y, BRONCE[2])
    img.rect(x + 1, y - 1, x + 3, y + 2, BRONCE[2])
    img.pon(x + 3, y, BRONCE[1])
    img.pon(x + 2, y - 1, BRONCE[1])
    img.pon(x + 2, y + 1, BRONCE[0])
    img.rect(x + 3, y, x + 12, y + 1, BRONCE[1])
    for k in range(4):
        img.pon(x + 10 + k, y - 1 - (k > 1), BRONCE[0])
        img.pon(x + 10 + k, y + 1 + (k > 1), BRONCE[0])
        img.pon(x + 10 + k, y - (k > 1), BRONCE[2] if k == 3 else BRONCE[1])


def escena_dardos(t):
    """Yara pisa la losa, los ojos avisan, se agacha y el dardo le pasa por encima."""
    img = lienzo()
    muro(img)
    piso(img, 0, W)
    BX, BY = W - 32, SUELO - 48
    for k in list(range(0, BY, 16)) + [BY + 32]:          # la pared de la boca
        pm.sillar(img, BX, k, seed=k + 5)
        pm.sillar(img, BX + 16, k, seed=k + 6)
    LX = 96
    pisada = 8 <= t
    if t < 10:
        est, rot = "reposo", ""
    elif t < 18:
        est, rot = ("aviso" if t % 2 == 0 else "reposo"), "AVISO"
    elif t < 22:
        est, rot = "dispara", "DARDO"
    else:
        est, rot = "reposo", ""
    if 8 <= t < 10:
        rot = "PISA"
    boca(img, BX, BY, est)
    losa_presion(img, LX, SUELO, pisada and t < 30)
    if t < 8:
        yara(img, 40 + t * 6.5, SUELO, "CORRE%d" % (t % 8 + 1))
    elif t < 13:
        yara(img, 92, SUELO, "QUIETA1")
    elif t < 27:
        yara(img, 92, SUELO, "AGACHA1" if t < 14 else "BAJO%d" % (t % 2 + 1))
    else:
        yara(img, 92 + (t - 27) * 6, SUELO, "CORRE%d" % (t % 8 + 1))
    if 18 <= t < 30:                                     # el dardo, a la altura del pecho
        dx = BX + 1 - (t - 18) * 14
        if dx > -16:
            dardo(img, dx, BY + 19)
        if t < 21:
            polvo(img, BX + 2, BY + 19, t - 18 + 1, semilla=t)
    if rot:
        texto(img, 6, 6, rot)
    return img


# ================================================================ 2 losa que se hunde
ORILLA_I, ORILLA_D, NIVEL = 48, 144, SUELO + 13


def agua(img, x0, x1, y0, t):
    for y in range(y0, len(img)):
        for x in range(x0, x1):
            v = AGU[0] if y > y0 + 2 else AGU[1]
            if y == y0 and (x + t * 2) % 12 < 7:
                v = AGU[2]
            elif y == y0 + 1 and (x - t) % 15 < 4:
                v = AGU[2]
            elif y > y0 + 3 and (x + y * 3 + t) % 23 == 0:
                v = AGU[1]
            img.pon(x, y, v)


def losa_hunde(img, x, y, dy, grieta=0):
    """Plataforma de 32x16 (2 metatiles) con una serpiente enroscada tallada;
    dy: lo que ha bajado; grieta 0-2."""
    for k in range(2):
        pm.sillar(img, x + k * 16, y + dy, musgo=True, seed=21 + k)
    cx, cy = x + 16, y + dy + 9                         # el relieve
    for i in range(46):
        a = i / 46 * 3.6 * math.pi
        r = 1 + a * .45
        img.pon(cx + r * math.cos(a) * 1.6, cy + r * math.sin(a) * .7, PIE[0])
    img.pon(cx - 1, cy, PIE[2])
    if grieta:
        for k in range(5 + 3 * grieta):
            img.pon(x + 9 + (k % 2) + k // 3, y + dy + 4 + k, PIE[0])
        if grieta > 1:
            for k in range(6):
                img.pon(x + 24 - (k % 2), y + dy + 5 + k, PIE[0])


def escena_hunde(t):
    img = lienzo()
    muro(img, y1=NIVEL)
    piso(img, 0, ORILLA_I)
    piso(img, ORILLA_D, W)
    LX = 80
    # cronología: 0-7 llega, 7-14 cruza (tiembla), 14-26 se hunde, 26-34 bajo el agua, 34+ vuelve
    if t < 7:
        dy, gr, rot = 0, 0, ""
    elif t < 14:
        dy, gr, rot = (t % 2), 1 + (t > 10), "SE AGRIETA"
    elif t < 26:
        dy, gr, rot = (0, 4, 4, 4, 8, 8, 8, 12, 12, 16, 16, 16)[t - 14], 2, "SE HUNDE"
    elif t < 34:
        dy, gr, rot = 16, 2, "BAJO EL AGUA"
    else:
        dy, gr, rot = max(0, 16 - (t - 34) * 4), 0, "VUELVE" if t < 40 else ""
    losa_hunde(img, LX, SUELO, dy, gr)
    agua(img, ORILLA_I, ORILLA_D, NIVEL, t)
    for k in range(2):                                   # la losa asoma por encima del agua
        pass
    if dy < NIVEL - SUELO:
        sub = Img([fila[:] for fila in lienzo()])
        losa_hunde(sub, LX, SUELO, dy, gr)
        for y in range(SUELO + dy, NIVEL):
            for x in range(LX, LX + 32):
                img[y][x] = sub[y][x]
    if 7 <= t < 14:
        polvo(img, LX + 10 + (t % 3) * 6, SUELO + dy + 16, (t - 7) % 4 + 1, n=5, semilla=t)
    if 22 <= t < 34:                                     # burbujas
        for j in range(4):
            yb = NIVEL + 10 - ((t * 2 + j * 5) % 11)
            img.pon(LX + 4 + j * 8, yb, AGU[2])
            img.pon(LX + 5 + j * 8, yb - 1, AGU[2])
    if t < 7:
        yara(img, 6 + t * 5, SUELO, "CAMINA%d" % (t % 8 + 1))
    elif t < 18:
        x = 41 + (t - 7) * 9.5
        yara(img, x, SUELO + (dy if LX - 8 < x < LX + 24 else 0), "CORRE%d" % (t % 8 + 1))
    else:
        yara(img, 146, SUELO, "QUIETA%d" % ((t // 2) % 8 + 1))
    if rot:
        texto(img, 6, 6, rot)
    return img


# ================================================================ 3 colmillos
def colmillos(img, x, y, alto):
    """Dos metatiles de suelo con tres ranuras; de ellas salen colmillos de
    serpiente (curvos, 16 px) hasta 'alto'. Las variantes: 0, 4, 10, 16."""
    pm.sillar(img, x, y, seed=41)
    pm.sillar(img, x + 16, y, seed=42)
    for k in range(3):
        cx = x + 3 + k * 10
        img.rect(cx - 1, y, cx + 6, y + 3, NEGRO)
        img.rect(cx - 1, y + 3, cx + 6, y + 4, PIE[0])
        if alto <= 0:
            continue
        h = 16
        def dentro(px, py, cx=cx):
            # py: 0 punta .. h base; el colmillo se curva hacia la izquierda
            u = py / h
            centro = 2.5 + (1 - u) ** 2 * -1.2
            ancho = 3 * u + .5
            return abs(px - centro) <= ancho
        fig = lienzo(8, h, 0)
        marca = gfx.rgb(0)
        solido(fig, 0, 0, 8, h, lambda px, py: dentro(px, py), PIE)
        for py in range(h):
            yy = y - alto + py
            if yy >= y:
                break
            for px in range(8):
                if fig[py][px] != marca:
                    img[yy][cx - 1 + px] = fig[py][px]


def escena_colmillos(t):
    img = lienzo()
    muro(img)
    piso(img, 0, W)
    CX = 80
    c = t % 22
    tabla = [(0, "")] * 8 + [(2, "AVISO"), (4, "AVISO"), (4, "AVISO"), (10, ""), (16, "FUERA"),
                              (16, "FUERA"), (16, "FUERA"), (16, "FUERA"), (16, "FUERA"), (10, ""), (4, ""), (0, ""),
                              (0, ""), (0, "")]
    alto, rot = tabla[c]
    colmillos(img, CX, SUELO, alto)
    if 8 <= c < 11:
        for j in range(3):
            polvo(img, CX + 5 + j * 10, SUELO - 1, c - 7, n=4, semilla=c * 3 + j)
    if t < 42:
        yara(img, 48, SUELO, "QUIETA%d" % ((t // 2) % 8 + 1))
    elif t < 52:
        yara(img, 48 + (t - 42) * 9, SUELO, "CORRE%d" % (t % 8 + 1))
    else:
        yara(img, 138, SUELO, "QUIETA1")
    if rot:
        texto(img, 6, 6, rot)
    return img


# ================================================================ 4 estalactita
def estalactita_forma(px, py, largo=30):
    u = py / largo
    ancho = 7.2 * (1 - u) ** .9
    centro = 7.5 + math.sin(py * .5) * .6 * (1 - u)
    if u < .25:                                          # base ancha e irregular
        ancho += 1.5 * math.sin(px * 1.7) * (1 - u * 4)
    return abs(px - centro) <= ancho


def estalactita(img, x, y, largo=30, sprite=False, gota=False):
    p = HIERRO if sprite else PIE
    solido(img, x, y, 16, largo + 1, lambda a, b: estalactita_forma(a, b, largo), p,
           lambda a, b: (a * 3 + b * 5) % 13 == 0 or (b % 7 == 3 and a % 4 == 1))
    if gota:
        img.pon(x + 7, y + largo + 1, AGU[2])
        img.pon(x + 7, y + largo + 2, AGU[1])


def trozo(img, x, y, k, pal=HIERRO):
    f = [(0, 3, 4), (1, 4, 3), (0, 2, 3)][k]
    solido(img, x, y, f[1] + 2, f[2] + 2, lambda a, b: a + b > 0 and a + b < f[1] + f[2], pal)


def escena_estalactita(t):
    img = lienzo()
    muro(img)
    techo(img)
    piso(img, 0, W)
    EX, EY = 104, 16
    rot = ""
    golpe = 21
    if t < 10:
        estalactita(img, EX, EY, gota=(t % 4 == 0))
    elif t < 16:
        estalactita(img, EX + (1, 0, -1, 0)[t % 4], EY)
        for j in range(3):                               # piedrecitas
            yy = EY + 32 + ((t - 10) * 7 + j * 9) % 44
            img.pon(EX + 4 + j * 4, yy, PIE[2])
            img.pon(EX + 4 + j * 4, yy + 1, PIE[1])
        rot = "TIEMBLA"
    if t >= 16:
        img.rect(EX + 3, EY, EX + 13, EY + 2, PIE[0])    # el muñón
        img.rect(EX + 4, EY + 2, EX + 12, EY + 3, PIE[1])
        img.rect(EX + 6, EY + 3, EX + 10, EY + 4, PIE[0])
    if 16 <= t < golpe:
        k = t - 16
        y = EY + 4 + 2.6 * k * k
        if y + 30 < SUELO:
            estalactita(img, EX, y, sprite=True)
            rot = "CAE"
        for j in range(2):
            img.rect(EX + 4 + j * 6, y - 6 - j * 3, EX + 5 + j * 6, y - 3 - j * 3, HIERRO[2])   # estela
    if t >= golpe:
        k = t - golpe
        if k < 10:
            for j, (vx, vy) in enumerate(((-2.2, -3.2), (1.6, -4), (3, -2))):
                px = EX + 6 + vx * k
                py = SUELO - 7 + vy * k + .7 * k * k
                if py < SUELO - 4:
                    trozo(img, px, py, j)
            polvo(img, EX + 8, SUELO - 2, k + 1, n=10, semilla=3)
            rot = "SE ROMPE"
    if t < 17:
        yara(img, 30 + t * 7, SUELO, "CORRE%d" % (t % 8 + 1))
    elif t < 26:
        yara(img, 142, SUELO, "QUIETA1_L")
    else:
        yara(img, 142, SUELO, "QUIETA%d_L" % ((t // 2) % 8 + 1))
    if rot:
        texto(img, 6, 22, rot)
    return img


# ================================================================ hoja de estados
def hoja(ruta):
    C = 64
    def con_suelo(f, n=2):
        def g(img, x, y):
            f(img, x, y)
        return g
    filas = [
        ("BOCA DE DARDOS (PARED 2X2)", [
            ("REPOSO", "", lambda i, x, y: boca(i, x + 16, y + 16, "reposo")),
            ("AVISO", "30 FR", lambda i, x, y: boca(i, x + 16, y + 16, "aviso")),
            ("DISPARA", "6 FR", lambda i, x, y: boca(i, x + 16, y + 16, "dispara")),
            ("DARDO", "SPRITE", lambda i, x, y: dardo(i, x + 24, y + 35))]),
        ("LOSA DE PRESION", [
            ("ARMADA", "", lambda i, x, y: (piso_mini(i, x, y + 40), losa_presion(i, x + 24, y + 40, False))),
            ("PISADA", "", lambda i, x, y: (piso_mini(i, x, y + 40), losa_presion(i, x + 24, y + 40, True)))]),
        ("LOSA QUE SE HUNDE", [
            ("FIRME", "", lambda i, x, y: hunde_mini(i, x, y, 0, 0)),
            ("GRIETA", "20 FR", lambda i, x, y: hunde_mini(i, x, y, 0, 2)),
            ("BAJA", "4-12 PX", lambda i, x, y: hunde_mini(i, x, y, 8, 2)),
            ("HUNDIDA", "180 FR", lambda i, x, y: hunde_mini(i, x, y, 16, 2))]),
        ("COLMILLOS", [
            ("OCULTOS", "90 FR", lambda i, x, y: colmillos(i, x + 16, y + 44, 0)),
            ("AVISO", "20 FR", lambda i, x, y: colmillos(i, x + 16, y + 44, 4)),
            ("MEDIO", "4 FR", lambda i, x, y: colmillos(i, x + 16, y + 44, 10)),
            ("FUERA", "40 FR", lambda i, x, y: colmillos(i, x + 16, y + 44, 16))]),
        ("ESTALACTITA (1X2)", [
            ("COLGADA", "", lambda i, x, y: (techo_mini(i, x, y), estalactita(i, x + 24, y + 16, gota=True))),
            ("TIEMBLA", "24 FR", lambda i, x, y: (techo_mini(i, x, y), estalactita(i, x + 25, y + 16))),
            ("CAE", "SPRITE", lambda i, x, y: estalactita(i, x + 24, y + 20, sprite=True)),
            ("TROZOS", "SPRITE", lambda i, x, y: [trozo(i, x + 18 + j * 10, y + 46 - j * 5, j) for j in range(3)])]),
    ]
    AN = 8 + 4 * (C + 8)
    img = lienzo(AN, len(filas) * (C + 44) + 4, FONDO)
    for r, (nombre, estados) in enumerate(filas):
        y0 = 4 + r * (C + 44)
        texto(img, 8, y0, nombre, 0x123)
        y0 += 4
        for k, (e, dur, f) in enumerate(estados):
            x = 8 + k * (C + 8)
            f(img, x, y0 + 10)
            texto(img, x + (C - 8 * len(e)) // 2, y0 + 12 + C, e, 0x234)
            if dur:
                texto(img, x + (C - 8 * len(dur)) // 2, y0 + 22 + C, dur, 0x812)
    gfx.png(ruta, img, 4)


def mini(img, x, y, s, v):
    """Texto en la fuente de 8 px a media escala (se ve en la hoja ampliada)."""
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for i, c in enumerate(f):
                if c != "." and i % 2 == 0 and r % 2 == 0:
                    img.pon(x + k * 4 + i // 2, y + r // 2, v)


def piso_mini(img, x, y):
    for k, sd in ((0, 4), (8, 6), (40, 5)):
        pm.sillar(img, x + k, y, w=16, h=16, musgo=True, seed=sd)


def techo_mini(img, x, y):
    for k in range(4):
        pm.sillar(img, x + k * 16, y, h=16, seed=k + 3)


def hunde_mini(img, x, y, dy, gr):
    sub = lienzo(64, 64, FONDO)
    pm.sillar(sub, 0, 30, w=16, h=34, musgo=True, seed=1)
    pm.sillar(sub, 48, 30, w=16, h=34, musgo=True, seed=2)
    losa_hunde(sub, 16, 30, dy, gr)
    keep = [row[:] for row in sub]
    agua(sub, 16, 48, 43, 0)
    for yy in range(30 + dy, 43):
        for xx in range(16, 48):
            sub[yy][xx] = keep[yy][xx]
    for yy in range(64):
        for xx in range(64):
            img[y + yy][x + xx] = sub[yy][xx]


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hoja(os.path.join(carpeta, "trampas_estados.png"))
    for nombre, f, n in (("dardos", escena_dardos, 34), ("hunde", escena_hunde, 46),
                         ("colmillos", escena_colmillos, 56), ("estalactita", escena_estalactita, 34)):
        animar.gif(os.path.join(carpeta, "trampa_%s.gif" % nombre),
                   [animar.escala(f(t), 3) for t in range(n)], 90)
    for viejo in ("trampa_dardos.png", "trampa_hunde.png", "trampa_colmillos.png", "trampa_estalactita.png"):
        p = os.path.join(carpeta, viejo)
        if os.path.exists(p):
            os.remove(p)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/trampas")
