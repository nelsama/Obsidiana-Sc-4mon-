"""Pantallas de título y del mapa del mundo (fase 7a), hechas con tiles de
8x8 y sus propias paletas: el juego cargará MENU.CHR (estos tiles) en lugar
de W1.CHR mientras se ven.

Uso: python tools/menu.py build/menu.inc [vista_titulo.png vista_mapa.png]

Escribe en output/sd:
  MENU.CHR    tiles (desde el 128) y paletas, en el formato de W1.CHR
  TITULO.PAN  pantalla de 40x30: 1200 bytes de tile (ASCII = texto) y 300 de
  MAPA.PAN    paleta (2 bits por celda, 4 celdas por byte, la primera abajo)
y en build/menu.inc las constantes que usa src/menu.s (tiles de los nodos,
posición de cada nodo y de Yara, filas del menú).

Aprobado el 2026-11-29. La paleta 3 sólo tiene 2 colores: su color 3 es el
fondo de la pantalla (entrada 15), como en el juego.
"""
import math
import random
import sys

sys.path.insert(0, "tools")
import gfx  # noqa: E402

# Paletas (RGB444): cuatro de 3 colores; el 3 de la paleta 3 es el fondo.
FONDO = 0x011
PAL = [[0x031, 0x163, 0x4A4],      # 0 selva
       [0x214, 0x63B, 0xDBF],      # 1 obsidiana (el título)
       [0x631, 0xB95, 0xEDB],      # 2 tierra, camino y texto (el 3 es el texto)
       [0x247, 0x5AD, FONDO]]      # 3 agua (2 colores)
P_SELVA, P_OBS, P_TIERRA, P_AGUA = 0, 1, 2, 3

T = {}                              # nombre -> (filas de 8 caracteres)


def tile(nombre, filas):
    assert len(filas) == 8 and all(len(f) == 8 for f in filas), nombre
    T[nombre] = filas


# --- selva vista desde arriba: matas de hojas (4 variantes)
rnd = random.Random(3)
for v in range(4):
    g = [["1"] * 8 for _ in range(8)]
    for _ in range(5):
        cx, cy, r = rnd.randrange(8), rnd.randrange(8), rnd.choice((1.6, 2.2, 2.8))
        for y in range(8):
            for x in range(8):
                for dx in (-8, 0, 8):
                    for dy in (-8, 0, 8):
                        d = math.hypot(x - cx + dx, y - cy + dy)
                        if d <= r:
                            g[y][x] = "3" if d < r * 0.45 and (x + y) % 2 else "2"
    tile("SELVA%d" % v, ["".join(f) for f in g])
# borde de la selva (silueta hacia arriba, para el título)
for v in range(2):
    g = [["0"] * 8 for _ in range(8)]
    for x in range(8):
        alto = 3 + int(2.5 * (1 + math.sin((x + v * 4) * 0.9)))
        for y in range(8 - alto, 8):
            g[y][x] = "1" if y < 8 - alto + 1 else ("2" if (x + y + v) % 3 else "1")
    tile("BORDE%d" % v, ["".join(f) for f in g])
# agua (2 variantes)
tile("AGUA0", ["11111111", "11222111", "12111211", "11111111", "11111222", "11112111", "11111111", "22111111"])
tile("AGUA1", ["11111111", "21111122", "12211211", "11111111", "11122111", "11211211", "11111111", "11111111"])
tile("BRILLO", ["11111111", "11111111", "11122111", "11111111", "11111111", "11111221", "11111111", "11111111"])
# camino de tierra (3 variantes: calzada clara, borde pisado abajo) y puente
for v in range(3):
    g = [["2"] * 8 for _ in range(8)]
    for x in range(8):
        if (x + v) % 3:
            g[0][x] = "3"
        g[7][x] = "1"
        if (x + v) % 2 == 0:
            g[6][x] = "1" if (x * 3 + v) % 5 == 0 else "2"
    for k in range(2):                                  # guijarros
        gx, gy = (v * 3 + k * 4 + 1) % 8, (2 + v + k * 2) % 5 + 1
        g[gy][gx] = "3" if k == 0 else "1"
    tile("CAMINO%d" % v, ["".join(f) for f in g])
# la selva del mapa: copas de árbol (12 variantes que se repiten sin costuras) y claros de hierba
rnd2 = random.Random(11)
for v in range(12):
    g = [["0"] * 8 for _ in range(8)]
    copas = []
    for _ in range(3 + v % 2):
        copas.append((rnd2.uniform(0, 8), rnd2.uniform(0, 8), rnd2.uniform(2.6, 3.5)))
    for cx, cy, r in copas:
        for y in range(8):
            for x in range(8):
                for dx in (-8, 0, 8):
                    for dy in (-8, 0, 8):
                        d = math.hypot(x - cx + dx, (y - cy + dy) * 1.1) / r
                        if d < 1:
                            luz = (cx - x - dx) * .5 + (cy - y - dy) * .7
                            g[y][x] = "1" if d > .8 else ("3" if luz > 1.2 and d < .65 else "2")
    for k in range(3):                                  # hojas sueltas
        x, y = rnd2.randrange(8), rnd2.randrange(8)
        if g[y][x] == "2":
            g[y][x] = "1"
    tile("JUNGLA%d" % v, ["".join(f) for f in g])
for v in range(5):
    g = [["3"] * 8 for _ in range(8)]
    for k in range(7):
        x, y = rnd2.randrange(8), rnd2.randrange(8)
        g[y][x] = "2"
        if k % 3 == 0 and y > 0:
            g[y - 1][x] = "2"
    if v % 2:
        g[rnd2.randrange(8)][rnd2.randrange(8)] = "1"
    tile("HIERBA%d" % v, ["".join(f) for f in g])
tile("PUENTE", ["32222223", "21111112", "32222223", "21111112", "32222223", "21111112", "32222223", "21111112"])


def bloque(nombre, filas):
    """Bloque de varios tiles: NOMBRE_fila_col."""
    h, w = len(filas) // 8, len(filas[0]) // 8
    for ty in range(h):
        for tx in range(w):
            tile("%s_%d%d" % (nombre, ty, tx), [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]])
    return w, h


def nodo_g(anillo, glifo, marca=False):
    """Un nodo: losa oscura con un anillo y, dentro, la hoja de la selva (o, el superado, una marca)."""
    g = [["1"] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 5.4 <= d <= 7.3:
                g[y][x] = anillo if (d > 6.2 or (x + y) < 13) else "2"
    if marca:                                            # superado: una marca de lanza
        for k in range(-3, 4):
            g[8 + k][8 + k] = glifo
            g[8 + k][7 - k] = glifo
        return ["".join(f) for f in g]
    for k in range(-5, 5):
        ancho = 3.4 * math.sin((k + 5.5) / 11 * math.pi)
        for dx in range(-4, 4):
            if abs(dx + .5) <= ancho * .62:
                g[8 + k][8 + dx] = glifo
        g[8 + k][7 if k % 2 else 8] = "1"                # nervio central
    return ["".join(f) for f in g]


bloque("NODO_ABIERTO", nodo_g("3", "3"))
bloque("NODO_CERRADO", nodo_g("2", "2"))
bloque("NODO_HECHO", nodo_g("3", "3", True))
# campamento del Cazador: suelo pisado, una tienda de piel, la hoguera y un cráneo en una estaca
g = [["1"] * 24 for _ in range(24)]
for y in range(24):
    for x in range(24):
        if math.hypot(x - 11.5, (y - 11.5) * 1.04) < 11.6:
            g[y][x] = "1" if (x * 7 + y * 3) % 11 == 0 else "2"
for i in range(11):                                      # la tienda
    y = 3 + i
    ancho = 1 + int(i * .8)
    for x in range(-ancho, ancho + 1):
        borde = i == 10 or abs(x) == ancho
        g[y][7 + x] = "1" if borde else ("3" if x <= 0 else "2")
for y in range(10, 14):                                  # su puerta
    for x in range(-1, 2):
        if abs(x) <= (y - 9) // 2:
            g[y][7 + x] = "1"
for y in range(8, 16):                                   # la estaca y el cráneo
    g[y][19] = "1"
for y in range(5, 8):
    for x in range(18, 21):
        g[y][x] = "3"
g[6][18] = g[6][20] = "1"
for x in range(11, 17):                                  # la hoguera: piedras y llama
    g[19][x] = "1"
for i, (w, c) in enumerate(((0, "3"), (1, "3"), (1, "2"), (2, "2"), (2, "1"))):
    for x in range(-w, w + 1):
        g[18 - i][14 + x] = c
bloque("CAMPO", ["".join(f) for f in g])

# --- letras del título (8x12 ampliadas al doble: 16x24, 2x3 tiles)
LETRAS = {
    "O": ["..####..", ".##..##.", "##....##", "##....##", "##....##", "##....##",
          "##....##", "##....##", "##....##", "##....##", ".##..##.", "..####.."],
    "B": ["######..", "##...##.", "##....##", "##....##", "##...##.", "######..",
          "##...##.", "##....##", "##....##", "##....##", "##...##.", "######.."],
    "S": ["..#####.", ".##...##", "##......", "##......", ".##.....", "..####..",
          ".....##.", "......##", "......##", "......##", "##...##.", ".#####.."],
    "I": ["..####..", "...##...", "...##...", "...##...", "...##...", "...##...",
          "...##...", "...##...", "...##...", "...##...", "...##...", "..####.."],
    "D": ["#####...", "##..##..", "##...##.", "##....##", "##....##", "##....##",
          "##....##", "##....##", "##....##", "##...##.", "##..##..", "#####..."],
    "A": ["...##...", "..####..", ".##..##.", ".##..##.", "##....##", "##....##",
          "########", "##....##", "##....##", "##....##", "##....##", "##....##"],
    "N": ["##....##", "###...##", "###...##", "####..##", "##.##.##", "##.##.##",
          "##..####", "##...###", "##...###", "##....##", "##....##", "##....##"],
}
for ch, b in LETRAS.items():
    g = [["0"] * 16 for _ in range(24)]
    for y in range(24):
        for x in range(16):
            if b[y // 2][x // 2] == "#":
                g[y][x] = "2"
    for y in range(24):                                 # cara con luz arriba y a
        for x in range(16):                             # la izquierda, brillos
            if g[y][x] != "2":
                continue
            arriba = y == 0 or g[y - 1][x] == "0"
            izq = x == 0 or g[y][x - 1] == "0"
            if arriba or izq or (x + 2 * y) % 11 == 0:
                g[y][x] = "3"
    for y in range(23, -1, -1):                         # canto oscuro: 1 px a la
        for x in range(15, -1, -1):                     # derecha y abajo
            if g[y][x] == "0" and ((x > 0 and g[y][x - 1] in "23") or
                                   (y > 0 and g[y - 1][x] in "23")):
                g[y][x] = "1"
    bloque("L" + ch, ["".join(f) for f in g])

# ---------------------------------------------------------------- pantallas
FUENTE = {}                                             # la fuente de la placa (vista)
FILA_MENU = 15
NODOS = [(22, 3), (15, 10), (21, 17), (15, 30), (7, 30)]  # 1-1 .. 1-4 y el campamento (fila, col;
#                                                   col <= 30: Yara en el mapa usa X de 8 bits)
TRAMOS = []                                             # celdas del camino (mapa())
BASE = []                                               # el mapa sin camino
NOMBRES = ["LA SELVA", "LAS RUINAS", "LOS TRES SELLOS", "EL ULTIMO PASO", "EL CAZADOR"]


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


def selva(p, f0, f1, c0=0, c1=40):
    for f in range(f0, f1):
        for c in range(c0, c1):
            pon(p, f, c, "SELVA%d" % ((c * 7 + f * 3 + (c * f) % 5) % 4), 0)


def titulo():
    p = pantalla()
    selva(p, 0, 3)
    x = 7
    for ch in "OBSIDIANA":
        pon_bloque(p, 6, x, "L" + ch, 2, 3, P_OBS)
        x += 3
    texto(p, 10, 10, "LA LANZA DE OBSIDIANA")
    texto(p, FILA_MENU, 14, "NUEVA PARTIDA")      # CONTINUAR y el cursor, menu.s
    texto(p, FILA_MENU + 4, 14, "SALIR")              # reinicia con autoarranque
    for c in range(40):
        pon(p, 24, c, "BORDE%d" % (c % 2), 0)
    selva(p, 25, 30)
    return p, [(64, 120)]                               # Yara (sprite) junto al menú


NODOS_RIO = 25                                         # centro del río (ondula un poco)


def rio_col(f):
    return NODOS_RIO + round(1.6 * math.sin(f / 2.6))


def linea(a, b):
    """Celdas (fila, col) de un tramo recto de a a b (los dos extremos incluidos)."""
    (f0, c0), (f1, c1) = a, b
    assert f0 == f1 or c0 == c1, (a, b)
    return [(f, c) for f in range(min(f0, f1), max(f0, f1) + 1) for c in range(min(c0, c1), max(c0, c1) + 1)]


# El camino de cada tramo (del nodo k al k+1), por esquinas: sale del lado del nodo, gira en
# ángulo recto y llega por otro lado. Ocupan celdas de una; el que cruza el río es un puente.
RUTAS = [[(23, 5), (23, 10), (17, 10)],
         [(16, 12), (16, 18), (20, 18)],
         [(22, 19), (22, 30), (17, 30)],
         [(14, 30), (9, 30)]]


def mapa():
    p = pantalla()
    texto(p, 1, 2, "MUNDO 1")
    texto(p, 1, 25, "LA SELVA")
    for f in range(3, 26):                              # la selva: copas de árbol
        for c in range(40):
            pon(p, f, c, "JUNGLA%d" % ((c * 7 + f * 5 + (c * f) % 7) % 12), 0)
    rio = {(f, c) for f in range(3, 26) for c in range(rio_col(f) - 1, rio_col(f) + 2)}
    sitios = [(f + 1, c + 1, 4.2, 3.2) for f, c in NODOS] + [(5.5, 32.5, 4.4, 3.8)]
    for f in range(3, 26):                              # los claros de hierba, junto a cada nodo
        for c in range(40):
            for cf, cc, rf, rc in sitios:
                d = ((f - cf) / rf) ** 2 + ((c - cc) / rc) ** 2
                if d + (((c * 73856093) ^ (f * 19349663)) & 0xFFFF) % 100 / 100 * .5 < 1:
                    pon(p, f, c, "HIERBA%d" % ((c * 3 + f) % 5), 0)
                    break
    for f, c in sorted(rio):                            # el río: baja desde arriba y ondula
        pon(p, f, c, "AGUA%d" % ((f + c) % 2) if (f * 3 + c) % 11 else "BRILLO", P_AGUA)
    nodos = [(f, c, "NODO_CERRADO") for f, c in NODOS]
    base = [fila[:] for fila in p]                      # sin camino (MAPA.PAN)
    # el tramo k va del nodo k al k+1 y se ve cuando el nivel k+1 está superado (menu.s)
    ocupado = {(f + y, c + x) for f, c, _ in nodos for y in (0, 1) for x in (0, 1)}
    ocupado |= {(4 + y, 31 + x) for y in range(3) for x in range(3)}
    del TRAMOS[:]
    vistas = set()
    for ruta in RUTAS:
        tramo = []
        for a, b in zip(ruta, ruta[1:]):
            for f, c in linea(a, b):
                if (f, c) in vistas:
                    continue
                vistas.add((f, c))
                n = "PUENTE" if (f, c) in rio else "CAMINO%d" % ((f * 5 + c * 3) % 3)
                pon(p, f, c, n, 2)
                if (f, c) not in ocupado:
                    tramo.append((f, c, n))
        TRAMOS.append(tramo)
    for f, c, n in nodos:
        pon_bloque(p, f, c, n, 2, 2, 2)
        pon_bloque(base, f, c, n, 2, 2, 2)
    pon_bloque(p, 4, 31, "CAMPO", 3, 3, 2)
    pon_bloque(base, 4, 31, "CAMPO", 3, 3, 2)
    texto(p, 28, 2, "FIRE: ENTRAR")                     # el nombre (fila 27), menu.s
    texto(base, 28, 2, "FIRE: ENTRAR")
    BASE[:] = base
    return p, [(10 * 8, 15 * 8 - 16)]                   # Yara de pie sobre el nodo 1-2


def agua(nombres=("AGUA0", "AGUA1", "BRILLO"), horizontal=False):
    """El río fluye: los tiles de agua se desplazan 1 px por fase, hacia abajo
    (el del mapa, que baja por el valle) o, con horizontal, hacia la derecha
    (el de la página 3 de la historia, que cruza la pantalla de lado a lado)."""
    filas = sum((T[n] for n in nombres), [])
    fases = []
    for ph in range(8):
        f = []
        for t in range(len(nombres)):
            r = filas[t * 8:t * 8 + 8]
            if horizontal:
                f += [(x[8 - ph:] + x[:8 - ph]) if ph else x for x in r]
            else:
                f += (r[8 - ph:] + r[:8 - ph]) if ph else r
        fases.append(f)
    return fases


def dibuja(p, yaras, ruta):
    img = [[gfx.rgb(FONDO)] * 320 for _ in range(240)]
    fuente = {}
    for f in range(30):
        for c in range(40):
            if not p[f][c]:
                continue
            nombre, pal = p[f][c]
            filas = letra(nombre[1]) if nombre[0] == "@" else T[nombre]
            for y in range(8):
                for x in range(8):
                    v = int(filas[y][x].replace(".", "0"))
                    if v:
                        img[f * 8 + y][c * 8 + x] = gfx.rgb(PAL[pal][v - 1])
    ani = yara_lanza()
    for x0, y0 in yaras:
        for y in range(32):
            for x in range(16):
                if ani[y][x] != ".":
                    img[y0 + y][x0 + x] = gfx.rgb([0x310, 0xA53, 0xE86][int(ani[y][x]) - 1])
    gfx.png(ruta, img, 2)


def letra(ch):
    """La fuente de la placa (la del emulador, que la copia del VHDL)."""
    if not FUENTE:
        import os
        import re
        ruta = os.path.join(os.environ.get("EMU_DIR", r"D:\Proyectos\EmuladorFpga6502"),
                            "src", "video", "font_c64.h")
        v = [int(x, 16) for x in re.findall(r"0x([0-9A-F]{2})", open(ruta).read().split("{", 1)[1])]
        for k in range(96):
            FUENTE[chr(32 + k)] = ["".join("3" if b >> (7 - x) & 1 else "." for x in range(8))
                                   for b in v[k * 8:k * 8 + 8]]
    return FUENTE.get(ch, ["........"] * 8)


def yara_lanza():
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    f = [l for l in s if l.startswith("f QUIETA1_L ")][0].split()[4:]
    g = []
    for ty in range(4):
        for r in range(8):
            g.append("".join(pats[int(f[ty * 2 + tx])][r] for tx in range(2)))
    return g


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


def escribe(inc):
    import os
    assert len(T) <= 128, len(T)
    idx = indices()
    os.makedirs("output/sd", exist_ok=True)
    t = titulo()[0]
    mapa()
    open("output/sd/MENU.CHR", "wb").write(chr_(idx))
    open("output/sd/TITULO.PAN", "wb").write(pan(t, idx))
    import tiles_anim
    assert [idx[n] for n in ("AGUA0", "AGUA1", "BRILLO")] == [idx["AGUA0"] + k for k in range(3)]
    # el camino lo pone menu.s; el agua animada, en MAPA.AN1
    open("output/sd/MAPA.PAN", "wb").write(pan(BASE, idx))
    open("output/sd/MAPA.AN1", "wb").write(tiles_anim.binario(idx["AGUA0"], agua(), 6))
    anim = ["; Generado por tools/menu.py: los tramos del camino del mapa"]
    ini, celdas = [], []
    for tr in TRAMOS:
        ini.append(len(celdas))
        celdas += tr
    ini.append(len(celdas))
    assert 3 * len(celdas) < 256
    anim.append("N_TRAMOS = %d" % len(TRAMOS))
    anim.append("tramo_ini: .byte " + ",".join(str(3 * k) for k in ini))
    anim.append("tramo_celdas:          ; fila, columna, tile")
    for f, c, n in celdas:
        anim.append("    .byte %d, %d, %d" % (f, c, idx[n]))
    open(os.path.splitext(inc)[0] + "_anim.inc", "w").write("\n".join(anim) + "\n")
    out = ["; Generado por tools/menu.py", "N_NODOS = %d" % len(NODOS),
           "FILA_MENU = %d" % FILA_MENU, "MENU_CHR_TAM = %d" % len(chr_(idx))]
    for est in ("HECHO", "ABIERTO", "CERRADO"):
        out.append("TM_NODO_%s = %d" % (est, idx["NODO_%s_00" % est]))
    for k in ("NODO_HECHO", "NODO_ABIERTO", "NODO_CERRADO"):     # bloques seguidos
        a = [idx["%s_%d%d" % (k, y, x)] for y in range(2) for x in range(2)]
        assert a == list(range(a[0], a[0] + 4)), (k, a)
    out.append(".macro NODOS_FILA\n  .byte %s\n.endmacro" % ",".join(str(f) for f, c in NODOS))
    out.append(".macro NODOS_COL\n  .byte %s\n.endmacro" % ",".join(str(c) for f, c in NODOS))
    for k, n in enumerate(NOMBRES):
        out.append(".macro NOMBRE_%d\n  .byte \"%s\", 0\n.endmacro" % (k + 1, n))
    open(inc, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    escribe(sys.argv[1])
    if len(sys.argv) > 3:
        p, y = titulo()
        dibuja(p, y, sys.argv[2])
        p, y = mapa()
        dibuja(p, y, sys.argv[3])
    print(len(T), "tiles")
