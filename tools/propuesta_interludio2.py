"""Propuesta: interludio entre el mundo 2 y el 3 (2026-12-06). No se usa en el build.

Uso: python tools/propuesta_interludio2.py [carpeta]

Mismas reglas que el interludio 1 (tools/propuesta_interludio1.py, del que
toma la escena, el texto y la cuenta de tiles): 40x30 tiles, ilustración en
las filas 0-14, 4 paletas de fondo (la 2 es la del texto, la 3 sólo tiene 2
colores), como mucho 128 tiles propios, animación por colores de paleta o por
tiles que cambian por fases (un grupo por página).

  1. La señal: a la salida del templo, pintadas con jade en la piedra, la luna
     y las tres trenzas del pueblo de Yara, y un cordón trenzado con cuentas
     de jade. Una cautiva la dejó para quien las siguiera. El jade brilla a la
     luz de la antorcha (un color de la paleta 1).
  2. El volcán: Yara, de espaldas sobre una roca, mira el volcán; la lava baja
     por sus laderas (un color que late) y una fila de antorchas sube hacia la
     fortaleza, negra a contraluz.
  3. El General: el busto del General de la máscara en la muralla, iluminado
     desde abajo por la lava (un color); detrás suben chispas (tiles por
     fases).

Escribe interludio2_1.png ... _3.png y sus GIF.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_interludio1 as i1  # noqa: E402
from propuesta_interludio1 import Escena, cap, cuenta, imagen  # noqa: E402

FONDO = i1.FONDO
W, HI = i1.W, i1.HI
TXT = [0x211, 0xA86, 0xEDB]
TEXTOS = [
    ["A la salida del templo, en la",
     "piedra: la luna y las tres",
     "trenzas de su pueblo, pintadas",
     "con jade. Una cautiva las dejó."],
    ["Al otro lado de la montaña, el",
     "volcán. Una fila de antorchas",
     "subía por sus laderas hacia la",
     "fortaleza del General."],
    ["Nadie había visto el rostro tras",
     "la máscara del General. A sus",
     "pies, las cautivas sacaban bronce",
     "de la lava. Yara empezó a subir."],
]


def relleno(esc, dentro, x0, y0, x1, y1, luz=(-1, -1), textura=None, solo_dentro=None):
    """Pinta la forma dentro(x, y) con volumen: '3' en el borde que mira a la
    luz, '1' en el contrario y en el contorno, '2' en el cuerpo."""
    lx, ly = luz
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not dentro(x, y):
                continue
            if not (dentro(x - 1, y) and dentro(x + 1, y) and dentro(x, y - 1) and dentro(x, y + 1)):
                v = "1"
                if dentro(x - lx, y - ly) and not dentro(x + lx, y + ly):
                    v = "3"
            elif not dentro(x + 2 * lx, y + 2 * ly) or not dentro(x + lx, y + ly):
                v = "3"
            elif not dentro(x - 2 * lx, y - 2 * ly):
                v = "1"
            else:
                v = "2"
                if textura:
                    v = textura(x, y) or v
            esc.px(x, y, v)


def poli(pts):
    def f(px, py):
        px, py = px + .5, py + .5
        r = False
        for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
            if (ya > py) != (yb > py) and px < xa + (py - ya) * (xb - xa) / (yb - ya):
                r = not r
        return r
    return f


# ------------------------------------------------------------ página 1
def vineta(esc, cx, cy, r0, r1):
    """Oscurece hacia los bordes con punteados de período 4 (tiles que se
    repiten): pasado r0, el '2' se vuelve '1' a cuadros; pasado r1, el '1'
    se vuelve fondo a cuadros y la arista de luz se apaga."""
    for y in range(HI):
        for x in range(W):
            d = math.hypot((x - cx) / 1.5, y - cy)
            # el radio se redondea a la rejilla de 8 para que los tiles se repitan
            d = math.hypot(((x // 8) * 8 + 4 - cx) / 1.5, (y // 8) * 8 + 4 - cy)
            v = esc.g[y][x]
            if d > r0:
                if v == "3":
                    v = "2"
                if v == "2" and (x + y) % 2 == 0:
                    v = "1"
            if d > r1:
                if v == "2":
                    v = "1"
                if v == "1" and (x % 2 == 0 and y % 2 == 0):
                    v = "0"
            esc.g[y][x] = v


def pagina1(jade, luz):
    esc = Escena([[0x100, 0x421, luz],          # 0 piedra a la luz de la antorcha
                  [0x100, 0x421, jade],         # 1 la estela y las cuentas (el 3 es el jade)
                  TXT,                          # 2 texto
                  [0x100, 0x210, FONDO]])       # 3 (libre)
    # el muro: sillares de 32x16 a soga
    for y in range(HI):
        for x in range(W):
            f = y // 16
            xx = (x + (f % 2) * 16) % 32
            yy = y % 16
            if yy == 15 or xx == 31:
                v = "1"
            elif yy == 0 or xx == 0:
                v = "3"
            else:
                v = "2"
                if (xx * 5 + yy * 3) % 23 == 0:
                    v = "1"
            esc.px(x, y, v)
    # la estela: una losa lisa, encajada en el muro (sin aristas de luz dentro)
    SX0, SY0, SX1, SY1 = 104, 8, 184, 112
    for y in range(SY0 - 2, SY1 + 2):
        for x in range(SX0 - 2, SX1 + 2):
            borde = x < SX0 or x >= SX1 or y < SY0 or y >= SY1
            if borde:
                v = "1"
            else:
                v = "2"
                if (x % 8) * 3 + (y % 8) * 5 == 19 or (x % 8, y % 16) == (6, 11):
                    v = "1"
            esc.px(x, y, v)
    # la marca, pintada con los dedos: una luna grande y tres trenzas
    MX, MY = 144, 14
    rnd = random.Random(7)
    pint = set()
    for y in range(-18, 19):
        for x in range(-18, 19):
            if math.hypot(x, y) <= 17 and math.hypot(x - 9, y - 5) >= 14.5:
                pint.add((MX + x, MY + 18 + y))
    for k in range(3):                                 # trenzas: espigas en V
        bx = MX - 14 + k * 14
        for y in range(42, 90):                         # espigas de período 8: tiles iguales
            seg = (MY + y) % 8
            for x in range(-3, 4):
                if abs(abs(x) - seg * .5) < .8 or (seg == 0 and abs(x) <= 2):
                    pint.add((bx + x, MY + y))
        for y in range(90, 95):                         # el lazo del final
            for x in range(-2, 3):
                pint.add((bx + x, MY + y))
    for (x, y) in pint:
        esc.px(x, y, "3")
    for x0, n in ((MX + 1, 8),):          # chorretones
        for k in range(n):
            esc.px(x0, MY + 34 + k, "3")
    # el nicho: un arco oscuro con el cordón y las cuentas colgando
    NX, NY = 212, 32
    for y in range(NY - 4, NY + 64):
        for x in range(NX - 20, NX + 20):
            dx = x + .5 - NX
            arco = y >= NY + 16 or math.hypot(dx, y - NY - 16) <= 16
            arco2 = y >= NY + 16 or math.hypot(dx, y - NY - 16) <= 19
            if arco and abs(dx) <= 16:
                esc.px(x, y, "1" if dx > 12 or (y > NY + 58) else "0")    # dentro, a oscuras
            elif arco2 and abs(dx) <= 19:
                esc.px(x, y, "3" if dx < 0 and y < NY + 40 else "1")       # dovelas
    for y in range(NY + 60, NY + 68):
        for x in range(NX - 20, NX + 20):
            esc.px(x, y, "3" if y == NY + 60 else ("1" if y == NY + 67 else "2"))
    # el cordón trenzado y las cuentas de jade
    for i in range(90):
        t = i / 89
        x = NX + 7 * math.sin(t * math.pi) - 3 + 6 * t
        y = NY + 6 + 46 * t
        esc.px(x - 1, y, "2")
        esc.px(x, y, "2")
        esc.px(x + 1, y, "1" if (i // 2) % 2 else "2")
    for k, t in enumerate((.14, .34, .54, .74, .94)):
        x = NX + 7 * math.sin(t * math.pi) - 3 + 6 * t + .5
        y = NY + 6 + 46 * t
        r = 4.4 if k == 2 else 3.4
        relleno(esc, lambda a, b, x=x, y=y, r=r: math.hypot(a + .5 - x, b + .5 - y) <= r,
                int(x) - 5, int(y) - 5, int(x) + 6, int(y) + 6, luz=(-1, -1),
                textura=lambda a, b: "3")
        esc.px(x - 1, y - 1, "2")                     # brillo (el 2 sobre jade: un reflejo)
    vineta(esc, 160, 56, 76, 124)
    esc.paleta(SX0 // 8 - 1, SY0 // 8 - 1, SX1 // 8 + 1, 15, 1)
    esc.paleta((NX - 20) // 8, (NY - 4) // 8, (NX + 20) // 8 + 1, (NY + 68) // 8 + 1, 1)
    # en las teselas del jade, las aristas de luz de la piedra se apagan
    for y in range(HI):
        for x in range(W):
            if esc.tp[y // 8][x // 8] == 1 and esc.g[y][x] == "3" and not jade_px(x, y, pint, NX, NY):
                esc.g[y][x] = "2"
    return esc


def jade_px(x, y, pint, nx, ny):
    if (x, y) in pint:
        return True
    if y >= 46 and y <= 54 and 140 <= x <= 160:
        pass
    return nx - 16 <= x <= nx + 16 and ny + 4 <= y <= ny + 60 and not (x < nx - 12)


# ------------------------------------------------------------ página 2
def pagina2(lava, fase):
    esc = Escena([[0x000, 0x312, lava],         # 0 el volcán y la lava (el 3 late)
                  [0x000, 0x852, 0xEB5],        # 1 (libre)
                  TXT,                          # 2 texto
                  [0x000, 0x834, FONDO]])       # 3 la roca y Yara a contraluz
    VX, VY = 236, 16                            # la boca del volcán

    def volcan(x, y):
        if y < VY:
            return False
        h = y - VY
        return abs(x - VX) <= 12 + h + max(0, h - 56)          # laderas a 45° y 63°: tiles repetidos

    for y in range(HI):                          # resplandor en el cielo
        for x in range(W):
            d = math.hypot(((x // 8) * 8 - VX) / 1.6, (y // 8) * 8 - VY)
            if d < 18 and x % 4 == 0 and y % 4 == 0:
                esc.px(x, y, "2")
    for y in range(VY, HI):
        for x in range(W):
            if volcan(x, y):
                v = "2"
                if not volcan(x - 1, y) or not volcan(x + 1, y):
                    v = "1"
                elif x % 8 == 3 and y % 8 == 5:
                    v = "1"
                esc.px(x, y, v)
    for k, (x0, dx, largo) in enumerate(((VX - 4, -.62, 70), (VX + 5, .74, 104))):
        for h in range(largo):
            x = x0 + dx * h + 3 * math.sin(h * .15 + k * 2)
            ancho = (h > 25) + (h > 70)
            for a in range(-ancho, ancho + 1):
                esc.px(x + a, VY + h, "3")
    for x in range(VX - 11, VX + 12):
        esc.px(x, VY, "3")
        esc.px(x, VY - 1, "2" if x % 2 else "0")
    # la fortaleza: muralla con dos torres y el torreón de la máscara
    FX, FY = 196, 60

    def muro(x, y):
        if FX <= x < FX + 60 and FY + 4 <= y < FY + 20:
            return not (y < FY + 7 and (x - FX) % 6 >= 3)
        for tx in (FX - 2, FX + 52):
            if tx <= x < tx + 10 and FY - 4 <= y < FY + 20:
                return not (y < FY - 1 and (x - tx) % 4 >= 2)
        if FX + 22 <= x < FX + 38 and FY - 12 <= y < FY + 20:
            return not (y < FY - 9 and (x - FX - 22) % 4 >= 2)
        return False
    # a contraluz: muros negros, el filo de arriba rojizo, ventanas y puerta con la luz de la lava
    for y in range(FY - 14, FY + 22):
        for x in range(FX - 4, FX + 64):
            if muro(x, y):
                esc.px(x, y, "2" if not muro(x, y - 1) else "1")
    for (wx, wy) in ((FX + 28, FY - 4), (FX + 2, FY + 2), (FX + 56, FY + 2), (FX + 12, FY + 12), (FX + 44, FY + 12)):
        esc.px(wx, wy, "3")
        esc.px(wx + 1, wy, "3")
        esc.px(wx, wy + 1, "3")
        esc.px(wx + 1, wy + 1, "3")
    for y in range(FY + 12, FY + 20):            # la puerta abierta
        for x in range(FX + 27, FX + 33):
            esc.px(x, y, "3")
    for y in range(FY - 9, FY - 3):              # la máscara sobre el torreón
        for x in range(FX + 27, FX + 33):
            esc.px(x, y, "0" if (y == FY - 7 and x in (FX + 28, FX + 31)) or (y == FY - 4 and x in (FX + 29, FX + 30)) else "2")
    # el camino en zigzag; las antorchas avanzan (tiles por fases)
    camino = [(126, 117), (190, 104), (162, 93), (214, 86), (226, 80)]
    pts = []
    for (xa, ya), (xb, yb) in zip(camino, camino[1:]):
        n = int(math.hypot(xb - xa, yb - ya))
        for i in range(n):
            pts.append((xa + (xb - xa) * i / n, ya + (yb - ya) * i / n))
    for k in range(len(pts)):
        if (k - fase * 3) % 12 == 0:              # el camino va de abajo a arriba: suben
            x, y = pts[k]
            esc.px(x, y, "3")
            esc.px(x, y - 1, "3")
            esc.px(x + ((k // 12 + fase) % 2), y - 2, "3")
            esc.px(x - 1, y + 1, "1")                 # el que la lleva
            esc.px(x - 1, y, "1")
    for y in range(HI):                          # en la paleta 1, el volcán sin puntos
        for x in range(W):
            pass
    # Yara de espaldas sobre la roca, a contraluz (paleta 3)
    YX, YB = 54, 104

    def roca(x, y):
        return x < 150 and y >= YB - (x < 40) * 2 + max(0, (x - 88) // 2)

    def pelo(x, y):
        return (math.hypot(x - YX, y - (YB - 52)) <= 5.4 or
                cap(x, y, (YX + 2, YB - 50), (YX + 5, YB - 24), 2.2 - (y > YB - 30) * .6))

    def yara(x, y):
        c = (x, y)
        return (cap(*c, (YX, YB - 52), (YX, YB - 47), 4.6) or           # cabeza
                cap(*c, (YX, YB - 45), (YX, YB - 42), 2.2) or           # cuello
                poli([(YX - 9, YB - 41), (YX + 9, YB - 41), (YX + 6, YB - 30), (YX + 4, YB - 26),
                      (YX + 7, YB - 18), (YX - 7, YB - 18), (YX - 4, YB - 26), (YX - 6, YB - 30)])(x - .5, y - .5) or
                cap(*c, (YX - 4, YB - 18), (YX - 7, YB - 9), 3.2) or     # muslos
                cap(*c, (YX + 4, YB - 18), (YX + 6, YB - 9), 3.2) or
                cap(*c, (YX - 7, YB - 9), (YX - 8, YB), 2.4) or          # piernas
                cap(*c, (YX + 6, YB - 9), (YX + 8, YB), 2.4) or
                cap(*c, (YX - 9, YB - 39), (YX - 12, YB - 28), 2.1) or   # brazos
                cap(*c, (YX - 12, YB - 28), (YX - 11, YB - 19), 1.8) or
                cap(*c, (YX + 9, YB - 39), (YX + 13, YB - 30), 2.1) or
                cap(*c, (YX + 13, YB - 30), (YX + 15, YB - 37), 1.8) or
                cap(*c, (YX + 16, YB - 74), (YX + 16, YB + 1), .8) or    # la lanza
                poli([(YX + 16, YB - 84), (YX + 19, YB - 76), (YX + 16, YB - 72), (YX + 13, YB - 76)])(x - .5, y - .5) or
                pelo(x, y))

    for y in range(20, HI):
        for x in range(0, 152):
            dentro = roca(x + .5, y + .5) or yara(x + .5, y + .5)
            if not dentro:
                continue
            v = "1"
            if not (roca(x + 1.5, y + .5) or yara(x + 1.5, y + .5)) and x > 30:
                v = "2"                                    # filo de luz roja a la derecha
            if not (roca(x + .5, y - .5) or yara(x + .5, y - .5)) and x > 70:
                v = "2"
            if y < YB - 18 and v == "2" and (x, y) and abs(x - YX - 16) > 1 and x < YX + 8:
                v = "1"
            esc.px(x, y, v)
    esc.paleta(3, 2, 12, 14, 3)
    for y in range(HI):
        for x in range(W):
            if esc.tp[y // 8][x // 8] == 3 and esc.g[y][x] == "3":
                esc.g[y][x] = "2"
    return esc


# ------------------------------------------------------------ página 3
def pagina3(luz, fase):
    """El General, visto desde abajo: corona de rayos de bronce, máscara de
    mandíbula ancha con los colmillos al aire y dos brasas por ojos en las
    cuencas negras. La luz de la lava le da de abajo: lo de arriba queda en
    sombra y se encienden los bordes de abajo (ceño, pómulos, dientes)."""
    esc = Escena([[0x200, 0x753, luz],          # 0 el bronce (luz de la lava, de abajo)
                  [0x100, 0x602, 0xB23],        # 1 capa carmesí y brasas de los ojos
                  TXT,                          # 2 texto
                  [0x200, 0x720, FONDO]])       # 3 la muralla y las chispas
    CX = 160
    for y in range(64, HI):                      # resplandor de la lava, de abajo
        for x in range(W):
            if (y >= 104 and (x + y) % 2 == 0) or (y >= 80 and x % 2 == 0 and y % 2 == 0):
                esc.px(x, y, "1")
    for x in range(W):                           # almenas
        if abs(x - CX) < 64:
            continue
        top = 92 if (x // 8) % 2 else 84
        for y in range(top, HI):
            esc.px(x, y, "2" if y == top or x % 16 == 0 else "1")
    rnd = random.Random(5)                       # chispas (tiles por fases)
    for k in range(6):
        x0 = rnd.choice((rnd.randrange(12, 80), rnd.randrange(240, 308)))
        y = (rnd.randrange(0, 80) - fase * 7) % 80
        if (k + fase) % 3 or y < 64:
            continue
        esc.px(x0 + 2 * math.sin((y + k) * .2), y, "2")
    fondo = [fila[:] for fila in esc.g]

    def sombra_arriba(x, y, y0, y1):
        """La luz viene de abajo: arriba, el cuerpo medio se puntea de oscuro."""
        k = (y - y0) / (y1 - y0)
        if k < .28:
            return "1" if x % 2 == 0 and y % 2 == 0 else None
        return None

    # la capa y las hombreras con púas
    def capa(x, y):
        return y > 100 and abs(x - CX) < 60 + (y - 100) * 2
    relleno(esc, lambda x, y: capa(x + .5, y + .5), CX - 100, 94, CX + 100, HI, luz=(0, 1),
            textura=lambda x, y: "1" if x % 8 == 0 else None)

    def hombrera(x, y, s):
        """Hombreras enormes que suben hasta la mandíbula, con dos púas."""
        x, y = x + .5, y + .5
        d = s * (x - CX)
        top = 92 + max(0, d - 54) ** 2 * .25
        if 14 <= d <= 66 and top <= y:
            return True
        for pd, alto in ((40, 18), (56, 12)):
            base = 93
            if base - alto <= y <= base and abs(d - pd - (base - y) * .35) <= (y - base + alto) / alto * 3.2:
                return True
        return False
    for s in (-1, 1):
        relleno(esc, lambda x, y, s=s: hombrera(x, y, s), CX - 80, 70, CX + 80, HI, luz=(0, 1),
                textura=lambda x, y: "3" if y in (103, 111) else ("1" if y < 102 or y in (104, 112) else None))
    # la gorguera
    relleno(esc, lambda x, y: abs(x + .5 - CX) < 18 and 90 <= y < 120, CX - 24, 88, CX + 24, 120,
            luz=(0, 1), textura=lambda x, y: "1" if y % 4 == 0 else None)

    # la corona: rayos de bronce que salen de detrás del yelmo
    def corona(x, y):
        x, y = x + .5, y + .5
        for k in range(5):
            a = -1.0 + k * .5
            largo = (40, 42, 46, 42, 40)[k]
            ex, ey = CX + largo * math.sin(a), 30 - largo * math.cos(a)
            t = max(0, min(1, ((x - CX) * (ex - CX) + (y - 30) * (ey - 30)) / largo ** 2))
            r = 5.0 * (1 - t)
            if t > .25 and math.hypot(x - CX - t * (ex - CX), y - 30 - t * (ey - 30)) <= r:
                return True
        return False
    relleno(esc, corona, CX - 44, 0, CX + 44, 32, luz=(0, 1),
            textura=None)
    # el yelmo: cúpula con banda
    def yelmo(x, y):
        x, y = x + .5, y + .5
        return 14 <= y <= 34 and abs(x - CX) <= 26 * math.sqrt(max(0, 1 - ((y - 34) / 20) ** 2))
    relleno(esc, yelmo, CX - 30, 12, CX + 30, 36, luz=(0, 1),
            textura=lambda x, y: "2" if y in (28, 29) else ("3" if y == 30 else "1"))

    # la máscara: mandíbula ancha y cuadrada, barbilla en punta
    MASC = [(CX - 25, 32), (CX + 25, 32), (CX + 28, 46), (CX + 29, 60), (CX + 26, 76), (CX + 16, 92),
            (CX, 98), (CX - 16, 92), (CX - 26, 76), (CX - 29, 60), (CX - 28, 46)]
    masc = poli(MASC)

    def tex_masc(x, y):
        dx = x - CX
        if y < 47:
            return "1"                                # la frente, en sombra
        if 47 <= y < 54 and abs(dx) > 20:
            return "1"                                # las sienes
        if y >= 88:
            return "3"                                # la barbilla recibe la lava de lleno
        return None
    relleno(esc, masc, CX - 32, 30, CX + 32, 100, luz=(0, 1), textura=tex_masc)
    for x in range(CX - 26, CX + 27):            # el borde del yelmo sobre la máscara
        esc.px(x, 32, "1")
        esc.px(x, 33, "3" if x % 2 else "2")
    for s in (-1, 1):
        # el ceño: barra gruesa en V, la luz de abajo enciende su borde inferior
        for i in range(22):
            x = CX + s * (1 + i)
            y = 48 - i * .55
            esc.px(x, y - 3, "1")
            esc.px(x, y - 2, "2")
            esc.px(x, y - 1, "2")
            esc.px(x, y, "3")
        # la cuenca: una cuña negra bajo el ceño
        for i in range(2, 20):
            x = CX + s * (1 + i)
            y = 48 - i * .55
            hondo = 5 - abs(i - 10) * .4
            for a in range(1, int(hondo) + 1):
                esc.px(x, y + a, "0")
            esc.px(x, y + int(hondo) + 1, "3")        # el pómulo, encendido
        # el ojo: una brasa (tile en la paleta 1: el carmesí claro y un punto blanco-rojo)
        ex = CX + s * 11
        for a in range(-3, 4):
            esc.px(ex + a, 44 - a * s * .3, "3")
            if abs(a) < 2:
                esc.px(ex + a, 45 - a * s * .3, "3")
        # surcos de la nariz a la boca
        for i in range(12):
            esc.px(CX + s * (8 + i * .5), 64 + i, "1")
    for y in range(50, 70):                       # la nariz: ancha, con la arista encendida abajo
        w = 2 + (y - 50) * .2
        esc.px(CX - w, y, "1")
        esc.px(CX + w, y, "1")
    for x in range(CX - 6, CX + 7):
        esc.px(x, 70, "1" if abs(x - CX) in (3, 4) else "3")
    # la boca abierta: colmillos arriba y abajo
    for y in range(76, 86):
        for x in range(CX - 14, CX + 15):
            if abs(x - CX) <= 14 - max(0, y - 82) * 2 - max(0, 78 - y) * 2:
                esc.px(x, y, "0")
    for x in range(CX - 13, CX + 14):
        dx = abs(x - CX)
        if dx % 3 == 1:
            largo = 5 if dx in (7, 10) else 2         # dos colmillos largos arriba
            for k in range(largo):
                esc.px(x, 77 + k, "3" if k < largo - 1 else "2")
        if dx % 3 == 2 and dx < 12:
            largo = 4 if dx == 8 else 2
            for k in range(largo):
                esc.px(x, 84 - k, "3")
    for x in range(CX - 15, CX + 16):
        esc.px(x, 75, "1")
        esc.px(x, 87, "3")                         # el labio de abajo, encendido
    # paletas
    esc.paleta(0, 0, 40, 15, 3)
    esc.paleta((CX - 48) // 8, 0, (CX + 48) // 8, 15, 0)
    esc.paleta((CX - 64) // 8, 9, (CX + 64) // 8, 15, 0)
    esc.paleta((CX - 100) // 8, 13, (CX - 48) // 8, 15, 1)
    esc.paleta((CX + 48) // 8, 13, (CX + 100) // 8 + 1, 15, 1)
    for y in range(HI):                            # el fondo no se ve en los tiles de la figura
        for x in range(W):
            if esc.tp[y // 8][x // 8] != 3 and esc.g[y][x] == fondo[y][x]:
                esc.g[y][x] = "0"
    return esc


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    pulso = [0x253, 0x253, 0x264, 0x375, 0x486, 0x597, 0x6A8, 0x6B9, 0x7CA, 0x6B9, 0x6A8, 0x597,
             0x486, 0x375, 0x264, 0x253]
    llama = [0x865, 0x976, 0x865, 0x754]
    lava = [0xC30, 0xD41, 0xE52, 0xF63, 0xF74, 0xF63, 0xE52, 0xD41]
    luz = [0xEC7, 0xFD8, 0xEC7, 0xDB6]
    paginas = [
        ([pagina1(pulso[k], llama[k % 4]) for k in range(16)], 110,
         "jade y luz de la antorcha: dos colores de paleta"),
        ([pagina2(lava[k % 8], k % 4) for k in range(16)], 120,
         "lava: un color; antorchas: tiles por fases"),
        ([pagina3(luz[k % 4], k % 12) for k in range(12)], 120,
         "luz de la lava: un color; chispas: tiles por fases"),
    ]
    for n, (fases, ms, nota) in enumerate(paginas, 1):
        imgs = []
        for e in fases:
            img, ntext = imagen(e, TEXTOS[n - 1])
            imgs.append(animar.escala(img, 2))
        gfx.png(os.path.join(carpeta, "interludio2_%d.png" % n), imagen(fases[0], TEXTOS[n - 1])[0], 2)
        animar.gif(os.path.join(carpeta, "interludio2_%d.gif" % n), imgs, ms)
        unicos, cambian = cuenta(fases)
        print("página %d: %d tiles + %d de texto; %d más para las fases (%s)"
              % (n, unicos, ntext, cambian, nota))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/interludio2")
