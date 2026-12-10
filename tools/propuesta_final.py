"""Propuesta: el final del juego (2026-12-06). No se usa en el build.

Uso: python tools/propuesta_final.py [carpeta]

Cuatro páginas con las reglas de los interludios (tools/propuesta_interludio1.py:
40x30 tiles, ilustración en las filas 0-14, 4 paletas de fondo, la 3 con sólo 2
colores, como mucho 128 tiles propios contando las tildes; animación por
colores de paleta o por tiles que cambian por fases, un grupo por página).

  1. La máscara partida: tras vencer al General, su máscara yace partida en
     dos sobre el basalto; por las cuencas vacías se ve el suelo. La Lanza,
     clavada al lado. La lava de las grietas late (un color).
  2. Las cadenas: al amanecer, las cautivas salen por la puerta de la
     fortaleza; en primer plano, las cadenas rotas. El sol sube (un color).
  3. El regreso: las canoas bajan el río hacia la selva; en la primera, Yara
     de pie con la Lanza en alto. El agua corre (tiles por fases).
  4. FIN: la Lanza clavada ante la aldea que se levanta de nuevo; humo de
     los fuegos de cocina. El filo de obsidiana destella (un color).

Escribe final_1.png ... _4.png y sus GIF.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_interludio1 as i1  # noqa: E402
from propuesta_interludio1 import Escena, cap, cuenta, imagen  # noqa: E402
from propuesta_interludio2 import poli, relleno  # noqa: E402

FONDO = i1.FONDO
W, HI = i1.W, i1.HI
TXT = [0x211, 0xA86, 0xEDB]
TEXTOS = [
    ["La máscara del General se partió",
     "contra el basalto. Bajo el bronce",
     "no había ningún dios: sólo un",
     "hombre que ya no daría órdenes."],
    ["Yara rompió las cadenas una a",
     "una. Al amanecer, las cautivas",
     "salieron de la fortaleza con la",
     "trenza suelta y la frente alta."],
    ["Río abajo, las canoas volvían",
     "a la selva. Delante, Yara alzaba",
     "la Lanza de Obsidiana. Su pueblo",
     "seguía vivo."],
    ["Y la selva volvió a oír los",
     "cantos de las amazonas.",
     "",
     "               FIN"],
]


def cielo_alba(esc, hz, x0=0, x1=W):
    """Degradado con punteados de período 8 (tiles que se repiten)."""
    for y in range(hz):
        k = y / hz
        for x in range(x0, x1):
            x8 = x % 8
            if k < 0.2:
                v = "1" if (x8 + 2 * y) % 4 == 0 else "0"
            elif k < 0.4:
                v = "1" if (x8 + y) % 2 == 0 else "0"
            elif k < 0.55:
                v = "1"
            elif k < 0.7:
                v = "2" if (x8 + 2 * y) % 4 == 0 else "1"
            elif k < 0.85:
                v = "2" if (x8 + y) % 2 == 0 else "1"
            else:
                v = "2"
            esc.px(x, y, v)


def silueta_mujer(esc, x0, pie, paso, alto=30, brazo=None, v="1", trenza=1):
    """Una amazona de perfil (mira a la derecha), en silueta."""
    s = alto / 30
    a = (2.2 if paso else -2.2) * s

    def p(dx, dy):
        return (x0 + dx * s, pie - alto + dy * s)
    for y in range(int(pie - alto - 2), pie + 1):
        for x in range(int(x0 - 10 * s), int(x0 + 10 * s)):
            X, Y = x + .5, y + .5
            if (math.hypot(X - p(.5, 3.6)[0], Y - p(.5, 3.6)[1]) < 3.0 * s or
                    cap(X, Y, p(0, 7), p(0, 16), 2.4 * s) or
                    cap(X, Y, p(0, 16), p(a, 30), 1.3 * s) or
                    cap(X, Y, p(0, 16), p(-a, 30), 1.3 * s) or
                    cap(X, Y, p(0, 8), brazo and p(*brazo) or p(-a * .7, 17), 1.0 * s) or
                    (trenza and cap(X, Y, p(-2.4, 3), p(-3.6 - .6 * paso, 15), 1.0 * s))):
                esc.px(x, y, v)


# ------------------------------------------------------------ página 1
def mascara_lienzo():
    """La máscara del General (la de la página 3 del interludio 2, a menor
    escala), en un lienzo aparte, para partirla. Luz: la lava, de abajo a la
    derecha."""
    m = Escena([[0] * 3] * 4)
    CX = 32
    MASC = [(CX - 22, 4), (CX + 22, 4), (CX + 25, 16), (CX + 26, 28), (CX + 23, 42), (CX + 14, 56),
            (CX, 62), (CX - 14, 56), (CX - 23, 42), (CX - 26, 28), (CX - 25, 16)]
    masc = poli(MASC)
    relleno(m, masc, 0, 0, 64, 66, luz=(1, 1),
            textura=lambda x, y: "1" if y < 16 else None)
    for s in (-1, 1):
        for i in range(19):
            x = CX + s * (1 + i)
            y = 19 - i * .5
            m.px(x, y - 2, "1")
            m.px(x, y - 1, "2")
            m.px(x, y, "3")
        for i in range(2, 17):
            x = CX + s * (1 + i)
            y = 19 - i * .5
            for a in range(1, int(4.5 - abs(i - 9) * .35) + 1):
                m.px(x, y + a, "0")                       # la cuenca, vacía
        for i in range(10):
            m.px(CX + s * (7 + i * .45), 32 + i, "1")
    for y in range(20, 36):
        w = 2 + (y - 20) * .2
        m.px(CX - w, y, "1")
        m.px(CX + w, y, "1")
    for x in range(CX - 5, CX + 6):
        m.px(x, 36, "3")
    for y in range(41, 49):                               # la boca y los colmillos
        for x in range(CX - 12, CX + 13):
            if abs(x - CX) <= 12 - max(0, y - 46) * 2 - max(0, 43 - y) * 2:
                m.px(x, y, "0")
    for x in range(CX - 11, CX + 12):
        dx = abs(x - CX)
        if dx % 3 == 1:
            for k in range(4 if dx in (7, 10) else 2):
                m.px(x, 42 + k, "3")
    return m


def pagina1(lava):
    esc = Escena([[0x200, 0x753, 0xEC7],        # 0 el bronce de la máscara
                  [0x100, 0x312, lava],         # 1 el basalto, la lava y la Lanza (la obsidiana refleja la lava)
                  TXT,                          # 2 texto
                  [0x100, 0x211, FONDO]])       # 3 (libre)
    SU = 70                                     # el suelo empieza aquí
    for y in range(SU, HI):                     # basalto: juntas en la sombra, grietas encendidas
        for x in range(W):
            fila = (y - SU) // 16
            xx = (x + fila * 16) % 32
            if (y - SU) % 16 == 0 or xx == 0:
                esc.px(x, y, "1")
            elif (xx * 5 + (y - SU) * 3) % 29 == 0:
                esc.px(x, y, "1")
    for y in range(SU - 4, SU):                 # humo bajo, punteado
        for x in range(W):
            if (x + 2 * y) % 4 == 0:
                esc.px(x, y, "1")
    rnd = random.Random(4)
    grietas = []
    for g in range(5):
        x, y = rnd.choice((rnd.randrange(8, 96), rnd.randrange(228, 300))), rnd.randrange(SU + 6, HI - 4)
        for k in range(rnd.randrange(16, 30)):
            grietas.append((x, y))
            x += rnd.choice((1, 1, 2))
            y += rnd.choice((-1, 0, 0, 1))
    for (x, y) in grietas:
        esc.px(x, y, "3")
        esc.px(x, y + 1, "2")
    # la máscara partida: dos mitades, separadas y algo giradas
    m = mascara_lienzo()

    def corte(x, y):
        return x < 32 + 2 * math.sin(y * .9) + (y % 7 == 0)
    for lado, (ox, oy, ang) in ((0, (130, 80, -.42)), (1, (190, 86, .55))):
        ca, sa = math.cos(ang), math.sin(ang)
        for y in range(-50, 50):
            for x in range(-50, 50):
                sx = 32 + ca * x + sa * y
                sy = 34 - sa * x + ca * y
                X, Y = int(sx), int(sy)
                if not (0 <= X < 64 and 0 <= Y < 66):
                    continue
                if corte(X, Y) != (lado == 0):
                    continue
                v = m.g[Y][X]
                if v != "0":
                    esc.px(ox + x, oy + y, v)
    # la Lanza, clavada a la derecha: obsidiana negra con el reflejo de la lava
    LX = 252
    for y in range(30, 108):
        esc.px(LX, y, "1")
        esc.px(LX + 1, y, "2")
    hoja = poli([(LX + .5, 2), (LX + 6.5, 16), (LX + 4.5, 26), (LX + .5, 30), (LX - 3.5, 26), (LX - 5.5, 16)])
    relleno(esc, hoja, LX - 8, 0, LX + 10, 32, luz=(1, 1),
            textura=lambda x, y: "1" if not (x == LX + 2 and 10 < y < 26) else "3")
    for x in range(LX - 2, LX + 4):             # la atadura
        for y in (31, 33):
            esc.px(x, y, "2")
    for y in range(104, 110):                   # el resplandor donde se clava
        esc.px(LX - 2 + (y % 3), y, "3")
    esc.paleta(0, 0, 40, 15, 1)
    for y in range(HI):                         # bajo la máscara, sin grietas (bronce)
        for x in range(W):
            if 112 <= x < 216:
                pass
    esc.paleta(14, 5, 27, 15, 0)
    for y in range(40, HI):                     # en los tiles del bronce, sólo la máscara
        for x in range(112, 216):
            if esc.tp[y // 8][x // 8] == 0 and (x, y) in set(grietas):
                esc.g[y][x] = "0"
    return esc


# ------------------------------------------------------------ página 2
def pagina2(sol, fase):
    esc = Escena([[0x102, 0xA34, sol],          # 0 el cielo del alba y las siluetas
                  [0x100, 0x431, 0x964],        # 1 la puerta de bronce
                  TXT,                          # 2 texto
                  [0x102, 0x889, FONDO]])       # 3 las cadenas rotas
    HZ = 100
    cielo_alba(esc, HZ)
    for y in range(HZ - 24, HZ):                # el sol, a la derecha
        for x in range(232, 300):
            if math.hypot(x - 266, y - HZ) < 22 and (y % 4 != 1 or y < HZ - 12):
                esc.px(x, y, "3")
    for y in range(HZ, HI):                     # el suelo, en silueta
        for x in range(W):
            esc.px(x, y, "1")
    # la puerta: muralla y hojas abiertas (paleta 1)
    PX = 64

    def muralla(x, y):
        return x < PX + 40 and (y >= 16 or (x // 8) % 2 == 0 and y >= 8)

    def hueco(x, y):
        return abs(x - PX) < 20 and y > 46 and (y > 62 or math.hypot(x - PX, y - 62) < 20)
    for y in range(4, HZ):
        for x in range(0, PX + 46):
            if muralla(x, y) and not hueco(x, y):
                v = "2"
                if not muralla(x + 1, y) or hueco(x - 1, y):
                    v = "3"                           # la luz del alba les da de frente
                elif not muralla(x, y - 1) or hueco(x, y + 1):
                    v = "3"
                elif y % 8 == 0 or (x + (y // 8) * 8) % 16 == 0:
                    v = "1"
                esc.px(x, y, v)
            elif hueco(x, y):
                esc.px(x, y, "0")
    # las que salen (siluetas, paleta 0): andan hacia la derecha
    for k, (x0, alto) in enumerate(((PX - 4, 24), (PX + 44, 29), (PX + 70, 27), (PX + 96, 30),
                                    (PX + 122, 26), (PX + 148, 31))):
        paso = (k + fase) % 2
        brazo = (6, 10) if k == 3 else None          # una sostiene a otra por el hombro
        silueta_mujer(esc, x0, HZ, paso, alto, brazo)
    # Yara, quieta, con la Lanza vertical, mirando cómo pasan
    YX = 232
    silueta_mujer(esc, YX, HZ, 0, 33, (7, 2))
    for y in range(HZ - 48, HZ):
        esc.px(YX + 7, y, "1")
    for y in range(HZ - 54, HZ - 47):
        for x in range(YX + 5, YX + 10):
            if abs(x - YX - 7) <= (y - HZ + 54) * .4:
                esc.px(x, y, "1")
    # las cadenas rotas en primer plano (paleta 3)
    for c0, y0, n in ((112, 112, 6), (196, 110, 5)):
        for i in range(n):
            x = c0 + i * 8
            y = y0 + int(2 * math.sin(i * .9))
            if i % 2 == 0:                               # eslabón de frente: un óvalo
                for a in range(-5, 6):
                    for b in range(-3, 4):
                        d = (a / 5.5) ** 2 + (b / 3.5) ** 2
                        if .45 < d <= 1:
                            esc.px(x + a, y + b, "2" if b < 0 else "1")
            else:                                        # eslabón de canto: una barra
                for a in range(-4, 5):
                    esc.px(x + a, y, "2")
                    esc.px(x + a, y + 1, "1")
        x = c0 + n * 8                                   # el eslabón roto, abierto
        for a in range(-5, 3):
            esc.px(x + a, y0 - 3 + (a > 0) * 2, "2")
            esc.px(x + a, y0 + 3, "1")
    esc.paleta(0, 0, 40, 15, 0)
    esc.paleta(0, 0, (PX + 40) // 8, HZ // 8, 1)
    esc.paleta(0, 13, 40, 15, 3)
    for y in range(HI):                          # entre las almenas, el cielo oscuro
        for x in range(W):
            if esc.tp[y // 8][x // 8] == 1 and not (muralla(x, y) or hueco(x, y)) and not (PX + 20 <= x < PX + 30):
                esc.g[y][x] = "0"
    return esc


# ------------------------------------------------------------ página 3
def pagina3(fase):
    esc = Escena([[0x113, 0x846, 0xFC8],         # 0 cielo, siluetas y el agua, que refleja el alba
                  [0x000, 0x235, 0x579],         # 1 (libre)
                  TXT,                           # 2 texto
                  [0x136, 0x48B, FONDO]])        # 3 (libre)
    HZ = 88
    cielo_alba(esc, HZ)
    for y in range(HZ - 26, HZ):                 # el sol que sale, al fondo
        for x in range(136, 196):
            if math.hypot(x - 166, y - HZ) < 22 and (y % 4 != 1 or y < HZ - 12):
                esc.px(x, y, "3")
    # la selva en las dos orillas: copas redondas en silueta
    rnd = random.Random(2)
    for lado in (0, 1):
        for k in range(9):
            cx = (rnd.randrange(0, 80) if lado == 0 else rnd.randrange(250, 330))
            r = rnd.randrange(10, 18)
            cy = HZ - rnd.randrange(14, 40) + (8 if abs(cx - 166) < 70 else 0)
            for y in range(cy - r, HZ):
                for x in range(cx - r, cx + r):
                    if math.hypot(x - cx, (y - cy) * 1.2) < r or (abs(x - cx) < 2 and y > cy):
                        esc.px(x, y, "1")
    for y in range(HZ - 3, HZ):                  # las orillas bajas
        for x in range(W):
            if x < 104 or x >= 232:
                esc.px(x, y, "1")
    # el agua: refleja el alba (rosa) con ondas oscuras que corren y el reflejo del sol
    for y in range(HZ, HI):
        for x in range(W):
            fila = y - HZ
            v = "2"
            if fila % 4 == 1 and (x + (fase % 4) * 2 + (fila // 4) * 4) % 8 < 3:
                v = "1"
            if 140 <= x < 192 and fila % 3 == 0 and (x + (fase % 2) * 3 + fila) % 6 < 4 and abs(x - 166) < 26 - fila * .6:
                v = "3"
            esc.px(x, y, v)
    # las canoas: tres, la primera con Yara de pie y la Lanza en alto
    for k, (cx, cy, n) in enumerate(((150, 108, 3), (60, 98, 2))):
        s = 1.5 if k == 0 else .9
        largo = int(46 * s)
        for x in range(cx - largo // 2, cx + largo // 2):
            t = (x - cx) / (largo / 2)
            for d in range(int(3 * s)):
                esc.px(x, cy - d, "1")
            if abs(t) > .8:
                for d in range(int((abs(t) - .8) * 12 * s)):
                    esc.px(x, cy - 2 - d, "1")
        for j in range(n):                       # remeras, sentadas
            px_ = cx - largo // 2 + 8 + j * int(10 * s)
            for y in range(int(cy - 16 * s), cy - 1):
                for x in range(int(px_ - 5 * s), int(px_ + 5 * s)):
                    X, Y = x + .5, y + .5
                    if (math.hypot(X - px_, Y - (cy - 13 * s)) < 2.2 * s or
                            cap(X, Y, (px_, cy - 10 * s), (px_ - .5 * s, cy - 3 * s), 1.9 * s) or
                            cap(X, Y, (px_ - 1.8 * s, cy - 13 * s), (px_ - 3 * s, cy - 7 * s), .8 * s)):
                        esc.px(x, y, "1")
            pa = (j + fase // 2) % 2             # el remo
            for i in range(int(12 * s)):
                esc.px(px_ + 2 * s - i * (.7 if pa else .25), cy - 9 * s + i, "1")
        if k == 0:                               # Yara, de pie en la proa
            yx = cx + largo // 2 - 8
            silueta_mujer(esc, yx, cy - 3, 0, 40, (6, -8))
            for y in range(cy - 74, cy - 20):    # la Lanza en alto
                esc.px(yx + 9, y, "1")
                esc.px(yx + 10, y, "1")
            for y in range(cy - 86, cy - 73):
                for x in range(yx + 5, yx + 15):
                    if abs(x + .5 - yx - 10) <= min(y - cy + 86, cy - 72 - y + 4) * .45:
                        esc.px(x, y, "1")
    for k, (cx, cy) in enumerate(((150, 109), (60, 99))):   # la estela clara bajo cada canoa
        largo = 72 if k == 0 else 42
        for x in range(cx - largo // 2 - 4, cx + largo // 2 + 6):
            if x % 3:
                esc.px(x, cy + 1, "3" if k == 0 and x % 2 else "2")
    return esc


# ------------------------------------------------------------ página 4
def pagina4(filo, fase):
    esc = Escena([[0x113, 0x846, filo],          # 0 cielo, aldea, humo y la Lanza (el 3: filo y fuegos)
                  [0x000, 0x235, 0x579],         # 1 (libre)
                  TXT,                           # 2 texto
                  [0x000, 0x655, FONDO]])        # 3 (libre)
    HZ = 100
    cielo_alba(esc, HZ)
    for y in range(HZ, HI):
        for x in range(W):
            esc.px(x, y, "1")
    # la aldea: chozas redondas con techo cónico y la empalizada a medio hacer
    for cx, r in ((40, 16), (88, 20), (232, 22), (284, 15)):
        for y in range(HZ - int(r * 1.8), HZ):
            for x in range(cx - r - 4, cx + r + 5):
                techo = y < HZ - r * .7 and abs(x - cx) <= (y - HZ + r * 1.8) * .9
                pared = y >= HZ - r * .7 and abs(x - cx) <= r * .8
                if techo or pared:
                    esc.px(x, y, "1")
        for y in range(HZ - 8, HZ):              # la puerta, con luz dentro
            for x in range(cx - 3, cx + 3):
                esc.px(x, y, "3" if (x + y) % 2 else "2")
    for x in range(110, 210, 5):                 # empalizada
        for y in range(HZ - 12 - (x % 3), HZ):
            esc.px(x, y, "1")
            esc.px(x + 1, y, "1")
    # el humo (tiles por fases): punteado claro del alba
    for cx in (88, 232):
        for y in range(20, HZ - 36):
            ox = cx + 4 * math.sin((y + fase * 4) * .14) - (HZ - y) * .12
            for x in range(int(ox - 2), int(ox + 3)):
                if (x + y) % 2 == 0:
                    esc.px(x, y, "2")
    # la Lanza, clavada en el centro, en silueta; el filo destella (color 3)
    LX, LY = 160, 34
    for y in range(LY + 30, 114):
        esc.px(LX - 1, y, "1")
        esc.px(LX, y, "1")
    hoja = poli([(LX + .5, LY), (LX + 9.5, LY + 20), (LX + 7, LY + 34), (LX + .5, LY + 40), (LX - 6, LY + 34), (LX - 8.5, LY + 20)])
    for y in range(LY, LY + 42):
        for x in range(LX - 10, LX + 12):
            if hoja(x, y):
                borde = not (hoja(x + 1, y) and hoja(x, y - 1) and hoja(x - 1, y) and hoja(x, y + 1))
                esc.px(x, y, "3" if (x == LX - 1 and LY + 5 < y < LY + 34) else ("2" if borde else "1"))
    for y in range(LY + 40, LY + 50):            # la atadura
        for x in range(LX - 3, LX + 3):
            if y % 2 == 0:
                esc.px(x, y, "2")
    for x in range(LX - 14, LX + 14):            # el montón de tierra
        for y in range(HZ + 10 - (14 - abs(x - LX)) // 3, HZ + 14):
            esc.px(x, y, "1")
    return esc


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    lava = [0xC30, 0xD41, 0xE52, 0xF63, 0xF74, 0xF63, 0xE52, 0xD41]
    sol = [0xE83, 0xE94, 0xFA5, 0xFB6, 0xFC7, 0xFC7, 0xFC7, 0xFC7]
    filo = [0xFC8, 0xFC8, 0xFC8, 0xFD9, 0xFEB, 0xFFE, 0xFEB, 0xFD9]
    paginas = [
        ([pagina1(lava[k % 8]) for k in range(16)], 120, "lava de las grietas: un color"),
        ([pagina2(sol[min(k, 7)], k % 2) for k in range(16)], 160, "el sol sube: un color; el paso: fases"),
        ([pagina3(k % 8) for k in range(16)], 120, "agua y remos: tiles por fases"),
        ([pagina4(filo[k % 8], k % 4) for k in range(16)], 120, "destello del filo: un color; humo: fases"),
    ]
    for n, (fases, ms, nota) in enumerate(paginas, 1):
        imgs = []
        for e in fases:
            img, ntext = imagen(e, TEXTOS[n - 1])
            imgs.append(animar.escala(img, 2))
        gfx.png(os.path.join(carpeta, "final_%d.png" % n), imagen(fases[-1], TEXTOS[n - 1])[0], 2)
        animar.gif(os.path.join(carpeta, "final_%d.gif" % n), imgs, ms)
        unicos, cambian = cuenta(fases)
        print("página %d: %d tiles + %d de texto; %d más para las fases (%s)"
              % (n, unicos, ntext, cambian, nota))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/final")
