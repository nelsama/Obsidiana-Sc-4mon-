"""Mapa del mundo 3, «Volcán» (basado en tools/propuesta_mapa3.py y tools/menu2.py).

Uso: python tools/menu3.py build/menu3.inc [vista_mapa.png]

Mismo esquema que el mapa del mundo 2: 40x30 celdas de tiles de 8x8 y cuatro paletas
de 3 colores (la 3, con 2 colores y el fondo). Escribe en output/sd:
  MENU3.CHR   tiles (desde el 128) y paletas, en el formato de MENU.CHR
  MAPA3.PAN   la pantalla (1200 bytes de tile y 300 de paleta), sin camino
  MAPA3.AN1   la lava, que se desliza despacio (un único tile animado)
  MAPA3.AN2   el cráter y las dos coladas del volcán (3 tiles seguidos, 4 cuadros)
  MAP3.TAB    nodos, nombres y celdas de cada tramo del camino (tools/mapa_tab.py)
El mar es de lava, las islas de basalto, el volcán humea sobre la mayor y el camino
es de bronce; el último nodo es la sala de la máscara (el 3-5).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import mapa_tab  # noqa: E402
import menu  # noqa: E402

FONDO = 0x400
PAL = [[0x211, 0x434, 0x877],       # 0 basalto: sombra, roca, luz
       [0x434, 0xF71, 0xFC4],       # 1 fuego: roca (como la del basalto), llama, destello
       [0x530, 0xA73, 0xED8],       # 2 bronce: camino, nodos y texto (el 3 es el texto)
       [0xB31, 0xF93, FONDO]]       # 3 lava (2 colores y el fondo)
P_ROCA, P_FUEGO, P_BRONCE, P_LAVA = 0, 1, 2, 3

T = {}                              # nombre -> filas de 8 caracteres


def tile(nombre, filas):
    assert len(filas) == 8 and all(len(f) == 8 for f in filas), nombre
    T[nombre] = filas


def bloque(nombre, filas):
    h, w = len(filas) // 8, len(filas[0]) // 8
    for ty in range(h):
        for tx in range(w):
            tile("%s_%d%d" % (nombre, ty, tx), [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]])


def hsh(a, b, s=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (s * 83492791)) & 0xFFFF


# --- lava: un solo tile que se desliza (el primero: es el animado); su fondo es el del mapa
tile("AGUA0", ["00000000", "00110000", "00010000", "00000000", "00000000", "00000110", "00000100", "00000000"])


def veta(lado, f):
    """Una colada de lava por la ladera (diagonal; lado "/" o "\\"): cada 8 filas, un tramo
    brillante que baja 2 filas por cuadro."""
    g = [["1"] * 8 for _ in range(8)]
    for r in range(8):
        cx = 7 - r if lado == "/" else r
        vivo = (r - 2 * f) % 8 < 3
        for dx in (-1, 0, 1):
            x = cx + dx
            if 0 <= x < 8:
                g[r][x] = ("3" if dx == 0 else "2") if vivo else ("2" if dx == 0 else "1")
    return ["".join(r) for r in g]


def cráter(f):
    """El cráter: lava con destellos que cambian de sitio en cada cuadro."""
    base = ["00000000", "01111110", "12222221", "12222221", "12222221", "12222221", "12222221", "12222221"]
    out = []
    for y, fila in enumerate(base):
        out.append("".join(("3" if (x * 3 + y * 5 + f * 4) % 9 == 0 else "2") if (y >= 2 and 0 < x < 7) else c
                           for x, c in enumerate(fila)))
    return out


# los tres tiles animados del volcán, seguidos (ids 129-131): el cráter y las dos coladas
VOLCAN_ANIM = [cráter(f) + veta("/", f) + veta("\\", f) for f in range(4)]
tile("V_CRA", cráter(0))
tile("V_VETA_I", veta("/", 0))
tile("V_VETA_D", veta("\\", 0))
tile("CAMINO", ["22222221", "22222221", "22222221", "22222221", "22222221", "22222221", "22222221", "11111111"])
tile("PUENTE", ["32222223", "21111112", "32222223", "21111112", "32222223", "21111112", "32222223", "21111112"])


def losa(v, s, w, e):
    """Una losa de basalto: v = variante (grietas y junta), s/w/e = borde sur, oeste o este."""
    g = [["2"] * 8 for _ in range(8)]
    for x in range(8):
        g[0][x] = "3"
        g[7][x] = "1"
    jx = 7 if v & 1 else 3
    for y in range(8):
        g[y][jx] = "1"
    if v & 2:
        for k in range(1, 5):
            g[k + 1][k] = "1"
    if s:
        for y in range(5, 8):
            for x in range(8):
                g[y][x] = "1"
    if w:
        for y in range(8):
            g[y][0] = "3"
    if e:
        for y in range(8):
            g[y][7] = "1"
    return ["".join(f) for f in g]


def nombre_losa(v, s, w, e):
    n = "LOSA%d%d%d%d" % (v, s, w, e)
    if n not in T:
        tile(n, losa(v, s, w, e))
    return n


# --- pilar de basalto de 2x2
pil = [["2"] * 16 for _ in range(16)]
for y in range(16):
    for x in range(16):
        v = "3" if (x < 2 or y < 2) else "2"
        if x > 11 or y > 11:
            v = "1"
        if 3 <= x <= 12 and 3 <= y <= 12:
            v = "2" if (x + y) % 7 else "1"
        pil[y][x] = v
bloque("PILAR", ["".join(f) for f in pil])


# --- nodos: anillo de bronce con una llama (cerrado, abierto, hecho)
LLAMA = {3: 0, 4: 1, 5: 1, 6: 2, 7: 3, 8: 3, 9: 3, 10: 2, 11: 1}


def anillo(borde, hecho=False):
    g = [["0"] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.5 <= d <= 7.2:
                g[y][x] = borde if d > 6.2 or (x + y) < 13 else "2"
            elif d < 4.5:
                g[y][x] = "1"
    for y, hw in LLAMA.items():
        for x in range(8 - hw, 8 + hw):
            g[y][x] = "3" if (y >= 8 and abs(x - 7.5) < 1.6) else "2"
    if hecho:
        for k in range(-3, 4):
            g[7 + k][7 + k] = "3"
            g[7 + k][8 - k] = "3"
    return ["".join(f) for f in g]


bloque("NODO_ABIERTO", anillo("3"))
bloque("NODO_CERRADO", anillo("1"))
bloque("NODO_HECHO", anillo("3", True))

# --- la sala de la máscara (3x3): un edificio de bronce con la máscara sobre la puerta
san = [["0"] * 24 for _ in range(24)]
for k, v in enumerate(("2", "3", "2", "1")):
    m = 24 - 4 * k
    o = 2 * k
    for y in range(m):
        for x in range(m):
            borde = x == 0 or y == 0 or x == m - 1 or y == m - 1
            san[o + y][o + x] = "1" if borde and k else v
for y in range(4, 17):
    for x in range(4, 20):
        dx = x - 11.5
        cara = abs(dx) <= 5.5 - max(0, y - 10) * .9 and 7 <= y <= 16
        cuerno = y <= 9 and 4 <= abs(dx) + (9 - y) * .5 <= 6.2 and abs(dx) >= 4
        if cara or cuerno:
            san[y][x] = "3" if (x + y) % 5 else "2"
for y in (10, 11):
    for dx in (-3, -2, 2, 3):
        san[y][int(11.5 + dx + (.5 if dx > 0 else -.5))] = "1"
for x in range(8, 16):
    if x % 2:
        san[15][x] = "1"
        san[16][x] = "1"
for y in range(16, 24):                                  # la puerta
    for x in range(10, 14):
        san[y][x] = "1"
bloque("SANTUARIO", ["".join(f) for f in san])

# --- el volcán: cono de basalto de 6 filas (4, 6, ... 14 celdas), cráter y humo
tile("V_SL", ["".join("0" if x < 7 - y else ("3" if x == 7 - y else ("1" if (x + y) % 5 == 0 else "2"))
                      for x in range(8)) for y in range(8)])
tile("V_SR", ["".join("0" if x > y else ("1" if x == y else ("1" if (x * 3 + y) % 6 == 0 else "2"))
                      for x in range(8)) for y in range(8)])
tile("V_FA", ["".join("1" if (x * 3 + y * 5) % 7 == 0 else "2" for x in range(8)) for y in range(8)])
tile("V_FB", ["".join("3" if (x * 5 + y * 3) % 9 == 0 else ("1" if (x + y * 2) % 8 == 0 else "2") for x in range(8))
              for y in range(8)])
tile("V_HUMO0", ["00000000", "00000000", "00011000", "00122100", "01222210", "00122100", "00011000", "00000000"])
tile("V_HUMO1", ["00000000", "00110000", "01221000", "01221100", "00112210", "00001221", "00000110", "00000000"])
VOLCAN = (8, 11)                    # fila del cráter y columna izquierda de sus 2 celdas

# ---------------------------------------------------------------- pantalla
NODOS = [(22, 4), (22, 14), (22, 24), (13, 30), (7, 30)]   # (fila, col; col <= 30)
NOMBRES = ["LA CANTERA", "LA FORJA", "LAS MURALLAS", "LA COLADA", "LA MASCARA"]
ISLAS = [(5, 23, 6, 4), (15, 23, 6, 4), (25, 23, 6, 4), (30, 14, 6, 4), (32, 5, 7, 4),
         (12, 16, 9, 3), (20, 14, 4, 3), (36, 21, 3, 3), (22, 6, 4, 3), (2, 17, 3, 3)]
# Tramos: puntos (fila, col) unidos en línea recta, de un nodo al siguiente
RUTAS = [[(23, 5), (23, 15)], [(23, 15), (23, 25)],
         [(23, 25), (18, 25), (18, 31), (14, 31)], [(14, 31), (8, 31)]]
TRAMOS, BASE = [], []


def pantalla():
    return [[None] * 40 for _ in range(30)]


def pon(p, fila, col, nombre, pal):
    p[fila][col] = (nombre, pal)


def pon_bloque(p, fila, col, nombre, w, h, pal):
    for ty in range(h):
        for tx in range(w):
            pon(p, fila + ty, col + tx, "%s_%d%d" % (nombre, ty, tx), pal)


def texto(p, fila, col, s):
    for k, ch in enumerate(s):
        if ch != " ":
            p[fila][col + k] = ("@" + ch, 2)


def volcan(p):
    f0, c0 = VOLCAN
    for k in range(6):
        f = f0 + k
        pon(p, f, c0 - 1 - k, "V_SL", P_ROCA)
        pon(p, f, c0 + 2 + k, "V_SR", P_ROCA)
        for c in range(c0 - k, c0 + 2 + k):
            if k == 0:
                pon(p, f, c, "V_CRA", P_FUEGO)
            elif c == c0 - (k - 1):                      # las dos coladas de lava por las laderas
                pon(p, f, c, "V_VETA_I", P_FUEGO)
            elif c == c0 + k:
                pon(p, f, c, "V_VETA_D", P_FUEGO)
            else:
                pon(p, f, c, "V_FA" if hsh(c, f) % 2 else "V_FB", P_ROCA)
    pon(p, f0 - 1, c0, "V_HUMO0", P_ROCA)
    pon(p, f0 - 1, c0 + 1, "V_HUMO1", P_ROCA)
    pon(p, f0 - 2, c0 + 1, "V_HUMO0", P_ROCA)
    pon(p, f0 - 2, c0 + 2, "V_HUMO1", P_ROCA)


def mapa():
    p = pantalla()
    texto(p, 1, 2, "MUNDO 3")
    texto(p, 1, 24, "VOLCAN")
    isla = set()
    for r in range(3, 26):
        for c in range(40):
            for cx, cy, rx, ry in ISLAS:
                d = ((c - cx) / rx) ** 2 + ((r - cy) / ry) ** 2
                if d + (hsh(c, r) % 100) / 100 * .45 < 1:
                    isla.add((r, c))
    for f in range(3, 26):                               # la lava
        for c in range(40):
            if (f, c) not in isla:
                pon(p, f, c, "AGUA0", P_LAVA)
    for (f, c) in isla:
        h = hsh(c, f)
        pon(p, f, c, nombre_losa(h % 4, (f + 1, c) not in isla, (f, c - 1) not in isla,
                                 (f, c + 1) not in isla), P_ROCA)
    for f, c in ((12, 19), (5, 22), (20, 36), (19, 7)):
        if all((f + y, c + x) in isla for y in (0, 1) for x in (0, 1)):
            pon_bloque(p, f, c, "PILAR", 2, 2, P_ROCA)
    volcan(p)
    nodos = [(f, c, "NODO_CERRADO") for f, c in NODOS]
    ocupado = {(f + y, c + x) for f, c, _ in nodos for y in (0, 1) for x in (0, 1)}
    ocupado |= {(4 + y, 31 + x) for y in range(3) for x in range(3)}
    base = [fila[:] for fila in p]                       # (sin camino)
    del TRAMOS[:]
    vistas = set()
    for puntos in RUTAS:
        celdas = []
        for (f0, c0), (f1, c1) in zip(puntos, puntos[1:]):
            assert f0 == f1 or c0 == c1
            n = max(abs(f1 - f0), abs(c1 - c0))
            for k in range(n + 1):
                celdas.append((f0 + (f1 - f0) * k // n, c0 + (c1 - c0) * k // n))
        tramo = []
        for f, c in celdas:
            agua = (f, c) not in isla
            n = "PUENTE" if agua else "CAMINO"
            pon(p, f, c, n, P_BRONCE)
            if (f, c) not in ocupado and (f, c) not in vistas:
                tramo.append((f, c, n))
                vistas.add((f, c))
        TRAMOS.append(tramo)
    for f, c, n in nodos:
        pon_bloque(p, f, c, n, 2, 2, P_BRONCE)
        pon_bloque(base, f, c, n, 2, 2, P_BRONCE)
    pon_bloque(p, 4, 31, "SANTUARIO", 3, 3, P_BRONCE)
    pon_bloque(base, 4, 31, "SANTUARIO", 3, 3, P_BRONCE)
    texto(p, 28, 2, "FIRE: ENTRAR")
    texto(base, 28, 2, "FIRE: ENTRAR")
    BASE[:] = base
    return p, [(14 * 8, 23 * 8 - 16)]


def lava():
    """Las 8 fases del tile de lava: se desliza 1 píxel por fase hacia la derecha."""
    return [[(x[8 - ph:] + x[:8 - ph]) if ph else x for x in T["AGUA0"]] for ph in range(8)]


def indices():
    return {n: 128 + k for k, n in enumerate(T)}


def pan(p, idx):
    t, pal = [], [0] * 300
    for f in range(30):
        for c in range(40):
            k = f * 40 + c
            if not p[f][c]:
                t.append(0x20)
                continue
            nombre, pa = p[f][c]
            t.append(ord(nombre[1]) if nombre[0] == "@" else idx[nombre])
            pal[k >> 2] |= pa << (2 * (k & 3))
    return bytes(t + pal)


def chr_(idx):
    out = b""
    for n, k in idx.items():
        out += bytes([0, k] + gfx.planos([f.replace(".", "0") for f in T[n]]))
    out += bytes([255])
    for p in range(4):
        for c in range(3):
            if p == 3 and c == 2:
                continue
            v = PAL[p][c]
            out += bytes([p * 4 + c + 1, v & 255, v >> 8])
    out += bytes([15, FONDO & 255, FONDO >> 8]) + gfx.paletas_sprite() + bytes([255])
    return out


def dibuja(p, yaras, ruta):
    img = [[gfx.rgb(FONDO)] * 320 for _ in range(240)]
    for f in range(30):
        for c in range(40):
            if not p[f][c]:
                continue
            nombre, pal = p[f][c]
            filas = menu.letra(nombre[1]) if nombre[0] == "@" else T[nombre]
            for y in range(8):
                for x in range(8):
                    v = int(filas[y][x].replace(".", "0"))
                    if v:
                        img[f * 8 + y][c * 8 + x] = gfx.rgb(PAL[pal][v - 1])
    ani = menu.yara_lanza()
    for x0, y0 in yaras:
        for y in range(32):
            for x in range(16):
                if ani[y][x] != ".":
                    img[y0 + y][x0 + x] = gfx.rgb([0x310, 0xA53, 0xE86][int(ani[y][x]) - 1])
    gfx.png(ruta, img, 2)


def escribe(inc):
    import tiles_anim
    mapa()                                               # (crea las losas que usa)
    assert len(T) <= 128, len(T)
    idx = indices()
    os.makedirs("output/sd", exist_ok=True)
    assert idx["AGUA0"] == 128
    open("output/sd/MENU3.CHR", "wb").write(chr_(idx))
    open("output/sd/MAPA3.PAN", "wb").write(pan(BASE, idx))
    open("output/sd/MAPA3.AN1", "wb").write(tiles_anim.binario(128, lava(), 16))   # (despacio)
    assert idx["V_VETA_I"] == idx["V_CRA"] + 1 and idx["V_VETA_D"] == idx["V_CRA"] + 2
    open("output/sd/MAPA3.AN2", "wb").write(tiles_anim.binario(idx["V_CRA"], VOLCAN_ANIM, 10))   # el volcán
    n = mapa_tab.escribe("output/sd/MAP3.TAB", [[(f, c, idx[nm]) for f, c, nm in tr] for tr in TRAMOS], NODOS,
                         NOMBRES, (idx["NODO_HECHO_00"], idx["NODO_ABIERTO_00"], idx["NODO_CERRADO_00"]))
    open(inc, "w").write("; Generado por tools/menu3.py: el mapa del mundo 3 va en MAP3.TAB (%d bytes)\n" % n)


if __name__ == "__main__":
    escribe(sys.argv[1])
    if len(sys.argv) > 2:
        p, y = mapa()
        dibuja(p, y, sys.argv[2])
    print(len(T), "tiles")
