"""Propuesta de la comba de los puentes del 3-3 (2026-12-15). No se usa en el build.

Uso: python tools/propuesta_comba.py [carpeta]   ->  comba_3-3.gif

Tres tiempos sobre el mismo puente de 24 columnas de 8 px:
  1. En reposo: el piso baja hasta 4 px hacia el centro (seno) y la soga de
     arriba la mitad; con los tiles del puente que cede (0-6 px) ya hechos.
  2. Yara lo cruza: el piso cede bajo ella hasta 6 px en total (comba + cedido)
     y ella baja con él.
  3. Arde: los tablones caen detrás de la llama, pero el poste y la soga de
     arriba quedan, negros, sujetando el vacío.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402
import propuesta_w3_3 as p3  # noqa: E402

W, H = w3.W, w3.H
X0, N, Y0 = 64, 24, 150                       # el puente: columna 0, columnas, y del piso en los extremos
MAX = 6
MADERA = (0x210, 0x532, 0x975)
NEGRO = (0x101, 0x213, 0x324)
FUEGO = (0xB21, 0xF71, 0xFD4)


def comba(c):
    """Cuánto baja el piso en la columna c (0-4 px)."""
    return int(round(4 * math.sin(math.pi * (c + .5) / N)))


def cede(c, cy):
    """Lo que cede además bajo Yara (cy = su columna): 3 px y se reparte."""
    return max(0, 3 - abs(c - cy) // 2) if cy is not None else 0


def pinta(img, x, y, col):
    if 0 <= x < W and 0 <= y < H:
        w3.punto(img, x, y, col)


def puente(img, fase, cy=None, quemado=0):
    """quemado: columnas ya caídas desde la izquierda; la llama va 3 más allá."""
    wo, wm, wl = MADERA
    no, nm, nl = NEGRO
    for c in range(N):
        d = min(MAX, comba(c) + cede(c, cy))
        sg = (d + 1) // 2
        caido = c < quemado
        for k in range(8):
            x = X0 + c * 8 + k
            top = Y0 + d
            rope = Y0 - 18 + sg
            if not caido:
                if k < 7:
                    pinta(img, x, top, wl)
                    for y in range(top + 1, top + 4):
                        pinta(img, x, y, wm)
                    pinta(img, x, top + 4, wo)
                pinta(img, x, top + 6, wm)                    # soga de abajo
            quemada = c < quemado + 3 and quemado > 0
            col = (no, nl) if (caido or quemada) else (wl, wo)
            pinta(img, x, rope, col[0])
            pinta(img, x, rope + 1, col[1])
            if c % 2 == 0 and k == 3:                         # poste
                for y in range(rope, rope + 18):
                    pinta(img, x, y, nm if (caido or quemada) else wm)
    if quemado:
        for k in range(3):
            c = quemado + k
            if c >= N:
                continue
            bx = X0 + c * 8 + 4
            by = Y0 + comba(c)
            for i in range(-4, 5):
                alto = int(11 - abs(i) * 1.8 - (k == 2) * 4 + 3 * math.sin(i + fase * math.tau / 4))
                for y in range(by - max(alto, 0), by):
                    pinta(img, bx + i, y, FUEGO[1] if abs(i) > 2 or y < by - alto // 2 else FUEGO[2])


def torres(img):
    mo, mm, ml = p3.PALS["muro"]
    for x0, x1 in ((0, X0), (X0 + N * 8, W)):
        for y in range(Y0, 232):
            for x in range(x0, x1):
                w3.punto(img, x, y, ml if y < Y0 + 2 else mm if (y // 8 + x // 16) % 2 or y % 8 else mo)


def yara(img, x, pie, t):
    cuadros = t2.yara_cuadros("TRENZA_CORRER")
    for j, f in enumerate(cuadros[t % len(cuadros)]):
        for i, c in enumerate(f):
            if c != ".":
                pinta(img, x + i, pie - 31 + j, t2.COLOR[c])


def escena(t):
    img = [[gfx.rgb(p3.fondo(y))] * W for y in range(H)]
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    torres(img)
    for y in range(Y0 + 40, 232):                       # la lava
        for x in range(X0, X0 + N * 8):
            w3.punto(img, x, y, FUEGO[1] if (x // 3 + y // 2 + t) % 5 else FUEGO[0])
    if t < 14:                                          # 1. reposo
        puente(img, t % 4)
        pj.etiqueta(img, 8, 12, "1 EN REPOSO: COMBA 0-4 PX", 0xFD7)
    elif t < 40:                                        # 2. Yara lo cruza
        px = 24 + (t - 14) * 10
        cy = (px + 8 - X0) // 8
        d = min(MAX, comba(cy) + cede(cy, cy)) if 0 <= cy < N else 0
        puente(img, t % 4, cy if 0 <= cy < N else None)
        yara(img, px, Y0 + d + 1 if 0 <= cy < N else Y0 + 1, t)
        pj.etiqueta(img, 8, 12, "2 CEDE BAJO YARA: HASTA 6 PX", 0xFD7)
    else:                                               # 3. arde
        q = min(N, (t - 40) // 2)
        puente(img, t % 4, None, quemado=q if q else 0)
        yara(img, 260, Y0 + 1, t)
        pj.etiqueta(img, 8, 12, "3 ARDE: SOGA Y POSTES NEGROS QUEDAN", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(p3.PALS)
    cuadros = [escena(t) for t in range(40 + 2 * N + 4)]
    t2.gif_lzw(os.path.join(carpeta, "comba_3-3.gif"), [animar.escala(f, 2) for f in cuadros], 110)
    gfx.png(os.path.join(carpeta, "comba_3-3.png"), escena(24), 3)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
