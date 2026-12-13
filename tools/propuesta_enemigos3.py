"""Propuesta: los enemigos nuevos del mundo 3 (Forjador, Escudero, Lancero y
Arquero de las murallas), 2026-12-13. No se usa en el build.

Uso: python tools/propuesta_enemigos3.py [carpeta]

Misma receta que la escolta del mundo 2 (tools/carcelero.py): piernas por
esqueleto con el ciclo de marcha de Yara, brazos por cinemática inversa,
cabeza de PERFIL pintada a mano (miran a la derecha) y las cuatro paletas de
la escolta (bronce, cuero, hierro, carmesí) con el oscuro común; cada celda de
8x8 usa la del material que más tiene.

Escribe enemigos3_hoja.png (todos los cuadros), enemigos3_zoom.png (junto a
Yara, para la escala) y enemigos3.gif (los cuatro moviéndose).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import piernas as esq  # noqa: E402
import propuesta_amazonas as am  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

W, H = 64, 56
SUELO = H - 1
FONDO = 0xBCC
PALS = {
    "b": (0x101, 0x963, 0xEC7),     # bronce: máscaras, piel curtida, brasa
    "l": (0x101, 0x632, 0xA64),     # cuero
    "i": (0x101, 0x567, 0xACD),     # hierro
    "r": (0x101, 0x612, 0xB34),     # carmesí del imperio
}
# Letra del arte a mano -> (color 1-3, material)
LETRA = {"K": ("1", None), "m": ("2", "b"), "M": ("3", "b"), "i": ("2", "i"), "I": ("3", "i"),
         "r": ("2", "r"), "R": ("3", "r"), "c": ("2", "l"), "C": ("3", "l")}


# ------------------------------------------------------------ lienzo
def punto(o, ang, l):
    """0 = abajo, 90 = delante, 180 = arriba."""
    a = math.radians(ang)
    return (o[0] + l * math.sin(a), o[1] + l * math.cos(a))


def cap(x, y, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy) <= ra + (rb - ra) * t


def en_poli(x, y, pts):
    dentro = False
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        if (ya > y) != (yb > y) and x < xa + (y - ya) * (xb - xa) / (yb - ya):
            dentro = not dentro
    return dentro


class Lienzo:
    def __init__(self):
        self.g = [["."] * W for _ in range(H)]
        self.m = [["l"] * W for _ in range(H)]

    def px(self, x, y, v, mat):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < W and 0 <= y < H:
            self.g[y][x] = v
            self.m[y][x] = mat

    def parte(self, f, mat, relleno="2", luz=True):
        m = [[f(x + .5, y + .5) for x in range(W)] for y in range(H)]

        def fuera(x, y):
            return not (0 <= x < W and 0 <= y < H and m[y][x])
        for y in range(H):
            for x in range(W):
                if not m[y][x]:
                    continue
                if fuera(x + 1, y) or fuera(x - 1, y) or fuera(x, y + 1) or fuera(x, y - 1):
                    v = "1"
                elif luz and relleno == "2" and (fuera(x - 2, y) or fuera(x, y - 2)):
                    v = "3"
                else:
                    v = relleno
                self.g[y][x] = v
                self.m[y][x] = mat

    def arte(self, x0, y0, filas, giro=0):
        """Arte a mano; 'giro' desplaza en x las filas altas (cabeceo)."""
        filas = filas.strip("\n").split("\n")
        for y, f in enumerate(filas):
            corr = round((len(filas) / 2 - y) * giro)
            for x, ch in enumerate(f):
                if ch in LETRA:
                    v, mat = LETRA[ch]
                    xx, yy = int(x0) + x + corr, int(y0) + y
                    if 0 <= xx < W and 0 <= yy < H:
                        self.g[yy][xx] = v
                        if mat:
                            self.m[yy][xx] = mat


# ------------------------------------------------------------ esqueleto
def piernas(L, hx, paso=None, fija=None, muslo=9.0, esp=8.6, rm=(2.9, 2.3), re=(2.3, 1.9),
            tela="r", greba="i"):
    """Pinta las piernas y devuelve la y de la cadera."""
    if paso is not None:
        cerca, lejos = esq.angulos("caminar", paso), esq.angulos("caminar", (paso + .5) % 1)
    else:
        cerca, lejos = fija

    def pts(angs, cx):
        m, r, pi = angs
        rod = punto((cx, 0.0), m, muslo)
        tob = punto(rod, m - r, esp)
        return (cx, 0.0), rod, tob, punto(tob, 90 - pi, 3.4)
    pc, pl = pts(cerca, hx + 1.0), pts(lejos, hx - 1.0)
    cy = SUELO - max(p[1] for p in pc + pl) - re[1] + .4
    for ps, delante in ((pl, False), (pc, True)):
        cad, rod, tob, pun = [(x, y + cy) for x, y in ps]
        L.parte(lambda x, y: cap(x, y, cad, rod, *rm), tela, luz=delante)
        L.parte(lambda x, y: cap(x, y, rod, tob, *re), greba, "2" if delante else "1", luz=delante)
        L.parte(lambda x, y: cap(x, y, (tob[0] - .4, tob[1] - 1.6), tob, re[1] + .2)
                or cap(x, y, (tob[0] - .6, tob[1] + .3), pun, 1.8, 1.4), "l", "2" if delante else "1", luz=False)
        if delante:
            L.parte(lambda x, y: math.hypot(x - rod[0], y - rod[1]) < re[0] + .3, greba)    # rodillera
    return cy


def ik(hombro, mano, a, b, codo_abajo=True):
    """Codo para llegar de 'hombro' a 'mano' con brazo 'a' y antebrazo 'b'."""
    dx, dy = mano[0] - hombro[0], mano[1] - hombro[1]
    d = math.hypot(dx, dy) or .01
    if d > a + b:
        mano = (hombro[0] + dx * (a + b) / d, hombro[1] + dy * (a + b) / d)
        dx, dy, d = mano[0] - hombro[0], mano[1] - hombro[1], a + b
    k = (a * a - b * b + d * d) / (2 * d)
    h = math.sqrt(max(0, a * a - k * k))
    mx, my = hombro[0] + dx * k / d, hombro[1] + dy * k / d
    c1 = (mx - dy * h / d, my + dx * h / d)
    c2 = (mx + dy * h / d, my - dx * h / d)
    return (max(c1, c2, key=lambda c: c[1]) if codo_abajo else min(c1, c2, key=lambda c: c[1])), mano


def brazo(L, hombro, mano, lon, radio, manga, guante, atras=False, codo_abajo=True):
    codo, mano = ik(hombro, mano, lon, lon, codo_abajo)
    rell = "1" if atras else "2"
    L.parte(lambda x, y: cap(x, y, hombro, codo, radio, radio * .85)
            or cap(x, y, codo, mano, radio * .85, radio * .75), manga, rell, luz=not atras)
    m2 = ((codo[0] + mano[0]) / 2, (codo[1] + mano[1]) / 2)
    L.parte(lambda x, y: cap(x, y, m2, mano, radio * .9) or math.hypot(x - mano[0], y - mano[1]) < radio,
            guante, rell, luz=not atras)
    return mano


# ------------------------------------------------------------ Forjador
CAB_FORJADOR = """
...KKKKK....
.KKIIIiiKK..
KIIiiiiiiiK.
KiiKKKKKKKKK
KiiKMMKKKMMK
KccKMMMMKMMK
KcCKmmMMMMMK
KccKmKKKKKK.
.KccKKmKmKK.
..KCccCKKK..
...KKcCK....
"""


def forjador(pose, paso=None):
    lean, mano, ang, cab, chispa = {
        "anda": (7, (7, 5), 122, 0, 0),
        "alza1": (-6, (2, -5), 212, -.1, 0),
        "alza2": (-15, (-1, -10), 232, -.2, 0),
        "golpe1": (8, (9, -5), 140, .1, 0),
        "golpe2": (25, (9, 8), 46, .25, 1),
        "golpe3": (27, (9, 9), 42, .25, 2),
        "herido": (-17, (-2, 7), 325, -.3, 0),
    }[pose]
    L = Lienzo()
    hx = 24
    fija = ((24, 14, 0), (-24, 12, 6))
    cy = piernas(L, hx, paso, fija, muslo=7.2, esp=6.8, rm=(3.3, 2.7), re=(2.6, 2.2), tela="l")
    rl = math.radians(lean)
    pel = (hx, cy)
    hom = (hx + 10 * math.sin(rl), cy - 10 * math.cos(rl))
    mn = (hom[0] + mano[0], hom[1] + mano[1])
    mn2 = punto(mn, ang + 180, 4.0)
    # brazo de atrás (la mano baja del mango)
    hb_atras = (hom[0] - 3.0, hom[1] + 1)
    brazo(L, hb_atras, mn2, 5.8, 2.3, "b", "i", atras=True)
    # torso enorme: espalda cargada y pecho
    L.parte(lambda x, y: cap(x, y, pel, hom, 4.8, 6.4)
            or math.hypot(x - hom[0] + 1.6, y - hom[1] - .4) < 5.8, "b")
    # mandil de cuero hasta las rodillas, con peto
    r = math.cos(rl), math.sin(rl)

    def T(dx, dy):                                  # punto en el marco del torso (dy desde la cadera)
        return (pel[0] + dx * r[0] - dy * r[1], pel[1] + dx * r[1] + dy * r[0])
    mandil = [T(-1, -8.5), T(5, -8.5), T(6, -2), (pel[0] + 6, pel[1] + 7), (pel[0] - 1, pel[1] + 8), T(-3, -1)]
    L.parte(lambda x, y: en_poli(x, y, mandil), "l")
    L.parte(lambda x, y: cap(x, y, T(-5, -1), T(6, -1), 1.6), "l", "1", luz=False)          # cinturón
    for dx, dy in ((1, -7), (4, -7), (1, -4), (4, -4)):                                      # remaches
        p = T(dx, dy)
        L.px(p[0], p[1], "3", "i")
    L.px(*T(0, -1), "3", "b")
    L.px(*T(1, -1), "3", "b")
    for k in range(7):                              # la correa del mandil al hombro
        p = T(3 - k * .8, -8.5 - k * .5)
        L.px(p[0], p[1], "1", "l")
    # cabeza hundida entre los hombros
    L.arte(hom[0] - 4, hom[1] - 11, CAB_FORJADOR, giro=cab)
    # el martillo
    d = punto((0, 0), ang, 1)
    n = (d[1], -d[0])                               # hacia donde golpea la cara
    cola = punto(mn, ang + 180, 6)
    cab_m = punto(mn, ang, 14)
    L.parte(lambda x, y: cap(x, y, cola, cab_m, 1.5), "l")

    def Q(a, b):
        return (cab_m[0] + n[0] * a + d[0] * b, cab_m[1] + n[1] * a + d[1] * b)
    bloque = [Q(-4.5, -3), Q(3, -3.8), Q(3, 3.8), Q(-4.5, 3)]
    L.parte(lambda x, y: en_poli(x, y, bloque), "i")
    cara = [Q(2, -3.8), Q(5.5, -3.4), Q(5.5, 3.4), Q(2, 3.8)]                                       # la cara al rojo
    L.parte(lambda x, y: en_poli(x, y, cara), "b", "3", luz=False)
    for b in range(-2, 3):
        L.px(*Q(2.6, b), "2", "r")
    for a in (-2, -1):                              # zuncho
        for b in range(-3, 4):
            L.px(*Q(a, b), "1", "i")
    # brazo de delante, encima del mango
    hb = (hom[0] + 1.0, hom[1] + 1.5)
    brazo(L, hb, mn, 5.8, 2.5, "b", "i")
    L.parte(lambda x, y: math.hypot(x - hb[0] + 1, y - hb[1] + .5) < 3.1, "l")               # hombrera
    for dx, dy in ((-2, -1), (0, -2), (0, 1)):
        L.px(hb[0] - 1 + dx, hb[1] + dy, "3", "i")
    if chispa:
        cx, cyy = Q(7, 0)
        cyy = min(cyy, SUELO - 1)
        for k, (dx, dy) in enumerate(((5, -1), (7, -4), (4, -6), (-3, -5), (8, 0), (2, -9), (-6, -2), (10, -6))):
            if chispa == 1 and k > 4:
                break
            e = 1.0 if chispa == 1 else 1.5
            L.px(cx + dx * e, cyy + dy * e, "3", "b")
            L.px(cx + dx * e - (1 if dx > 0 else -1), cyy + dy * e + 1, "2", "r")
    return L


# ------------------------------------------------------------ Escudero
CAB_ESCUDERO = """
..KKKKK....
KKRRRRRKK..
KRrrrrrrrK.
KrKIIIiiKr.
.KIiiiiiiK.
.KiKKKKKKKK
.KiKmKKKmmK
.KiKmMMKMmK
.KKiKmmmmK.
..KKKmKKKK.
...KmmmK...
"""


def escudero(pose, paso=None):
    lean, esc, esp_mano, esp_ang, cab, agacha = {
        "anda": (6, (8, 2), (-3, 5), 150, 0, 0),
        "bloquea": (14, (9, 3), (-4, 3), 158, .15, 1),
        "prepara": (-6, (6, 2), (-7, 0), 95, -.1, 0),
        "estocada": (22, (5, 4), (13, 2), 92, .2, 0),
        "herido": (-18, (10, 9), (-6, 6), 40, -.3, 0),
    }[pose]
    L = Lienzo()
    hx = 22
    fija = {0: ((22, 8, 0), (-20, 10, 6)), 1: ((48, 62, 0), (-14, 56, 20))}[agacha]
    cy = piernas(L, hx, paso, fija, muslo=7.0, esp=6.6, rm=(2.4, 2.0), re=(1.9, 1.6))
    rl = math.radians(lean)
    pel = (hx, cy)
    hom = (hx + 8 * math.sin(rl), cy - 8 * math.cos(rl))
    # la espada corta, por detrás del escudo salvo al estocar
    mano = (hom[0] + esp_mano[0], hom[1] + esp_mano[1])

    def espada():
        ang = esp_ang
        d = punto((0, 0), ang, 1)
        n = (-d[1], d[0])
        base, punta = punto(mano, ang, 2), punto(mano, ang, 14)
        hoja = [(base[0] + n[0] * 1.9, base[1] + n[1] * 1.9), (punta[0] - d[0] * 3 + n[0] * 1.6, punta[1] - d[1] * 3 + n[1] * 1.6),
                punta, (punta[0] - d[0] * 3 - n[0] * 1.6, punta[1] - d[1] * 3 - n[1] * 1.6), (base[0] - n[0] * 1.9, base[1] - n[1] * 1.9)]
        L.parte(lambda x, y: en_poli(x, y, hoja), "i", "3", luz=False)
        L.parte(lambda x, y: cap(x, y, (base[0] + n[0] * 3.2, base[1] + n[1] * 3.2),
                                 (base[0] - n[0] * 3.2, base[1] - n[1] * 3.2), 1.4), "b")
    atras = pose != "estocada"
    if atras:
        brazo(L, (hom[0] - 2.0, hom[1] + 1), mano, 4.6, 1.7, "l", "l", atras=True)
        espada()
    # torso: coraza de hierro y faldar carmesí
    L.parte(lambda x, y: cap(x, y, pel, hom, 3.5, 4.4), "i")
    L.parte(lambda x, y: en_poli(x, y, [(pel[0] - 3.6, pel[1] - 2), (pel[0] + 3.6, pel[1] - 2),
                                         (pel[0] + 4.4, pel[1] + 4), (pel[0] - 4.4, pel[1] + 4)]), "r")
    L.parte(lambda x, y: cap(x, y, (pel[0] - 3.2, pel[1] - 2), (pel[0] + 3.2, pel[1] - 2), 1.3), "b")
    for x in range(int(pel[0]) - 3, int(pel[0]) + 4, 3):
        for y in range(int(pel[1]), int(pel[1]) + 3):
            L.px(x, y, "1", "r")
    L.arte(hom[0] - 4, hom[1] - 10.5, CAB_ESCUDERO, giro=cab)
    L.parte(lambda x, y: math.hypot(x - hom[0] + 2.5, y - hom[1] - 1) < 2.7, "i")             # hombrera
    if not atras:
        brazo(L, (hom[0] - 2.0, hom[1] + 1), mano, 7.0, 1.8, "l", "l")
        espada()
    # el escudo: alto, abombado, con la máscara-sol del imperio
    sx, sy = hom[0] + esc[0], hom[1] + esc[1] - 2
    if pose == "herido":
        giro = math.radians(34)
    else:
        giro = 0

    def S(dx, dy):
        dx, dy = dx * .82, dy * .82
        dy2 = dy - 7
        return (sx + dx * math.cos(giro) - dy2 * math.sin(giro), sy + 7 + dx * math.sin(giro) + dy2 * math.cos(giro))
    alto = min(21, (SUELO - 1 - sy) / .82) if pose != "herido" else 18
    fuera = [S(-5, -2), S(-2, -6), S(2, -7), S(5, -4), S(6, alto * .4), S(5, alto - 3), S(1, alto), S(-4, alto - 2), S(-6, alto * .4)]
    brazo(L, (hom[0] + 1.2, hom[1] + 1.5), S(-3, 5), 4.6, 1.8, "l", "i")
    L.parte(lambda x, y: en_poli(x, y, fuera), "b")
    dentro = [S(-3.4, -1), S(-1.5, -4.4), S(1.5, -5), S(3.4, -3), S(4.2, alto * .4), S(3.4, alto - 4), S(.8, alto - 2), S(-2.8, alto - 3.5), S(-4.2, alto * .4)]
    L.parte(lambda x, y: en_poli(x, y, dentro), "r")
    cx, cyy = S(0, 5)
    for k in range(8):                              # los rayos
        a = k * math.pi / 4
        for t in (3.0, 3.8):
            L.px(cx + math.cos(a) * t, cyy + math.sin(a) * t, "3", "b")
    L.parte(lambda x, y: math.hypot(x - cx, y - cyy) < 2.5, "b")
    for dx, dy in ((-1.5, -.6), (.8, -.6), (-.8, 1.4), (0, 1.4), (.8, 1.4)):
        L.px(cx + dx, cyy + dy, "1", "b")
    for dy in (-3, alto - 5):                       # remaches
        L.px(*S(0, dy), "3", "i")
    return L


# ------------------------------------------------------------ Arquero
CAB_ARQUERO = """
....KKKK...
..KKrrRRK..
KKrrrrrrRK.
.KrrKKKKKrK
..KrKmmmmKK
..KrKKKmKK.
.KrrKmMKMmK
.KrrKmmmmK.
..KrrKKKK..
...KrrrK...
....KKK....
"""


def arquero(pose, paso=None):
    """aim: hacia dónde apunta el brazo del arco; tira: cuánto se tensa la cuerda."""
    lean, aim, tira, flecha, cab, arco_mano = {
        "quieto1": (3, 40, 0, False, 0, 9),
        "quieto2": (5, 44, 0, False, .08, 9),
        "tensa1": (0, 92, 2, True, 0, 11),
        "tensa2": (-3, 92, 6, True, -.05, 11.5),
        "tensa3": (-6, 92, 10, True, -.08, 11.8),
        "suelta": (2, 93, -1, False, .1, 11.8),
        "alto": (-12, 126, 10, True, -.2, 11.8),
        "alto_suelta": (-8, 130, -1, False, -.15, 11.8),
        "herido": (-20, 20, 0, False, -.3, 8),
    }[pose]
    L = Lienzo()
    hx = 22
    cy = piernas(L, hx, paso, ((24, 8, 0), (-24, 8, 8)), muslo=7.0, esp=6.6, rm=(2.1, 1.7), re=(1.7, 1.4), greba="l")
    rl = math.radians(lean)
    pel = (hx, cy)
    hom = (hx + 8 * math.sin(rl), cy - 8 * math.cos(rl))
    mano = punto((hom[0] + 1, hom[1] + 1), aim, arco_mano * .8)
    d = punto((0, 0), aim, 1)
    n = (d[1], -d[0])                               # perpendicular al tiro (eje del arco)
    tira *= .75
    flex = 2.5 + max(0, tira) * .22
    puntas = [(mano[0] - d[0] * flex + n[0] * s * (9 - max(0, tira) * .15),
               mano[1] - d[1] * flex + n[1] * s * (9 - max(0, tira) * .15)) for s in (-1, 1)]
    nock = (mano[0] - d[0] * (flex + max(0, tira)), mano[1] - d[1] * (flex + max(0, tira)))
    # aljaba a la espalda, con las flechas
    a0, a1 = (hom[0] - 4, hom[1] + 7), (hom[0] - 6, hom[1] - 1)
    for k, dx in enumerate((-2.2, 0, 2.0)):
        for t in range(6):
            L.px(a1[0] + dx - t * .3, a1[1] - t, "2", "l")
        for ex, ey in ((-1, -5), (0, -6), (-2, -4)):
            L.px(a1[0] + dx + ex - .8, a1[1] + ey - (k == 1), "3", "r")
    L.parte(lambda x, y: cap(x, y, a0, a1, 1.8, 2.2), "l")
    L.parte(lambda x, y: cap(x, y, a1, (a1[0] + .3, a1[1] + 1.2), 2.2), "b")
    # capa corta
    capa = [(hom[0] - 2, hom[1] - 1), (hom[0] - 5.5, hom[1] + 9),
            (hom[0] - 2.5, hom[1] + 7), (hom[0] - 1, hom[1] + 10), (hom[0] + 1, hom[1] + 3)]
    L.parte(lambda x, y: en_poli(x, y, capa), "r")
    # brazo de la cuerda (detrás al tensar)
    hb = (hom[0] - 2, hom[1] + 1)
    if flecha or tira < 0:
        tirador = nock if flecha else (hom[0] - 5, hom[1] - 1)
    else:
        tirador = (pel[0] - 1, pel[1] - 1)
    brazo(L, hb, tirador, 4.7, 1.6, "l", "b", atras=True)
    # torso: jubón de cuero y faldón
    L.parte(lambda x, y: cap(x, y, pel, hom, 2.9, 3.7), "l")
    L.parte(lambda x, y: en_poli(x, y, [(pel[0] - 3.0, pel[1] - 1), (pel[0] + 3.0, pel[1] - 1),
                                         (pel[0] + 3.6, pel[1] + 3), (pel[0] - 3.6, pel[1] + 3)]), "r")
    L.parte(lambda x, y: cap(x, y, (pel[0] - 2.7, pel[1] - 1), (pel[0] + 2.7, pel[1] - 1), 1.2), "b")
    for k in range(8):                              # bandolera
        L.px(hom[0] - 3 + k * .7, hom[1] + 1 + k * .8, "1", "l")
    L.arte(hom[0] - 4, hom[1] - 10, CAB_ARQUERO, giro=cab)
    # el arco (encima del cuerpo)
    medio = [(mano[0] - d[0] * (flex * (s * s)) + n[0] * s * (9 - max(0, tira) * .15),
              mano[1] - d[1] * (flex * (s * s)) + n[1] * s * (9 - max(0, tira) * .15))
             for s in [i / 5 - 1 for i in range(11)]]
    for a, b in zip(medio, medio[1:]):
        for t in range(9):
            x, y = a[0] + (b[0] - a[0]) * t / 8, a[1] + (b[1] - a[1]) * t / 8
            L.px(x - d[0], y - d[1], "1", "b")
            L.px(x, y, "3", "b")
    for p, q in ((puntas[0], nock), (nock, puntas[1])):                                     # cuerda
        for t in range(25):
            x, y = p[0] + (q[0] - p[0]) * t / 24, p[1] + (q[1] - p[1]) * t / 24
            if L.g[max(0, min(H - 1, int(y)))][max(0, min(W - 1, int(x)))] == ".":
                L.px(x, y, "1", "i")
    brazo(L, (hom[0] + 1.2, hom[1] + 1.5), mano, 4.9, 1.6, "l", "b")
    if flecha:                                      # flecha incendiaria
        largo = int(flex + tira) + 6
        for t in range(largo):
            L.px(nock[0] + d[0] * t, nock[1] + d[1] * t, "2", "l")
        px_, py_ = nock[0] + d[0] * largo, nock[1] + d[1] * largo
        llama = ((0, 0, "3", "b"), (1, 0, "3", "b"), (0, -1, "3", "b"), (-1, -1, "2", "r"), (1, -1, "2", "r"),
                 (0, -2, "2", "r"), (-1, 0, "2", "r"), (2, 0, "2", "r"), (0, 1, "2", "r"), (-2, -2, "2", "r"),
                 (1, 1, "2", "r"), (-1, -3, "3", "b"))
        for dx, dy, v, mat in llama:
            L.px(px_ + dx, py_ + dy, v, mat)
    for s in (-1, 1):                               # plumas de la flecha
        if flecha:
            L.px(nock[0] + d[0] + n[0] * s, nock[1] + d[1] + n[1] * s, "3", "r")
    return L


# ------------------------------------------------------------ Lancero
CAB_LANCERO = """
..KKKK.....
KRRRRRRK...
RRRKKRRRK..
RRK.KKKKKK.
RK.KMMMMmmK
K..KmmmmmmK
...KmKKKKKK
...KmKmKKmK
...KmKmMMKm
...KKKmmmmK
....KKmKKK.
....KmmmK..
"""


def lancero(pose, paso=None):
    """La lanza va a la altura del pecho: Yara la esquiva rodando."""
    lean, mano, ang, dos, fija = {
        "anda": (4, (6, 5), 174, False, None),
        "guardia": (8, (6, 6), 91, True, ((28, 20, 0), (-24, 14, 8))),
        "carga": (-8, (0, 5), 91, True, ((20, 30, 0), (-30, 30, 14))),
        "estocada": (24, (11, 4), 90, True, ((48, 50, 0), (-40, 8, 24))),
        "alta": (-6, (8, 2), 130, True, ((34, 40, 0), (-28, 12, 10))),
        "herido": (-18, (4, 9), 148, False, ((26, 14, 0), (-22, 24, 10))),
    }[pose]
    L = Lienzo()
    hx = 22
    cy = piernas(L, hx, paso, fija, muslo=7.0, esp=6.6, rm=(2.3, 1.9), re=(1.8, 1.5), greba="b")
    rl = math.radians(lean)
    pel = (hx, cy)
    hom = (hx + 8 * math.sin(rl), cy - 8 * math.cos(rl))
    mn = (hom[0] + mano[0], hom[1] + mano[1])
    d = punto((0, 0), ang, 1)
    n = (-d[1], d[0])
    atras = (mn[0] - d[0] * 7.5, mn[1] - d[1] * 7.5)
    # capa corta, al viento según la inclinación
    vuelo = 6 + max(0, lean) * .2
    capa = [(hom[0] - 1, hom[1] - 1), (hom[0] - vuelo, hom[1] + 7), (hom[0] - vuelo + 1, hom[1] + 12),
            (hom[0] - 3, hom[1] + 9), (hom[0], hom[1] + 5)]
    L.parte(lambda x, y: en_poli(x, y, capa), "r")
    brazo(L, (hom[0] - 2, hom[1] + 1), atras if dos else (pel[0] - 2, pel[1]), 4.6, 1.6, "l", "b", atras=True)
    # torso: peto de láminas de bronce
    L.parte(lambda x, y: cap(x, y, pel, hom, 3.1, 4.0), "b")
    for dy in (3, 5):
        for dx in range(-2, 3):
            L.px(hom[0] + dx - dy * math.sin(rl), hom[1] + dy, "1", "b")
    L.parte(lambda x, y: en_poli(x, y, [(pel[0] - 3.2, pel[1] - 1), (pel[0] + 3.2, pel[1] - 1),
                                         (pel[0] + 3.9, pel[1] + 4), (pel[0] - 3.9, pel[1] + 4)]), "r")
    L.parte(lambda x, y: cap(x, y, (pel[0] - 2.9, pel[1] - 1), (pel[0] + 2.9, pel[1] - 1), 1.2), "b")
    L.arte(hom[0] - 5, hom[1] - 11, CAB_LANCERO, giro=-.1 if pose == "herido" else 0)
    # la lanza: asta, hoja de hierro y borla carmesí
    largo = 19
    cola, cuello = (mn[0] - d[0] * 13, mn[1] - d[1] * 13), (mn[0] + d[0] * largo, mn[1] + d[1] * largo)
    for t in range(65):
        x = cola[0] + (cuello[0] - cola[0]) * t / 64
        y = cola[1] + (cuello[1] - cola[1]) * t / 64
        L.px(x + n[0], y + n[1], "1", "l")
        L.px(x, y, "3", "l")

    def Q(a, b):
        return (cuello[0] + d[0] * a + n[0] * b, cuello[1] + d[1] * a + n[1] * b)
    hoja = [Q(0, -1.4), Q(2.5, -2.6), Q(8, 0), Q(2.5, 2.6), Q(0, 1.4)]
    L.parte(lambda x, y: en_poli(x, y, hoja), "i", "3", luz=False)
    for a, b, v in ((-1, 1, "2"), (-2, 2, "2"), (-3, 3, "3"), (-1, 2, "2"), (-2, 3, "2")):
        L.px(*Q(a, b), v, "r")
    brazo(L, (hom[0] + 1.2, hom[1] + 1.5), mn, 4.8, 1.7, "l", "b")
    L.parte(lambda x, y: math.hypot(x - hom[0] - .4, y - hom[1] - 1) < 2.5, "r")            # hombrera
    return L


# ------------------------------------------------------------ animaciones
ANIMS = {
    "FORJADOR": (forjador, {
        "ANDA": [("anda", k / 6) for k in range(6)],
        "GOLPE": [("alza1", None), ("alza2", None), ("golpe1", None), ("golpe2", None), ("golpe3", None)],
        "HERIDO": [("herido", None)],
    }, ["anda", "anda", "alza1", "alza2", "alza2", "alza2", "golpe1", "golpe2", "golpe3", "golpe3", "golpe2", "anda"]),
    "ESCUDERO": (escudero, {
        "ANDA": [("anda", k / 6) for k in range(6)],
        "ATAQUE": [("bloquea", None), ("prepara", None), ("estocada", None)],
        "HERIDO": [("herido", None)],
    }, ["bloquea", "bloquea", "bloquea", "prepara", "prepara", "estocada", "estocada", "estocada", "bloquea", "herido", "herido", "bloquea"]),
    "LANCERO": (lancero, {
        "ANDA": [("anda", k / 6) for k in range(6)],
        "ATAQUE": [("guardia", None), ("carga", None), ("estocada", None)],
        "ALTA": [("alta", None)],
        "HERIDO": [("herido", None)],
    }, ["guardia", "guardia", "carga", "carga", "estocada", "estocada", "estocada", "guardia", "alta", "alta", "herido", "guardia"]),
    "ARQUERO": (arquero, {
        "ESPERA": [("quieto1", None), ("quieto2", None)],
        "TIRO": [("tensa1", None), ("tensa2", None), ("tensa3", None), ("suelta", None)],
        "ARRIBA": [("alto", None), ("alto_suelta", None)],
        "HERIDO": [("herido", None)],
    }, ["quieto1", "quieto2", "tensa1", "tensa2", "tensa3", "tensa3", "suelta", "suelta", "alto", "alto", "alto_suelta", "herido"]),
}


def paletas_celda(L):
    """La paleta de cada celda de 8x8: la del material con más píxeles de color."""
    out = {}
    for ty in range(H // 8):
        for tx in range(W // 8):
            n = {}
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    if L.g[y][x] in "23":
                        k = L.m[y][x]
                        n[k] = n.get(k, 0) + {"b": 1.6}.get(k, 1)
            out[ty, tx] = max(n, key=n.get) if n else "l"
    return out


def pinta(img, L, x0, y0):
    pc = paletas_celda(L)
    for y in range(H):
        for x in range(W):
            c = L.g[y][x]
            if c != ".":
                pm.pon_libre(img, x0 + x, y0 + y, PALS[pc[y // 8, x // 8]][int(c) - 1])


def sprites(L):
    """Sprites de 8x8 que cubren el cuadro colocándolos por franjas de 8 px."""
    mejor = 999
    for oy in range(8):
        n = 0
        for y0 in range(oy - 8, H, 8):
            fin = -1
            for x in range(W):
                if x > fin and any(L.g[y][x] != "." for y in range(max(0, y0), min(H, y0 + 8))):
                    n, fin = n + 1, x + 7
        mejor = min(mejor, n)
    return mejor


def yara():
    datos = ("YARA", am.CLARA, (0x500, 0xB20, 0xF64), (0x530, 0xA64), "TRENZA", ())
    return am.amazona(animar.lee("gfx/yara/animaciones.txt"), datos)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hechos = {n: {a: [f(p, paso) for p, paso in fr] for a, fr in anims.items()}
              for n, (f, anims, _) in ANIMS.items()}
    # hoja
    CW = 60
    ancho = 6 * CW + 70
    filas = sum(len(a) for a in hechos.values())
    img = pm.lienzo(ancho, filas * (H + 4) + 30, FONDO)
    y = 2
    for n, anims in hechos.items():
        pj.etiqueta(img, 2, y, n, 0x000)
        y += 9
        for a, fr in anims.items():
            pj.etiqueta(img, 2, y + 24, a, 0x333)
            for k, L in enumerate(fr):
                pinta(img, L, 66 + k * CW, y)
            y += H + 4
        peor = max(sprites(L) for fr in anims.values() for L in fr)
        print("%s: %d cuadros, peor cuadro %d sprites" % (n, sum(len(v) for v in anims.values()), peor))
    gfx.png(os.path.join(carpeta, "enemigos3_hoja.png"), img, 3)
    # zoom con Yara al lado
    z = pm.lienzo(314, 70, FONDO)
    am.pinta(z, yara(), 4, 8 + H - am.H, 1)
    pj.etiqueta(z, 4, 1, "YARA", 0x000)
    for k, (n, a, i) in enumerate((("FORJADOR", "ANDA", 0), ("ESCUDERO", "ANDA", 0), ("LANCERO", "ATAQUE", 0), ("ARQUERO", "TIRO", 2))):
        pinta(z, hechos[n][a][i], 26 + k * 66, 8)
        pj.etiqueta(z, 40 + k * 66, 1, n, 0x000)
    for x in range(314):
        z[8 + H][x] = gfx.rgb(0x877)
    gfx.png(os.path.join(carpeta, "enemigos3_zoom.png"), z, 6)
    # GIF: los tres a la vez
    cuadros = []
    for t in range(12):
        f = pm.lienzo(266, 66, FONDO)
        for k, (n, (fun, _, guion)) in enumerate(ANIMS.items()):
            p = guion[t]
            paso = (t / 6) % 1 if p == "anda" else None
            pinta(f, fun(p, paso), 4 + k * 66, 6)
        for x in range(266):
            f[6 + H][x] = gfx.rgb(0x877)
        cuadros.append(animar.escala(f, 3))
    animar.gif(os.path.join(carpeta, "enemigos3.gif"), cuadros, 140)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_enemigos3")
