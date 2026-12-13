"""Propuesta: el General con esqueleto y artes marciales (2026-12-12). No se
usa en el build.

Uso: python tools/general_rig.py carpeta

El General se arma con piezas (muslos, espinillas con bota, brazos, antebrazos
con mano, torso con hombreras, cabeza y la Lanza) que cuelgan de un esqueleto:
una pose es un puñado de ángulos (grados) y la altura del salto. Cada pieza se
dibuja una vez, ya sombreada, y se gira por vecino más próximo (el hardware no
gira sprites: en el juego cada pose sale ya girada y troceada en patrones).
Los pies se apoyan solos en el suelo salvo en el aire.

Ángulos: miembros, 0 = hacia abajo y positivo = hacia delante (mira a la
derecha en el dibujo); torso, cabeza y Lanza, 0 = hacia arriba, positivo =
hacia delante.

Escribe general_poses.png (poses clave con los sprites de cada una) y
general_marciales.gif (los movimientos, interpolados).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_general as pg  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

W, H = 80, 92
SUELO = 86
CX = 34


# --- Piezas: se dibujan una vez, sombreadas, con el pivote en (0, 0) ---------
def hornea(dibuja, ox=20, oy=30):
    L = pg.Lienzo()
    dibuja(L, ox, oy)
    return {(x - ox, y - oy): c for y in range(pg.CH) for x in range(pg.CW)
            if (c := L.g[y][x]) is not None}


def R(ox, oy, x0, y0, x1, y1):
    return pg.rect(x0 + ox, y0 + oy, x1 + ox, y1 + oy)


def E(ox, oy, cx, cy, rx, ry):
    return pg.elipse(cx + ox, cy + oy, rx, ry)


def P(ox, oy, pts):
    return pg.poly([(a + ox, b + oy) for a, b in pts])


def p_muslo(L, ox, oy):
    L.forma(R(ox, oy, -3, 0, 3, 11), pg.ACERO)
    L.forma(R(ox, oy, -3, 0, 3, 1), pg.OROG, bisel=False)


def p_espinilla(L, ox, oy):
    L.forma(R(ox, oy, -2, 0, 3, 8), pg.ACERO)
    L.forma(E(ox, oy, 0, 0, 3, 3), pg.OROG)
    L.forma(E(ox, oy, 0, 0, 1.4, 1.4), pg.ACERO)
    L.forma(P(ox, oy, [(-3, 7), (5, 7), (6, 10), (-3, 10)]), pg.OROG)


def p_brazo(L, ox, oy):
    L.forma(R(ox, oy, -2, 0, 3, 7), pg.ACERO)


def p_antebrazo(L, ox, oy):
    L.forma(R(ox, oy, -2, 0, 2, 7), pg.ACERO)
    L.forma(R(ox, oy, -2, 1, 2, 2), pg.OROG, bisel=False)
    L.forma(R(ox, oy, -2, 7, 2, 10), pg.TEZ)


def p_antebrazo_fuego(L, ox, oy):
    p_antebrazo(L, ox, oy)
    L.forma(R(ox, oy, -1, 8, 1, 10), (0xF90, 0xFC3, 0xFF8), bisel=False)


def p_torso(L, ox, oy):
    L.forma(P(ox, oy, [(-7, -16), (7, -16), (6, -3), (-6, -3)]), pg.ROJO_)
    L.forma(R(ox, oy, -1, -15, 1, -4), pg.OROG, bisel=False)
    L.forma(R(ox, oy, -6, -11, 6, -10), pg.OROG, bisel=False)
    L.forma(R(ox, oy, -7, -4, 7, 0), pg.ROJO_)
    L.forma(R(ox, oy, -7, -4, 7, -3), pg.OROG, bisel=False)
    L.forma(R(ox, oy, -2, -4, 2, 0), pg.OROG)
    L.forma(R(ox, oy, -4, -19, 4, -16), pg.ACERO)
    for cx in (-9, 9):
        L.forma(E(ox, oy, cx, -15, 4.6, 3.6), pg.OROG)
        L.forma(E(ox, oy, cx, -15, 2.8, 2), pg.ACERO)


def p_falda(L, ox, oy):
    L.forma(P(ox, oy, [(-3, 0), (3, 0), (2, 11), (0.5, 8), (-0.5, 11)]), pg.ROJO_)


# La cabeza de PERFIL (mira a la derecha), pivote en el cuello: moño, cuerno de
# media luna, yelmo con banda y el medallón de la frente, ceja, ojo con brasa,
# nariz que sobresale, boca y barbilla en punta; la oreja en punta asoma por
# detrás. La silueta es un polígono y el sombreado sale del borde.
def p_cabeza(L, ox, oy):
    def Pt(pts):
        return pg.poly([(x - 8 + ox, y - 16 + oy) for x, y in pts])

    def pt(x, y, c):
        L.punto(x - 8 + ox, y - 16 + oy, c)
    L.forma(Pt([(5, 0), (9, 0), (10, 3), (4, 3)]), (0x112, 0x334, 0x667))              # moño
    L.forma(Pt([(3, 5), (5, 3), (11, 3), (12, 6), (12, 8), (14, 8), (13, 9), (16, 11),
                (14, 12), (15, 13), (14, 14), (13, 16), (8, 16), (5, 14), (3, 10)]), pg.OROG)
    L.forma(Pt([(10, 3), (11, 0), (14, 0), (12, 3)]), pg.OROG)                          # cuerno
    L.forma(Pt([(1, 8), (4, 8), (4, 11), (0, 10)]), pg.OROG)                            # oreja
    for x in range(3, 7):                                                               # banda sólo atrás, en el borde del yelmo
        pt(x, 6, pg.OROG[0])
    for (x, y) in ((9, 4), (10, 4), (8, 5), (11, 5), (9, 6), (10, 6)):                  # medallón redondo
        pt(x, y, pg.OROG[0])
    for (x, y) in ((9, 5), (10, 5)):
        pt(x, y, pg.OROG[2])
    for x in (9, 10, 11, 12):                                                           # ceja y ojo
        pt(x, 8, 0x100)
    pt(11, 9, 0x100)
    pt(12, 9, 0xFD8)
    for y in (10, 11):                                                                  # nariz
        pt(13, y, pg.OROG[0])
    for x in (10, 11, 12, 13):                                                          # boca
        pt(x, 13, 0x100)
    pt(9, 11, pg.OROG[0])                                                               # rejilla de la mejilla
    pt(7, 12, pg.OROG[0])
    pt(8, 14, pg.OROG[0])


def p_lanza(L, ox, oy):
    L.forma(R(ox, oy, -1, -28, 1, 16), pg.MADERA)
    L.forma(R(ox, oy, -2, -2, 2, -1), pg.OROG, bisel=False)
    L.forma(P(ox, oy, [(-2, -26), (1, -34), (4, -42), (0, -48), (-3, -40)]), pg.NEGRO)
    for y in (-30, -35, -40):
        L.punto(ox - 1, oy + y, pg.NEGRO[2])


PIEZAS = {n: hornea(f) for n, f in (
    ("muslo", p_muslo), ("espinilla", p_espinilla), ("brazo", p_brazo),
    ("antebrazo", p_antebrazo), ("fuego", p_antebrazo_fuego), ("torso", p_torso),
    ("falda", p_falda), ("cabeza", p_cabeza), ("lanza", p_lanza))}


# --- Dibujo con giro ----------------------------------------------------------
class Img:
    def __init__(self):
        self.g = [[None] * W for _ in range(H)]

    def pieza(self, nombre, px, py, theta_deg):
        parte = PIEZAS[nombre]
        t = math.radians(theta_deg)
        c, s = math.cos(t), math.sin(t)
        r = max(math.hypot(x, y) for x, y in parte) + 2
        for Y in range(int(py - r), int(py + r) + 1):
            for X in range(int(px - r), int(px + r) + 1):
                dx, dy = X + .5 - px, Y + .5 - py
                lx = dx * c + dy * s                   # giro inverso
                ly = -dx * s + dy * c
                col = parte.get((math.floor(lx), math.floor(ly)))
                if col is not None and 0 <= X < W and 0 <= Y < H:
                    self.g[Y][X] = col

    def contorno(self):
        n = [f[:] for f in self.g]
        for y in range(H):
            for x in range(W):
                if self.g[y][x] is None:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        xx, yy = x + dx, y + dy
                        if 0 <= xx < W and 0 <= yy < H and self.g[yy][xx] is not None:
                            n[y][x] = pg.CONTORNO
                            break
        self.g = n


def dir_miembro(a):
    r = math.radians(a)
    return math.sin(r), math.cos(r)


def dir_arriba(a):
    r = math.radians(a)
    return math.sin(r), -math.cos(r)


def pose_img(p, dy_fijo=None):
    """Dibuja una pose (diccionario de ángulos) y devuelve (Img, dy)."""
    def una(dy):
        im = Img()
        hx, hy = CX, 40 + dy
        # piernas (trasera B, delantera A)
        pies = []
        for lado, (a_m, a_e) in ((-1, (p["mB"], p["eB"])), (1, (p["mA"], p["eA"]))):
            kx, ky = hx + 4 * lado, hy
            vx, vy = dir_miembro(a_m)
            rx, ry = kx + vx * 10.5, ky + vy * 10.5
            im.pieza("muslo", kx, ky, -a_m)
            im.pieza("espinilla", rx, ry, -a_e)
            ex, ey = dir_miembro(a_e)
            pies.append(ry + ey * 10 + 1)
        # falda y torso
        im.pieza("falda", hx, hy, p["torso"] * .5)
        im.pieza("torso", hx, hy, p["torso"])
        ux, uy = dir_arriba(p["torso"])
        px_, py_ = -uy, ux                              # perpendicular (hacia delante)
        sh = []
        for lado in (-1, 1):
            sh.append((hx + ux * 15 + px_ * 9 * lado, hy + uy * 15 + py_ * 9 * lado))
        manos = {}
        dibuja_brazo(im, p, sh[0][0], sh[0][1], p["uB"], p["fB"], manos, -1)
        # cabeza
        hxp, hyp = hx + ux * 17, hy + uy * 17
        im.pieza("cabeza", hxp, hyp, p["cabeza"] + p["torso"] * .5)
        if p.get("lanza") is not None:
            gx, gy = manos["B"]
            im.pieza("lanza", gx, gy, p["lanza"])
        dibuja_brazo(im, p, sh[1][0], sh[1][1], p["uA"], p["fA"], manos, 1)
        return im, max(pies)
    im, pie = una(0)
    dy = (SUELO - p.get("aire", 0)) - pie if dy_fijo is None else dy_fijo
    im, _ = una(dy)
    im.contorno()
    return im, dy


def dibuja_brazo(im, p, sx, sy, ua, fa, manos, lado):
    vx, vy = dir_miembro(ua)
    ex, ey = sx + vx * 6, sy + vy * 6
    im.pieza("brazo", sx, sy, -ua)
    fv = dir_miembro(fa)
    im.pieza("fuego" if (p.get("fuego") and lado == 1) else "antebrazo", ex, ey, -fa)
    manos["A" if lado == 1 else "B"] = (ex + fv[0] * 8.5, ey + fv[1] * 8.5)


# --- Poses clave (ángulos en grados) --------------------------------------------
def pose(**k):
    base = dict(torso=0, cabeza=0, mA=0, eA=0, mB=0, eB=0, uA=0, fA=0, uB=0, fB=0,
                lanza=None, aire=0, fuego=False)
    base.update(k)
    return base


POSES = {
    "guardia":   pose(torso=10, cabeza=-6, mA=34, eA=2, mB=-26, eB=-6, uA=48, fA=100, uB=32, fB=96, lanza=66),
    "respira":   pose(torso=12, cabeza=-4, mA=36, eA=4, mB=-28, eB=-8, uA=52, fA=104, uB=36, fB=100, lanza=70),
    "carga":     pose(torso=-14, cabeza=8, mA=22, eA=-6, mB=-44, eB=-16, uA=-62, fA=-30, uB=-48, fB=-40, lanza=100),
    "estocada":  pose(torso=26, cabeza=-8, mA=62, eA=2, mB=-52, eB=-24, uA=84, fA=92, uB=70, fB=88, lanza=88),
    "barrido_1": pose(torso=-22, cabeza=10, mA=28, eA=0, mB=-40, eB=-14, uA=-30, fA=-10, uB=-40, fB=-20, lanza=-36),
    "barrido_2": pose(torso=22, cabeza=-6, mA=50, eA=0, mB=-48, eB=-20, uA=70, fA=110, uB=60, fB=100, lanza=122),
    "barrido_3": pose(torso=34, cabeza=-10, mA=58, eA=4, mB=-52, eB=-22, uA=90, fA=120, uB=80, fB=110, lanza=150),
    "patada_1":  pose(torso=-12, cabeza=0, mA=78, eA=8, mB=-6, eB=16, uA=-30, fA=-60, uB=36, fB=150, aire=16),
    "patada_2":  pose(torso=-36, cabeza=8, mA=86, eA=90, mB=18, eB=-48, uA=-44, fA=-84, uB=40, fB=154, aire=32),
    "patada_3":  pose(torso=-14, cabeza=2, mA=50, eA=40, mB=-14, eB=14, uA=-20, fA=-50, uB=30, fB=140, aire=12),
    "puno":      pose(torso=22, cabeza=-8, mA=50, eA=0, mB=-44, eB=-16, uA=88, fA=90, uB=-24, fB=120, fuego=True),
    "aturdido":  pose(torso=22, cabeza=28, mA=24, eA=-12, mB=-16, eB=14, uA=12, fA=6, uB=-6, fB=2),
    "desarmado": pose(torso=8, cabeza=-4, mA=30, eA=0, mB=-24, eB=-4, uA=26, fA=128, uB=-18, fB=122),
}


def interpola(a, b, t):
    t = t * t * (3 - 2 * t)
    out = {}
    for k in a:
        if isinstance(a[k], (int, float)) and not isinstance(a[k], bool) and isinstance(b[k], (int, float)):
            out[k] = a[k] + (b[k] - a[k]) * t
        else:
            out[k] = b[k] if t > .5 else a[k]
    if a["lanza"] is None or b["lanza"] is None:
        out["lanza"] = b["lanza"] if t > .5 else a["lanza"]
    return out


MOVIMIENTOS = (
    ("GUARDIA", ("guardia", "respira", "guardia", "respira", "guardia")),
    ("ESTOCADA FUERTE", ("guardia", "carga", "carga", "estocada", "estocada", "guardia")),
    ("BARRIDO DE LANZA", ("guardia", "barrido_1", "barrido_2", "barrido_3", "guardia")),
    ("PATADA VOLADORA", ("desarmado", "patada_1", "patada_2", "patada_2", "patada_3", "desarmado")),
    ("PUNO DE FUEGO", ("desarmado", "puno", "puno", "desarmado")),
    ("ATURDIDO", ("desarmado", "aturdido", "desarmado", "aturdido", "desarmado")),
)


def cuadros():
    out = []
    for nombre, claves in MOVIMIENTOS:
        for a, b in zip(claves, claves[1:]):
            for k in range(6):
                out.append((nombre, interpola(POSES[a], POSES[b], k / 6)))
        out.append((nombre, POSES[claves[-1]]))
    return out


def sprites(im):
    """Mínimo de sprites de 8x8 que cubren la pose, probando los 64 desfases."""
    mejor = 999
    for oy in range(8):
        for ox in range(8):
            t = set()
            for y in range(H):
                for x in range(W):
                    if im.g[y][x] is not None:
                        t.add(((x + ox) // 8, (y + oy) // 8))
            mejor = min(mejor, len(t))
    return mejor


def lienzo_pose(im, fondo=0xBCC):
    img = pm.lienzo(W, H, fondo)
    for y in range(H):
        for x in range(W):
            if im.g[y][x] is not None:
                img[y][x] = gfx.rgb(im.g[y][x]) if isinstance(im.g[y][x], int) else im.g[y][x]
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    ims = {n: pose_img(p)[0] for n, p in POSES.items()}
    cols = 6
    filas = (len(POSES) + cols - 1) // cols
    img = pm.lienzo(cols * (W + 2) + 2, filas * (H + 14) + 2, 0xBCC)
    peor = 0
    for i, (n, im) in enumerate(ims.items()):
        x0, y0 = 2 + (i % cols) * (W + 2), 2 + (i // cols) * (H + 14)
        sp = sprites(im)
        peor = max(peor, sp)
        pj.etiqueta(img, x0, y0, "%s %d" % (n[:7].upper(), sp), 0x000)
        for y in range(H):
            for x in range(W):
                if im.g[y][x] is not None:
                    img[y0 + 10 + y][x0 + x] = gfx.rgb(im.g[y][x])
    gfx.png(os.path.join(carpeta, "general_poses.png"), img, 3)
    cab = pm.lienzo(40, 22, 0xBCC)
    for (x, y), c in PIEZAS["cabeza"].items():
        cab[y + 17][x + 12] = gfx.rgb(c)
    gfx.png(os.path.join(carpeta, "general_perfil.png"), cab, 16)
    print("peor pose: %d sprites" % peor)
    frames = []
    for nombre, p in cuadros():
        im, _ = pose_img(p)
        f = pm.lienzo(W + 40, H + 14, 0xBCC)
        pj.etiqueta(f, 2, 1, nombre, 0x000)
        for y in range(H):
            for x in range(W):
                if im.g[y][x] is not None:
                    f[12 + y][20 + x] = gfx.rgb(im.g[y][x])
        for x in range(W + 40):
            f[H + 12][x] = gfx.rgb(0x877)
        frames.append(animar.escala(f, 2))
    animar.gif(os.path.join(carpeta, "general_marciales.gif"), frames, 90)
    print("listo", len(frames), "cuadros")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_general")
