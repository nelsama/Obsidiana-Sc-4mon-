"""Propuesta: la Serpiente de piedra, versión 2 (2026-12-09), más fiera.
No se usa en el build.

Uso: python tools/propuesta_serp2.py carpeta
Escribe serp_hoja.png (poses y fases de la cabeza, patrones del cuerpo) y
serp_combate.gif (un ciclo: acecha, se echa atrás, embiste, clavada, se retira).
Todo se pinta desde los sprites reales (las paletas de la escolta), sobre gris.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import serpiente2 as s  # noqa: E402

W, H = 320, 216
FONDO = 0xCCC


def lienzo():
    return [[gfx.rgb(FONDO)] * W for _ in range(H)]


def pon(im, x, y, c):
    if 0 <= x < W and 0 <= y < len(im):
        im[y][x] = gfx.rgb(c)


def sprite(im, x, y, fl, filas, z=1, escala=1):
    pal = s.PALS[fl]
    for r, f in enumerate(filas):
        for c, ch in enumerate(f):
            if ch != "0":
                for dy in range(escala):
                    for dx in range(escala):
                        pon(im, x + c * escala + dx, y + r * escala + dy, pal[int(ch) - 1])


def cabeza(im, x, y, frame):
    for dx, dy, fl, filas in frame:
        sprite(im, x + dx, y + dy - s.HUD, fl, filas)


def cuerpo(im, bx, by, nx, ny, t):
    """7-9 placas en una curva de (bx, by) al cuello (nx, ny), ondulando."""
    n = 9
    for k in range(n, 0, -1):
        u = k / n
        e = 1 - (1 - u) ** 2
        x = bx + (nx - bx) * u
        y = by + (ny - by) * e + 3 * math.sin(t * .35 + k * .9)
        pat = s.cuerpo_patrones()[2 if k >= n - 1 else (k % 2)]
        sprite(im, int(x), int(y), s.FLAGS_CARMESI if k % 2 else s.FLAGS_HIERRO, pat, escala=2)


SUELO = 160
POZA = (176, 256)


def escena(t, frames):
    im = lienzo()
    for y in range(SUELO, H):
        for x in range(W):
            if not (POZA[0] <= x < POZA[1]) or y < SUELO + 4:
                pon(im, x, y, 0x987 if (x // 16 + y // 16) % 2 else 0xA98)
    for x in range(POZA[0], POZA[1]):
        for y in range(SUELO + 4, H):
            pon(im, x, y, 0x8AC if (x + y) % 4 else 0x9BD)
    # el ciclo de 48 cuadros
    if t < 8:
        hx, hy, p = 110 + int(3 * math.sin(t)), 88 + int(2 * math.sin(t * .8)), 0
    elif t < 14:
        k = (t - 8) / 6
        hx, hy, p = 110 + int(40 * k), 88 - int(30 * k), 1
    elif t < 18:
        k = (t - 14) / 4
        hx, hy, p = int(150 - 106 * k), int(58 + 78 * k * k), 1
    elif t < 36:
        hx, hy, p = 44, SUELO - 24, 2
    else:
        k = (t - 36) / 12
        hx, hy, p = int(44 + 66 * k), int(136 - 48 * k), 0
    fase = 1 if t >= 30 else 0
    cuerpo(im, 192, 168, hx + 24, hy + 8, t)
    cabeza(im, hx, hy, frames[p * 3 + fase])
    return im


def hoja(ruta, frames):
    im = [[gfx.rgb(FONDO)] * 330 for _ in range(262)]
    for i, (n, p) in enumerate((("REPOSO", 0), ("ATAQUE", 1), ("ATURDIDA", 2))):
        for fase in range(3):
            f = frames[p * 3 + fase]
            for dx, dy, fl, filas in f:
                sprite(im, 6 + i * 108 + dx, 6 + fase * 34 + dy - s.HUD, fl, filas)
    for k, pat in enumerate(s.cuerpo_patrones()):
        sprite(im, 6 + k * 40, 120, s.FLAGS_HIERRO, pat, escala=4)
        sprite(im, 6 + k * 40, 160, s.FLAGS_HIERRO, pat, escala=2)
    cuerpo(im, 192, 230, 150, 160, 3)
    gfx.png(ruta, im, 3)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    frames = s.cuadros()
    hoja(os.path.join(carpeta, "serp_hoja.png"), frames)
    gfx.png(os.path.join(carpeta, "serp_combate.png"), escena(20, frames), 3)
    animar.gif(os.path.join(carpeta, "serp_combate.gif"),
               [animar.escala(escena(t, frames), 2) for t in range(48)], 100)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/serpiente")
