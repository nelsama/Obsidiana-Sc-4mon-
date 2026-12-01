"""Yara trepando por la liana, vista de espaldas: ciclo de 4 frames mano sobre
mano (propuesta del 2026-11-30, en lugar de alternar el espejo del único
dibujo de trepar de perfil).

Uso: python tools/trepar.py salida.txt

Todo con un esqueleto sencillo: cabeza (el pelo) y espalda fijas; brazos de
dos huesos con el codo hacia fuera; piernas de cadera, rodilla y tobillo. La
mano que agarra se queda en su sitio de la liana: como Yara sube 4 px por
frame, en el marco baja 4 px por frame (arriba, a media altura, al hombro);
mientras, la otra sube despegada de la liana y la agarra arriba. La rodilla
contraria a la mano de arriba sube con el pie contra la liana.

Escribe las partes ESPALDA, BRAZOS_k, PIERNAS_k y LIANA, y las animaciones
TREPAR (con la liana, para las propuestas) y TREPAR_YARA (la del juego:
gfx/yara_frames.txt), para tools/animar.py (marco de 24x32, la liana en el
centro, x 11-12: en el sprite, columnas 7-8, sobre la liana del metatile).
Aprobada el 2026-11-30, frente a una versión de perfil.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piernas as P  # noqa: E402

W, H = 24, 32
CX = 12.0                       # centro: la liana
BRAZO, ANTEBRAZO = 4.6, 4.6
HOMBROS = ((8.6, 11.3), (15.4, 11.3))
# Mano izquierda y derecha (de la pantalla) en cada frame: (altura, agarra)
ALTO, MEDIO, BAJO = 1.5, 5.5, 9.5
MANOS = [((ALTO, True), (BAJO, True)),
         ((MEDIO, True), (MEDIO, False)),
         ((BAJO, True), (ALTO, True)),
         ((MEDIO, False), (MEDIO, True))]
# Piernas: (rodilla, tobillo) relativos a la cadera, en px (x hacia fuera)
ESTIRADA = ((0.2, 5.0), (0.6, 9.3))
SUBIDA = ((-1.6, 1.8), (1.0, 5.6))     # rodilla arriba, el pie hacia la liana
MEDIA = ((-0.8, 3.6), (0.6, 7.6))
PIERNAS = [(ESTIRADA, SUBIDA), (MEDIA, MEDIA), (SUBIDA, ESTIRADA), (MEDIA, MEDIA)]
CADERAS = ((9.9, 21.0), (14.1, 21.0))


def vacio():
    return [["."] * W for _ in range(H)]


def pinta_segs(g, segs, tinta_fn):
    for y in range(H):
        for x in range(W):
            px, py = x + 0.5, y + 0.5
            for k, (a, b, ra, rb) in enumerate(segs):
                d, t, lado = P.dist_seg(px, py, a, b)
                r = ra + (rb - ra) * t
                if d <= r:
                    c = tinta_fn(k, t, d, r, px, py)
                    if c:
                        g[y][x] = c


def cabeza(g):
    """La cabeza de espaldas: todo pelo."""
    for y in range(H):
        for x in range(W):
            if ((x + 0.5 - CX) / 3.4) ** 2 + ((y + 0.5 - 6.2) / 3.6) ** 2 <= 1:
                g[y][x] = "1"


def espalda():
    """Cuello, espalda con la tira del bikini y la braguita (la cabeza y la
    trenza van aparte, en TRENZA_ESPALDA: son pelo, y así se pueden pintar con
    su color)."""
    g = vacio()
    for y in range(H):
        for x in range(W):
            px, py = x + 0.5, y + 0.5
            if ((px - CX) / 3.4) ** 2 + ((py - 6.2) / 3.6) ** 2 <= 1:          # (la cabeza)
                continue
            elif 9 <= y <= 10 and 11 <= x <= 12:                                 # cuello
                g[y][x] = "2"
            elif 10 <= y <= 18:                                                  # espalda
                media = 4.0 if y <= 15 else 3.0 if y <= 17 else 3.3
                if y == 10:
                    media = 3.5
                if abs(px - CX) <= media:
                    g[y][x] = "2" if px - CX > media - 1.6 or px - CX < -media + 0.6 else "3"
                    if y == 13:                                                  # tira del bikini
                        g[y][x] = "1"
            elif 19 <= y <= 21 and abs(px - CX) <= 3.8 - (y - 19) * 0.4:        # braguita
                g[y][x] = "1"
    return ["".join(f) for f in g]


def trenza_espalda():
    """La cabeza y la trenza que baja por la espalda."""
    g = vacio()
    cabeza(g)
    for y in range(9, 17):
        x = 11 + (y % 2)
        g[y][x] = "1"
        g[y][x + (1 if y % 2 == 0 else -1)] = "1"
    return ["".join(f) for f in g]


def codo(hombro, mano, lado):
    hx, hy = hombro
    dx, dy = mano[0] - hx, mano[1] - hy
    d = min(math.hypot(dx, dy), BRAZO + ANTEBRAZO - 0.01)
    a = math.atan2(dy, dx)
    c = (BRAZO ** 2 + d ** 2 - ANTEBRAZO ** 2) / (2 * BRAZO * d)
    b = math.acos(max(-1.0, min(1.0, c)))
    op = [(hx + BRAZO * math.cos(a + s * b), hy + BRAZO * math.sin(a + s * b)) for s in (1, -1)]
    return min(op, key=lambda p: p[0] * lado)          # el codo hacia fuera


def brazos(k):
    g = vacio()
    for lado, hombro, (y, agarra) in ((-1, HOMBROS[0], MANOS[k][0]), (1, HOMBROS[1], MANOS[k][1])):
        x = CX + lado * (1.6 if agarra else 3.4)
        mano = (x, y)
        c = codo(hombro, mano, -lado)

        def tinta(i, t, d, r, px, py, lado=lado):
            return "2" if (px - CX) * lado > 0 and d > r - 0.8 else "3"
        pinta_segs(g, [(hombro, c, 1.25, 1.0), (c, mano, 1.0, 0.9)], tinta)
        for yy in range(H):
            for xx in range(W):
                if math.hypot(xx + 0.5 - mano[0], yy + 0.5 - mano[1]) <= 1.25:
                    g[yy][xx] = "3"
    return ["".join(f) for f in g]


def piernas(k):
    g = vacio()
    for lado, cadera, (rod, tob) in ((-1, CADERAS[0], PIERNAS[k][0]), (1, CADERAS[1], PIERNAS[k][1])):
        r = (cadera[0] - lado * rod[0], cadera[1] + rod[1])
        t = (cadera[0] - lado * tob[0], cadera[1] + tob[1])
        pie = (t[0], t[1] + 1.6)

        def tinta(i, tt, d, rr, px, py, lado=lado):
            if i == 2 or (i == 1 and tt > 0.45):
                return "1"                                   # botas
            return "2" if (px - cadera[0]) * lado < -0.3 and d > rr - 0.9 else "3"
        pinta_segs(g, [(cadera, r, 1.6, 1.4), (r, t, 1.3, 1.0), (t, pie, 1.2, 1.2)], tinta)
    return ["".join(f) for f in g]


def main(salida):
    out = ["# Generado por tools/trepar.py: no editar a mano.", ""]
    out.append("parte LIANA 2x32")
    out += ["ab"] * 32
    out.append("")
    out.append("parte TRENZA_ESPALDA %dx%d" % (W, H))
    out += trenza_espalda()
    out.append("")
    out.append("parte ESPALDA %dx%d" % (W, H))
    out += espalda()
    out.append("")
    for k in range(4):
        out.append("parte BRAZOS_%d %dx%d" % (k, W, H))
        out += brazos(k)
        out.append("")
        out.append("parte PIERNAS_%d %dx%d" % (k, W, H))
        out += piernas(k)
        out.append("")
    out.append("anim TREPAR 120")
    for k in range(4):
        # los brazos, detrás de la espalda y la cabeza: la liana está delante
        # de Yara, así que las manos que agarran a la altura de la cabeza
        # quedan tapadas por ella (sólo se ve la de arriba, sobre la cabeza)
        out.append("f LIANA 11 0, PIERNAS_%d 0 0, BRAZOS_%d 0 0, ESPALDA 0 0, TRENZA_ESPALDA 0 0" % (k, k))
    out.append("")
    out.append("anim TREPAR_YARA 120     # la del juego: sin la liana (es del fondo)")
    for k in range(4):
        out.append("f PIERNAS_%d 0 0, BRAZOS_%d 0 0, ESPALDA 0 0, TRENZA_ESPALDA 0 0" % (k, k))
    open(salida, "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
