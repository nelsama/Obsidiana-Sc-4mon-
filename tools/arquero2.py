"""Propuesta: el arquero de las cornisas del mundo 2 (2026-12-06). No se usa en el build.

Uso: python tools/arquero2.py [carpeta]

De la escolta del General, como el carcelero y el portador de antorcha: las
mismas 4 paletas de sprite por celda y las mismas piernas por esqueleto
(tools/carcelero.py), aquí en una pose fija: rodilla en tierra, porque
dispara apostado en las cornisas y los nichos del templo. Silueta propia:
yelmo de bronce con una cresta alta en peineta, jubón de cuero, capa corta
carmesí y aljaba a la espalda.

Los dos brazos son un esqueleto con cinemática inversa: la mano del arco
sigue la dirección de tiro y la de la cuerda tira hasta la mejilla según la
tensión; el arco se curva con ella y la cuerda sale de las puntas a la mano.
Tira en horizontal y en diagonal hacia abajo (desde lo alto, hacia Yara).

Animaciones: QUIETO (2), APUNTA (3) y SUELTA (2) en horizontal, APUNTA_ABAJO
(3) y SUELTA_ABAJO (1), HERIDO (1). Flechas: horizontal (16x8) y diagonal (8x8).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import carcelero as C  # noqa: E402
import gfx  # noqa: E402

W, H = C.W, C.H
cap, punto = C.cap, C.punto
RODILLA = ((72, 100, 0), (14, 104, 150))         # cercana: pie delante; lejana: rodilla en el suelo
# (espinillas más cortas y la lejana con la rodilla adelantada: así el pie, que antes se salía
# por la izquierda de los 16 px, cabe; las botas, de cuero y no de hierro)


def ik(a, obj, l1, l2, codo_abajo=True):
    """Codo de un brazo de dos huesos que lleva la mano a obj (o lo más cerca)."""
    dx, dy = obj[0] - a[0], obj[1] - a[1]
    d = max(.1, min(l1 + l2 - .01, math.hypot(dx, dy)))
    base = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    ang = math.acos(max(-1, min(1, c)))
    s = 1 if codo_abajo else -1
    codo = (a[0] + l1 * math.cos(base + s * ang), a[1] + l1 * math.sin(base + s * ang))
    mano = (a[0] + d * math.cos(base), a[1] + d * math.sin(base))
    return codo, mano


def frame(tiro=90, tension=0.0, arco_bajo=False, vibra=0, flecha=True, lean=4, cab=0, respira=0):
    L = C.Lienzo()
    cy = C.piernas(L, pose_p=RODILLA, tela="r", greba="l", esp=6.2)
    rl = math.radians(lean)
    pelv = (7.0, cy)
    hombro = (pelv[0] + 7.6 * math.sin(rl), pelv[1] - 7.6 * math.cos(rl) + respira)
    rc = math.radians(lean + cab)
    cabz = (hombro[0] + 1.0 + 5.4 * math.sin(rc), hombro[1] - 5.6 * math.cos(rc))
    # --- aljaba a la espalda con las plumas asomando
    L.mat = "l"
    a, b = (hombro[0] - 4.2, hombro[1] - 3.2), (pelv[0] - 4.0, pelv[1] - 2)
    L.parte(lambda x, y: cap(x, y, a, b, 1.6, 1.4), "2", luz=False)
    L.mat = "i"
    for k in range(3):
        L.px(a[0] - 1 + k, a[1] - 2 - (k % 2), "3")
    # --- capa corta carmesí por detrás
    L.mat = "r"
    L.parte(lambda x, y: cap(x, y, (hombro[0] - 1.5, hombro[1]), (pelv[0] - 3.5, pelv[1] - 1), 2.4, 3.2), "2", luz=False)
    # --- jubón de cuero, cinturón
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, pelv, hombro, 3.0, 3.6)
            or cap(x, y, (pelv[0], pelv[1]), (pelv[0] + .5, pelv[1] + 1.5), 3.0, 3.2))
    for x in range(16):
        y = int(pelv[1]) - 1
        if L.g[y][x] in "23":
            L.g[y][x] = "1"
    # --- dirección de tiro y el arco
    dirx, diry = math.sin(math.radians(tiro)), math.cos(math.radians(tiro))
    hb = (hombro[0] + 1.0, hombro[1] + 1.2)
    if arco_bajo:
        obj_arco = (hb[0] + 4.5, hb[1] + 5.5)
    else:
        obj_arco = (hb[0] + 7.6 * dirx, hb[1] + 7.6 * diry)
    codo_b, mano_b = ik(hb, obj_arco, 4.2, 3.8, codo_abajo=False)
    # la mano de la cuerda: de delante (encocha) a la mejilla (tensado)
    mejilla = (cabz[0] + .5 - 1.2 * dirx, cabz[1] + 2.2 - 1.2 * diry)
    encocha = (mano_b[0] - 2.5 * dirx, mano_b[1] - 2.5 * diry)
    t = tension
    obj_c = (encocha[0] + (mejilla[0] - encocha[0]) * t, encocha[1] + (mejilla[1] - encocha[1]) * t)
    if arco_bajo:
        obj_c = (hb[0] + 1.5, hb[1] + 6)
    codo_c, mano_c = ik((hombro[0] + .2, hombro[1] + 1.4), obj_c, 4.2, 3.8, codo_abajo=True)
    # el arco: perpendicular al tiro, se curva hacia atrás con la tensión
    px_, py_ = -diry, dirx                        # perpendicular (arriba del arco si tiro = 90)
    if arco_bajo:
        px_, py_ = -.55, .8
        dirx, diry = .8, .55
    curva = 1.5 + 2.2 * t
    pts = []
    for k in range(-7, 8):
        u = k / 7
        off = curva * (1 - u * u) - 1.2 * abs(u) ** 3     # las puntas se doblan hacia delante (recurvo)
        pts.append((mano_b[0] + px_ * k + dirx * off, mano_b[1] + py_ * k + diry * off))
    L.mat = "l"
    for p0, p1 in zip(pts, pts[1:]):
        L.parte(lambda x, y: cap(x, y, p0, p1, .75), "2", luz=False, contorno=False)
    for p_ in (pts[0], pts[-1]):
        L.px(p_[0], p_[1], "1")
    # la cuerda: de punta a punta, por la mano si tensa; vibra al soltar
    nudo = mano_c if t > 0 and not arco_bajo else (
        (pts[0][0] + pts[-1][0]) / 2 + vibra * dirx * .8, (pts[0][1] + pts[-1][1]) / 2 + vibra * diry * .8)
    for extremo in (pts[0], pts[-1]):
        n = 12
        for k in range(n + 1):
            L.mat = "l"
            L.px(extremo[0] + (nudo[0] - extremo[0]) * k / n, extremo[1] + (nudo[1] - extremo[1]) * k / n, "3")
    # la flecha montada: del nudo hacia delante, punta de hierro
    if flecha and not arco_bajo:
        largo = 11
        cola = (nudo[0] - 1.0 * dirx, nudo[1] - 1.0 * diry)
        punta = (cola[0] + largo * dirx, cola[1] + largo * diry)
        n = 16
        for k in range(n + 1):
            L.mat = "l"
            L.px(cola[0] + (punta[0] - cola[0]) * k / n, cola[1] + (punta[1] - cola[1]) * k / n, "2")
        L.mat = "i"
        L.px(punta[0], punta[1], "3")
        L.px(punta[0] - dirx, punta[1] - diry, "2")
        L.mat = "r"                              # las plumas, carmesí
        L.px(cola[0] - px_, cola[1] - py_, "3")
        L.px(cola[0] + px_, cola[1] + py_, "3")
    # --- brazo del arco (de atrás en el cuerpo, pero delante del torso aquí)
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, hb, codo_b, 1.4, 1.2) or cap(x, y, codo_b, mano_b, 1.2, 1.1), "2", luz=False)
    L.parte(lambda x, y: math.hypot(x - mano_b[0], y - mano_b[1]) < 1.4, "1", luz=False)
    # --- yelmo de bronce: cubrenuca de cuero y cresta maciza que sube y se curva
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, (cabz[0] - 2.2, cabz[1]), (cabz[0] - 2.8, cabz[1] + 3.4), 1.5, 1.7), "2", luz=False)
    L.mat = "b"
    L.parte(lambda x, y: math.hypot((x - cabz[0]) / 3.0, (y - cabz[1]) / 3.3) < 1)
    m = L.parte(lambda x, y: cap(x, y, (cabz[0] - 2.4, cabz[1] - 2.0), (cabz[0] - 1.0, cabz[1] - 5.6), 1.1, 1.3)
                or cap(x, y, (cabz[0] - 1.0, cabz[1] - 5.6), (cabz[0] + 1.6, cabz[1] - 5.0), 1.3, .9), "2", luz=True, contorno=False)
    for y in range(H):                           # contorno sólo por detrás y arriba
        for x in range(1, W - 1):
            if m[y][x] and (not m[y][x - 1] or y > 0 and not m[y - 1][x] and x < cabz[0] - 1):
                L.g[y][x] = "1" if not m[y][x - 1] else "3"
    cx, cyy = int(cabz[0]), int(cabz[1])
    for x in range(cx + 1, cx + 4):              # la ranura de los ojos
        if L.g[cyy][x] != ".":
            L.g[cyy][x] = "1"
    L.g[cyy + 1][cx + 1] = "1"                   # la nariz
    # --- brazo de la cuerda, delante de todo
    L.mat = "l"
    hc = (hombro[0] + .2, hombro[1] + 1.4)
    L.parte(lambda x, y: cap(x, y, hc, codo_c, 1.6, 1.4))
    L.mat = "i"
    L.parte(lambda x, y: cap(x, y, codo_c, mano_c, 1.4, 1.3), "2", luz=False)   # brazal de hierro
    L.mat = "l"
    L.parte(lambda x, y: math.hypot(x - mano_c[0], y - mano_c[1]) < 1.4, "1", luz=False)
    # retoques del pie delantero (a mano, sobre la rejilla de 16x40): un píxel suelto a su
    # izquierda, fuera; el pie baja 2 filas (a ras del suelo de la pierna arrodillada) y la
    # bota es rectangular, de 4 columnas por 5 filas, con la caña acortada
    L.g[35][11] = "."
    for y in (37, 38):
        for x in range(12, 16):
            if L.g[36][x] == "1":
                L.g[y][x] = "1"
                L.m[y][x] = "l"
    for y in (36, 37, 38):
        L.g[y][12], L.m[y][12] = "1", "l"
    for y in (32, 33):
        for x in range(12, 16):
            L.g[y][x], L.m[y][x] = L.g[31][x], L.m[31][x]
    f = C.Cuadro("".join(r) for r in L.g)
    f.m = L.m
    return f


def flecha(diag):
    L = C.Lienzo()
    if diag:
        a, b, n = (1, 1), (7, 7), 12
        dx, dy = 1, 1
    else:
        a, b, n = (1, 4), (15, 4), 28
        dx, dy = 1, 0
    for k in range(n + 1):
        L.mat = "l"
        L.px(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n, "2")
    L.mat = "i"
    L.px(b[0], b[1], "3")
    L.px(b[0] - dx, b[1] - dy, "3")
    L.mat = "r"
    L.px(a[0] + dy, a[1] - dx, "3")
    L.px(a[0] - dy + (1 if diag else 0), a[1] + dx, "3")
    w = 8 if diag else 16
    f = C.Cuadro("".join(r[:w]) for r in L.g[:8])
    f.m = [r[:w] for r in L.m[:8]]
    return f


def animaciones():
    an = {}
    an["QUIETO"] = [frame(arco_bajo=True, flecha=False), frame(arco_bajo=True, flecha=False, respira=1)]
    an["APUNTA"] = [frame(90, .15), frame(90, .6), frame(90, 1.0)]
    an["SUELTA"] = [frame(90, 0, vibra=2, flecha=False, lean=2), frame(90, 0, vibra=-1, flecha=False)]
    an["APUNTA_ABAJO"] = [frame(58, .15, lean=10, cab=8), frame(58, .6, lean=12, cab=10), frame(58, 1.0, lean=12, cab=10)]
    an["SUELTA_ABAJO"] = [frame(58, 0, vibra=2, flecha=False, lean=10, cab=8)]
    an["HERIDO"] = [frame(arco_bajo=True, flecha=False, lean=-16, cab=-14)]
    return an


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    an = animaciones()
    hoja = []
    for fr in an.values():
        hoja += C.tira(fr, ancho=32)
    w = max(len(r) for r in hoja)
    hoja = [r + [gfx.rgb(C.FONDO)] * (w - len(r)) for r in hoja]
    gfx.png(os.path.join(carpeta, "arquero2_hoja.png"), hoja, 5)
    tiro = an["QUIETO"] + an["APUNTA"] + [an["APUNTA"][2]] * 2 + an["SUELTA"] + an["QUIETO"]
    animar.gif(os.path.join(carpeta, "arquero2_tira.gif"), [animar.escala(C.a_rgb(f), 6) for f in tiro], 140)
    abajo = an["QUIETO"][:1] + an["APUNTA_ABAJO"] + [an["APUNTA_ABAJO"][2]] * 2 + an["SUELTA_ABAJO"] * 2 + an["QUIETO"][:1]
    animar.gif(os.path.join(carpeta, "arquero2_abajo.gif"), [animar.escala(C.a_rgb(f), 6) for f in abajo], 140)
    fl = [flecha(False), flecha(True)]
    pr = set()
    for f in fl:
        for tx in range(0, len(f[0]), 8):
            pr.add(tuple(r[tx:tx + 8] for r in f))
    cuerpo = set()
    for fr in an.values():
        cuerpo |= C.patrones(fr)
    print("arquero: %d cuadros, %d patrones; flechas: %d"
          % (sum(len(v) for v in an.values()), len(cuerpo), len(pr)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/arquero")
