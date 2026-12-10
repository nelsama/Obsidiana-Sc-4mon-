"""Propuesta: las bestias de las ruinas del mundo 2 (2026-12-06). No se usa en el build.

Uso: python tools/bestias2.py [carpeta]

Sustituyen a las de tools/enemigos2.py, al nivel de la escolta del General
(tools/carcelero.py): esqueleto en todo lo que se mueve, varias paletas de
sprite por bestia (cada celda de 8x8 elige la suya, el oscuro es común) y
vistas sobre fondo claro.

  Murciélago gigante (32x24): alas con húmero, antebrazo y tres dedos que
     sostienen la membrana (borde festoneado entre los dedos); cuerpo de
     pelo pardo y alas de piel vinosa. CUELGA (2, cabeza abajo con las alas
     envueltas), SUELTA (2), VUELA (8, ciclo de aleteo), PICA (3), HERIDO (1).
  Piraña (24x16): columna de 6 vértebras que se dobla; lomo plateado y
     vientre rojo, dientes en la mandíbula de abajo. SALTA (8: sale del agua,
     arquea, muerde arriba y cae de cabeza), HERIDA (1), y el chapoteo (3).
  Culebra de agua (48x24): 16 vértebras con una onda que viaja de la cabeza
     a la cola; anillos amarillos, cabeza con ojo y lengua rojos (otra
     paleta). NADA (6), ATACA (4: se alza en S y lanza la cabeza), HERIDA (1).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402

FONDO = 0xBCC                                   # vistas sobre fondo claro
OSC = 0x101                                     # el oscuro común de todas las paletas


class Lz:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [["."] * w for _ in range(h)]
        self.m = [["."] * w for _ in range(h)]
        self.mat = "a"

    def px(self, x, y, v):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = v
            self.m[y][x] = self.mat

    def parte(self, f, relleno="2", luz=True, contorno=True):
        W, H = self.w, self.h
        mk = [[bool(f(x + .5, y + .5)) for x in range(W)] for y in range(H)]
        fuera = lambda xx, yy: not (0 <= xx < W and 0 <= yy < H and mk[yy][xx])
        for y in range(H):
            for x in range(W):
                if not mk[y][x]:
                    continue
                if contorno and (fuera(x + 1, y) or fuera(x - 1, y) or fuera(x, y + 1) or fuera(x, y - 1)):
                    v = "1"
                elif luz and relleno == "2" and (fuera(x - 1, y - 1) or fuera(x, y - 2)):
                    v = "3"
                else:
                    v = relleno
                self.g[y][x] = v
                self.m[y][x] = self.mat
        return mk

    def cuadro(self):
        return ["".join(r) for r in self.g], [r[:] for r in self.m]


def cap(x, y, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) <= ra + (rb - ra) * t


def pol(x, y, pts):
    """¿(x, y) dentro del polígono?"""
    dentro = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            dentro = not dentro
    return dentro


def pd(o, ang, l):
    """Punto a distancia l en ángulo ang (grados, 0 = derecha, 90 = abajo)."""
    a = math.radians(ang)
    return (o[0] + l * math.cos(a), o[1] + l * math.sin(a))


def a_rgb(fr, pals, pesos=None):
    """Cada celda de 8x8 toma la paleta del material con más píxeles de color."""
    g, m = fr
    h, w = len(g), len(g[0])
    pesos = pesos or {}
    img = [[gfx.rgb(FONDO)] * w for _ in range(h)]
    for ty in range(h // 8):
        for tx in range(w // 8):
            n = {}
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    if g[y][x] in "23":
                        n[m[y][x]] = n.get(m[y][x], 0) + pesos.get(m[y][x], 1)
            p = max(n, key=n.get) if n else next(iter(pals))
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    c = g[y][x]
                    if c != ".":
                        img[y][x] = gfx.rgb(OSC if c == "1" else pals[p][int(c) - 1])
    return img


def patrones(frames):
    s = set()
    for g, _ in frames:
        for ty in range(len(g) // 8):
            for tx in range(len(g[0]) // 8):
                t = tuple(r[tx * 8:tx * 8 + 8] for r in g[ty * 8:ty * 8 + 8])
                if any(c != "." for r in t for c in r):
                    s.add(t)
    return len(s)


def tira(frames, pals, pesos=None, sep=4):
    h, w = len(frames[0][0]), len(frames[0][0][0])
    img = [[gfx.rgb(FONDO)] * ((w + sep) * len(frames) + sep) for _ in range(h + 2 * sep)]
    for k, fr in enumerate(frames):
        im = a_rgb(fr, pals, pesos)
        for y in range(h):
            for x in range(w):
                img[sep + y][sep + k * (w + sep) + x] = im[y][x]
    return img


# ================================================================ murciélago
PAL_M = {"p": (OSC, 0x534, 0xDB8),               # pelo pardo, ojos y colmillos claros
         "a": (OSC, 0x635, 0xA59)}               # alas de piel vinosa
MW, MH = 32, 24


def murcielago(alza=0.0, plegado=0.0, cabeza_abajo=False, herido=False, boca=0):
    """alza: -1 (alas abajo) .. 1 (arriba). plegado: 0 abiertas .. 1 cerradas."""
    L = Lz(MW, MH)
    cx, cy = 16.0, 11.0
    # --- las dos alas (simétricas): húmero, antebrazo y tres dedos
    for lado in (-1, 1):
        hom = (cx + lado * 2.2, cy - 1.0)
        a_h = -alza * 40 + plegado * 70           # ángulo del húmero sobre la horizontal
        a_a = a_h + 25 + plegado * 90 + alza * 10  # el antebrazo se dobla hacia abajo
        lh, la = 4.6 * (1 - .3 * plegado), 5.6 * (1 - .4 * plegado)
        codo = (hom[0] + lado * lh * math.cos(math.radians(a_h)), hom[1] - lh * math.sin(math.radians(a_h)))
        mun = (codo[0] + lado * la * math.cos(math.radians(a_a - 50)), codo[1] - la * math.sin(math.radians(a_a - 50)))
        dedos = []
        for k, (ld, da) in enumerate(((7.0, -20), (8.0, -62), (6.5, -100))):
            ang = a_a - 50 + da + alza * 12 * (k + 1) / 3 - plegado * 40
            ld *= (1 - .6 * plegado)
            dedos.append((mun[0] + lado * ld * math.cos(math.radians(ang)), mun[1] - ld * math.sin(math.radians(ang))))
        cadera = (cx + lado * 2.0, cy + 4.5)
        # membrana: hombro, codo, muñeca, puntas de los dedos con el borde
        # festoneado entre ellos (hacia dentro) y la cadera
        borde = [hom, codo, mun, dedos[0]]
        for p0, p1 in zip(dedos, dedos[1:] + [cadera]):
            med = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            hacia = ((mun[0] + med[0]) / 2, (mun[1] + med[1]) / 2)   # el festón se mete hacia la muñeca
            borde += [(med[0] * .65 + hacia[0] * .35, med[1] * .65 + hacia[1] * .35), p1]
        L.mat = "a"
        L.parte(lambda x, y: pol(x, y, borde), "2", luz=False)
        for y in range(MH):                      # la membrana, más clara cerca del brazo
            for x in range(MW):
                if L.g[y][x] == "2" and L.m[y][x] == "a":
                    d = min(math.hypot(x - q[0], y - q[1]) for q in (codo, mun))
                    if d < 2.2 and (x + y) % 2 == 0:
                        L.g[y][x] = "3"
        for a, b in [(hom, codo), (codo, mun)] + [(mun, d) for d in dedos]:   # los huesos
            n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
            for k in range(n + 1):
                L.px(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, "1")
        L.px(mun[0], mun[1] - 1, "3")            # el pulgar con su garra
        L.px(mun[0] + lado, mun[1] - 2, "1")
    # --- cuerpo, cabeza y orejas
    L.mat = "p"
    L.parte(lambda x, y: math.hypot((x - cx) / 3.8, (y - cy - 2) / 5.0) < 1)
    L.parte(lambda x, y: math.hypot((x - cx) / 3.4, (y - cy + 4.2) / 3.0) < 1
            or cap(x, y, (cx - 2.2, cy - 6), (cx - 3.4, cy - 10), 1.4, .5)
            or cap(x, y, (cx + 2.2, cy - 6), (cx + 3.4, cy - 10), 1.4, .5))
    for s_ in (-1, 1):                           # el interior de la oreja
        L.px(cx + s_ * 2.6 - (s_ < 0), cy - 7.5, "3")
    for k in range(4):                           # el pelo del pecho
        L.px(cx - 1 + (k % 2) * 2, cy + 1 + k, "3" if k % 2 else "2")
    ey = int(cy - 4.5)
    for ex in (int(cx - 2), int(cx + 1)):
        L.g[ey][ex] = "3" if not herido else "1"
        if herido:
            L.g[ey - 1][ex] = "1"
    L.g[int(cy - 3)][int(cx - 1)] = "1"          # el hocico
    L.g[int(cy - 3)][int(cx)] = "1"
    fy = int(cy - 2) + boca
    for ex in (int(cx - 1), int(cx)):            # colmillos
        L.g[fy][ex] = "3"
    if boca:
        L.g[fy - 1][int(cx - 1)] = "1"
        L.g[fy - 1][int(cx)] = "1"
    for lado in (-1, 1):                         # las patas con garras
        L.px(cx + lado * 1.5, cy + 6.5, "1")
        L.px(cx + lado * 2, cy + 7.5, "1")
    g, m = L.cuadro()
    if cabeza_abajo:
        g, m = g[::-1], m[::-1]
    return g, m


def anim_murcielago():
    an = {}
    an["CUELGA"] = [murcielago(alza=-.2, plegado=1.0, cabeza_abajo=True),
                    murcielago(alza=-.1, plegado=.95, cabeza_abajo=True)]
    an["SUELTA"] = [murcielago(alza=.2, plegado=.6, boca=1), murcielago(alza=.8, plegado=.2, boca=1)]
    an["VUELA"] = [murcielago(alza=math.cos(2 * math.pi * k / 8) * (1 if k < 4 else .85),
                              plegado=.25 * max(0, -math.cos(2 * math.pi * k / 8)))
                   for k in range(8)]
    an["PICA"] = [murcielago(alza=.9, plegado=.5, boca=1), murcielago(alza=.4, plegado=.85, boca=1),
                  murcielago(alza=.2, plegado=.95, boca=1)]
    an["HERIDO"] = [murcielago(alza=-.6, plegado=.3, herido=True, boca=1)]
    return an


# ================================================================ piraña
# Una sola paleta: si el vientre fuera otra, en las celdas de 8x8 mezcladas
# (al girar en el salto) casi nunca ganaría y no se vería rojo.
PAL_P = {"l": (OSC, 0x689, 0xD43),              # plata; el 3, el vientre rojo
         "w": (OSC, 0x48B, 0xCEF)}               # el chapoteo: agua
PW, PH = 24, 24


def espina(centro, theta, curva, n, l):
    """Columna de n vértebras centrada en centro; theta: hacia dónde mira la
    cabeza (grados, 0 = derecha); curva: cuánto se dobla cada vértebra."""
    pts = [(0.0, 0.0)]
    ang = 0.0
    for k in range(n - 1):
        ang += curva
        pts.append(pd(pts[-1], 180 + ang, l))
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    ct, st = math.cos(math.radians(theta)), math.sin(math.radians(theta))
    return [(centro[0] + (x - mx) * ct - (y - my) * st, centro[1] + (x - mx) * st + (y - my) * ct) for x, y in pts]


def cuerpo_espina(L, pts, radios, mat_lomo, mat_vientre, arriba=(0, -1), bandas=None):
    """Rellena el cuerpo a lo largo de la columna; el lado de arriba es lomo y el
    de abajo vientre (según el lado del eje en que caiga cada píxel)."""
    W, H = L.w, L.h
    mk = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            mejor = None
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                dx, dy = b[0] - a[0], b[1] - a[1]
                l2 = dx * dx + dy * dy or 1
                t = max(0, min(1, ((x + .5 - a[0]) * dx + (y + .5 - a[1]) * dy) / l2))
                qx, qy = a[0] + t * dx, a[1] + t * dy
                d = math.hypot(x + .5 - qx, y + .5 - qy)
                r = radios[i] + (radios[i + 1] - radios[i]) * t
                if d <= r and (mejor is None or d / r < mejor[0]):
                    lado = (x + .5 - qx) * (-dy) + (y + .5 - qy) * dx       # >0: a la izquierda del avance
                    mejor = (d / r, i + t, lado, d, r)
            if mejor:
                mk[y][x] = mejor
    for y in range(H):
        for x in range(W):
            if not mk[y][x]:
                continue
            f, s, lado, d, r = mk[y][x]
            fuera = lambda xx, yy: not (0 <= xx < W and 0 <= yy < H and mk[yy][xx])
            vientre = lado < -r * .15
            L.mat = mat_vientre if vientre else mat_lomo
            if fuera(x + 1, y) or fuera(x - 1, y) or fuera(x, y + 1) or fuera(x, y - 1):
                v = "1"
            elif not vientre and f > .55:
                v = "3" if (fuera(x, y - 2) or fuera(x - 1, y - 1)) else "2"
            else:
                v = "2"
            if bandas and bandas(s) and v == "2":
                v = "3"
            L.px(x, y, v)
    return mk


def piel(u, v, boca):
    """El dibujo de la piraña de perfil, en coordenadas de su columna: u desde
    el morro (0) hacia la cola, v hacia el vientre. Devuelve (material, tinta)
    o None."""
    if u < -0.6:
        return None
    if u <= 14:                                   # el cuerpo: alto y romo
        k = max(0.0, u) / 14
        h = 1.6 + 4.4 * math.sin(math.pi * min(1, (k + .1) / 1.0)) ** .7 * (1 - .75 * k)
        h = max(h, 1.3)
        if u < 1.2:
            h *= .55 + .45 * (u + .6) / 1.8
        if abs(v) <= h:
            if boca > 0 and u < 3.2 and abs(v - .6) < boca * (3.2 - u) * .55:
                return ("l", "1") if u > .9 else None    # la boca abierta, oscura por dentro
            mat = "v" if v > h * .2 and u > 1.0 else "l"
            return mat, "2"
        if 5.5 <= u <= 10.5 and -h - 2.6 * (1 - abs(u - 7.5) / 3) <= v < -h:
            return "l", "2"                       # aleta dorsal
        if 9 <= u <= 12 and h < v <= h + 1.8 * (1 - abs(u - 10.5) / 1.6):
            return "v", "2"                       # aleta anal
        return None
    if u <= 19.5:                                 # la cola horquillada
        w = (u - 14) * .95 + .8
        hueco = max(0, (u - 16.5)) * .9
        if hueco <= abs(v) <= w:
            return "l", "2"
    return None


def pirana(theta=0, curva=0.0, boca=0.0, herida=False, centro=(12, 12)):
    L = Lz(PW, PH)
    pts = espina(centro, theta, curva, 6, 2.8)   # pts[0] = el morro
    segs = list(zip(pts, pts[1:]))
    acum = [0.0]
    for a_, b_ in segs:
        acum.append(acum[-1] + math.hypot(b_[0] - a_[0], b_[1] - a_[1]))
    mk = [[None] * PW for _ in range(PH)]
    for y in range(PH):
        for x in range(PW):
            mejor = None
            for i, (a_, b_) in enumerate(segs):
                dx, dy = b_[0] - a_[0], b_[1] - a_[1]
                l = math.hypot(dx, dy) or 1
                t = ((x + .5 - a_[0]) * dx + (y + .5 - a_[1]) * dy) / (l * l)
                if i > 0:
                    t = max(0, t)
                if i < len(segs) - 1:
                    t = min(1, t)
                qx, qy = a_[0] + t * dx, a_[1] + t * dy
                d = math.hypot(x + .5 - qx, y + .5 - qy)
                if mejor is None or d < mejor[0]:
                    lado = ((x + .5 - qx) * (-dy) + (y + .5 - qy) * dx) / l
                    # v > 0 hacia el vientre: a la derecha de la marcha morro->cola... con la
                    # cabeza a la derecha, el vientre queda abajo
                    mejor = (d, acum[i] + t * l, -lado)
            d, u, v = mejor
            r = piel(u, v, boca)
            if r:
                mk[y][x] = (r, u, v)
    for y in range(PH):
        for x in range(PW):
            if not mk[y][x]:
                continue
            (mat, tinta), u, v = mk[y][x]
            fuera = lambda xx, yy: not (0 <= xx < PW and 0 <= yy < PH and mk[yy][xx])
            L.mat = "l"
            if tinta == "1" or fuera(x + 1, y) or fuera(x - 1, y) or fuera(x, y + 1) or fuera(x, y - 1):
                t = "1"
            elif mat == "v":
                t = "3"                           # el vientre rojo
            elif v < -2.0 and u < 13 and (int(u * 1.3) + int(v)) % 3 == 0:
                t = "1"                           # escamas: un punteado oscuro en el lomo
            else:
                t = "2"
            if 13.5 < u < 15 and t == "2":
                t = "1"                           # el arranque de la cola, en sombra
            L.px(x, y, t)
    # el ojo, los dientes y la agalla, en las coordenadas de la columna
    def en(u, v):
        best = None
        for y in range(PH):
            for x in range(PW):
                if mk[y][x]:
                    _, uu, vv = mk[y][x]
                    d = (uu - u) ** 2 + (vv - v) ** 2
                    if best is None or d < best[0]:
                        best = (d, x, y)
        return best[1], best[2]
    ex, ey = en(2.6, -1.8)
    L.mat = "l"
    L.px(ex, ey, "1" if not herida else "3")
    L.px(ex - 1, ey, "1")
    for u in (4.6, 5.0):                          # la agalla
        gx, gy = en(u, .5)
        L.px(gx, gy, "1")
    for u in (.8, 1.8, 2.8):                      # los dientes de abajo
        tx, ty = en(u, .4 + boca * 1.6)
        L.mat = "l"
        L.px(tx, ty, "2")                         # dientes: plata sobre la boca oscura
    if boca > .4:
        for u in (1.0, 2.2):
            tx, ty = en(u, .4 - boca * 1.2)
            L.px(tx, ty, "2")
    return L.cuadro()


def chapoteo(k):
    L = Lz(PW, 8)
    L.mat = "w"
    for j, (x0, vx, vy) in enumerate(((10, -1.6, -2.4), (13, 1.5, -2.6), (8, -2.4, -1.4), (15, 2.4, -1.2), (12, 0, -3))):
        t = k + 1
        x, y = x0 + vx * t, 7 + vy * t + .5 * t * t * .9
        L.px(x, y, "3" if j % 2 else "2")
        L.px(x, y + 1, "1")
    for x in range(6, 18):                       # la ola
        if (x + k) % 3 != 0:
            L.px(x, 7 - (k < 2), "3")
    return L.cuadro()


def anim_pirana():
    an = {}
    th = [-80, -62, -40, -14, 14, 40, 62, 80]
    cu = [8, 12, 10, 4, -4, -10, -12, -8]
    bo = [0, .3, .9, 1, .6, 0, 0, 0]
    an["SALTA"] = [pirana(t, c, b) for t, c, b in zip(th, cu, bo)]
    an["HERIDA"] = [pirana(10, -14, .5, herida=True)]
    an["CHAPOTEO"] = [chapoteo(k) for k in range(3)]
    return an


# ================================================================ culebra
PAL_C = {"c": (OSC, 0x362, 0xCC4),               # cuerpo verde con anillos amarillos; cabeza
         "k": (OSC, 0x362, 0xE43)}               # la lengua roja (si cae sola en su celda)
CW, CH = 48, 24


def culebra(angs, cabeza=(40.0, 14.0), boca=0.0, lengua=0, herida=False):
    """angs: ángulo de cada vértebra (grados), de la cabeza a la cola."""
    L = Lz(CW, CH)
    pts = [cabeza]
    for a in angs:
        pts.append(pd(pts[-1], a + 180, 2.6))
    radios = [2.0, 2.6, 2.3, 2.4, 2.6, 2.7, 2.7, 2.6, 2.5, 2.4, 2.2, 2.0, 1.7, 1.4, 1.1, .8, .5][:len(pts)]
    cuerpo_espina(L, pts, radios, "c", "c", bandas=lambda s: s > 1.6 and int(s * 2.2) % 3 == 0)
    # la cabeza: ancha y en punta de lanza, verde arriba y labio amarillo
    a0 = math.degrees(math.atan2(pts[0][1] - pts[1][1], pts[0][0] - pts[1][0]))
    ca, sa = math.cos(math.radians(a0)), math.sin(math.radians(a0))
    hd = pd(pts[0], a0, 1.6)

    def loc(x, y):                                # coordenadas de la cabeza: u delante, v abajo
        dx, dy = x - hd[0], y - hd[1]
        return dx * ca + dy * sa, -dx * sa + dy * ca

    def forma(x, y):
        u, v = loc(x, y)
        if u < -3.5 or u > 4.6:
            return False
        ancho = 3.0 * (1 - max(0, u) / 5.2) ** .6 if u > 0 else 3.0 - (u + 3.5) * .1 * 0 - max(0, -u - 2.5) * .6
        if boca > 0 and u > -.5 and abs(v - .3) < boca * (u + .5) * .75:
            return False
        return abs(v) <= ancho
    L.mat = "c"
    mk = L.parte(forma, "2", luz=False)
    for y in range(CH):
        for x in range(CW):
            if mk[y][x] and L.g[y][x] == "2":
                u, v = loc(x + .5, y + .5)
                if v > .9 and u > -2.5:
                    L.g[y][x] = "3"               # el labio y la garganta, amarillos
                elif v < -1.2 and u < 1.5:
                    L.g[y][x] = "1" if (int(u * 2) % 3 == 0) else "2"     # escamas de la cabeza
    o = (hd[0] + .6 * ca + 1.2 * sa, hd[1] + .6 * sa - 1.2 * ca)
    L.px(o[0], o[1], "1")                         # el ojo: negro con su anillo
    L.px(o[0] + ca, o[1] + sa, "3" if not herida else "1")
    if boca > 0:
        for s_ in (-1, 1):                        # colmillos
            q = pd(hd, a0 + s_ * 20 * (1 + boca), 3.2)
            L.px(q[0], q[1], "3")
    if lengua and boca <= .3:
        base = pd(hd, a0, 4.6)
        L.mat = "k"
        for k in range(lengua + 1):
            L.px(*pd(base, a0, k), "3")
        for s_ in (-1, 1):
            L.px(*pd(pd(base, a0, lengua + 1), a0 + s_ * 45, 1), "3")
    return L.cuadro()


def onda(fase, n=16, amp=26.0, lon=6.0, base=0.0):
    return [base + amp * math.sin(2 * math.pi * (k / lon) - fase) * min(1, (k + 2) / 4) for k in range(n)]


def anim_culebra():
    an = {}
    an["NADA"] = [culebra(onda(2 * math.pi * k / 6), lengua=(k % 3 == 0) * 2) for k in range(6)]
    # se alza en S (la cabeza mira a Yara), echa el cuello atrás y lanza la cabeza
    s1 = [0, -30, -75, -105, -100, -60, -10, 15, 10, 0, -5, 0, 5, 0, 0, 0]
    s2 = [10, -40, -95, -125, -115, -65, -15, 15, 10, 0, -5, 0, 5, 0, 0, 0]
    golpe = [5, 0, -5, -15, -30, -40, -25, 0, 15, 10, 0, -5, 0, 0, 0, 0]
    an["ATACA"] = [
        culebra([a * .5 for a in s1], cabeza=(36, 11), lengua=2),
        culebra(s2, cabeza=(33, 5)),
        culebra(golpe, cabeza=(45, 10), boca=1),
        culebra([a * .5 for a in golpe], cabeza=(42, 12), boca=.4),
    ]
    an["HERIDA"] = [culebra(onda(1.0, amp=50), cabeza=(38, 13), boca=.6, herida=True)]
    return an


# ================================================================ salida
def exporta(carpeta, nombre, an, pals, pesos=None, gifs=()):
    filas = []
    for k, fr in an.items():
        filas += tira(fr, pals, pesos)
    w = max(len(r) for r in filas)
    filas = [r + [gfx.rgb(FONDO)] * (w - len(r)) for r in filas]
    gfx.png(os.path.join(carpeta, nombre + "_hoja.png"), filas, 5)
    for k, ms in gifs:
        fr = an[k]
        animar.gif(os.path.join(carpeta, "%s_%s.gif" % (nombre, k.lower())),
                   [animar.escala(a_rgb(f, pals, pesos), 7) for f in fr], ms)
    todos = [f for v in an.values() for f in v]
    print("%s: %d cuadros, %d patrones" % (nombre, len(todos), patrones(todos)))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    m = anim_murcielago()
    exporta(carpeta, "murcielago", m, PAL_M, {"p": 1.5}, (("VUELA", 70),))
    animar.gif(os.path.join(carpeta, "murcielago_ataque.gif"),
               [animar.escala(a_rgb(f, PAL_M, {"p": 1.5}), 7) for f in
                m["CUELGA"] * 2 + m["SUELTA"] + m["VUELA"] * 2 + m["PICA"] + [m["PICA"][2]] * 2 + m["VUELA"]], 90)
    p = anim_pirana()
    exporta(carpeta, "pirana", p, PAL_P, None, (("SALTA", 90), ("CHAPOTEO", 100)))
    c = anim_culebra()
    exporta(carpeta, "culebra", c, PAL_C, {"k": 4}, (("NADA", 110), ("ATACA", 140)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/bestias")
