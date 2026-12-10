"""Propuesta de mejoras gráficas con la placa nueva (2026-12-01): paletas 8+8,
prioridad de celda y ciclo de paletas. No se usa en el build.

Uso: python tools/propuesta_graficos.py carpeta

  aldea_antes.png / aldea_despues.png  la aldea del 1-1 (variante aprobada,
      tiles de 8x8 con una paleta por tile, como en la placa) y Yara;
      después: el fuego con su paleta (f4), el humo (f5), el resplandor (f6)
      y un primer plano de estacas quemadas (f7) que tapa a Yara (prioridad
      de celda);
  aldea_fuego.gif    el fuego animado sólo cambiando los 3 colores de f4 (6
      bytes por frame en el VBLANK, en vez de reescribir patrones);
  sprites.png        soldado y arquero (hoy comparten s1) y el arquero con su
      paleta (s5); el Cazador con la suya (s6).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aldea as A  # noqa: E402
import galeria  # noqa: E402
import gfx  # noqa: E402

PAL = A.PAL
# Paletas nuevas (RGB444), color 1-3 (el 0 es transparente)
F_FUEGO = [0x410, 0xD40, 0xFD6]               # f4: brasa, naranja, llama
F_HUMO = [0x211, 0x433, 0x655]                # f5: humo oscuro, gris pardo, claro
F_RESPLANDOR = [0x300, 0x620, 0xA31]          # f6: el cielo rojo del incendio
F_PRIMER = [0x000, 0x100, 0x310]              # f7: siluetas del primer plano
CICLO = [[0x410, 0xD40, 0xFD6], [0x520, 0xE60, 0xFE8], [0x400, 0xC30, 0xFB5],
         [0x510, 0xE50, 0xFFA]]               # el fuego, 4 fases


def color(pal, v, despues, fuego=None):
    if not despues or pal < 4:
        return gfx.rgb(PAL[pal * 4 + v])
    tabla = {4: fuego or F_FUEGO, 5: F_HUMO, 6: F_RESPLANDOR, 7: F_PRIMER}[pal]
    return gfx.rgb(tabla[v - 1])


def escena(despues, fuego=None, fase=0, yara=("QUIETA1_L", 6 * 16)):
    cel, _ = A.aldea("D", fase)
    fondo = A.fondo_celdas()
    COLS = 40
    W, H = COLS * 16, 13 * 16
    img = [[gfx.rgb(PAL[15])] * W for _ in range(H)]
    for (ty, tx), (pal, pat) in cel.items():
        p = pal
        if despues:
            if fondo.get((ty, tx)) is not None and fondo[(ty, tx)][1] == pat and 10 <= ty < 14:
                p = 6                                   # el resplandor del cielo
            elif pal == 2:
                p = 4                                   # el fuego
            elif pal == 3:
                p = 5                                   # el humo
        for y in range(8):
            for x in range(8):
                v = int(pat[y][x])
                if v:
                    img[ty * 8 + y][tx * 8 + x] = color(p, v, despues, fuego)
    # la selva desde la columna 25 (los tiles del juego)
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    tiles, sim = {}, {}
    for tipo, nombre, idx, a, h, filas, pals in b:
        sim[nombre] = idx
        for ty in range(h):
            for tx in range(a):
                tiles[idx + ty * a + tx] = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
    mts = A.nivel.lee_metatiles("gfx/fondo/metatiles.txt", sim)
    ind = {nn: k for k, (nn, *_r) in enumerate(mts)}
    ancho, ini, m, en = A.nivel.construye("niveles/w1l1.txt", ind)
    for r in range(13):
        for c in range(25, COLS):
            nombre, val, pl, prop = mts[m[r][c - 25]]
            for k in range(4):
                if val[k]:
                    p = (pl >> (2 * k)) & 3
                    for y, f in enumerate(tiles[val[k]]):
                        for x, ch in enumerate(f):
                            if ch not in ".0":
                                img[r * 16 + (k >> 1) * 8 + y][c * 16 + (k & 1) * 8 + x] = \
                                    gfx.rgb(PAL[p * 4 + int(ch)])
    # Yara (sprite, paleta s0)
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    fr = [l for l in s if l.startswith("f %s " % yara[0])][0].split()[4:]
    yx, yy = yara[1], 9 * 16
    for ty in range(4):
        for r in range(8):
            fila = "".join(pats[int(fr[ty * 2 + tx])][r] for tx in range(2))
            for x, ch in enumerate(fila):
                if ch not in ".0":
                    img[yy + ty * 8 + r][yx + x] = gfx.rgb(PAL[16 + int(ch)])
    if despues:                                         # primer plano, por delante
        primer_plano(img, W, H)
    return img


def primer_plano(img, W, H):
    """Hierba seca y estacas quemadas delante del suelo, en f7: con la
    prioridad de celda se dibujan por delante de los sprites (tapan a Yara)."""
    import math
    suelo = 11 * 16                                     # donde pisan Yara y las chozas

    def pon(x, y, v):
        if 0 <= x < W and 0 <= y < H:
            img[y][x] = gfx.rgb(F_PRIMER[v - 1])
    for x in range(W):                                  # hierba seca: sube por delante
        alto = 2 + int(3 * abs(math.sin(x * 0.9)) + 3 * abs(math.sin(x * 0.23)))
        for y in range(suelo - alto, suelo + 6):
            pon(x, y, 1 if y > suelo - alto + 2 else 2)
    for x0, alto in ((122, 40), (134, 26), (200, 36), (300, 48), (314, 30), (520, 40)):
        for y in range(suelo - alto, suelo + 8):        # estacas quemadas
            for dx in range(7):
                if y < suelo - alto + 5 and abs(dx - 3) > (y - (suelo - alto)):
                    continue                            # la punta
                pon(x0 + dx, y, 2 if dx in (2, 3) else 1)
            if (y * 5 + x0) % 13 == 0:
                pon(x0 + 3, y, 3)                       # ascuas


def recorta(img, x0, x1):
    return [f[x0:x1] for f in img]


def sprites(ruta):
    en = galeria.enemigos()
    fondo = galeria.FONDO
    s1 = [gfx.rgb(c) for c in (0x211, 0x863, 0xDB6)]
    s5 = [gfx.rgb(c) for c in (0x121, 0x463, 0x9B6)]    # arquero: verde de monte
    s6 = [gfx.rgb(c) for c in (0x200, 0x833, 0xDA7)]    # Cazador: rojo de caza

    def recolor(img, de, a, desde=0):
        """Cambia la paleta de las filas de tiles desde la fila 'desde' (cada
        fila de 8 px de un sprite puede llevar su paleta: la cabeza, con la
        piel, se queda en la de siempre)."""
        m = dict(zip(de, a))
        return [[m.get(px, px) for px in f] if y >= desde else f[:] for y, f in enumerate(img)]
    caz = [n for n in en if n.startswith("CAZ")] if any(n.startswith("CAZ") for n in en) else []
    filas = [
        [en["SOLDADO1"], en["ARQUERO1"], en["ARQUERO2"]],
        [en["SOLDADO1"], recolor(en["ARQUERO1"], s1, s5, len(en["ARQUERO1"]) - 24),
         recolor(en["ARQUERO2"], s1, s5, len(en["ARQUERO2"]) - 24)],
    ]
    if caz:
        filas.append([en[caz[0]], recolor(en[caz[0]], s1, s6)])
    alto = max(len(i) for f in filas for i in f)
    img = []
    for f in filas:
        bloque = [[] for _ in range(alto)]
        for im in f:
            w = len(im[0])
            for y in range(alto):
                yy = y - (alto - len(im))
                bloque[y] += (im[yy] if yy >= 0 else [fondo] * w) + [fondo] * 6
        ancho = max(len(r) for r in bloque)
        img += [r + [fondo] * (ancho - len(r)) for r in bloque] + [[(60, 60, 60)] * ancho]
    ancho = max(len(r) for r in img)
    img = [r + [fondo] * (ancho - len(r)) for r in img]
    gfx.png(ruta, img, 6)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    antes = recorta(escena(False), 0, 320)
    despues = recorta(escena(True), 0, 320)
    gfx.png(os.path.join(carpeta, "aldea_antes.png"), antes, 3)
    gfx.png(os.path.join(carpeta, "aldea_despues.png"), despues, 3)
    import animar
    # la forma de las llamas (las 4 fases de tiles que ya tiene el juego, una
    # cada 5 frames) y, encima, el brillo por ciclo de paletas (cada 3 frames)
    def zona(img):                                      # la choza que arde
        return [f[30:180] for f in img[50:180]]
    imgs, antes = [], []
    for k in range(20):
        fase = (k * 3 // 5) % 4
        imgs.append(animar.escala(zona(escena(True, CICLO[k % 4], fase)), 3))
        antes.append(animar.escala(zona(escena(False, None, fase)), 3))
    animar.gif(os.path.join(carpeta, "aldea_fuego.gif"), imgs, 50)
    animar.gif(os.path.join(carpeta, "aldea_fuego_antes.gif"), antes, 50)
    # Yara caminando por la aldea, por detrás del primer plano (prioridad de
    # celda): cada frame de vídeo avanza 1 px; un dibujo de caminar cada 6
    camina = []
    for k in range(40):
        x = 40 + k * 4
        fr = "CAMINA%d_L" % (1 + k % 8)
        fase = (k * 2 // 3) % 4
        img = escena(True, CICLO[k % 4], fase, (fr, x))
        camina.append(animar.escala([f[20:240] for f in img[100:192]], 2))
    animar.gif(os.path.join(carpeta, "aldea_camina.gif"), camina, 100)
    sprites(os.path.join(carpeta, "sprites.png"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mejoras")
