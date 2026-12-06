"""Propuestas de muerte de Yara con esqueleto completo (no entra en el build).

Uso: python tools/morir.py carpeta_salida

Cada pose es un esqueleto de perfil mirando a la derecha: pelvis, torso, cabeza,
trenza, dos brazos y dos piernas (muslo, espinilla, pie), más la lanza. Los
ángulos son absolutos, en grados: en los miembros 0 = hacia abajo y + hacia
delante (90 = horizontal a la derecha, 180 = arriba, -90 = a la izquierda); en el
torso 0 = erguido y + = inclinado hacia delante; en la cabeza 0 = mira al frente,
+ = hacia abajo. Cada pose se baja sola hasta apoyar el punto más bajo en el suelo
(así ningún frame flota). Colores como en el juego: 1 = botas, bikini y pelo
oscuro, 2 = piel en sombra, 3 = piel con luz, r = pelo rojo, 4 = sombra del pelo.

Tres secuencias, para elegir:
  A  cae hacia delante y queda boca abajo        (tumbada: pide 4x2 sprites)
  B  cae hacia atrás y queda boca arriba         (tumbada: pide 4x2 sprites)
  C  se apoya en la lanza, se arrodilla y se doblan (cabe en los 2x4 de siempre)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402

W, H = 52, 36
SUELO = 31
FONDO = gfx.rgb(0x011)
COL = {".": FONDO, "1": gfx.rgb(0x310), "2": gfx.rgb(0xA53), "3": gfx.rgb(0xE86),
       "r": gfx.rgb(0xC42), "4": gfx.rgb(0x821), "a": gfx.rgb(0x101),
       "b": gfx.rgb(0x963), "c": gfx.rgb(0x86B), "g": gfx.rgb(0x153)}

MUSLO, ESPINILLA, PIE = 7.0, 6.6, 2.6
BRAZO, ANTEBRAZO = 4.6, 4.4
TORSO = 9.0
LANZA = 27.0                    # (en el juego, la de la muerte mide LANZA_MUERTE)


def dir_miembro(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)               # (dx, dy): 0 = abajo, + = adelante


def dir_torso(t):
    r = math.radians(t)
    return math.sin(r), -math.cos(r)              # 0 = arriba, + = adelante


class Lienzo:
    def __init__(self):
        self.g = [["."] * W for _ in range(H)]

    def pon(self, x, y, c):
        if 0 <= x < W and 0 <= y < H:
            self.g[y][x] = c

    def segmento(self, a, b, grosor, color, botas=0.0, luz=(-0.6, -0.8)):
        """Línea gruesa con luz (3) arriba-izquierda y sombra (2) en el otro lado.
        'botas': fracción final del segmento que va en color oscuro (1)."""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy or 1e-9
        r = grosor / 2.0
        for y in range(int(min(ay, by) - r - 1), int(max(ay, by) + r + 2)):
            for x in range(int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 2)):
                px, py = x + 0.5, y + 0.5
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
                cx, cy = ax + t * dx, ay + t * dy
                d = math.hypot(px - cx, py - cy)
                if d > r:
                    continue
                if botas and t >= 1.0 - botas:
                    self.pon(x, y, "1")
                    continue
                if color in "23":
                    lit = ((px - cx) * luz[0] + (py - cy) * luz[1]) > -0.15 * r
                    self.pon(x, y, "3" if lit else "2")
                else:
                    self.pon(x, y, color)

    def disco(self, c, rx, ry, color):
        for y in range(int(c[1] - ry - 1), int(c[1] + ry + 2)):
            for x in range(int(c[0] - rx - 1), int(c[0] + rx + 2)):
                if ((x + 0.5 - c[0]) / rx) ** 2 + ((y + 0.5 - c[1]) / ry) ** 2 <= 1.0:
                    self.pon(x, y, color)


def suma(p, d, k):
    return p[0] + d[0] * k, p[1] + d[1] * k


def esqueleto(p):
    """Calcula los puntos de la pose p (diccionario) con la pelvis en (px, py)."""
    pel = (p["x"], p["y"])
    d_t = dir_torso(p["t"])
    hombro = suma(pel, d_t, TORSO)
    # la cabeza: encima del hombro, girada con 'h' (la nuca queda hacia atrás)
    cuello = suma(hombro, dir_torso(p["t"] + p.get("cuello", 0)), 2.6)
    cabeza = suma(cuello, dir_torso(p["t"] + p.get("cuello", 0)), 2.6)
    pts = {"pel": pel, "hombro": hombro, "cuello": cuello, "cabeza": cabeza}
    for lado in ("n", "l"):                       # cercano y lejano
        m, e, f = p["pierna_" + lado]
        rod = suma(pel, dir_miembro(m), MUSLO)
        tob = suma(rod, dir_miembro(e), ESPINILLA)
        dedo = suma(tob, dir_miembro(f), PIE)
        pts["rod_" + lado], pts["tob_" + lado], pts["dedo_" + lado] = rod, tob, dedo
        u, a = p["brazo_" + lado]
        cod = suma(hombro, dir_miembro(u), BRAZO)
        man = suma(cod, dir_miembro(a), ANTEBRAZO)
        pts["cod_" + lado], pts["man_" + lado] = cod, man
    return pts


def lanza_puntos(p, pts):
    modo = p.get("lanza")
    if modo is None:
        return None
    if modo[0] == "mano":                         # empuñada: el centro del asta en la mano
        d = dir_torso(modo[1])
        mano = pts["man_n"]
        return suma(mano, d, -LANZA * 0.45), suma(mano, d, LANZA * 0.55)
    if modo[0] == "planta":                       # clavada en el suelo, pasando por la mano
        d = dir_torso(modo[1])
        mano = pts["man_n"]
        u = (SUELO + 1.0 - mano[1]) / (-d[1])
        base = suma(mano, d, -u)
        return base, suma(base, d, LANZA)
    if modo[0] == "suelo":                        # tirada: el extremo del asta en el suelo, en x
        d = dir_torso(modo[2])
        base = (modo[1], SUELO + 0.5)
        return base, suma(base, d, LANZA)
    raise ValueError(modo)


def dibuja(p):
    pts = esqueleto(p)
    lz = Lienzo()
    # lejanos primero (todo en sombra)
    rod, tob, dedo = pts["rod_l"], pts["tob_l"], pts["dedo_l"]
    lz.segmento(pts["pel"], rod, 3.4, "2")
    lz.segmento(rod, tob, 2.8, "2", botas=0.45)
    lz.segmento(tob, dedo, 2.2, "1")
    lz.segmento(pts["hombro"], pts["cod_l"], 2.2, "2")
    lz.segmento(pts["cod_l"], pts["man_l"], 2.0, "2")
    # torso con bikini
    pel, hom = pts["pel"], pts["hombro"]
    lz.segmento(pel, hom, 4.4, "3")                       # vientre y espalda: piel
    rt = math.radians(p["t"])
    frente = (math.cos(rt) * 0.5, math.sin(rt) * 0.5)    # el top va sólo por delante
    c0 = suma(suma(pel, dir_torso(p["t"]), 6.0), frente, 1.0)
    c1 = suma(suma(pel, dir_torso(p["t"]), 7.8), frente, 1.0)
    lz.segmento(c0, c1, 2.8, "1")                         # bikini: el top, pequeño
    # cercanos
    rod, tob, dedo = pts["rod_n"], pts["tob_n"], pts["dedo_n"]
    lz.segmento(pel, rod, 3.8, "3")
    lz.segmento(rod, tob, 3.0, "3", botas=0.45)
    lz.segmento(tob, dedo, 2.4, "1")
    lz.segmento(suma(pel, dir_torso(p["t"]), -0.8), suma(pel, dir_torso(p["t"]), 1.4), 4.6, "1")  # bikini: la braguita
    # la trenza: de la nuca, por encima de la espalda y por debajo de la cabeza
    cur = (pts["cabeza"][0] - math.cos(math.radians(p["h"])) * 2.8,
           pts["cabeza"][1] - math.sin(math.radians(p["h"])) * 2.8 + 0.6)
    for k, a in enumerate(p["trenza"]):
        sig = suma(cur, dir_miembro(a), 3.0)
        lz.segmento(cur, sig, 2.0, "r")
        for q in range(3):                         # el trenzado: zigzag de sombra
            f = (q + 0.5) / 3
            zx, zy = cur[0] + (sig[0] - cur[0]) * f, cur[1] + (sig[1] - cur[1]) * f
            if (k * 3 + q) % 2 == 0:
                lz.pon(int(zx), int(zy), "4")
        cur = sig
    lz.disco(cur, 1.3, 1.3, "1")                  # la borla
    # cabeza: piel, nariz al frente, pelo detrás y encima
    cab = pts["cabeza"]
    r = math.radians(p["h"])
    fd = (math.cos(r), math.sin(r))               # hacia dónde mira
    up = (math.sin(r), -math.cos(r))              # "arriba" de la cabeza
    lz.disco(cab, 3.5, 3.8, "3")
    lz.pon(int(cab[0] + fd[0] * 3.6), int(cab[1] + fd[1] * 3.6 + 0.3), "2")     # nariz
    lz.pon(int(cab[0] + fd[0] * 1.8 + up[0] * 0.5), int(cab[1] + fd[1] * 1.8 + up[1] * 0.5), "1")   # ojo
    for y in range(int(cab[1] - 5), int(cab[1] + 5)):
        for x in range(int(cab[0] - 5), int(cab[0] + 5)):
            qx, qy = x + 0.5 - cab[0], y + 0.5 - cab[1]
            if (qx / 3.7) ** 2 + (qy / 4.0) ** 2 > 1.0:
                continue
            atras = qx * fd[0] + qy * fd[1]
            alto = qx * up[0] + qy * up[1]
            if atras < -0.6 or alto > 2.1 or (alto > 1.2 and atras < 1.2):
                lz.pon(x, y, "r" if (x + y) % 5 else "4")
    lz.segmento(pts["hombro"], pts["cod_n"], 2.4, "3")
    lz.segmento(pts["cod_n"], pts["man_n"], 2.2, "3")
    lz.pon(int(pts["man_n"][0]), int(pts["man_n"][1]), "2")
    lanza = lanza_puntos(p, pts)
    return lz, lanza, pts


def pinta_lanza(lz, lanza):
    a, b = lanza
    lz.segmento(a, b, 1.2, "b")
    d = (b[0] - a[0], b[1] - a[1])
    n = math.hypot(*d) or 1
    d = (d[0] / n, d[1] / n)
    lz.segmento(suma(b, d, -3.0), suma(b, d, 1.0), 1.8, "c")


def baja(p):
    """Baja (o sube) la pose hasta que su punto más bajo apoye en el suelo."""
    for _ in range(2):
        lz, lanza, _ = dibuja(p)
        ys = [y for y in range(H) for x in range(W) if lz.g[y][x] != "."]
        p["y"] += SUELO - max(ys)
    return p


def trenza_auto(t):
    """Tramos de la trenza según la inclinación del torso: cuelga por la espalda
    de pie, se va echando hacia atrás al tumbarse y queda sobre la espalda o
    en el suelo, hacia atrás, cuando está tumbada."""
    if t <= -45:                                  # boca arriba: en el suelo, hacia atrás
        return (-90, -90, -90, -90)
    if t <= 45:
        k = max(0.0, t)
        return (-14 - 0.3 * k, -7 - 0.15 * k, -3, 0)
    f = (t - 45) / 45.0
    base = (-27.5, -13.75, -3, 0)
    return tuple(b * (1 - f) + (-90) * f for b in base)


def frame(p):
    p = dict(p)
    p["trenza"] = trenza_auto(p["t"])
    p.setdefault("x", 26)
    p.setdefault("y", 18)
    p.setdefault("cuello", 0)
    p.setdefault("trenza", (10, 15, 15))
    p.setdefault("h", 0)
    baja(p)
    lz, lanza, pts = dibuja(p)
    if lanza is not None:
        # la lanza va por detrás del cuerpo en el suelo y por delante si se empuña
        cuerpo = lz.g
        lz2 = Lienzo()
        pinta_lanza(lz2, lanza)
        if p["lanza"][0] == "suelo":
            for y in range(H):
                for x in range(W):
                    if cuerpo[y][x] == "." and lz2.g[y][x] != ".":
                        cuerpo[y][x] = lz2.g[y][x]
        else:
            for y in range(H):
                for x in range(W):
                    if lz2.g[y][x] != ".":
                        cuerpo[y][x] = lz2.g[y][x]
    g = lz.g
    for x in range(W):                            # la línea del suelo
        if g[SUELO + 1][x] == ".":
            g[SUELO + 1][x] = "g"
    return g


def capas(p):
    """(cuerpo, lanza): dos rejillas con la pose ya apoyada en el suelo; la lanza
    va aparte porque en el juego son sprites con su propia paleta."""
    p = dict(p)
    p["trenza"] = trenza_auto(p["t"])
    p.setdefault("x", 26)
    p.setdefault("y", 18)
    p.setdefault("cuello", 0)
    p.setdefault("h", 0)
    baja(p)
    lz, lanza, pts = dibuja(p)
    sp = Lienzo()
    if lanza is not None:
        pinta_lanza(sp, lanza)
    return lz.g, sp.g


def rgb(g):
    return [[COL[c] for c in f] for f in g]


# --------------------------------------------------------------- secuencias
def P(**k):
    return k


# Impacto, común a las tres: el golpe la echa hacia atrás.
IMPACTO = P(t=-14, h=-14, brazo_n=(-35, -20), brazo_l=(-60, -45), pierna_n=(10, 0, 90),
            pierna_l=(-18, -22, 90), trenza=(25, 30, 35), lanza=("mano", -25))

SEC_A = [   # cae hacia delante
    ("impacto", 150, IMPACTO),
    ("tambalea", 150, P(t=-6, h=10, brazo_n=(-20, 10), brazo_l=(-40, -10),
                        pierna_n=(35, 70, 90), pierna_l=(-5, 10, 90), trenza=(15, 20, 25),
                        lanza=("suelo", 36, 55))),
    ("rodillas ceden", 160, P(t=8, h=20, brazo_n=(15, 100), brazo_l=(10, 40),
                              pierna_n=(80, 5, 90), pierna_l=(15, -80, -90),
                              trenza=(-5, -5, 0), lanza=("suelo", 18, 89))),
    ("de rodillas", 200, P(t=20, h=40, brazo_n=(15, 10), brazo_l=(5, 0),
                           pierna_n=(85, 5, 90), pierna_l=(10, -85, -90),
                           trenza=(-5, -10, -15), lanza=("suelo", 18, 89))),
    ("se inclina", 160, P(t=48, h=55, brazo_n=(60, 85), brazo_l=(50, 75),
                          pierna_n=(80, 0, 90), pierna_l=(15, -80, -90),
                          trenza=(-10, -30, -50), lanza=("suelo", 18, 89))),
    ("cae sobre las manos", 140, P(t=78, h=65, brazo_n=(95, 95), brazo_l=(88, 90),
                                   pierna_n=(35, -60, -90), pierna_l=(30, -80, -90),
                                   trenza=(-40, -70, -85), lanza=("suelo", 18, 89))),
    ("tumbada", 200, P(t=89, h=72, brazo_n=(95, 95), brazo_l=(90, 92),
                       pierna_n=(-88, -92, -90), pierna_l=(-86, -90, -90),
                       trenza=(-80, -90, -90), lanza=("suelo", 18, 89))),
    ("quieta", 600, P(t=89, h=78, brazo_n=(100, 95), brazo_l=(92, 92),
                      pierna_n=(-90, -92, -80), pierna_l=(-88, -90, -80),
                      trenza=(-85, -90, -90), lanza=("suelo", 18, 89))),
]

SEC_B = [   # cae hacia atrás
    ("impacto", 150, P(t=-20, h=-20, brazo_n=(-40, -25), brazo_l=(-70, -55),
                       pierna_n=(12, 0, 90), pierna_l=(-20, -24, 90),
                       trenza=(25, 30, 35), lanza=("mano", -30))),
    ("pasos atrás", 150, P(t=-32, h=-30, brazo_n=(-80, -95), brazo_l=(-100, -115),
                           pierna_n=(-22, -10, 90), pierna_l=(22, 40, 90),
                           trenza=(35, 40, 45), lanza=("suelo", 18, 88))),
    ("pierde el equilibrio", 140, P(t=-55, h=-40, brazo_n=(-120, -135), brazo_l=(-100, -125),
                                    pierna_n=(40, 5, 90), pierna_l=(20, -5, 90),
                                    trenza=(40, 45, 50), lanza=("suelo", 18, 88))),
    ("cae sentada", 140, P(t=-78, h=-50, brazo_n=(-150, -165), brazo_l=(-130, -150),
                           pierna_n=(100, 25, 90), pierna_l=(88, 10, 90),
                           trenza=(60, 70, 80), lanza=("suelo", 18, 88))),
    ("tumbada", 220, P(t=-90, h=-62, brazo_n=(-155, -170), brazo_l=(-140, -160),
                       pierna_n=(115, 15, 90), pierna_l=(105, 5, 90),
                       trenza=(80, 90, 90), lanza=("suelo", 18, 88))),
    ("quieta", 600, P(t=-90, h=-70, brazo_n=(-150, -160), brazo_l=(-130, -150),
                      pierna_n=(95, 92, 150), pierna_l=(92, 90, 150),
                      trenza=(85, 90, 90), lanza=("suelo", 18, 88))),
]

SEC_C = [   # se apoya en la lanza, se arrodilla y se doblan
    ("impacto", 150, P(t=-14, h=-14, brazo_n=(-35, -20), brazo_l=(-60, -45),
                       pierna_n=(10, 0, 90), pierna_l=(-18, -22, 90),
                       trenza=(25, 30, 35), lanza=("mano", -25))),
    ("se apoya", 160, P(t=6, h=15, brazo_n=(40, 70), brazo_l=(25, 45),
                        pierna_n=(35, 70, 90), pierna_l=(-8, 8, 90),
                        trenza=(15, 20, 25), lanza=("planta", 10))),
    ("una rodilla", 180, P(t=12, h=28, brazo_n=(40, 75), brazo_l=(30, 60),
                           pierna_n=(80, 5, 90), pierna_l=(12, -80, -90),
                           trenza=(15, 25, 30), lanza=("planta", 8))),
    ("de rodillas", 220, P(t=22, h=42, brazo_n=(35, 70), brazo_l=(28, 60),
                           pierna_n=(82, 3, 90), pierna_l=(10, -85, -90),
                           trenza=(25, 35, 45), lanza=("planta", 6))),
    ("la cabeza cae", 240, P(t=32, h=58, brazo_n=(45, 85), brazo_l=(35, 70),
                             pierna_n=(82, 3, 90), pierna_l=(10, -85, -90),
                             trenza=(35, 50, 65), lanza=("planta", 4))),
    ("derrumbada", 600, P(t=42, h=68, brazo_n=(40, 95), brazo_l=(30, 80),
                          pierna_n=(82, 3, 90), pierna_l=(10, -85, -90),
                          trenza=(45, 65, 80), lanza=("planta", 2))),
]


# D: como C hasta quedar de rodillas; la lanza resbala y cae como en A.
SEC_D = SEC_C[:4] + [
    ("la lanza resbala", 170, P(t=34, h=55, brazo_n=(50, 95), brazo_l=(40, 85),
                                pierna_n=(82, 3, 90), pierna_l=(10, -85, -90),
                                trenza=(-5, -10, -15), lanza=("planta", 30))),
] + SEC_A[4:]


def secuencia(carpeta, nombre, sec):
    frames = [rgb(frame(p)) for _n, _ms, p in sec]
    gfx.png(os.path.join(carpeta, "muerte_%s.png" % nombre), hoja(frames), 4)
    # el GIF respeta la duración de cada frame repitiéndolo (a 50 ms por paso)
    rep = []
    for f, (_n, ms, _p) in zip(frames, sec):
        rep += [animar.escala(f, 5)] * max(1, ms // 50)
    animar.gif(os.path.join(carpeta, "muerte_%s.gif" % nombre), rep, 50)


def hoja(frames):
    filas = []
    for y in range(H):
        f = []
        for k, im in enumerate(frames):
            f += im[y] + ([FONDO] * 2 if k + 1 < len(frames) else [])
        filas.append(f)
    return filas


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    for n, s in (("A_cae_hacia_delante", SEC_A), ("B_cae_hacia_atras", SEC_B),
                 ("C_se_apoya_en_la_lanza", SEC_C),
                 ("D_se_apoya_y_cae", SEC_D)):
        secuencia(carpeta, n, s)
    print("ok", carpeta)


if __name__ == "__main__":
    main(sys.argv[1])
