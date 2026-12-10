"""Enemigos del mundo 2 por esqueleto (propuesta, 2026-12-06). No se usa en el build.

Uso: python tools/enemigos2.py carpeta

Mismo método que los del mundo 1 (tools/piernas.py, perro.py, soldado.py): cada
cuerpo es un esqueleto de huesos (cápsulas) con cinemática directa; las poses
clave se interpolan para tener todos los cuadros que haga falta, y el pie más
bajo toca siempre el suelo (el bote del cuerpo sale solo). Contorno oscuro,
luz en el borde de arriba y una sola paleta por enemigo (3 colores; el
guardián, como el Cazador, una por franja de 8 filas).

  Guardián de piedra  24x32  biped: piernas con el ciclo de marcha de Yara
                             (pesado), brazos de dos huesos, escudo y lanza
  Murciélago          24x16  alas de brazo, antebrazo y tres dedos con
                             membrana; ciclo de aleteo con retraso en la punta
  Piraña              16x16  columna de 6 vértebras con curvatura: el cuerpo
                             gira solo a lo largo del arco del salto
  Culebra de agua     24x16  cadena de 12 segmentos con onda viajera

Escribe, por enemigo, una hoja (cada animación en fila) y un GIF por animación;
cuenta los patrones de 8x8 distintos (cada uno gasta un patrón de sprite).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import piernas as P  # noqa: E402  (el ciclo de marcha de Yara)

FONDO = 0xBCC                                   # fondo claro en las vistas: se ve el contorno oscuro


# --- Lienzo y huesos -----------------------------------------------------------
class Lienzo:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [["."] * w for _ in range(h)]

    def px(self, x, y, ch):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = ch

    def cap(self, a, b, ra, rb, tinta):
        """Cápsula entre a y b (radios ra, rb). tinta: carácter o f(d, t, r)."""
        x0 = int(min(a[0], b[0]) - max(ra, rb) - 1)
        x1 = int(max(a[0], b[0]) + max(ra, rb) + 2)
        y0 = int(min(a[1], b[1]) - max(ra, rb) - 1)
        y1 = int(max(a[1], b[1]) + max(ra, rb) + 2)
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                d, t, lado = P.dist_seg(x + .5, y + .5, a, b)
                r = ra + (rb - ra) * t
                if d <= r:
                    self.g[y][x] = tinta(d, t, r, lado) if callable(tinta) else tinta

    def linea(self, a, b, ch):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1) * 2)
        for k in range(n + 1):
            self.px(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, ch)

    def poli(self, pts, ch):
        n = len(pts)
        for y in range(self.h):
            for x in range(self.w):
                dentro = False
                j = n - 1
                for i in range(n):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    if (yi > y + .5) != (yj > y + .5) and x + .5 < (xj - xi) * (y + .5 - yi) / (yj - yi) + xi:
                        dentro = not dentro
                    j = i
                if dentro:
                    self.g[y][x] = ch

    def elipse(self, c, rx, ry, ch):
        for y in range(self.h):
            for x in range(self.w):
                if ((x + .5 - c[0]) / rx) ** 2 + ((y + .5 - c[1]) / ry) ** 2 <= 1:
                    self.g[y][x] = ch


def punto(o, ang, l):
    """Punto a distancia l de o; ang en grados desde la vertical hacia abajo,
    + = hacia delante (derecha), como los ángulos de piernas.py."""
    a = math.radians(ang)
    return (o[0] + l * math.sin(a), o[1] + l * math.cos(a))


def acaba(g, fila_luz=0, luz=True):
    """Contorno oscuro y luz en el borde de arriba, sobre los píxeles 2."""
    h, w = len(g), len(g[0])
    base = [r[:] for r in g]

    def v(y, x):
        return base[y][x] if 0 <= y < h and 0 <= x < w else "."
    for y in range(h):
        for x in range(w):
            if base[y][x] in "23" and any(v(y + dy, x + dx) == "." for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[y][x] = "1"
    out = [r[:] for r in g]
    if luz:
        for y in range(max(1, fila_luz), h):
            for x in range(w):
                if out[y][x] == "2" and out[y - 1][x] in "1.":
                    g[y][x] = "3"
    return g


def sobre_suelo(g, fila):
    """Baja o sube el dibujo hasta que su punto más bajo caiga en 'fila'."""
    h, w = len(g), len(g[0])
    baja = max((y for y in range(h) for x in range(w) if g[y][x] != "."), default=h - 1)
    d = fila - baja
    if d > 0:
        g = [["."] * w for _ in range(d)] + g[:h - d]
    elif d < 0:
        g = g[-d:] + [["."] * w for _ in range(-d)]
    return g


def lerp(a, b, t):
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


def mezcla(p0, p1, t):
    """Interpola dos poses (diccionarios de números y tuplas)."""
    t = t * t * (3 - 2 * t)                     # suave en los extremos
    return {k: lerp(p0[k], p1[k], t) if isinstance(p0[k], (int, float, tuple, list)) and not isinstance(p0[k], bool)
            else p0[k] for k in p0}


# --- GUARDIÁN DE PIEDRA ---------------------------------------------------------
# Franjas de 8 filas: la cabeza lleva el verde jade (ojos y punta de la lanza)
PAL_GUARDIA = [(0x023, 0x357, 0x7F9)] + [(0x023, 0x468, 0x9CE)] * 3
GW, GH = 24, 32
PELVIS = (9.0, 19.0)


def pose_g(**k):
    p = dict(lean=3.0, cab=0.0, ojos=1, cadera=(0.0, 0.0, 0.0), lejos=(0.0, 0.0, 0.0),
             brazo_c=(15.0, 30.0), brazo_l=(-12.0, 20.0), lanza=18.0, escudo=0.0, polvo=0)
    p.update(k)
    return p


HH = GH + 12                                   # lienzo alto: se dibuja entero y luego se apoya en el suelo
C0 = [None]                                     # recorte mínimo del ciclo (bote de 2 alturas)


def guardian_raw(p):
    """Los píxeles sin recortar (para medir hasta dónde llegan los pies)."""
    return guardian_frame(p, c0=-999, devuelve_raw=True)


def guardian_frame(p, c0=None, devuelve_raw=False):
    L = Lienzo(GW, HH)
    pelv = PELVIS
    rl = math.radians(p["lean"])
    hombro = (pelv[0] + 8.0 * math.sin(rl), pelv[1] - 8.0 * math.cos(rl))
    cuello = (hombro[0] + 1.2 * math.sin(math.radians(p["lean"] + p["cab"])), hombro[1] - 1.4)
    cabeza = (cuello[0] + 1.0 * math.sin(math.radians(p["lean"] + p["cab"])), cuello[1] - 3.4)

    def pierna(angs, x_cad, tinta):
        m, r, pi = angs
        cad = (pelv[0] + x_cad, pelv[1] + 1.0)
        rod = punto(cad, m, 7.0)
        tob = punto(rod, m - r, 6.6)
        L.cap(cad, rod, 2.9, 2.3, tinta)                                    # muslo
        L.cap(rod, tob, 2.3, 1.8, tinta)                                    # espinilla
        L.cap((tob[0] - .6, tob[1] + .3), (tob[0] + 3.4, tob[1] + .3), 1.5, 1.3, "1")      # pie
        return rod
    # --- lejos: pierna oscura, brazo de atrás y la lanza
    pierna(p["lejos"], -.8, "1")
    cod_l = punto((hombro[0] - 1.4, hombro[1] + 1), p["brazo_l"][0], 5.0)
    hl = punto(cod_l, p["brazo_l"][1], 4.6)
    ang_l = math.radians(p["lanza"])
    cola = (hl[0] - 12 * math.sin(ang_l), hl[1] + 12 * math.cos(ang_l))
    punta = (hl[0] + 11 * math.sin(ang_l), hl[1] - 11 * math.cos(ang_l))
    L.cap((hombro[0] - 1.4, hombro[1] + 1), cod_l, 1.9, 1.6, "1")
    L.cap(cod_l, hl, 1.6, 1.4, "1")
    L.linea(cola, punta, "2")                                               # el asta, en tono medio
    L.linea((cola[0] + .8, cola[1]), (punta[0] + .8, punta[1]), "1")
    rod_c = pierna(p["cadera"], .8, "2")
    # --- cuerpo: faldón, torso ancho, hombreras, cuello y yelmo
    L.cap((pelv[0], pelv[1] + 4.0), (pelv[0], pelv[1] + 1.0), 4.6, 4.0, "2")
    L.cap(pelv, hombro, 3.9, 5.0, "2")
    for dx in (-4.2, 4.2):
        L.cap((hombro[0] + dx, hombro[1] + 0.4), (hombro[0] + dx * .9, hombro[1] + 1.2), 2.5, 2.2, "2")
    L.cap(cuello, (cuello[0], cuello[1] + 1.2), 1.9, 1.9, "2")
    L.cap((cabeza[0] - 0.4, cabeza[1] + 0.6), (cabeza[0] + 0.4, cabeza[1] - 0.4), 3.4, 3.3, "2")     # yelmo
    L.cap((cabeza[0] - 2, cabeza[1] - 3.4), (cabeza[0] - 5.4, cabeza[1] - 1.6), 1.1, 0.7, "2")        # cimera de piedra
    L.cap((cabeza[0] - 2, cabeza[1] - 3.4), (cabeza[0] + .6, cabeza[1] - 4.3), 1.0, 1.0, "2")
    # --- brazo cercano
    cod = punto((hombro[0] + 2.2, hombro[1] + 1), p["brazo_c"][0], 5.0)
    mano = punto(cod, p["brazo_c"][1], 4.6)
    L.cap((hombro[0] + 2.2, hombro[1] + 1), cod, 2.0, 1.7, "2")
    L.cap(cod, mano, 1.7, 1.5, "2")
    g = L.g
    baja = max(y for y in range(HH) for x in range(GW) if g[y][x] != ".")
    if devuelve_raw:
        return g
    nat = baja - (GH - 1)
    c = nat if c0 is None else max(c0, min(c0 + 1, nat))     # el pie más bajo toca el suelo (o 1 px por encima)
    g = [r[:] for r in g[c:c + GH]]
    # --- contorno y luz arriba y a la izquierda (sólo bajo la cabeza: allí la paleta es otra)
    acaba(g, fila_luz=9)
    h, w = len(g), len(g[0])
    base = [r[:] for r in g]
    for y in range(9, h):
        for x in range(1, w):
            if base[y][x] == "2" and base[y][x - 1] in "1.":
                g[y][x] = "3"
    S = lambda x, y: (int(round(x)), int(round(y - c)))          # del lienzo alto al cuadro

    def pon(x, y, ch, solo=".23"):
        if 0 <= x < w and 0 <= y < h and g[y][x] != "." or ch in "13" and 0 <= x < w and 0 <= y < h and solo == "*":
            g[y][x] = ch
    cx, cy = S(*cabeza)
    for x in range(cx - 1, cx + 4):                                   # visera
        if 0 <= cy < h and g[cy][x] != ".":
            g[cy][x] = "1"
    if 0 <= cy - 1 < h:
        for x in range(cx - 1, cx + 3):                               # ceja de piedra
            if g[cy - 1][x] in "23":
                g[cy - 1][x] = "2"
    if p["ojos"]:
        for x in (cx + 1, cx + 3):
            if g[cy][x] != ".":
                g[cy][x] = "3"
    hx, hy = S(*hombro)
    for k in range(3):                                                # juntas del peto
        yy = hy + 3 + k * 3
        for x in range(hx - 2, hx + 3):
            if 0 <= yy < h and g[yy][x] in "23":
                g[yy][x] = "1"
    for k in range(4):                                                # pliegues del faldón
        px_, py_ = S(pelv[0] - 3.2 + k * 2.2, pelv[1] + 3.0)
        for yy in range(py_, py_ + 3):
            if 0 <= yy < h and 0 <= px_ < w and g[yy][px_] in "23":
                g[yy][px_] = "1"
    rx, ry = S(*rod_c)                                                # rodillera
    if 0 <= ry < h and 0 <= rx + 1 < w and g[ry][rx + 1] in "2":
        g[ry][rx + 1] = "3"
    # --- punta de lanza de jade
    px, py = S(*punta)
    for k in range(3):
        for ex in (0, 1):
            ix, iy = int(round(px - k * math.sin(ang_l) + ex)), int(round(py + k * math.cos(ang_l)))
            if 0 <= ix < w and 0 <= iy < h:
                g[iy][ix] = "3"
    # --- escudo redondo: borde oscuro, cara, luz arriba a la izquierda, umbo y cruz
    sx, sy = S(mano[0] + 2.0 + p["escudo"], mano[1] - 1.5)
    for y in range(h):
        for x in range(w):
            d = ((x + .5 - sx) / 4.0) ** 2 + ((y + .5 - sy) / 7.0) ** 2
            if d <= 1:
                g[y][x] = "1" if d > .66 else ("3" if (x - sx) * .8 + (y - sy) * .5 < -1.6 else "2")
    for dx_, dy_ in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)):
        ix, iy = sx - 1 + dx_ + 1, sy - 1 + dy_ + 1
        if 0 <= ix < w and 0 <= iy < h:
            g[iy][ix] = "3"
    for dy_ in range(-4, 5):                                          # cruz del escudo
        if 0 <= sy + dy_ < h and 0 <= sx < w and g[sy + dy_][sx] == "2":
            g[sy + dy_][sx] = "1"
    if p["polvo"]:                                                    # grano que cae del cuerpo al despertar
        rnd = random.Random(p["polvo"])
        for _ in range(p["polvo"] + 3):
            x, y = int(cabeza[0]) - 5 + rnd.randrange(11), 8 + rnd.randrange(16)
            if 0 <= x < w and 0 <= y < h and g[y][x] == ".":
                g[y][x] = "2"
    return ["".join(f) for f in g]


# Marcha: el ciclo de Yara (piernas.angulos) con menos vuelo (es de piedra)
def pose_marcha(p):
    m1, r1, pi1 = P.angulos("caminar", p)
    m2, r2, pi2 = P.angulos("caminar", (p + .5) % 1)
    sw = round(math.sin(2 * math.pi * p) * 1.2) / 1.2         # el braceo, en tres posiciones
    return pose_g(lean=3, cab=0.0, cadera=(m1 * .9, r1 * .8 + 3, 0), lejos=(m2 * .9, r2 * .8 + 3, 0),
                  brazo_c=(24 - 8 * sw, 52 - 6 * sw), brazo_l=(-10 + 6 * sw, 24), lanza=20 + 3 * sw)


KEYS_G = {
    "dormido": pose_g(lean=14, cab=34, ojos=0, brazo_c=(5, 70), brazo_l=(5, 60), lanza=0,
                      cadera=(6, 8, 0), lejos=(2, 8, 0), escudo=-3),
    "alza": pose_g(lean=8, cab=14, ojos=1, brazo_c=(10, 50), brazo_l=(0, 45), lanza=6,
                   cadera=(8, 10, 0), lejos=(0, 8, 0), escudo=-2),
    "guardia": pose_g(lean=3, cab=0, brazo_c=(24, 52), brazo_l=(-10, 24), lanza=20,
                      cadera=(8, 8, 0), lejos=(-8, 8, 0)),
    "arma": pose_g(lean=3, cab=0, brazo_c=(30, 62), brazo_l=(-48, 40), lanza=38,
                   cadera=(-8, 12, 0), lejos=(20, 10, 0)),
    "estocada": pose_g(lean=3, cab=0, brazo_c=(40, 70), brazo_l=(60, 40), lanza=84,
                       cadera=(34, 26, 0), lejos=(-26, 6, 10)),
    "herido": pose_g(lean=-9, cab=-16, ojos=1, brazo_c=(-4, 20), brazo_l=(-26, 12), lanza=-4,
                     cadera=(-10, 22, 0), lejos=(16, 12, 0), escudo=-1),
    "bloquea": pose_g(lean=3, cab=0, brazo_c=(44, 100), brazo_l=(-10, 24), lanza=22,
                      cadera=(10, 12, 0), lejos=(-8, 8, 0), escudo=1.5),
}


def secuencia(claves, n):
    """n cuadros entre claves consecutivas: lista de poses."""
    out = []
    for a, b in zip(claves, claves[1:]):
        for k in range(n):
            out.append(mezcla(KEYS_G[a], KEYS_G[b], k / n))
    return out


def calcula_c0():
    """Recorte común: el cuerpo sólo sube y baja 1 px a lo largo del ciclo."""
    poses = [pose_marcha(k / 6) for k in range(6)] + [KEYS_G[k] for k in ("guardia", "arma", "estocada", "bloquea")]
    mins = []
    for p in poses:
        g = guardian_raw(p)
        mins.append(max(y for y in range(HH) for x in range(GW) if g[y][x] != ".") - (GH - 1))
    return min(mins)


def anim_guardian():
    an = {}
    C0[0] = calcula_c0()
    an["DORMIDO"] = [guardian_frame(KEYS_G["dormido"], C0[0])]
    desp = []
    for k, t in enumerate((0.3, .6, .85, 1.0)):
        p = mezcla(KEYS_G["dormido"], KEYS_G["alza"], t) if t < 1 else mezcla(KEYS_G["alza"], KEYS_G["guardia"], .6)
        p["ojos"] = 1 if k >= 1 else 0
        p["polvo"] = 3 + k if k in (0, 1, 2) else 0
        desp.append(guardian_frame(p, C0[0]))
    an["DESPIERTA"] = desp
    an["ANDA"] = [guardian_frame(pose_marcha(k / 6), C0[0]) for k in range(6)]
    seq = [mezcla(KEYS_G["guardia"], KEYS_G["arma"], .6), KEYS_G["arma"],
           mezcla(KEYS_G["arma"], KEYS_G["estocada"], .6), KEYS_G["estocada"]]
    an["GOLPEA"] = [guardian_frame(p, C0[0]) for p in seq]
    an["BLOQUEA"] = [guardian_frame(KEYS_G["bloquea"], C0[0])]
    an["HERIDO"] = [guardian_frame(KEYS_G["herido"], C0[0])]
    an["ROMPE"] = rompe(guardian_frame(KEYS_G["herido"], C0[0]))
    return an


def rompe(base):
    """Se agrieta y cae a pedazos: cabeza, torso, piernas, escudo y lanza."""
    g = [list(f) for f in base]
    trozos = {"cabeza": [], "torso": [], "piernas": [], "escudo": [], "lanza": []}
    for y in range(GH):
        for x in range(GW):
            if g[y][x] == ".":
                continue
            k = ("lanza" if x <= 3 and y < 26 else "cabeza" if y < 9 else
                 "escudo" if x >= 12 and 8 <= y < 24 else "torso" if y < 20 else "piernas")
            trozos[k].append((x, y, g[y][x]))
    rnd = random.Random(4)
    cuadros = []
    desp = [dict(cabeza=(0, 0), torso=(0, 0), piernas=(0, 0), escudo=(0, 0), lanza=(0, 0), grietas=1),
            dict(cabeza=(-2, 3), torso=(0, 2), piernas=(0, 0), escudo=(2, 3), lanza=(-2, 1), grietas=3),
            dict(cabeza=(-4, 13), torso=(0, 7), piernas=(0, 3), escudo=(5, 12), lanza=(-6, 8), grietas=0),
            dict(cabeza=(-4, 15), torso=(0, 11), piernas=(0, 6), escudo=(5, 15), lanza=(-7, 12), grietas=0, ruina=1)]
    for d in desp:
        c = [["."] * GW for _ in range(GH)]
        for nombre, lista in trozos.items():
            dx, dy = d[nombre]
            for x, y, ch in lista:
                xx, yy = x + dx, y + dy
                if 0 <= xx < GW and 0 <= yy < GH:
                    c[yy][xx] = ch
        if d["grietas"]:                                    # grietas oscuras en el torso
            for k in range(3 + d["grietas"] * 2):
                x, y = 9 + (k * 2) % 6, 10 + k
                if c[y][x] != ".":
                    c[y][x] = "1"
        if d.get("ruina"):
            for x0, w_, h_ in ((2, 5, 3), (8, 6, 4), (15, 5, 3)):
                for y in range(GH - h_, GH):
                    for x in range(x0, x0 + w_):
                        c[y][x] = "1" if y == GH - 1 or x in (x0, x0 + w_ - 1) else ("3" if y == GH - h_ else "2")
        cuadros.append(["".join(f) for f in c])
    return cuadros



# --- MURCIÉLAGO (24x16): alas de brazo, antebrazo y tres dedos con membrana --------
PAL_MURCI = (0x102, 0x536, 0xBA9)          # oscuro, violeta, ojos claros
MW, MH = 24, 16


def pose_m(**k):
    p = dict(ala=20.0, ala2=10.0, dedos=(-38.0, -8.0, 22.0), dy=0.0, patas=0, ojos=1, simetria=1.0, abierta=1.0)
    p.update(k)
    return p


def murcielago_frame(p, flip=False):
    L = Lienzo(MW, MH)
    cy = 7.5 + p["dy"]
    for lado in (-1, 1):
        a1 = p["ala"] if lado == 1 else p["ala"] * p["simetria"]
        hom = (12 + lado * 2.0, cy - 1.0)
        # ángulos desde la horizontal hacia fuera (+ arriba), dedos relativos al antebrazo
        def dir_(ang, l, o):
            r = math.radians(ang)
            return (o[0] + lado * l * math.cos(r), o[1] - l * math.sin(r))
        cod = dir_(a1, 4.2, hom)
        mun = dir_(p["ala2"] + a1 * .45, 5.2, cod)
        tips = [dir_(p["ala2"] + a1 * .45 + d, l * p["abierta"], mun) for d, l in zip(p["dedos"], (5.6, 6.6, 5.6))]
        base_ = (12 + lado * 1.4, cy + 3.5)
        pts = [hom, cod, mun, tips[2]]
        for i in (2, 1):                                     # festón entre dedos: el borde se mete
            a, b = tips[i], tips[i - 1]
            pts.append(((a[0] + b[0]) / 2 - lado * 0.9, (a[1] + b[1]) / 2 - 1.0))
            pts.append(b)
        pts += [((tips[0][0] + base_[0]) / 2 - lado * 0.6, (tips[0][1] + base_[1]) / 2 - 0.6), base_]
        L.poli(pts, "2")
        # huesos oscuros: antebrazo y dedos
        L.linea(hom, cod, "1")
        L.linea(cod, mun, "1")
        for t in tips:
            L.linea(mun, t, "1")
    # cuerpo, cabeza y orejas
    L.cap((12, cy + 2.5), (12, cy - 0.5), 2.2, 2.4, "2")
    L.cap((12, cy - 1.2), (12, cy - 2.8), 2.1, 2.1, "2")
    for lado in (-1, 1):
        L.poli([(12 + lado * 1.0, cy - 4.0), (12 + lado * 2.8, cy - 6.6), (12 + lado * 3.0, cy - 3.6)], "2")
    acaba(L.g, luz=False)
    g = L.g
    if p["ojos"]:
        for x in (11, 13):
            if g[int(cy - 2)][x] != ".":
                g[int(cy - 2)][x] = "3"
    for x in (11, 12, 13):                                   # hocico
        yy = int(cy - 0.5)
        if g[yy][x] != ".":
            g[yy][x] = "1" if x == 12 else g[yy][x]
    if p["patas"]:                                           # garras de la picada
        for x in (10, 14):
            for dy_ in range(p["patas"]):
                yy = int(cy + 3.8) + dy_
                if 0 <= yy < MH:
                    g[yy][x] = "1"
                    if dy_ == p["patas"] - 1:
                        g[yy][x + (1 if x == 10 else -1)] = "1"
    return ["".join(f) for f in g]


def anim_murcielago():
    an = {}
    vuelo = []
    for k in range(6):                                       # aleteo con la punta retrasada
        t = k / 6
        ang = 8 + 52 * math.sin(2 * math.pi * t)
        vuelo.append(murcielago_frame(pose_m(ala=ang, ala2=14 - 26 * math.sin(2 * math.pi * (t - .12)),
                                             dedos=(-34, -6, 24), dy=-1.4 * math.sin(2 * math.pi * t))))
    an["VUELA"] = vuelo
    an["PICA"] = [murcielago_frame(pose_m(ala=-18, ala2=-30, dedos=(-14, -4, 8), abierta=.8, dy=-1, patas=2)),
                  murcielago_frame(pose_m(ala=-46, ala2=-52, dedos=(-10, -3, 5), abierta=.7, dy=0, patas=4))]
    an["HERIDO"] = [murcielago_frame(pose_m(ala=-35, ala2=20, dedos=(-20, 0, 30), simetria=.3, dy=1, ojos=0))]
    return an


# --- PIRAÑA (16x16): columna de 6 vértebras con curvatura -----------------------
PAL_PIRANA = (0x012, 0x2A8, 0xDEE)          # oscuro, verde, vientre plateado
RADIOS_P = (1.3, 2.6, 3.0, 2.4, 1.5, 0.8)


def pirana_frame(theta, curva, boca=0.0, splash=0, invertida=False, centro=(8.0, 8.0), ojos=1):
    L = Lienzo(16, 16)
    th = [theta - curva * i for i in range(6)]
    pts = [centro]
    for i in range(5):
        a = math.radians(th[i])
        pts.append((pts[-1][0] - 2.0 * math.cos(a), pts[-1][1] + 2.0 * math.sin(a)))
    cx = sum(p[0] for p in pts) / 6
    cy = sum(p[1] for p in pts) / 6
    pts = [(x - cx + 8, y - cy + 8) for x, y in pts]          # el pez, en el centro del cuadro
    hdir = lambda i: (math.cos(math.radians(th[min(i, 4)])), -math.sin(math.radians(th[min(i, 4)])))

    def abajo(i):
        a = math.radians(th[min(i, 4)])
        v = (math.sin(a), math.cos(a))
        return (-v[0], -v[1]) if invertida else v
    # aletas (detrás del cuerpo)
    d1 = abajo(2)
    arriba = (-d1[0], -d1[1])
    L.poli([(pts[1][0] + arriba[0] * 2.4, pts[1][1] + arriba[1] * 2.4),
            (pts[3][0] + arriba[0] * 1.6, pts[3][1] + arriba[1] * 1.6),
            (pts[2][0] + arriba[0] * 5.6 - hdir(2)[0] * 1.6, pts[2][1] + arriba[1] * 5.6 - hdir(2)[1] * 1.6)], "2")
    h5 = hdir(4)
    cola = pts[5]
    n5 = abajo(5)
    L.poli([(cola[0] + h5[0] * 0.5, cola[1] + h5[1] * 0.5),
            (cola[0] - h5[0] * 3.6 + n5[0] * 3.2, cola[1] - h5[1] * 3.6 + n5[1] * 3.2),
            (cola[0] - h5[0] * 2.4, cola[1] - h5[1] * 2.4),
            (cola[0] - h5[0] * 3.6 - n5[0] * 3.2, cola[1] - h5[1] * 3.6 - n5[1] * 3.2)], "2")
    for i in range(5):                                       # el cuerpo
        L.cap(pts[i], pts[i + 1], RADIOS_P[i], RADIOS_P[i + 1], "2")
    if boca > 0:                                             # boca abierta: cuña oscura y mandíbula
        h0 = hdir(0)
        d0 = abajo(0)
        tip = (pts[0][0] + h0[0] * 1.2, pts[0][1] + h0[1] * 1.2)
        esq = (pts[1][0] + h0[0] * 0.2, pts[1][1] + h0[1] * 0.2)
        inf = (tip[0] + d0[0] * (3.4 * boca) - h0[0] * 0.8, tip[1] + d0[1] * (3.4 * boca) - h0[1] * 0.8)
        L.poli([esq, (tip[0] - d0[0] * 0.2, tip[1] - d0[1] * 0.2), inf], "1")
        L.cap(esq, inf, 1.0, 0.8, "2")
    acaba(L.g, luz=False)
    g = L.g
    # vientre plateado y ojo
    base = [r[:] for r in g]
    for y in range(16):
        for x in range(16):
            if base[y][x] != "2":
                continue
            m, dmin = None, 9
            for i in range(5):
                d, t, _ = P.dist_seg(x + .5, y + .5, pts[i], pts[i + 1])
                if d < dmin:
                    dmin, m = d, (i, t)
            i, t = m
            n = abajo(i)
            q = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
            lado = (x + .5 - q[0]) * n[0] + (y + .5 - q[1]) * n[1]
            r = RADIOS_P[i] + (RADIOS_P[i + 1] - RADIOS_P[i]) * t
            if lado > 0.25 * r and i < 4:
                g[y][x] = "3"
    ex, ey = pts[1][0] + hdir(1)[0] * 0.9 + (-abajo(1)[0]) * 1.0, pts[1][1] + hdir(1)[1] * 0.9 + (-abajo(1)[1]) * 1.0
    if ojos:
        L.px(ex, ey, "3")
        L.px(ex - hdir(1)[0] * 0.8, ey - hdir(1)[1] * 0.8, "1")
    else:                                                     # aturdida: ojo en cruz
        L.px(ex, ey, "1")
    if boca > 0:                                              # dientes
        h0 = hdir(0)
        L.px(pts[0][0] + h0[0] * 1.2, pts[0][1] + h0[1] * 1.2 + (0.8 if not invertida else -0.8), "3")
    for k in range(splash):                                   # salpicaduras
        L.px(2 + k * 3 + (k % 2), 14 - (k % 2), "3")
        L.px(3 + k * 3, 12 + (k % 2), "3")
    return ["".join(f) for f in g]


def anim_pirana():
    an = {}
    an["SALTA"] = [pirana_frame(80, -.14, splash=3),
                   pirana_frame(55, -.08),
                   pirana_frame(18, .06, boca=.8),
                   pirana_frame(-18, .12, boca=1.0),
                   pirana_frame(-55, .08),
                   pirana_frame(-82, -.1, splash=3)]
    an["HERIDA"] = [pirana_frame(8, .02, boca=.6, invertida=True, ojos=0)]
    return an


# --- CULEBRA DE AGUA (24x16): cadena de 12 segmentos con onda viajera --------------
PAL_CULEBRA = (0x031, 0x2A5, 0xEC4)        # oscuro, verde, franjas amarillas
RADIOS_C = (2.6, 1.9, 2.2, 2.5, 2.6, 2.6, 2.4, 2.2, 1.9, 1.5, 1.1, 0.7)


def culebra_frame(thetas, cabeza=(20.5, 8.0), boca=0.0, lengua=0, invertida=False):
    """thetas: ángulo (grados, + arriba) de cada segmento desde la cabeza."""
    L = Lienzo(24, 16)
    pts = [cabeza]
    for i in range(11):
        a = math.radians(thetas[i])
        pts.append((pts[-1][0] - 1.9 * math.cos(a), pts[-1][1] + 1.9 * math.sin(a)))
    for i in range(11):
        L.cap(pts[i], pts[i + 1], RADIOS_C[i], RADIOS_C[i + 1], "2")
    hx, hy = pts[0]
    a0 = math.radians(thetas[0])
    h = (math.cos(a0), -math.sin(a0))
    L.cap((hx + h[0] * 1.2, hy + h[1] * 1.2), (hx - h[0] * 1.0, hy - h[1] * 1.0), 1.5, 2.3, "2")     # cabeza en cuña
    if boca:
        L.poli([(hx + h[0] * 3.2, hy + h[1] * 3.2 - 0.8), (hx - h[0] * .5, hy - h[1] * .5 + .3),
                (hx + h[0] * 3.2 - h[1] * 2.6 * boca, hy + h[1] * 3.2 + h[0] * 2.6 * boca)], "1")
    acaba(L.g, luz=True)
    g = L.g
    base = [r[:] for r in g]
    for i in range(2, 10, 2):                                 # franjas cruzadas amarillas (1 px)
        for dy_ in range(-4, 5):
            x, y = int(round(pts[i][0])), int(round(pts[i][1] + dy_))
            if 0 <= x < 24 and 0 <= y < 16 and base[y][x] in "23":
                g[y][x] = "3"
    ex, ey = int(round(hx + h[0] * 0.6 - h[1] * 0.0)), int(round(hy - 0.9))
    if 0 <= ex < 24 and 0 <= ey < 16:
        g[ey][ex] = "3"
    if lengua:                                                # lengua bífida
        for k in range(lengua):
            x, y = int(round(hx + h[0] * (3 + k))), int(round(hy + h[1] * (3 + k)))
            if 0 <= x < 24 and 0 <= y < 16:
                g[y][x] = "3"
        if lengua > 1:
            x, y = int(round(hx + h[0] * (3 + lengua))), int(round(hy + h[1] * (3 + lengua)))
            for d in (-1, 1):
                if 0 <= x < 24 and 0 <= y + d < 16:
                    g[y + d][x] = "3"
    g = sobre_suelo(g, 15)
    return ["".join(f) for f in g]


def onda_c(fase, amp=40.0):
    return [amp * math.sin(0.85 * i - fase) * (0.45 + i / 18) for i in range(11)]


def anim_culebra():
    an = {}
    an["NADA"] = [culebra_frame([0] + onda_c(2 * math.pi * k / 4)[:10], lengua=(2 if k == 2 else 0)) for k in range(4)]
    an["ATACA"] = [culebra_frame([46, 30, 8, -22, -34, -12, 6, 0, 0, 0, 0], cabeza=(17.5, 4.5), boca=.6),
                   culebra_frame([78, 58, 30, -10, -40, -30, -4, 0, 0, 0, 0], cabeza=(14.5, 3.5), boca=.5),
                   culebra_frame([-8, -4, 4, 12, 14, 2, 0, 0, 0, 0, 0], cabeza=(22.0, 10.0), boca=1.0)]
    an["ENROSCA"] = [culebra_frame([30, 40, 52, 66, 80, 95, 110, 125, 140, 155, 170], cabeza=(16.0, 7.0))]
    an["HERIDA"] = [culebra_frame([10, -20, 24, -28, 22, -18, 12, -8, 4, 0, 0], cabeza=(20.5, 9.0), invertida=True)]
    return an


# --- Salida ------------------------------------------------------------------------
def color_celda(ch, pal):
    return gfx.rgb(pal[int(ch) - 1])


def a_rgb(fila_chars, pals):
    """pals: una paleta (3 colores) o una por franja de 8 filas."""
    out = []
    for y, f in enumerate(fila_chars):
        p = pals[min(y // 8, len(pals) - 1)] if isinstance(pals[0], tuple) else pals
        out.append([gfx.rgb(FONDO) if c == "." else gfx.rgb(p[int(c) - 1]) for c in f])
    return out


def patrones(frames):
    """Patrones de 8x8 distintos (cada uno gasta uno de los 256 de sprite)."""
    vistos = set()
    for f in frames:
        h, w = len(f), len(f[0])
        for ty in range(0, h, 8):
            for tx in range(0, w, 8):
                t = tuple(f[ty + r][tx:tx + 8] for r in range(8))
                if any(c != "." for fila in t for c in fila):
                    vistos.add(t)
    return len(vistos)


def tira(nombre, frames, pals, z=3, sep=4):
    """Una fila de cuadros ampliados, como las hojas de soldado_anda.png."""
    imgs = [a_rgb(f, pals) for f in frames]
    h, w = len(imgs[0]), len(imgs[0][0])
    fila = [[gfx.rgb(FONDO)] * ((w + sep) * len(imgs) + sep) for _ in range(h + 2 * sep)]
    for i, im in enumerate(imgs):
        for y in range(h):
            for x in range(w):
                fila[sep + y][sep + i * (w + sep) + x] = im[y][x]
    return fila


def apila(filas):
    W = max(len(f[0]) for f in filas)
    out = []
    for f in filas:
        for r in f:
            out.append(r + [gfx.rgb(FONDO)] * (W - len(r)))
    return out


def etiqueta_img(texto):
    img = [[gfx.rgb(FONDO)] * (8 * len(texto) + 8) for _ in range(12)]
    for k, ch in enumerate(texto):
        for r, f in enumerate(menu.letra(ch)):
            for x, c in enumerate(f):
                if c != ".":
                    img[2 + r][4 + k * 8 + x] = gfx.rgb(0xEDB)
    return img


def exporta(carpeta, nombre, anims, pals, z=3):
    filas = []
    todo = []
    for an, frames in anims.items():
        filas.append(etiqueta_img("%s %d" % (an, len(frames))))
        filas.append(tira(an, frames, pals))
        todo += frames
        gif = [animar.escala(a_rgb(f, pals), 6) for f in frames]
        if len(gif) > 1:
            animar.gif(os.path.join(carpeta, "%s_%s.gif" % (nombre, an.lower())), gif, 110)
    gfx.png(os.path.join(carpeta, "%s_hoja.png" % nombre), apila(filas), z)
    print("%s: %d cuadros, %d patrones de 8x8" % (nombre, len(todo), patrones(todo)))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    exporta(carpeta, "guardian", anim_guardian(), PAL_GUARDIA)
    exporta(carpeta, "murcielago", anim_murcielago(), PAL_MURCI)
    exporta(carpeta, "pirana", anim_pirana(), PAL_PIRANA)
    exporta(carpeta, "culebra", anim_culebra(), PAL_CULEBRA)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/enemigos")
