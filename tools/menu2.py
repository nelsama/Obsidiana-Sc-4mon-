"""Mapa del mundo 2, «Templo hundido» (basado en tools/propuesta_mapa2.py).

Uso: python tools/menu2.py build/menu2.inc [vista_mapa.png]

Mismo esquema que el mapa del mundo 1 (tools/menu.py): 40x30 celdas hechas con
tiles de 8x8 y cuatro paletas de 3 colores (la 3 sólo tiene 2: su color 3 es el
fondo). Escribe en output/sd:
  MENU2.CHR   tiles (desde el 128) y paletas, en el formato de MENU.CHR
  MAPA2.PAN   la pantalla (1200 bytes de tile y 300 de paleta), sin camino
  MAPA2.AN1   el agua, que se desliza (tiles animados)
y en build/menu2.inc lo que usa src/menu.s: tiles de los nodos, posición de cada
nodo, nombres y las celdas de cada tramo del camino (el tramo k une el nodo k
con el k+1 y se dibuja al superar el nivel k+1).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import menu  # noqa: E402

FONDO = 0x012
PAL = [[0x012, 0x245, 0x79A],       # 0 losas: sombra, piedra, luz
       [0x021, 0x153, 0x4A5],       # 1 losas con musgo
       [0x211, 0xA86, 0xEDB],       # 2 calzada, nodos y texto (el 3 es el texto)
       [0x024, 0x36B, FONDO]]       # 3 agua (2 colores y el fondo)
P_LOSA, P_MUSGO, P_TIERRA, P_AGUA = 0, 1, 2, 3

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


# --- agua (primero: son los tiles animados; seguidos y sin cruzar página)
tile("AGUA0", ["11111111", "11222111", "12111211", "11111111", "11111222", "11112111", "11111111", "22111111"])
tile("AGUA1", ["11111111", "21111122", "12211211", "11111111", "11122111", "11211211", "11111111", "11111111"])
tile("BRILLO", ["11111111", "11111111", "11122111", "11111111", "11111111", "11111221", "11111111", "11111111"])
# calzada y tablones sobre el agua
tile("CAMINO", ["22222221", "22222221", "22222221", "22222221", "22222221", "22222221", "22222221", "11111111"])
tile("PUENTE", ["32222223", "21111112", "32222223", "21111112", "32222223", "21111112", "32222223", "21111112"])


def losa(v, s, w, e, musgo):
    """Una losa de la isla: v = variante (grietas y junta), s/w/e = borde sur,
    oeste o este (sin losa al lado)."""
    g = [["2"] * 8 for _ in range(8)]
    for x in range(8):
        g[0][x] = "3"
        g[7][x] = "1"
    jx = 7 if v & 1 else 3
    for y in range(8):
        g[y][jx] = "1"
    if v & 2:                                        # grieta
        for k in range(1, 5):
            g[k + 1][k] = "1"
    if musgo:
        for x in range(8):
            g[1][x] = "3" if (x + v) % 2 else "2"
        g[3][(v * 3 + 1) % 8] = "3"
        g[4][(v * 5 + 2) % 8] = "3"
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


def nombre_losa(v, s, w, e, m):
    n = "LOSA%d%d%d%d%d" % (v, s, w, e, m)
    if n not in T:
        tile(n, losa(v, s, w, e, m))
    return n


# --- bloques de ruinas: pilar de 2x2 y columna caída de 4x1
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
col = [["1"] * 32 for _ in range(8)]
for y in range(8):
    for x in range(32):
        v = "3" if y < 2 else ("2" if y < 6 else "1")
        col[y][x] = "1" if x % 8 == 0 else v
bloque("COLUMNA", ["".join(f) for f in col])


# --- nodos: anillo con la serpiente en espiral (cerrado, abierto, hecho)
def anillo(borde, hecho=False):
    g = [["0"] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.5 <= d <= 7.2:
                g[y][x] = borde if d > 6.2 or (x + y) < 13 else "2"
            elif d < 4.5:
                g[y][x] = "1"
    for i in range(80):
        t = i / 80 * 4.2 * math.pi
        rr = 1 + t * .55
        if rr < 4.2:
            g[int(8 + rr * math.sin(t))][int(8 + rr * math.cos(t))] = "3" if borde == "3" else "2"
    if hecho:
        for k in range(-3, 4):
            g[7 + k][7 + k] = "3"
            g[7 + k][8 - k] = "3"
    return ["".join(f) for f in g]


bloque("NODO_ABIERTO", anillo("3"))
bloque("NODO_CERRADO", anillo("1"))
bloque("NODO_HECHO", anillo("3", True))

# --- el santuario de la Serpiente (3x3): un templo de piedra con la puerta
san = [["0"] * 24 for _ in range(24)]
for k, v in enumerate(("2", "3", "2", "1")):
    m = 24 - 4 * k
    o = 2 * k
    for y in range(m):
        for x in range(m):
            borde = x == 0 or y == 0 or x == m - 1 or y == m - 1
            san[o + y][o + x] = "1" if borde and k else v
for i in range(70):                                      # la serpiente enroscada
    t = i / 70 * 3.4 * math.pi
    rr = .6 + t * .75
    san[int(12 + rr * math.sin(t))][int(12 + rr * math.cos(t))] = "3" if i > 5 else "2"
for y in range(16, 24):                                  # la puerta
    for x in range(10, 14):
        san[y][x] = "1"
bloque("SANTUARIO", ["".join(f) for f in san])

# ---------------------------------------------------------------- pantalla
NODOS = [(22, 4), (24, 15), (16, 20), (9, 10), (6, 30)]   # (fila, col; col <= 30)
NOMBRES = ["LA ORILLA", "LOS CANALES", "LAS GALERIAS", "LA MESETA", "LA SERPIENTE"]
# Islas: (columna, fila, radio en columnas, radio en filas)
ISLAS = [(5, 23, 7, 4), (16, 24, 7, 3), (21, 17, 7, 4), (11, 10, 6, 4), (32, 6, 7, 4),
         (10, 19, 3, 2), (28, 12, 4, 3), (34, 18, 5, 4), (3, 12, 3, 3), (26, 22, 4, 3),
         (20, 6, 4, 2), (37, 23, 3, 2)]
# Tramos: cada uno de punto a punto (fila, col); "hv" = primero horizontal
RUTAS = [((23, 5), (25, 16), "hv"), ((25, 16), (17, 21), "hv"),
         ((17, 21), (10, 11), "hv"), ((10, 11), (7, 31), "vh")]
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


def mapa():
    p = pantalla()
    texto(p, 1, 2, "MUNDO 2")
    texto(p, 1, 24, "TEMPLO HUNDIDO")
    isla = set()
    for r in range(3, 26):
        for c in range(40):
            for cx, cy, rx, ry in ISLAS:
                d = ((c - cx) / rx) ** 2 + ((r - cy) / ry) ** 2
                if d + (hsh(c, r) % 100) / 100 * .45 < 1:
                    isla.add((r, c))
    for f in range(3, 26):                               # el agua
        for c in range(40):
            if (f, c) not in isla:
                pon(p, f, c, "AGUA%d" % ((f + c) % 2) if (f * 3 + c) % 11 else "BRILLO", P_AGUA)
    for (f, c) in isla:
        h = hsh(c, f)
        m = h % 5 == 1
        pon(p, f, c, nombre_losa(h % 4, (f + 1, c) not in isla, (f, c - 1) not in isla,
                                 (f, c + 1) not in isla, m), P_MUSGO if m else P_LOSA)
    for f, c in ((19, 8), (19, 24), (7, 13), (8, 32), (19, 33), (4, 22)):
        if all((f + y, c + x) in isla for y in (0, 1) for x in (0, 1)):
            pon_bloque(p, f, c, "PILAR", 2, 2, P_LOSA)
    for f, c in ((20, 17), (11, 24)):
        if all((f, c + x) in isla for x in range(4)):
            for x in range(4):
                pon(p, f, c + x, "COLUMNA_0%d" % x, P_LOSA)
    nodos = [(f, c, "NODO_CERRADO") for f, c in NODOS]
    ocupado = {(f + y, c + x) for f, c, _ in nodos for y in (0, 1) for x in (0, 1)}
    ocupado |= {(3 + y, 31 + x) for y in range(3) for x in range(3)}
    base = [fila[:] for fila in p]                       # (sin camino)
    del TRAMOS[:]
    vistas = set()
    for (f0, c0), (f1, c1), modo in RUTAS:
        def rango(a, b):
            return range(a, b + 1) if b >= a else range(a, b - 1, -1)
        if modo == "hv":
            celdas = [(f0, c) for c in rango(c0, c1)] + [(f, c1) for f in rango(f0, f1)]
        else:
            celdas = [(f, c0) for f in rango(f0, f1)] + [(f1, c) for c in rango(c0, c1)]
        tramo = []
        for f, c in celdas:
            agua = (f, c) not in isla
            n = "PUENTE" if agua else "CAMINO"
            pon(p, f, c, n, P_TIERRA)
            if (f, c) not in ocupado and (f, c) not in vistas:
                tramo.append((f, c, n))
                vistas.add((f, c))
        TRAMOS.append(tramo)
    for f, c, n in nodos:
        pon_bloque(p, f, c, n, 2, 2, P_TIERRA)
        pon_bloque(base, f, c, n, 2, 2, P_TIERRA)
    pon_bloque(p, 3, 31, "SANTUARIO", 3, 3, P_TIERRA)
    pon_bloque(base, 3, 31, "SANTUARIO", 3, 3, P_TIERRA)
    texto(p, 28, 2, "FIRE: ENTRAR")
    texto(base, 28, 2, "FIRE: ENTRAR")
    BASE[:] = base
    return p, [(16 * 8, 20 * 8 - 16)]


def agua():
    nombres = ("AGUA0", "AGUA1", "BRILLO")
    filas = sum((T[n] for n in nombres), [])
    fases = []
    for ph in range(8):
        f = []
        for t in range(3):
            r = filas[t * 8:t * 8 + 8]
            f += [(x[8 - ph:] + x[:8 - ph]) if ph else x for x in r]    # hacia la derecha
        fases.append(f)
    return fases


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
    assert [idx[n] for n in ("AGUA0", "AGUA1", "BRILLO")] == [128, 129, 130]
    open("output/sd/MENU2.CHR", "wb").write(chr_(idx))
    open("output/sd/MAPA2.PAN", "wb").write(pan(BASE, idx))
    open("output/sd/MAPA2.AN1", "wb").write(tiles_anim.binario(128, agua(), 6))
    ini, celdas = [], []
    for tr in TRAMOS:
        ini.append(len(celdas))
        celdas += tr
    ini.append(len(celdas))
    assert 3 * len(celdas) < 256, 3 * len(celdas)
    out = ["; Generado por tools/menu2.py: el mapa del mundo 2",
           "tramo2_ini: .byte " + ",".join(str(3 * k) for k in ini),
           "tramo2_celdas:         ; fila, columna, tile"]
    for f, c, n in celdas:
        out.append("    .byte %d, %d, %d" % (f, c, idx[n]))
    for est in ("HECHO", "ABIERTO", "CERRADO"):
        out.append("TM2_NODO_%s = %d" % (est, idx["NODO_%s_00" % est]))
    out.append("nodos2_fila: .byte %s" % ",".join(str(f) for f, c in NODOS))
    out.append("nodos2_col:  .byte %s" % ",".join(str(c) for f, c in NODOS))
    for k, n in enumerate(NOMBRES):
        out.append("nom2_%d: .byte \"%s\", 0" % (k + 1, n))
    out.append("nombres2_lo: .lobytes %s" % ", ".join("nom2_%d" % (k + 1) for k in range(5)))
    out.append("nombres2_hi: .hibytes %s" % ", ".join("nom2_%d" % (k + 1) for k in range(5)))
    open(inc, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    escribe(sys.argv[1])
    if len(sys.argv) > 2:
        p, y = mapa()
        dibuja(p, y, sys.argv[2])
    print(len(T), "tiles")
