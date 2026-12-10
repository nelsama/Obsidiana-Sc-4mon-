"""Propuesta: el portador de antorcha del mundo 2 (2026-12-06). No se usa en el build.

Uso: python tools/antorchero.py [carpeta]

De la escolta del General, como el carcelero (tools/carcelero.py): 16x40,
las mismas 4 paletas de sprite por celda (bronce, cuero, carmesí, hierro) y
las mismas piernas por esqueleto, aquí algo más finas: es más joven y ligero.
Lleva yelmo-máscara de bronce con cubrenuca de cuero, gambesón carmesí
acolchado y, a la espalda, un haz de antorchas de repuesto.

La llama usa la paleta del bronce (oscuro, bronce, brillo): no gasta paleta.

Animaciones: ANDA (6, la antorcha delante y la llama viva), PREPARA (2),
LANZA (2), SACA (3: coge otra antorcha del haz y la enciende), HERIDO (1).
Proyectil: la antorcha girando (4) y el fuego en el suelo (3), de 16x16.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import carcelero as C  # noqa: E402
import gfx  # noqa: E402

W, H = C.W, C.H
C.PALS["f"] = C.PALS["b"]                     # la llama: la paleta del bronce (sin la regla de la máscara)
cap, punto = C.cap, C.punto

POSES = {
    "anda":    dict(brazo=(80, 125), antorcha=160, llama=True, lean=2, cab=0),
    "prepara1": dict(brazo=(170, 215), antorcha=230, llama=True, lean=-6, cab=-2),
    "prepara2": dict(brazo=(195, 240), antorcha=260, llama=True, lean=-10, cab=-4),
    "lanza1":  dict(brazo=(130, 110), antorcha=None, llama=False, lean=8, cab=6),
    "lanza2":  dict(brazo=(85, 80), antorcha=None, llama=False, lean=10, cab=6),
    "saca1":   dict(brazo=(200, 150), antorcha=None, llama=False, lean=-2, cab=-6, mano_atras=True),
    "saca2":   dict(brazo=(120, 120), antorcha=150, llama=False, lean=0, cab=0),
    "saca3":   dict(brazo=(85, 125), antorcha=160, llama="chispa", lean=2, cab=2),
    "herido":  dict(brazo=(60, 95), antorcha=140, llama=True, lean=-14, cab=-12),
}


def llama(L, base, fase, alto=10.0, ancho=2.4, ang=180):
    """La llama (paleta del bronce): gota alargada que sube y se mece, núcleo
    claro abajo, borde bronce y una lengua suelta arriba."""
    bx, by = base
    by += 1
    for y in range(int(by - alto - 3), int(by + 1)):
        for x in range(int(bx - 6), int(bx + 7)):
            k = (by - y - .5) / alto
            if k < 0 or k > 1:
                continue
            a = ancho * min(1, k / .22) * (1 - k) ** .85 + .35 * math.sin(k * 7 + fase * 2.1)
            d = abs(x + .5 - bx - 1.6 * math.sin(k * 3.2 + fase * 1.9) * k * k)
            if d <= a:
                L.mat = "f"
                L.px(x, y, "3" if d < a * .55 and k < .6 else "2")
    lx = bx + 1.6 * math.sin(3.2 + fase * 1.9) + (fase % 3 - 1)          # lengua suelta
    L.mat = "f"
    L.px(lx, by - alto - 1 - fase % 2, "2")


def frame(pose, paso=None, fase=0):
    p = POSES[pose]
    L = C.Lienzo()
    cy = C.piernas(L, paso, muslo_r=(2.6, 2.1), tela="l")
    rl = math.radians(p["lean"])
    pelv = (8.0, cy)
    hombro = (pelv[0] + 8 * math.sin(rl), pelv[1] - 8 * math.cos(rl))
    rc = math.radians(p["lean"] + p["cab"])
    cab = (hombro[0] + 1.2 + 6.0 * math.sin(rc), hombro[1] - 6.4 * math.cos(rc))
    # --- el haz de antorchas a la espalda (3 palos con la punta de brea)
    L.mat = "l"
    for k in range(3):
        a = (hombro[0] - 3.5 + k * .9, hombro[1] - 4.5 + k * .6)
        b = (pelv[0] - 4.5 + k * .9, pelv[1] - .5)
        L.parte(lambda x, y: cap(x, y, a, b, .8), "2", luz=False)
        L.parte(lambda x, y: cap(x, y, a, (a[0] + .4, a[1] + 1.6), 1.2), "1", luz=False)
    # --- brazo de atrás
    cod_a = punto((hombro[0] - 1.5, hombro[1] + 1), -6 - p["lean"] * .5, 4.2)
    L.parte(lambda x, y: cap(x, y, (hombro[0] - 1.5, hombro[1] + 1), cod_a, 1.3, 1.2)
            or cap(x, y, cod_a, punto(cod_a, 12, 3.8), 1.2, 1.1), "1", luz=False)
    # --- gambesón carmesí acolchado, cinturón de cuero y faldón
    L.mat = "r"
    L.parte(lambda x, y: cap(x, y, pelv, hombro, 3.3, 3.9)
            or cap(x, y, (pelv[0] - .3, pelv[1]), (pelv[0] - .3, pelv[1] + 1.6), 3.2, 3.4))
    for y in range(H):                           # el acolchado: costuras en rombo
        for x in range(16):
            if L.g[y][x] == "2" and L.m[y][x] == "r" and y < pelv[1] - 1 and (x + y) % 4 == 0 and (x - y) % 4 == 0:
                L.g[y][x] = "1"
    for x in range(16):
        for y in (int(pelv[1]) - 1, int(pelv[1])):
            if 0 <= y < H and L.g[y][x] in "23":
                L.g[y][x] = "1"
        y = int(pelv[1]) - 1
        if L.g[y][x] == "1" and x == int(pelv[0]) + 1:
            L.g[y][x] = "3"                      # hebilla
            L.m[y][x] = "i"

    # --- el brazo de la antorcha (esqueleto)
    def brazo():
        hb = (hombro[0] + 1.3, hombro[1] + 1)
        codo = punto(hb, p["brazo"][0], 4.3)
        mano = punto(codo, p["brazo"][1], 3.9)
        L.mat = "l"
        L.parte(lambda x, y: cap(x, y, hb, codo, 1.6, 1.4))
        L.mat = "l"
        L.parte(lambda x, y: cap(x, y, codo, mano, 1.4, 1.3))         # brazal de cuero
        L.parte(lambda x, y: math.hypot(x - mano[0], y - mano[1]) < 1.5, "1", luz=False)
        return mano
    alzado = p["brazo"][0] > 160
    mano = brazo() if alzado else None
    # --- yelmo-máscara de bronce con cubrenuca de cuero y cresta corta
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, (cab[0] - 2.5, cab[1] - .5), (cab[0] - 3.2, cab[1] + 3.2), 1.6, 1.8), "2", luz=False)
    L.mat = "b"
    L.parte(lambda x, y: math.hypot((x - cab[0]) / 3.3, (y - cab[1]) / 3.8) < 1)
    L.parte(lambda x, y: cap(x, y, (cab[0] - .5, cab[1] + 2), (hombro[0] + .5, hombro[1] - .5), 2.2), "2", luz=False)
    for y in range(8, H):                        # bajo la primera fila: el velo carmesí
        for x in range(16):
            if L.m[y][x] == "b" and L.g[y][x] != "." and y > cab[1] + 1:
                L.m[y][x] = "r"
                if (x + y) % 3 == 0 and L.g[y][x] == "2":
                    L.g[y][x] = "1"              # pliegues del velo
    cx, cyy = int(cab[0]), int(cab[1])
    for x in range(cx, cx + 4):                  # ranura de los ojos
        L.g[cyy][x] = "1" if L.g[cyy][x] != "." else "."
    L.g[cyy + 1][cx + 1] = "1"                   # la nariz
    for x in range(cx - 1, cx + 2):              # cresta corta de crin
        L.mat = "l"
        L.px(x, cyy - 3, "1")
        L.px(x - 1, cyy - 4, "2")
    if not alzado:
        mano = brazo()
    # --- la antorcha: palo de cuero y la llama
    if p.get("antorcha") is not None:
        ang = p["antorcha"]
        punta = punto(mano, ang, 5.5)
        cola = punto(mano, ang + 180, 2.0)
        L.mat = "l"
        L.parte(lambda x, y: cap(x, y, cola, punta, .9), "2", luz=False)
        L.parte(lambda x, y: cap(x, y, punto(punta, ang + 180, 1.5), punta, 1.4), "1", luz=False)  # la brea
        if p["llama"] is True:
            llama(L, punta, fase)
        elif p["llama"] == "chispa":
            llama(L, punta, fase, alto=4.5, ancho=1.4)
    f = C.Cuadro("".join(r) for r in L.g)
    f.m = L.m
    return f


# ------------------------------------------------------------ el proyectil
def antorcha_volando(k):
    """Gira un cuarto de vuelta por cuadro; la llama sube siempre."""
    L = C.Lienzo()
    ang = 90 + k * 90
    c = (8, 10.5)
    punta = punto(c, ang, 3.5)
    cola = punto(c, ang + 180, 3.5)
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, cola, punta, .8), "2", luz=False, contorno=False)
    L.parte(lambda x, y: cap(x, y, punto(punta, ang + 180, 1.2), punta, 1.3), "1", luz=False)
    llama(L, punta, k, alto=7, ancho=2.0)
    for j in range(3):                           # chispas que se quedan atrás
        L.mat = "f"
        L.px(punta[0] - 3 - j * 2, punta[1] - 2 - (j + k) % 3, "3" if j == 0 else "2")
    f = C.Cuadro("".join(r[:16]) for r in L.g[:16])
    f.m = [r[:16] for r in L.m[:16]]
    return f


def fuego_suelo(k):
    """La antorcha caída arde un momento en el suelo: tres lenguas."""
    L = C.Lienzo()
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, (2.5, 14.5), (13.5, 13.5), .9), "2", luz=False, contorno=False)
    for j, (bx, alto) in enumerate(((4.5, 7), (8.5, 12), (12, 8))):
        llama(L, (bx, 13.5), k + j * 2, alto=alto - (k + j) % 2, ancho=2.6)
    f = C.Cuadro("".join(r[:16]) for r in L.g[:16])
    f.m = [r[:16] for r in L.m[:16]]
    return f


def animaciones():
    an = {}
    an["ANDA"] = [frame("anda", k / 6, k % 3) for k in range(6)]
    an["PREPARA"] = [frame("prepara1", fase=0), frame("prepara2", fase=1)]
    an["LANZA"] = [frame("lanza1"), frame("lanza2")]
    an["SACA"] = [frame("saca1"), frame("saca2"), frame("saca3", fase=2)]
    an["HERIDO"] = [frame("herido", fase=1)]
    return an


def a_rgb16(f):
    pc = {}
    for ty in range(2):
        for tx in range(2):
            n = {}
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    if f[y][x] in "23":
                        n[f.m[y][x]] = n.get(f.m[y][x], 0) + 1
            pc[ty, tx] = max(n, key=n.get) if n else "l"
    return [[gfx.rgb(C.FONDO) if c == "." else gfx.rgb(C.PALS[pc[y // 8, x // 8]][int(c) - 1])
             for x, c in enumerate(r)] for y, r in enumerate(f)]


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    an = animaciones()
    hoja = []
    for fr in an.values():
        for r in C.tira(fr, ancho=32):
            hoja.append(r)
    w = max(len(r) for r in hoja)
    hoja = [r + [gfx.rgb(C.FONDO)] * (w - len(r)) for r in hoja]
    gfx.png(os.path.join(carpeta, "antorchero_hoja.png"), hoja, 5)
    animar.gif(os.path.join(carpeta, "antorchero_anda.gif"),
               [animar.escala(C.a_rgb(f), 6) for f in an["ANDA"]], 130)
    ataque = (an["ANDA"][:2] + an["PREPARA"] + [an["PREPARA"][1]] + an["LANZA"] + [an["LANZA"][1]]
              + an["SACA"] + an["ANDA"][:2])
    animar.gif(os.path.join(carpeta, "antorchero_ataque.gif"),
               [animar.escala(C.a_rgb(f), 6) for f in ataque], 120)
    vuela = [antorcha_volando(k) for k in range(4)]
    suelo = [fuego_suelo(k) for k in range(3)]
    proy = [a_rgb16(f) for f in vuela + suelo]
    img = [[gfx.rgb(C.FONDO)] * (len(proy) * 20 + 4) for _ in range(24)]
    for k, im in enumerate(proy):
        for y in range(16):
            for x in range(16):
                img[4 + y][4 + k * 20 + x] = im[y][x]
    gfx.png(os.path.join(carpeta, "antorchero_proyectil.png"), img, 8)
    animar.gif(os.path.join(carpeta, "antorchero_fuego.gif"),
               [animar.escala(a_rgb16(suelo[k % 3]), 8) for k in range(9)], 90)
    cuerpo = set()
    for fr in an.values():
        cuerpo |= C.patrones(fr)
    pr = set()
    for f in vuela + suelo:
        for ty in (0, 8):
            for tx in (0, 8):
                t = tuple(r[tx:tx + 8] for r in f[ty:ty + 8])
                if any(c != "." for r in t for c in r):
                    pr.add(t)
    print("antorchero: %d cuadros, %d patrones; proyectil y fuego: %d"
          % (sum(len(v) for v in an.values()), len(cuerpo), len(pr)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/antorchero")
