"""Propuesta: el final de los tres jefes (2026-12-19). No se usa en el build.

Uso: python tools/propuesta_muerte_jefes.py [carpeta]

Un GIF por jefe (Cazador, Serpiente, General) con el arte del juego. Imprime
los sprites que pediría cada uno (máximo en pantalla y por línea; la placa
tiene 48 y 16).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image  # noqa: E402

import campamento  # noqa: E402
import cazador  # noqa: E402
import general  # noqa: E402,F401  (sus poses de patada y carrera)
import general_rig as gr  # noqa: E402
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_5 as p5  # noqa: E402
import serpiente2 as s2  # noqa: E402

W, H = 320, 240
MS = 80                         # cada cuadro del GIF: unos 5 frames de juego
CAZ = campamento.PAL
punto = w3.punto


# ------------------------------------------------------------ sprites
class Cuadro:
    """El fondo (320x240, rgb) y la cuenta de los sprites de 8x8 que se le ponen."""
    def __init__(self, img, sacude=0):
        if sacude:
            img = [f[sacude:] + f[:sacude] for f in img]
        self.img = [list(f) for f in img]
        self.n, self.lineas = 0, [0] * H

    def spr(self, pix, cuenta=True, cel=8):
        """pix = {(x, y): color 0xRGB}. Cuenta las celdas que ocupa (cel=16: sprite SCALE2X)."""
        if not pix:
            return
        for (x, y), c in pix.items():
            punto(self.img, x, y, c)
        if not cuenta:
            return
        x0, y0 = min(x for x, _ in pix), min(y for _, y in pix)
        for cx, cy in {((x - x0) // cel, (y - y0) // cel) for x, y in pix}:
            self.n += 1
            for y in range(max(0, y0 + cy * cel), min(H, y0 + cy * cel + cel)):
                self.lineas[y] += 1

    def pil(self):
        im = Image.new("RGB", (W, H))
        im.putdata([tuple(px) for f in self.img for px in f])
        return im.resize((W * 3, H * 3), Image.NEAREST)


def forma(filas, col, x0, y0, espejo=False):
    out = {}
    for y, f in enumerate(filas):
        f = f[::-1] if espejo else f
        for x, ch in enumerate(f):
            if ch in col:
                out[x0 + x, y0 + y] = col[ch]
    return out


def gira(pix, grados, cx, cy, dx=0, dy=0):
    """Gira un dibujo alrededor de (cx, cy), por vecino más próximo."""
    if not pix:
        return {}
    t = math.radians(grados)
    c, s = math.cos(t), math.sin(t)
    r = int(max(math.hypot(x - cx, y - cy) for x, y in pix)) + 2
    out = {}
    for Y in range(cy - r, cy + r + 1):
        for X in range(cx - r, cx + r + 1):
            u, v = X - cx, Y - cy
            k = (cx + int(round(u * c + v * s)), cy + int(round(-u * s + v * c)))
            if k in pix:
                out[X + int(dx), Y + int(dy)] = pix[k]
    return out


def texto(img, s, col, fila, v=0xEDB):
    pj.etiqueta(img, col * 8, fila * 8, s, v)


def hud(img, nivel, vida, maxima=8):
    texto(img, nivel, 1, 2)
    for k in range(maxima):
        pm.rect(img, 22 * 8 + k * 8 + 1, 17, 22 * 8 + k * 8 + 7, 22, 0xC32 if k < vida else 0x321)


GEMA = (("..1111..", ".144331.", "14433321", "13333321", "13333221", "13332221", ".133221.", ".132221.",
         "..1221..", "..1221..", "...11...", "........"), {"1": 0x031, "2": 0x174, "3": 0x3C6, "4": 0xDFE})
BOLSA = ((".....1111.......", "....133321......", ".....1221.......", "....444444......", ".....1221.......",
          "...11333211.....", "..1333332221....", ".133333322221...", "13333332222221..", "13323322222221..",
          "13322222222221..", "13222222222221..", ".1222222222221..", "..11222222211...", "....1111111....."),
         {"1": 0x210, "2": 0x742, "3": 0xB74, "4": 0xFD5})
ROTA = (("................", "................", "................", "................", "................",
         "................", "................", "1..........1....", "131..1....131...", "13311331.13321..",
         "133344433333221.", "132355535533221.", ".12222222222221.", "..1122222222211.", "....111111111..."),
        {"1": 0x210, "2": 0x742, "3": 0xB74, "4": 0x3C6, "5": 0xDFE})
ESTRELLA = (("...1....", "...1....", ".11211..", "...1....", "...1...."), {"1": 0xFD4, "2": 0xFFF})


def destello(c, x, y, t, n=8, r=10, col=(0xFFF, 0xFD4)):
    rnd = random.Random(t * 31 + x)
    for i in range(n):
        a, d = rnd.uniform(0, math.tau), rnd.uniform(r * .4, r)
        c.spr({(int(x + math.cos(a) * d * k), int(y + math.sin(a) * d * k)): col[i % 2] for k in (.8, .9, 1.0)})


def nube(c, x, y, edad, v=(0x876, 0xBA8)):
    """Polvo: 16x16 que crece y se deshace."""
    if not 0 <= edad < 7:
        return
    r = 3 + edad
    rnd = random.Random(x + edad)
    c.spr({(x + i, y + j): v[(i + j) % 7 == 0] for i in range(-r, r + 1) for j in range(-r, r // 2 + 1)
           if i * i + 2 * j * j <= r * r and rnd.random() > edad / 8})


# ------------------------------------------------------------ 1. el Cazador
def fondo_cazador(fase):
    cel, _ = campamento.campamento(fase)
    img = [[gfx.rgb(CAZ[15])] * W for _ in range(H)]
    for (ty, tx), (pal, pat) in cel.items():
        for y in range(8):
            for x in range(8):
                v = int(pat[y][x])
                if v and 32 + ty * 8 + y < H:
                    img[32 + ty * 8 + y][tx * 8 + x] = gfx.rgb(CAZ[pal * 4 + v])
    return img


def pose_caz(nombre):
    for n, f, pals in cazador.variante("A"):
        if n == nombre:
            return f, pals


def dib_caz(nombre, x, y, filas=range(32), espejo=True):
    f, pals = pose_caz(nombre)
    out = {}
    for j in filas:
        fila = f[j][::-1] if espejo else f[j]
        for i, ch in enumerate(fila):
            if ch not in ".0":
                out[x + i, y + j] = CAZ[16 + pals[j // 8] * 4 + int(ch)]
    return out


def cazador_gif(carpeta):
    fondos = [fondo_cazador(k) for k in range(4)]
    piso = 32 + 11 * 16                                  # cara de arriba del suelo
    cx0, cy0 = 214, piso - 32
    bronce = {"1": CAZ[16 + 5], "2": CAZ[16 + 6], "3": CAZ[16 + 7]}
    madera = {"1": 0x321, "2": 0x754, "3": 0xEDB}
    ballesta = ("......11....", ".......121..", "........121.", "333333333121", "222222221121", "........121.",
                ".......121..", "......11....")
    cuadros, peor, linea = [], 0, 0
    for t in range(62):
        sac = (3, -3, 2, -2)[t % 4] if 3 <= t < 7 else 0
        bg = fondos[(t // 2) % 4]
        if t in (3, 4):                                  # golpe final: todo blanco
            bg = [[gfx.rgb(0xFFF if t == 3 else 0x998)] * W for _ in range(H)]
        c = Cuadro(bg, sac)
        hud(c.img, "SELVA 1-5", 1 if t < 3 else 0)
        yx = 186 if t < 8 else 186 - min(20, (t - 8) * 4)
        if t >= 46:
            yx = min(238, 166 + (t - 46) * 6)
        p5.yara(c.img, yx, piso - 1, "TRENZA_CORRER" if 8 <= t < 14 or 46 <= t < 60 else "TRENZA_QUIETA", t)
        c.n += 8
        # el cuerpo
        cx = cx0
        if t < 3:
            cuerpo = dib_caz("MAREADO", cx, cy0)
        elif t < 12:                                     # sale despedido hacia atrás, sin capucha
            k = (t - 3) / 9
            cx = int(cx0 + 28 * k)
            cuerpo = gira(dib_caz("MAREADO", cx, int(cy0 - 30 * math.sin(math.pi * k)), range(5, 32)),
                          22 * math.sin(math.pi * k), cx + 12, piso - 16)
        elif t < 22:                                     # de rodillas
            cx = cx0 + 28
            cuerpo = dib_caz("QUIETO", cx, cy0 + 8, range(5, 24))
        else:                                            # y cae de bruces
            cx = cx0 + 28
            a = min(90, (t - 22) * (t - 22) * 4)
            cuerpo = gira(dib_caz("QUIETO", cx, cy0, range(5, 32)), -a, cx + 8, piso - 6, dy=2 if a == 90 else 0)
        if t < 5 or t % 2 == 0 or t >= 9:
            c.spr(cuerpo)
        if t >= 3:                                       # la capucha de jaguar vuela y rueda
            k = min(1.0, (t - 3) / 18)
            hx, hy = int(cx0 + 4 - 46 * k), int(cy0 - 52 * math.sin(math.pi * k) + 25 * k)
            cap = dib_caz("QUIETO", hx, hy, range(0, 8))
            c.spr(gira(cap, k * 720 if k < 1 else 0, hx + 12, hy + 4))
            j = min(1.0, (t - 3) / 14)                   # la ballesta salta y se clava
            bx, by = int(cx0 + 16 + 46 * j), int(cy0 + 8 - 60 * math.sin(math.pi * j) + 14 * j)
            c.spr(gira(forma(ballesta, madera, bx, by), j * 450, bx + 6, by + 4))
        if 3 <= t < 6:
            destello(c, cx0 + 8, cy0 + 14, t, 10, 16)
        nube(c, cx0 + 44, piso - 4, t - 11)
        nube(c, cx0 + 24, piso - 4, t - 27)
        nube(c, cx0 + 60, piso - 4, t - 27)
        # su bolsa: salta del cinto, tiembla en el aire, revienta y queda abierta
        bx0, by0 = cx0 + 24, piso - 40
        if 23 <= t < 30:
            k = min(1.0, (t - 23) / 4)
            tiembla = (t % 2) * 2 - 1 if t >= 26 else 0
            c.spr(forma(BOLSA[0], BOLSA[1], bx0 + tiembla, int(piso - 16 - (piso - 16 - by0) * k)))
        if t >= 30:
            c.spr(forma(ROTA[0], ROTA[1], bx0, min(piso - 15, by0 + (t - 30) * (t - 30) * 2)))
        # revienta: lluvia de jade que Yara recoge
        if t >= 30:
            for i in range(5):
                rnd = random.Random(i)
                vx, vy = rnd.uniform(-7.5, 3), rnd.uniform(-11, -6)
                x, y, v = bx0 + 4.0, by0 + 4.0, vy * .85
                for _ in range(t - 30):
                    y, v, x = y + v, v + 1.3, x + vx
                    if y > piso - 11:
                        y, v, vx = piso - 11, -v * .45 if v > 3 else 0, vx * .6
                    x = max(40, min(276, x))
                if t >= 46 and x <= yx + 14:             # ya lo recogió
                    if x > yx - 8:
                        destello(c, int(x), int(y), t, 3, 6, (0xAFC, 0xFFF))
                    continue
                c.spr(forma(GEMA[0], GEMA[1], int(x), int(y)))
        if 30 <= t < 33:
            destello(c, bx0 + 8, by0 + 8, t, 3, 20)
        if t >= 34:                                      # y de él sale la tablilla
            k = min(1.0, (t - 34) / 10)
            tx, ty = int(cx0 + 30 + 14 * k), int(piso - 18 - 34 * math.sin(math.pi * k) + 4 * k)
            pix = {(tx + i, ty + j): bronce["1" if i in (0, 13) or j in (0, 13) else "3" if j == 2 else "2"]
                   for i in range(14) for j in range(14) if not (3 <= j <= 10 and j % 3 == 0 and 3 <= i <= 10)}
            c.spr(pix)
            if t % 6 < 3 and k == 1:
                c.spr(forma(ESTRELLA[0], ESTRELLA[1], tx + 6, ty - 4))
        if t >= 48:
            texto(c.img, "SELVA SUPERADA", 13, 9, 0xFD7)
        peor, linea = max(peor, c.n), max(linea, max(c.lineas))
        if os.environ.get('CUENTA') and (c.n > 48 or max(c.lineas) > 16):
            print(t, c.n, max(c.lineas))
        cuadros.append(c.pil())
    guarda(carpeta, "final_1_cazador", cuadros, {0: 500, 2: 300, 61: 1500})
    print("Cazador:   %2d sprites como mucho, %2d en una línea" % (peor, linea))


# ------------------------------------------------------------ 2. la Serpiente
def fondo_templo(t):
    img = pm.lienzo()
    pm.lejos(img, 0)
    pm.medio(img, 0)
    pm.techo(img, 0)
    pm.haz(img, 60, 22, t * .4)
    pm.haz(img, 250, 18, t * .4 + 2, 6)
    for x in range(0, W, 16):
        if pj.POZA_X0 <= x < pj.POZA_X1:
            continue
        for fila in range(2):
            pm.sillar(img, x, pj.SUELO + fila * 16, musgo=(fila == 0), seed=x // 16 * 5 + fila)
    pm.agua(img, 184, t * .5, 0)
    for y in range(pj.SUELO + 10, 184):
        for x in range(pj.POZA_X0, pj.POZA_X1):
            pm.pon_libre(img, x, y, pm.PAL["agua"][0 if (x + y) % 4 else 1])
    for x in range(pj.POZA_X0, pj.POZA_X1):
        pm.pon_libre(img, x, pj.SUELO + 10, pm.PAL["espuma"][2])
    return img


# lo que la Serpiente se había tragado: cosas que se reconocen a la primera
ORO = {"1": 0x420, "2": 0xC81, "3": 0xFD3, "4": 0xFFC, "5": 0xC22, "6": 0x3C6}
COPA = ("1111111111111111", "1433333333333221", "1433333333333221", ".14333553333221.", ".14335665333221.",
        "..143355333221..", "...1433333221...", ".....132221.....", "......1321......", "......1321......",
        ".....143221.....", "......1321......", "....11433211....", "..114333332211..", ".14333333332221.",
        ".11111111111111.")
CORONA = ("......11......", ".11..1441..11.", "1441.1331.1441", "1321..11..1321", ".13211321231..",
          ".133213321321.", ".143333333321.", ".133333333221.", ".135336533521.", ".133333333221.",
          ".122222222221.", ".111111111111.")
COLLAR = ("1..........1", "31........13", "131......131", ".31......13.", ".13......31.", "..131..131..",
          "...131131...", "....1331....", "...145521...", "...155551...", "....1551....", ".....11.....")


def color_serp(fl, v):
    return s2.PALS[fl][int(v) - 1]


def dib_cabeza(x, y, pose, fase, blanco=False, luz=0, cuadros=[]):
    if not cuadros:
        cuadros.extend(s2.cuadros())
    out = {}
    for dx, dy, fl, filas in cuadros[pose * 3 + fase]:
        for j, f in enumerate(filas):
            for i, v in enumerate(f):
                if v != "0":
                    out[x + dx + i, y + dy - s2.HUD + j] = 0xFFF if blanco else color_serp(fl, v)
    rnd = random.Random(5)
    for _ in range(luz):                                 # grietas de las que sale luz
        i, j = rnd.randrange(4, 28), rnd.randrange(3, 20)
        for _ in range(9):
            if (x + i, y + j) in out:
                out[x + i, y + j] = 0xFFC if rnd.random() < .6 else 0xFB3
            i, j = i + rnd.choice((-1, 0, 1)), j + rnd.choice((0, 1))
    return out


def trozos(c, x, y, edad, semilla, n=4, cols=(0x432, 0x865, 0xBA8)):
    """Cascotes que saltan de (x, y) y caen."""
    if edad < 0:
        return
    rnd = random.Random(semilla)
    for _ in range(n):
        vx, vy, r = rnd.uniform(-6, 6), rnd.uniform(-9, -3), rnd.choice((2, 3, 3))
        px, py = x + vx * edad, y + vy * edad + .7 * edad * edad
        if py > 188:
            continue
        c.spr({(int(px) + i, int(py) + j): cols[0 if j == r else 2 if i + j < -1 else 1]
               for i in range(-r, r + 1) for j in range(-r, r + 1) if abs(i) + abs(j) <= r + 1})


def salpica(c, x, edad, alto=52):
    if not 0 <= edad < 11:
        return
    h = int(alto * math.sin(math.pi * (edad + 1) / 12))
    rnd = random.Random(x + edad)
    for dx, k in ((-14, .55), (-6, .9), (2, 1.0), (10, .6)):
        c.spr({(x + dx + i, 176 - j): 0xEFF if j > h * k - 8 else 0x6CC for i in range(6)
               for j in range(int(h * k)) if rnd.random() < .85 - .4 * j / (alto + 1)}, cel=16)


def serpiente_gif(carpeta):
    cuadros, peor, linea = [], 0, 0
    N_SEG = 7
    for t in range(78):
        sac = (3, -3, 2, -2)[t % 4] if (3 <= t < 7 or 34 <= t < 42) else 0
        bg = fondo_templo(t)
        if t in (3, 4):
            bg = [[gfx.rgb(0xFFF if t == 3 else 0x9BA)] * W for _ in range(H)]
        c = Cuadro(bg, sac)
        hud(c.img, "TEMPLO 2-5", 1 if t < 3 else 0)
        yx = 52 if t < 52 else min(176, 52 + (t - 52) * 6)
        p5.yara(c.img, yx - 24, pj.SUELO - 1, "TRENZA_CORRER" if 52 <= t < 73 else "TRENZA_QUIETA", t)
        c.n += 8
        # agonía: la cabeza se sacude en alto y revienta el cuerpo de la cola al cuello
        hx, hy = 64, pj.SUELO - 24
        boca, aturd = 2, True
        if 5 <= t < 30:
            k = min(1, (t - 5) / 8)
            hx = int(64 + 66 * k + 10 * math.sin(t * 1.7) * k)
            hy = int(136 - 76 * k + 6 * math.sin(t * 2.3))
            boca, aturd = 6, False
        elif t >= 30:                                    # cae de golpe en la poza
            d = t - 30
            hx, hy = 136 + d * 14, 60 + d * d * 5
            boca, aturd = 6, False
        cu = pj.cuerpo((hx + 28, hy + 14), N_SEG)
        for k, (sx, sy) in enumerate(cu):
            revienta = 12 + k * 3                        # k = 0 es la cola (en la poza)
            if t < revienta:
                pix = {}
                seg = s2.cuerpo_patrones()[0 if k else 2]
                fl = (s2.FLAGS_HIERRO, s2.FLAGS_CARMESI)[k % 2]
                for j in range(16):
                    for i in range(16):
                        v = seg[j // 2][i // 2]
                        if v != "0":
                            pix[sx - 8 + i, sy - 8 + j] = 0xFFF if t == revienta - 1 else color_serp(fl, v)
                c.spr(pix, cel=16)
            else:
                trozos(c, sx, sy, t - revienta, k, 2 if t - revienta < 8 else 1)
                if t - revienta < 1:
                    destello(c, sx, sy, t, 4, 12)
        if t < 35 and hy < 168:
            luz = 0 if t < 7 else min(7, (t - 7) // 3 + 2)
            c.spr(dib_cabeza(hx, hy, 2 if aturd else 1 if boca else 0, min(2, t // 8), blanco=(t >= 27 and t % 2 == 0), luz=luz))
        if 3 <= t < 6:
            destello(c, hx + 16, hy + 8, t, 12, 20)
        if 26 <= t < 30:                                 # la luz estalla
            for i in range(6):
                a = i * math.tau / 6 + t * .1
                c.spr({(int(hx + 16 + math.cos(a) * r), int(hy + 12 + math.sin(a) * r)): 0xFFC
                       for r in range(14, 14 + (t - 25) * 9, 2)}, cel=16)
        trozos(c, 200, 170, t - 34, 77, 2 if t < 39 else 0)
        salpica(c, 204, t - 34, 90)
        salpica(c, 190, t - 45, 36)
        salpica(c, 224, t - 46, 36)
        for k in (0, 1, 2):                              # ondas en la poza
            r = (t - 36 - k * 4) * 4
            if 0 < r < 34:
                for x in (208 - r, 208 + r):
                    pm.rect(c.img, x - 3, 170, x + 3, 172, 0xCEE)
        # del agua salen despedidos la copa, la corona, el collar y jade
        for i, (forma_, col, x1, alto, sale) in enumerate((
                (COPA, ORO, 100, 96, 37), (CORONA, ORO, 134, 70, 39), (COLLAR, ORO, 68, 112, 41),
                (GEMA[0], GEMA[1], 156, 56, 40))):
            if t < sale:
                continue
            ancho, largo = len(forma_[0]), len(forma_)
            k = min(1.0, (t - sale) / 14)
            x = int(204 + (x1 - 204) * k)
            y = int((168 + (pj.SUELO - largo - 168) * k) - alto * math.sin(math.pi * k))
            if k == 1 and t - sale < 19:                 # un bote
                y -= int(8 * math.sin(math.pi * (t - sale - 14) / 5))
            if t >= 54 and x <= yx - 10:                 # Yara ya lo recogió
                if x > yx - 26:
                    destello(c, x + ancho // 2, y + largo // 2, t, 4, 11)
                continue
            c.spr(forma(forma_, col, x, y))
            if k == 1 and (t + i * 3) % 12 < 3:
                c.spr(forma(ESTRELLA[0], ESTRELLA[1], x + ancho - 6, y - 3))
        if t >= 66:
            texto(c.img, "LA SERPIENTE CAYO", 12, 9, 0xFD7)
        peor, linea = max(peor, c.n), max(linea, max(c.lineas))
        if os.environ.get('CUENTA') and (c.n > 48 or max(c.lineas) > 16):
            print(t, c.n, max(c.lineas))
        cuadros.append(c.pil())
    guarda(carpeta, "final_2_serpiente", cuadros, {0: 500, 2: 300, 51: 900, 77: 1500})
    print("Serpiente: %2d sprites como mucho, %2d en una línea" % (peor, linea))


# ------------------------------------------------------------ 3. el General
def dib_general(nombre, cx, mirar=-1, hundido=0, p=None):
    im, _ = gr.pose_img(p or gr.POSES[nombre])
    g = [f[::-1] for f in im.g] if mirar < 0 else im.g
    x0 = cx - ((gr.W - 1 - gr.CX) if mirar < 0 else gr.CX)
    y0 = p5.PISO - 1 - gr.SUELO + hundido
    return {(x0 + x, y0 + y): g[y][x] for y in range(gr.H) for x in range(gr.W) if g[y][x] is not None}


MEDIA = (".............33.",
         "............332.",
         "...........332..",
         "..........3321..",
         "3333333..33221..",
         "322222233332 1..",
         "3222222222221...",
         "322111222221....",
         "31144411222 1...",
         "311444411221....",
         "3221111222221...",
         "32222322222 1...",
         "3222232222221...",
         "322233222221....",
         "32222222221.....",
         "31111111221.....",
         "34343434221.....",
         "3444444421......",
         "34343434 1......",
         "3222222 1.......",
         "321111 1........",
         "31 11...........")


def media_mascara(lado):
    """Media máscara de oro, 16x22 (dos sprites de 8x8 de ancho), rota en zigzag."""
    col = {"1": 0x630, "2": 0xB82, "3": 0xFD5, "4": 0x200}
    out = {}
    for y, f in enumerate(MEDIA):
        for x, ch in enumerate(f):
            if ch in col and x >= (y % 4 == 1) + (y % 4 == 2) * 2:
                out[lado * x, y] = col[ch]
    return out


def poner(pix, x, y):
    return {(x + i, y + j): v for (i, j), v in pix.items()}


def general_gif(carpeta):
    w3.PALS.clear()
    w3.PALS.update(p5.PALS)
    salas, suelos = {}, {}

    def fondo(t, rota, ojos, lava):
        k = (t % 4, rota, ojos)
        if k not in salas:
            salas[k] = p5.sala(*k)
            salas[k].ajusta()
        if t % 4 not in suelos:
            suelos[t % 4] = p5.suelo(t % 4)
            suelos[t % 4].ajusta()
        img = [[gfx.rgb(p5.fondo(y))] * W for y in range(H)]
        w3.pon_capa(img, salas[k], 24, 0)
        w3.pon_capa(img, suelos[t % 4], p5.PISO, 0)
        if lava:                                         # la paleta se enciende
            img = [[(min(255, r + lava), g + lava // 5, b) for r, g, b in f] for f in img]
        return img

    cuadros, peor, linea = [], 0, 0
    GX = 216
    lanza = p5.lanza
    for t in range(92):
        sac = (4, -4, 3, -3)[t % 4] if (4 <= t < 8 or 30 <= t < 46) else (2, -2)[t % 2] if 14 <= t < 30 else 0
        rota = 0 if t < 16 else 1 if t < 24 else 2 if t < 32 else 3
        lava = 0 if t < 16 or t > 64 else min(70, (t - 16) * 5, (64 - t) * 4)
        bg = fondo(t, rota, 8 <= t < 32, lava)
        if t in (4, 5, 32):
            bg = [[gfx.rgb(0x000 if t == 4 else 0xFFF)] * W for _ in range(H)]
        c = Cuadro(bg, sac)
        hud(c.img, "VOLCAN 3-5", 1 if t < 4 else 0)
        yx = 172 if t < 8 else max(64, 172 - (t - 8) * 12)
        if t >= 70:
            yx = min(150, 64 + (t - 70) * 6)
        andando = 8 <= t < 17 or 70 <= t < 84
        p5.yara(c.img, yx, p5.PISO - 1, "TRENZA_CORRER" if andando else "TRENZA_QUIETA", t)
        c.n += 8

        # el cuerpo del General
        if t < 5:                                        # la estocada final
            cuerpo = dib_general("aturdido", GX)
            x = min(GX - 8, yx + 20 + t * 8)
            for i in range(40):
                punto(c.img, x - i, 172, 0x863 if i > 9 else 0xCDF)
                punto(c.img, x - i, 173, 0x321 if i > 9 else 0x68B)
            c.n += 5
        elif t < 30:                                     # de rodillas, la Lanza clavada, luz que sale de él
            temblor = (t % 2) * 2 - 1 if t > 14 else 0
            cuerpo = dib_general("aturdido", GX + temblor, hundido=min(6, t - 5))
        elif t < 46:                                     # se levanta por última vez y grita
            cuerpo = dib_general(None, GX, p=gr.interpola(gr.POSES["aturdido"], gr.POSES["guardia"], min(1, (t - 30) / 3)))
        else:
            cuerpo = dib_general("aturdido", GX, hundido=6)
        if t >= 48:                                      # se deshace en ceniza de arriba abajo
            top = min(y for _, y in cuerpo)
            corte = top + (t - 48) * 3
            resto = {}
            rnd = random.Random(9)
            for (x, y), v in cuerpo.items():
                if y > corte:
                    resto[x, y] = 0xF73 if y < corte + 3 else v
            cuerpo = resto
        if t < 68:
            if not (4 <= t < 7):
                c.spr(cuerpo)
            if 5 <= t < 30:                              # el asta que le sale del pecho
                for i in range(30):
                    punto(c.img, GX - 8 - i, 172 + i // 5, 0x863)
                    punto(c.img, GX - 8 - i, 173 + i // 5, 0x321)
                c.n += 4
        if 4 <= t < 8:
            destello(c, GX - 4, 170, t, 14, 24)
        if 14 <= t < 32:                                 # rayos de luz por las juntas de la armadura
            for i in range(min(5, (t - 12) // 3)):
                a = i * 2.4 + t * .05
                largo = 10 + (t - 14) * 2 - i * 3
                c.spr({(int(GX + math.cos(a) * r), int(170 + math.sin(a) * r)): 0xFFC if r % 4 else 0xFB3
                       for r in range(8, max(10, min(34, largo)), 2)}, cel=16)
        # la máscara de su cara salta partida en dos y queda en el suelo
        if t >= 46:
            d = t - 46
            for lado in (-1, 1):
                k = min(1.0, d / 20)
                mx = int(GX + lado * (4 + 44 * k))
                my = int(150 - 70 * math.sin(math.pi * k) + (p5.PISO - 20 - 150) * k)
                m = poner(media_mascara(lado), mx, my)
                m = gira(m, lado * k * 380 if k < 1 else lado * 20, mx + lado * 5, my + 10)
                c.spr(m, cuenta=d < 20)          # (ya quieta: pasa a ser fondo)
                nube(c, mx + lado * 6, p5.PISO - 5, d - 20)
        if 32 <= t < 40:
            destello(c, GX, 156, t, 2 if t < 36 else 0, 14 + (t - 32) * 9)
        # géiseres de lava por detrás y a los lados
        for x0, t0, alto in ((30, 36, 120), (282, 39, 140), (110, 43, 90), (250, 47, 100), (40, 54, 80)):
            e = t - t0
            if 0 <= e < 16:
                h = int(alto * math.sin(math.pi * (e + 1) / 17))
                rnd = random.Random(x0 + e)
                pix = {(x0 + i + int(round(math.sin((j + e * 9) * .22) * 2)), p5.PISO - 1 - j):
                       0xFD4 if abs(i) < 3 else 0xF72 if abs(i) < 6 else 0x911
                       for j in range(h) for i in range(-9, 10) if abs(i) < 10 - j * 5 // (h + 1)}
                for (x, y), v in pix.items():            # (fondo: tiles animados, sin sprites)
                    punto(c.img, x, y, v)
        # ceniza y brasas
        if 48 <= t < 84:
            for i in range(9):
                rnd = random.Random(i * 13)
                nace = 48 + i * 3
                e = t - nace
                if 0 <= e < 18:
                    x = int(GX + rnd.uniform(-14, 14) + math.sin((e + i) * .6) * 5 + e * rnd.uniform(-2, 1))
                    y = int(150 + rnd.uniform(0, 40) - e * rnd.uniform(3, 6))
                    col = 0xFD4 if e < 5 else 0xF73 if e < 10 else 0x655
                    c.spr({(x, y): col, (x + 1, y): col, (x, y + 1): col, (x + 1, y - 1): col})
        for i in range(5 if 52 <= t < 70 else 0):       # lluvia de brasas
            x = (i * 67 + t * 3) % W
            y = (i * 41 + t * (9 + i % 3)) % 190 + 8
            c.spr({(x, y): 0xF72, (x, y + 1): 0xFD4, (x, y + 2): 0x911}, cuenta=True)
        if t >= 62:                                      # la Lanza cae y queda clavada
            e = min(1.0, (t - 62) / 6)
            lanza(c.img, GX - 6, int(96 + (p5.PISO - 22 - 96) * e * e), -90, brillo=t % 6 < 3)
            c.n += 6
            nube(c, GX - 6, p5.PISO - 4, t - 68)
        if t >= 82:
            texto(c.img, "EL IMPERIO HA CAIDO", 11, 7, 0xFD7)
        peor, linea = max(peor, c.n), max(linea, max(c.lineas))
        if os.environ.get('CUENTA') and (c.n > 48 or max(c.lineas) > 16):
            print(t, c.n, max(c.lineas))
        cuadros.append(c.pil())
    guarda(carpeta, "final_3_general", cuadros, {0: 500, 3: 350, 45: 300, 91: 2000})
    print("General:   %2d sprites como mucho, %2d en una línea" % (peor, linea))


def guarda(carpeta, nombre, cuadros, pausas):
    d = [pausas.get(i, MS) for i in range(len(cuadros))]
    cuadros[0].save(os.path.join(carpeta, nombre + ".gif"), save_all=True, append_images=cuadros[1:],
                    duration=d, loop=0, optimize=False)
    n = len(cuadros)                                     # tira de momentos para revisar
    sel = [cuadros[i * (n - 1) // 11].resize((W, H), Image.NEAREST) for i in range(12)]
    hoja = Image.new("RGB", (W * 3 + 8, H * 4 + 12), (200, 200, 200))
    for i, im in enumerate(sel):
        hoja.paste(im, ((i % 3) * (W + 4), (i // 3) * (H + 4)))
    hoja.save(os.path.join(carpeta, nombre + "_momentos.png"))


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/jefes_muerte"
    os.makedirs(carpeta, exist_ok=True)
    cazador_gif(carpeta)
    serpiente_gif(carpeta)
    general_gif(carpeta)
