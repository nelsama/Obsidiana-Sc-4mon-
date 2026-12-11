"""La aldea de las amazonas ardiendo, al comienzo del 1-1 (propuesta).

Uso: python tools/aldea.py vista.png

Piezas con las paletas de la selva (gfx/paletas.txt):
  f0 tierra y madera (madera carbonizada, ceniza)
  f2 ruinas (rojo y crema: fuego y brasas)
  f3 selva lejana (grises: humo y la empalizada del fondo)
La vista pone ~25 columnas de aldea y, detrás, el comienzo de la selva del
1-1 de ahora (niveles/w1l1.txt), con Yara al principio.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import nivel  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")
rnd = random.Random(9)


def lienzo(w, h):
    return [["."] * w for _ in range(h)]


# ------------------------------------------------------------------ piezas
def suelo_ceniza():                             # 16x16: ceniza sobre tierra (f0)
    g = lienzo(16, 16)
    for y in range(16):
        for x in range(16):
            if y < 2:
                g[y][x] = "3" if (x * 5 + y) % 4 else "2"
            elif y < 4:
                g[y][x] = "2" if (x + y) % 3 else "1"
            else:
                g[y][x] = "1" if (x * 7 + y * 3) % 9 else "2"
    return g


def poste(alto, roto=False):                    # 16 x alto: poste carbonizado (f0)
    g = lienzo(16, alto)
    tope = 3 if roto else 0
    for y in range(alto):
        for x in range(5, 11):
            if y < tope + (x * 3) % 4 and roto:
                continue
            g[y][x] = "1" if x in (5, 10) else ("2" if (x + y * 2) % 7 else "1")
        if y % 9 == 4:                          # grietas de las brasas
            g[y][7] = "3"
    return g


def montón():                                   # 48x16: techo de paja caído (f0)
    g = lienzo(48, 16)
    for y in range(16):
        for x in range(48):
            alto = 9 + 5 * math.sin(x / 47 * math.pi) + 1.5 * math.sin(x * 0.9)
            if 16 - y <= alto:
                g[y][x] = "3" if (x * 2 + y) % 11 == 0 else ("2" if (x - y) % 5 else "1")
    return g


def llamas(fase):                               # 16x16, 4 fases (f2)
    g = lienzo(16, 16)
    for y in range(16):
        for x in range(16):
            h = 15 - y
            ancho = (15 - h) * 0.42 + 1.2 * math.sin(h * 0.9 + fase * 1.6)
            d = abs(x - 7.5 - 1.6 * math.sin(h * 0.55 + fase * 1.3))
            if d < ancho and h < 15:
                g[y][x] = "3" if d < ancho * 0.35 and h < 9 else ("2" if d < ancho * 0.7 else "1")
    return g


def hoguera(fase):                              # 32x40, 4 fases (f2)
    """Base ancha, lenguas irregulares, el núcleo claro abajo en el centro."""
    W, H = 32, 40
    g = lienzo(W, H)
    for x in range(W):
        prof = max(0.0, 1 - ((x - 15.5) / 15.5) ** 2)
        lengua = 6 * math.sin(x * 0.9 + fase * 1.7) + 4 * math.sin(x * 0.37 - fase * 1.1)
        h = 10 + 24 * prof + lengua * prof
        for y in range(H):
            rel = (H - y) / max(h, 1)
            if rel < 1 and prof > 0.05:
                if rel < 0.45 and abs(x - 15.5) < 9 * prof + 1:
                    g[y][x] = "3"
                elif rel < 0.8:
                    g[y][x] = "2"
                else:
                    g[y][x] = "1"
    for k in range(6):                          # chispas que suben
        x = int((k * 11 + fase * 5) % 28) + 2     # (int: fases intermedias)
        y = int((k * 7 - fase * 6) % 10)
        g[y][x] = "3"
    return g


def brasas(fase):                               # 16x8 sobre el suelo (f2)
    g = lienzo(16, 8)
    for x in range(16):
        for y in range(4, 8):
            if (x * 5 + y * 3 + fase * 7) % 6 == 0:
                g[y][x] = "3" if (x + fase) % 3 == 0 else "2"
            elif y == 7 and x % 2:
                g[y][x] = "1"
    return g


def estaca(rota=False):                         # 16x32: estaca de la empalizada (f0)
    g = lienzo(16, 32)
    inicio = 10 if rota else 0
    for y in range(inicio, 32):
        mitad = min(5, (y - inicio) // 2 + 1) if not rota else 5
        for x in range(8 - mitad, 8 + mitad):
            if rota and y < inicio + 3 and (x * 5) % 3 == 0:
                continue
            g[y][x] = "1" if x in (8 - mitad, 7 + mitad) else ("2" if (x + y) % 6 else "1")
    return g


def humo(fase):                                 # 16x16 (f3): bocanadas que suben
    g = lienzo(16, 16)
    for k in range(3):
        cy = (16 - ((fase * 4 + k * 6) % 18)) - 1
        cx = 8 + 3 * math.sin(k * 2.1 + fase * 0.7)
        r = 3 + k * 0.6
        for y in range(16):
            for x in range(16):
                if (x - cx) ** 2 + (y - cy) ** 2 < r * r:
                    g[y][x] = "2" if (x + y) % 3 else "1"
    return g


def empalizada_lejos():                         # 16x16 (f3): estacas en silueta
    g = lienzo(16, 16)
    for x in range(16):
        tope = 2 + (x % 4 in (0, 3)) * 2 + (x % 8 >= 4) * 1
        for y in range(tope, 16):
            g[y][x] = "1" if x % 4 else "2"
    return g


# ------------------------------------------------------------------ vista
def vista(ruta, fase=0):
    COLS = 40
    W, H = COLS * 16, 13 * 16
    fondo = gfx.rgb(PAL[15])
    img = [[fondo] * W for _ in range(H)]

    def pinta(g, x0, y0, p):
        for y, f in enumerate(g):
            for x, c in enumerate(f):
                if c not in ".0" and 0 <= y0 + y < H and 0 <= x0 + x < W:
                    img[y0 + y][x0 + x] = gfx.rgb(PAL[p * 4 + int(c)])

    # la selva del 1-1 actual, desde la columna 26 (tiles reales del juego)
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    tiles = {}
    sim = {}
    for tipo, nombre, idx, a, h, filas, pals in b:
        sim[nombre] = idx
        for ty in range(h):
            for tx in range(a):
                tiles[idx + ty * a + tx] = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
    mts = nivel.lee_metatiles("gfx/fondo/metatiles.txt", sim)
    ind = {n: k for k, (n, *_r) in enumerate(mts)}
    ancho, ini, m, en = nivel.construye("niveles/w1l1.txt", ind)
    X0 = 25
    for r in range(13):
        for c in range(X0, COLS):
            nombre, val, pl, prop = mts[m[r][c - X0]]
            for k in range(4):
                if val[k]:
                    p = (pl >> (2 * k)) & 3
                    g = tiles[val[k]]
                    pinta(g, c * 16 + (k & 1) * 8, r * 16 + (k >> 1) * 8, p)
    # la aldea: columnas 0-24
    for c in range(X0):
        for y in range(4 * 16, 7 * 16):                     # resplandor del incendio
            for x in range(16):                             # (f2, punteado)
                k = (y - 64) / 48
                if (x + y) % (4 if k < 0.4 else 2) == 0 and (k > 0.15 or (x + 2 * y) % 8 == 0):
                    img[y][c * 16 + x] = gfx.rgb(PAL[2 * 4 + 1])
        pinta(empalizada_lejos(), c * 16, 7 * 16, 3)        # empalizada del fondo
        pinta([["1" if (x + y) % 3 else "2" for x in range(16)] for y in range(32)], c * 16, 8 * 16, 3)
        pinta(suelo_ceniza(), c * 16, 11 * 16, 0)
        pinta([["1" if (x * 7 + y * 3) % 9 else "2" for x in range(16)] for y in range(16)],
              c * 16, 12 * 16, 0)

    def casa(c0, tipo):
        """Choza redonda de 64x80 (pared de madera y techo cónico de paja) que
        arde. Se dibuja por clases (P pared, T paja, V viga, F fuego, H humo) y
        se resuelve la paleta por tile: un tile con fuego es todo f2 (la paja
        y la madera de ese tile, al rojo); con humo, f3; si no, f0."""
        W, H = 64, 176                          # 96 px de cielo para llamas y humo
        g = [[None] * W for _ in range(H)]
        top = 96
        apex = top + (14 if tipo == "B" else 0)
        for y in range(top, top + 46):          # techo cónico
            for x in range(W):
                k = (y - top) / 46
                medio = 4 + 30 * k
                if abs(x - 31.5) <= medio and y >= apex:
                    v = 1 if (x * 2 + y) % 7 == 0 else (3 if (x - y) % 9 == 0 else 2)
                    g[y][x] = ("T", v)
        if tipo == "B":                         # techo hundido: vigas a la vista
            for y in range(top, apex + 4):
                for lado in (-1, 1):
                    x = int(31.5 + lado * (y - top) * 0.7)
                    for dx in (0, 1):
                        g[y][x + dx] = ("V", 1)
        for y in range(top + 44, H):            # pared de tablas
            for x in range(6, 58):
                v = 1 if x % 6 == 0 or y == top + 44 else (3 if x % 6 == 1 else 2)
                g[y][x] = ("P", v)
        for y in range(H - 22, H):              # puerta: el fuego dentro
            for x in range(26, 38):
                d = abs(x - 31.5) + (H - 1 - y) * 0.3
                g[y][x] = ("F", 3 if d < 3 else (2 if d < 6 else 1))
        # llamas: tipo A, la mitad derecha del techo; B, por el hueco; C, todo
        x0, x1 = {"A": (34, 64), "B": (14, 50), "C": (0, 64)}[tipo]
        for x in range(x0, x1):
            base = None
            for y in range(H):
                if g[y][x] and g[y][x][0] in "TV":
                    base = y
                    break
            if base is None:
                continue
            alto = 20 + 9 * math.sin(x * 0.7 + fase * 1.7) + 6 * math.sin(x * 0.29 - fase)
            for y in range(max(0, int(base - alto)), base + 10):
                if y >= H:
                    break
                rel = (base + 10 - y) / (alto + 10)
                v = 3 if rel < 0.35 else (2 if rel < 0.75 else 1)
                if g[y][x] is None or g[y][x][0] in "TV":
                    g[y][x] = ("F", v)
        cx = (x0 + x1) // 2                     # humo sobre las llamas
        for k in range(8):                      # columna ancha que sube y se tuerce
            hm = humo(fase + k)
            for y in range(16):
                for x in range(16):
                    yy = 62 - k * 8 + y - 16 + (k % 2) * 3
                    xx = cx - 8 + x + k * 3 + (k % 2) * 6 - 3
                    if hm[y][x] != "." and 0 <= yy < H and 0 <= xx < W and g[yy][xx] is None:
                        g[yy][xx] = ("H", int(hm[y][x]))
        y0 = 11 * 16 - H
        for ty in range(H // 8):                # paleta por tile
            for tx in range(W // 8):
                celdas = [g[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)]
                clases = {c[0] for c in celdas if c}
                if not clases:
                    continue
                pal = 2 if "F" in clases else (3 if clases == {"H"} else 0)
                for y in range(8):
                    for x in range(8):
                        c = g[ty * 8 + y][tx * 8 + x]
                        if not c:
                            continue
                        cl, v = c
                        if pal == 2 and cl != "F":
                            v = 2 if (v >= 2 and (x + y) % 3) else 1  # paja y madera al rojo
                        if pal == 0 and cl == "H":
                            continue
                        px, py = c0 * 16 + tx * 8 + x, y0 + ty * 8 + y
                        if 0 <= px < W_ and 0 <= py < H_:
                            img[py][px] = gfx.rgb(PAL[pal * 4 + v])

    W_, H_ = W, H
    casa(2, "A")
    casa(9, "B")
    for c in (14, 15, 17):                                  # empalizada rota
        pinta(estaca(), c * 16, 9 * 16, 0)
    pinta(estaca(True), 16 * 16, 9 * 16, 0)
    casa(19, "C")
    for c in (7, 13, 18):
        pinta(brasas(fase + c), c * 16, 10 * 16 + 8, 2)
    # Yara al principio (frame de reposo con la lanza)
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    fr = [l for l in s if l.startswith("f QUIETA1_L ")][0].split()[4:]
    yara = ["".join(pats[int(fr[ty * 2 + tx])][r] for tx in range(2)) for ty in range(4) for r in range(8)]
    pinta(yara, 1 * 16, 9 * 16 + 0, 4)                      # (paleta de sprite s0)
    gfx.png(ruta, img, 2)


# ------------------------------------------------------- vista fiel a la placa
# La aldea como rejilla de tiles de 8x8: (paleta, 8 filas de '0123'). Cada
# tile lleva una sola paleta; lo que tapa a medias se mezcla con el fondo de
# su celda: con la misma paleta, el fondo entra tal cual; con otra, sus
# píxeles pasan al color más oscuro de la paleta del tile (silueta). Así la
# vista es lo que se vería y la cuenta de tiles distintos, la de verdad.
TCOLS, TROWS = 50, 26                       # 25 metatiles x 13


def casa_clases(tipo, fase=0):
    """Choza de 64x176 por clases (P pared, T paja, V viga, F fuego, H humo)."""
    W, H = 64, 176
    g = [[None] * W for _ in range(H)]
    top = 96
    apex = top + (14 if tipo == "B" else 0)
    for y in range(top, top + 46):
        for x in range(W):
            medio = 4 + 30 * (y - top) / 46
            if abs(x - 31.5) <= medio and y >= apex:
                v = 1 if (x + 2 * y) % 8 == 0 else (3 if (x - y) % 8 == 0 else 2)
                g[y][x] = ("T", v)                  # (periodo 8: los tiles se repiten)
    if tipo == "B":
        for y in range(top, apex + 4):
            for lado in (-1, 1):
                x = int(31.5 + lado * (y - top) * 0.7)
                for dx in (0, 1):
                    g[y][x + dx] = ("V", 1)
    for y in range(top + 44, H):
        for x in range(6, 58):
            v = 1 if x % 8 == 0 or y == top + 44 else (3 if x % 8 == 1 else 2)
            g[y][x] = ("P", v)
    for y in range(H - 22, H):
        for x in range(26, 38):
            d = abs(x - 31.5) + (H - 1 - y) * 0.3
            g[y][x] = ("F", 3 if d < 3 else (2 if d < 6 else 1))
    x0, x1 = {"A": (34, 64), "B": (14, 50), "C": (0, 64), "D": (4, 30)}[tipo]
    w = 2 * math.pi * (fase + (3 if tipo == "D" else 0)) / N_FASES   # (D: lenguas desfasadas)
    for x in range(x0, x1):
        base = next((y for y in range(H) if g[y][x] and g[y][x][0] in "TV"), None)
        if base is None:
            continue
        # (armónicos enteros de la fase: el ciclo de N_FASES cierra sin salto)
        alto = 20 + 8 * math.sin(x * 0.7 + 2 * w) + 5 * math.sin(x * 0.29 - w) + 3 * math.sin(x * 1.3 + 3 * w)
        if tipo == "D":                         # (llamas más bajas: otra choza)
            alto *= 0.6
        for y in range(max(0, int(base - alto)), min(H, base + 10)):
            rel = (base + 10 - y) / (alto + 10)
            v = 3 if rel < 0.35 else (2 if rel < 0.75 else 1)
            if g[y][x] is None or g[y][x][0] in "TV":
                g[y][x] = ("F", v)
    cx = 32                                     # humo desde el centro: el mismo en
    for k in range(5):                          # todas (comparten sus tiles)
        hm = humo(k)
        for y in range(16):
            for x in range(16):
                yy = 62 - k * 8 + y - 16 + (k % 2) * 3
                xx = cx - 8 + x + k * 3 + (k % 2) * 6 - 3
                if hm[y][x] != "." and 0 <= yy < H and 0 <= xx < W and g[yy][xx] is None:
                    g[yy][xx] = ("H", int(hm[y][x]))
    return g


def ruina_clases(fase=0):
    """Choza ya derrumbada (64x176): dos postes, la paja caída y brasas."""
    W, H = 64, 176
    g = [[None] * W for _ in range(H)]
    for x0, alto, roto in ((8, 36, False), (44, 26, True)):
        p = poste(alto, roto)
        for y, f in enumerate(p):
            for x, c in enumerate(f):
                if c != ".":
                    g[H - 16 - alto + y][x0 + x - 5] = ("P", int(c))
    m = montón()
    for y, f in enumerate(m):
        for x, c in enumerate(f):
            if c != "." and x + 8 < W:                  # (textura de periodo 8)
                v = 1 if (x + 2 * y) % 8 == 0 else (3 if (x - y) % 8 == 0 else 2)
                g[H - 16 + y][x + 8] = ("T", v)
    b = brasas(fase)
    for y, f in enumerate(b):
        for x, c in enumerate(f):
            if c != ".":
                g[H - 8 + y][x + 24] = ("F", int(c))
    return g                                    # (sin humo: ahorra tiles)


def fondo_celdas():
    """Resplandor (filas de tile 10-13, f2), empalizada lejana (14-19, f0: de
    madera, como las chozas) y suelo de ceniza (22-25, f0)."""
    cel = {}
    for ty in range(10, 14):
        pat = []
        for y in range(8):
            yy = (ty - 10) * 8 + y
            k = yy / 32
            pat.append("".join("1" if (x + yy) % (4 if k < 0.4 else 2) == 0 and
                               (k > 0.15 or (x + 2 * yy) % 8 == 0) else "0" for x in range(8)))
        for tx in range(TCOLS):
            cel[(ty, tx)] = (2, pat)
    emp = empalizada_lejos()
    for ty in range(14, 20):
        for tx in range(TCOLS):
            if ty < 16:                         # (de madera, con la paleta de las
                pat = ["".join("0" if c == "." else c for c in r[(tx % 2) * 8:(tx % 2) * 8 + 8])
                       for r in emp[(ty - 14) * 8:(ty - 14) * 8 + 8]]   # chozas: sin recuadros)
            else:
                pat = ["".join("2" if x % 4 == 0 and y % 8 < 7 else "1" for x in range(8)) for y in range(8)]
            cel[(ty, tx)] = (0, pat)
    sc = suelo_ceniza()
    for ty in range(22, 26):
        for tx in range(TCOLS):
            if ty < 24:
                pat = ["".join(r[(tx % 2) * 8:(tx % 2) * 8 + 8]) for r in sc[(ty - 22) * 8:(ty - 22) * 8 + 8]]
            else:
                pat = ["".join("1" if (((tx % 2) * 8 + x) * 7 + y * 3) % 9 else "2" for x in range(8))
                       for y in range(8)]
            cel[(ty, tx)] = (0, pat)
    return cel


def pon_objeto(cel, g, tx0, ty0, clase_pal):
    """Pone un objeto por clases (filas de (clase, v) o None) en la rejilla."""
    H, W = len(g), len(g[0])
    for ty in range(H // 8):
        for tx in range(W // 8):
            pix = [[g[ty * 8 + y][tx * 8 + x] for x in range(8)] for y in range(8)]
            clases = {c[0] for r in pix for c in r if c}
            if not clases:
                continue
            pal = clase_pal(clases)
            fondo = cel.get((ty0 + ty, tx0 + tx))
            pat = []
            for y in range(8):
                fila = ""
                for x in range(8):
                    c = pix[y][x]
                    if c and (pal != 0 or c[0] != "H"):
                        cl, v = c
                        if pal == 2 and cl != "F":
                            v = 2 if (v >= 2 and (x + y) % 3) else 1
                        fila += str(v)
                    elif fondo and fondo[1][y][x] != "0":
                        fila += fondo[1][y][x] if fondo[0] == pal else "1"
                    else:
                        fila += "0"
                pat.append(fila)
            cel[(ty0 + ty, tx0 + tx)] = (pal, pat)


def pal_casa(clases):
    return 2 if "F" in clases else (3 if clases == {"H"} else 0)


def clases_de(dibujo, clase):
    return [[(clase, int(v)) if v != "." else None for v in r] for r in dibujo]


def aldea(variante, fase=0):
    cel = fondo_celdas()
    objetos = {"D": [("A", 3), ("D", 18)],
               "E": [("A", 2), ("R", 10), ("D", 19)],
               "A": [("A", 2), ("A", 9), ("A", 19)],
               "B": [("A", 2), ("C", 9), ("A", 19)],
               "C": [("A", 2), ("R", 10), ("A", 19)]}[variante]
    for tipo, c in objetos:
        g = ruina_clases(fase) if tipo == "R" else casa_clases(tipo, fase)
        pon_objeto(cel, g, c * 2, 0, pal_casa)
    estacas = ((14, False), (15, False), (16, False)) if variante == "D" else         ((14, False), (15, False), (16, True), (17, False))   # (D: sin la rota, por tiles)
    for c, rota in estacas:
        pon_objeto(cel, clases_de(estaca(rota), "P"), c * 2, 18, lambda cl: 0)
    for c in (7, 13):
        pon_objeto(cel, clases_de(brasas(0), "F"), c * 2, 21, lambda cl: 2)   # (quietas)
    distintos = {tuple(p) for (pal, p) in cel.values() if any(r != "00000000" for r in p)}
    return cel, len(distintos)


def vista_tiles(ruta, variante):
    cel, n = aldea(variante)
    COLS = 40
    W, H = COLS * 16, 13 * 16
    img = [[gfx.rgb(PAL[15])] * W for _ in range(H)]
    for (ty, tx), (pal, pat) in cel.items():
        for y in range(8):
            for x in range(8):
                v = int(pat[y][x])
                if v:
                    img[ty * 8 + y][tx * 8 + x] = gfx.rgb(PAL[pal * 4 + v])
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    tiles, sim = {}, {}
    for tipo, nombre, idx, a, h, filas, pals in b:
        sim[nombre] = idx
        for ty in range(h):
            for tx in range(a):
                tiles[idx + ty * a + tx] = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
    mts = nivel.lee_metatiles("gfx/fondo/metatiles.txt", sim)
    ind = {nn: k for k, (nn, *_r) in enumerate(mts)}
    ancho, ini, m, en = nivel.construye("niveles/w1l1.txt", ind)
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
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    fr = [l for l in s if l.startswith("f QUIETA1_L ")][0].split()[4:]
    for ty in range(4):
        for r in range(8):
            fila = "".join(pats[int(fr[ty * 2 + tx])][r] for tx in range(2))
            for x, ch in enumerate(fila):
                if ch not in ".0":
                    img[9 * 16 + ty * 8 + r][16 + x] = gfx.rgb(PAL[16 + int(ch)])
    gfx.png(ruta, img, 2)
    return n


# ------------------------------------------------------------- exportación
# La aldea aprobada (variante D, sin la estaca rota) para el juego: sus tiles
# van a los huecos de W1L1.CHR y cada celda de 16x16 es un metatile del 1-1.
ALDEA_COLS = 24                             # (múltiplo de 6: los troncos lejanos no se mueven)
# Caracteres que el 1-1 sigue necesitando de la fuente (HUD, «SELVA
# SUPERADA» y avisos de carga). La C sólo la usa el medidor «CPU» de las
# variantes de prueba: en el 1-1 se usa para la aldea (allí sale rara).
# Tampoco están la G y la H: «CARGANDO» se borra antes de subir estos tiles
# (carga.s, carga_juego), y la aldea necesita todos los huecos.
TEXTO_1_1 = " -:.0123456789ABDEFILMNOPRSTUVW"


def huecos():
    """Patrones libres en el 1-1, en orden de preferencia."""
    libres = list(range(1, 32)) + [134, 135] + list(range(234, 250)) + [254, 255]
    libres += [c for c in range(0x21, 0x80) if chr(c) not in TEXTO_1_1]
    return libres


N_FASES = 8                                 # fases de la llama (2026-12-11: antes 4)
N_ANIM = 14                                 # tiles de llama animados (2 grupos de 7: con 8, el VBLANK llegaba a 1.285 µs)
FRAMES_ANIM = 4                             # frames de vídeo por fase (2026-11-30: «más fuego»)


def exporta(ruta_json):
    """Además de tiles, metatiles y rejilla: las llamas que se animan (4
    fases, una cada 5 frames), en dos grupos de 8 tiles seguidos (huecos
    1-16): las puntas y el cuerpo del fuego."""
    import json
    fases = [aldea("D", f)[0] for f in range(N_FASES)]
    cel = fases[0]
    libres = huecos()
    vacio = tuple(["00000000"] * 8)
    # celdas de fuego (paleta 2 en todas las fases) que cambian: las más altas
    cambia = {}
    for k in cel:
        if any(fases[f].get(k, (None,))[0] != 2 for f in range(N_FASES)):
            continue
        seq = tuple(tuple(fases[f][k][1]) for f in range(N_FASES))
        if len(set(seq)) > 1:
            cambia[k] = seq
    def mueve(sig):                             # cuánto cambia entre una fase y la siguiente
        return sum(x != y for f in range(N_FASES)
                   for fa, fb in zip(sig[f], sig[(f + 1) % N_FASES]) for x, y in zip(fa, fb))
    firmas = []
    for k in sorted(cambia):
        if cambia[k] not in firmas:
            firmas.append(cambia[k])
    firmas = sorted(firmas, key=mueve, reverse=True)[:N_ANIM]    # (las que más se mueven)
    anim_idx = {sig: libres.pop(0) for sig in firmas}
    celda_anim = {k: anim_idx[cambia[k]] for k in cambia if cambia[k] in anim_idx}
    idx = {vacio: 0}
    for k in sorted(cel):                       # (orden estable: por filas)
        if k in celda_anim:
            continue
        p = tuple(cel[k][1])
        if p not in idx:
            assert libres, "no caben los tiles de la aldea"
            idx[p] = libres.pop(0)
    mts, rejilla = [], []
    for r in range(13):
        fila = []
        for c in range(ALDEA_COLS):
            t, pals = [], 0
            for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
                kk = (2 * r + dy, 2 * c + dx)
                pal, pat = cel.get(kk, (0, list(vacio)))
                t.append(celda_anim[kk] if kk in celda_anim else idx[tuple(pat)])
                pals |= (pal if t[-1] else 0) << (2 * k)
            m = (t[0], t[1], t[2], t[3], pals, "S" if r >= 11 else "-")
            if m not in mts:
                mts.append(m)
            fila.append(mts.index(m))
        rejilla.append(fila)
    tiles = {v: list(k) for k, v in idx.items() if v}
    for sig, v in anim_idx.items():             # (en la fase 0)
        tiles[v] = list(sig[0])
    grupos = []
    orden = sorted(anim_idx.items(), key=lambda kv: kv[1])
    for g in range(0, len(orden), 7):
        trozo = orden[g:g + 7]
        assert [v for _, v in trozo] == list(range(trozo[0][1], trozo[0][1] + len(trozo)))
        grupos.append({"tile": trozo[0][1], "frames": FRAMES_ANIM,
                       "fases": [sum((list(sig[f]) for sig, _ in trozo), []) for f in range(N_FASES)]})
    import final                                # el sendero del final (pisa el pórtico)
    t_fin, nombrados = final.construye()
    assert not set(t_fin) & set(tiles), "el final pisa tiles de la aldea"
    tiles.update(t_fin)
    json.dump({"tiles": tiles, "metatiles": mts, "rejilla": rejilla, "anim": grupos,
               "pisa": final.SLOTS, "nombrados": nombrados},
              open(ruta_json, "w"), indent=0)
    return len(tiles), len(mts)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".json"):
        print("aldea: %d tiles, %d metatiles" % exporta(sys.argv[1]))
    else:
        vista(sys.argv[1] if len(sys.argv) > 1 else "output/aldea.png")
