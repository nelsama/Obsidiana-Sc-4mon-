"""El campamento del Cazador (arena del jefe del mundo 1): propuesta.

Uso: python tools/campamento.py vista.png
     python tools/campamento.py build/campamento.json build/cazador.inc

Una pantalla fija (20 columnas, sin scroll) en un claro de la selva, de
noche, como en el mapa del mundo: dos tiendas de cuero, la hoguera en
medio, un cráneo en una estaca y la empalizada a los dos lados (son las
paredes: el Cazador, al embestir, se estrella contra ellas). Compuesto tile a
tile como en la placa (tools/aldea.py, pon_objeto): cada tile de 8x8 con una
sola paleta; lo que tapa a medias del fondo pasa a silueta. Cuenta los tiles
nuevos (los que no están ya en la selva).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aldea  # noqa: E402
import cazador  # noqa: E402
import gfx  # noqa: E402
import nivel  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")
COLS = 20


def tienda(W, H, luz):
    """Tienda de cuero (f0) de W x H: dos varas cruzadas arriba, costuras,
    la entrada oscura y el lado que da a la hoguera ('luz': -1 izq., 1 der.)
    más claro."""
    g = aldea.lienzo(W, H)
    cx = (W - 1) / 2
    for y in range(H):
        mitad = 1 + (y - 4) * (W / 2 - 1) / (H - 5) if y >= 4 else 0
        for x in range(W):
            d = x - cx
            if y < 4:                           # las varas, por encima
                if abs(abs(d) - (4 - y)) < 0.6:
                    g[y][x] = "1"
                continue
            if abs(d) > mitad:
                continue
            entrada = y > H * 0.5 and abs(d) < (y - H * 0.5) * 0.45
            if entrada:
                g[y][x] = "1"
            elif abs(d) > mitad - 1 or y == H - 1:
                g[y][x] = "1"                   # el borde
            elif int(abs(d)) % 9 == 4:
                g[y][x] = "1"                   # costuras
            else:
                g[y][x] = "3" if d * luz > 0 and abs(d) > mitad * 0.35 else "2"
    return g


def empalizada(alto, tope):
    """Columna de 16 x alto: dos estacas de 8 (f0), puntas desparejas."""
    g = aldea.lienzo(16, alto)
    for k, (x0, t) in enumerate(((0, tope), (8, tope + 3))):
        for y in range(t, alto):
            ancho = min(3, (y - t) // 2 + 1)
            for x in range(4 - ancho, 4 + ancho):
                borde = x in (4 - ancho, 3 + ancho)
                g[y][x0 + x] = "1" if borde or y % 8 == 5 else ("3" if x == 4 - ancho + 1 else "2")
    return g


def craneo():
    """16x40: cráneo de jaguar en una estaca (f0)."""
    g = aldea.lienzo(16, 40)
    C = ["....222222....",
         "...23333332...",
         "..2333333332..",
         "..2311331132..",
         "..2311331132..",
         "..2333113332..",
         "...23333332...",
         "...2.3.3.32...",
         "....2.2.2.....", ]
    for y, f in enumerate(C):
        for x, c in enumerate(f):
            if c != ".":
                g[y][x + 1] = c
    for y in range(9, 40):
        for x in (7, 8):
            g[y][x] = "1" if x == 7 else "2"
    return g


def fondo():
    """La selva de siempre, 20 columnas, en celdas de 8x8 (paleta, patrón)."""
    filas = ["." * COLS] * 11 + ["#" * COLS] * 2
    tmp = "build/_campo.txt"
    open(tmp, "w", encoding="utf-8").write("\n".join(filas) + "\n")
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    tiles, sim = {}, {}
    for tipo, nombre, idx, a, h, f, pals in b:
        sim[nombre] = idx
        for ty in range(h):
            for tx in range(a):
                tiles[idx + ty * a + tx] = [r[tx * 8:tx * 8 + 8].replace(".", "0") for r in f[ty * 8:ty * 8 + 8]]
    mts = nivel.lee_metatiles("gfx/fondo/metatiles.txt", sim)
    ind = {n: k for k, (n, *_r) in enumerate(mts)}
    _, _, m, _ = nivel.construye(tmp, ind)
    os.remove(tmp)
    cel = {}
    for r in range(13):
        for c in range(COLS):
            if 2 <= r <= 10:
                continue                        # el claro: sin troncos ni muro lejanos
            nombre, val, pl, prop = mts[m[r][c]]
            for k in range(4):
                if val[k]:
                    cel[(2 * r + (k >> 1), 2 * c + (k & 1))] = ((pl >> (2 * k)) & 3, tiles[val[k]])
    selva = {}
    for k in sorted(tiles):                     # patrón -> índice (el primero)
        selva.setdefault(tuple(tiles[k]), k)
    return cel, selva


def campamento(fase=0):
    cel, selva = fondo()
    P = lambda cl: 0                            # noqa: E731
    pon = aldea.pon_objeto
    # tiendas: la grande a la izquierda, la pequeña a la derecha
    pon(cel, aldea.clases_de(tienda(64, 48, 1), "P"), 2 * 3, 2 * 11 - 6, P)
    pon(cel, aldea.clases_de(tienda(48, 40, -1), "P"), 2 * 14, 2 * 11 - 5, P)
    # el cráneo en su estaca, junto a la tienda pequeña
    pon(cel, aldea.clases_de(craneo(), "P"), 2 * 12, 2 * 11 - 5, P)
    # la hoguera en medio, sobre sus brasas
    pon(cel, aldea.clases_de(aldea.hoguera(fase), "F"), 2 * 8 + 1, 2 * 11 - 5, lambda cl: 2)
    pon(cel, aldea.clases_de(aldea.brasas(fase), "F"), 2 * 8 + 1, 2 * 11 - 1, lambda cl: 2)
    pon(cel, aldea.clases_de(aldea.brasas(fase + 2), "F"), 2 * 9 + 1, 2 * 11 - 1, lambda cl: 2)
    # la empalizada: dos columnas a cada lado, de la fila 4 al suelo
    for c, t in ((0, 2), (1, 0), (18, 0), (19, 2)):
        pon(cel, aldea.clases_de(empalizada(7 * 16, t), "P"), 2 * c, 2 * 4, P)
    nuevos = {tuple(p) for (pal, p) in cel.values()
              if any(r != "00000000" for r in p) and tuple(p) not in selva}
    return cel, len(nuevos)


def vista(ruta):
    cel, n = campamento()
    W, H = COLS * 16, 13 * 16
    img = [[gfx.rgb(PAL[15])] * W for _ in range(H)]
    for (ty, tx), (pal, pat) in cel.items():
        for y in range(8):
            for x in range(8):
                v = int(pat[y][x])
                if v:
                    img[ty * 8 + y][tx * 8 + x] = gfx.rgb(PAL[pal * 4 + v])

    def sprite(filas, pals, x0, y0, espejo=False):
        for y, f in enumerate(filas):
            if espejo:
                f = f[::-1]
            for x, c in enumerate(f):
                if c not in ".0":
                    img[y0 + y][x0 + x] = gfx.rgb(PAL[16 + pals[y // 8] * 4 + int(c)])
    sprite(cazador.yara(), (0, 0, 0, 0), 3 * 16, 9 * 16)
    caz = dict((n_, (f, p)) for n_, f, p in cazador.variante("A"))
    f, p = caz["QUIETO"]
    sprite(f, p, 14 * 16 - 4, 9 * 16, espejo=True)
    gfx.png(ruta, img, 3)
    return n


# ------------------------------------------------------------------ exporta
N_ANIM = 14                                 # tiles de la hoguera animados (2 grupos de 7: con 8, 1.291 µs de VBLANK)
FASES_ANIM, FRAMES_ANIM = 8, 4              # 8 fases, una cada 4 frames (2026-11-30)
# La barra de vida del jefe en el HUD (hud.s: T_BARRA y T_BARRA_V, f2, la
# paleta de los corazones): un segmento lleno y uno vacío.
T_BARRA = {254: ["........",
                 "11111111",
                 "33333331",
                 "22222221",
                 "22222221",
                 "22222221",
                 "11111111",
                 "........"],
           255: ["........",
                 "11111111",
                 ".......1",
                 ".......1",
                 ".......1",
                 ".......1",
                 "11111111",
                 "........"]}
SOLIDO = {(r, c) for r in range(4, 11) for c in (0, 1, 18, 19)}   # la empalizada


def exporta(ruta_json, ruta_inc):
    """Tiles (en los huecos de la selva), metatiles y rejilla de las 20
    columnas, las puntas de la hoguera animadas (4 fases, dos grupos de 3) y
    los patrones de sprite del Cazador con sus frames (build/cazador.inc)."""
    import json
    fases = [campamento(k * 4 / FASES_ANIM)[0] for k in range(FASES_ANIM)]
    cel = fases[0]
    _, selva = fondo()
    libres = [t for t in aldea.huecos() if t not in T_BARRA]
    vacio = tuple(["00000000"] * 8)
    cambia = {}
    for k in cel:
        if any(fases[f].get(k, (None,))[0] != 2 for f in range(FASES_ANIM)):
            continue
        seq = tuple(tuple(fases[f][k][1]) for f in range(FASES_ANIM))
        if len(set(seq)) > 1:
            cambia[k] = seq
    firmas = []
    for k in sorted(cambia):                    # (por filas: primero las puntas)
        if cambia[k] not in firmas and len(firmas) < N_ANIM:
            firmas.append(cambia[k])
    anim_idx = {sig: libres.pop(0) for sig in firmas}
    celda_anim = {k: anim_idx[cambia[k]] for k in cambia if cambia[k] in anim_idx}
    idx = {vacio: 0}
    for k in sorted(cel):
        if k in celda_anim:
            continue
        p = tuple(cel[k][1])
        if p in idx:
            continue
        if p in selva:
            idx[p] = selva[p]                   # ya está en la selva
        else:
            assert libres, "no caben los tiles del campamento"
            idx[p] = libres.pop(0)
    mts, rejilla = [], []
    for r in range(13):
        fila = []
        for c in range(COLS):
            t, pals = [], 0
            for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
                kk = (2 * r + dy, 2 * c + dx)
                pal, pat = cel.get(kk, (0, list(vacio)))
                t.append(celda_anim[kk] if kk in celda_anim else idx[tuple(pat)])
                pals |= (pal if t[-1] else 0) << (2 * k)
            prop = "S" if r >= 11 or (r, c) in SOLIDO else "-"
            m = (t[0], t[1], t[2], t[3], pals, prop)
            if m not in mts:
                mts.append(m)
            fila.append(mts.index(m))
        rejilla.append(fila)
    tiles = {v: list(k) for k, v in idx.items() if v and tuple(k) not in selva}
    for sig, v in anim_idx.items():
        tiles[v] = list(sig[0])
    for v, f in T_BARRA.items():
        tiles[v] = [r.replace(".", "0") for r in f]
    grupos = []
    orden = sorted(anim_idx.items(), key=lambda kv: kv[1])
    for g in range(0, len(orden), 7):
        trozo = orden[g:g + 7]
        assert [v for _, v in trozo] == list(range(trozo[0][1], trozo[0][1] + len(trozo)))
        grupos.append({"tile": trozo[0][1],
                       "frames": FRAMES_ANIM,
                       "fases": [sum((list(sig[f]) for sig, _ in trozo), []) for f in range(FASES_ANIM)]})
    # el Cazador: sus frames van tras los de los enemigos
    sprites, inc, paletas = cazador.exporta(0)          # (su tabla: en_frames2, en actors.s)
    open(ruta_inc, "w", encoding="utf-8").write("\n".join(inc) + "\n")
    json.dump({"tiles": tiles, "metatiles": mts, "rejilla": rejilla, "anim": grupos,
               "sprites": sprites, "paletas": paletas}, open(ruta_json, "w"), indent=0)
    return len(tiles), len(mts), len(sprites)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1].endswith(".json"):
        print("campamento: %d tiles, %d metatiles, %d patrones del Cazador" % exporta(*sys.argv[1:3]))
    else:
        print("campamento: %d tiles nuevos" % vista(sys.argv[1] if len(sys.argv) > 1 else "output/campamento.png"))
