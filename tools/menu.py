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
import memoria  # noqa: E402  (direcciones de src/hardware.s)

# Paletas (RGB444): cuatro de 3 colores; el 3 de la paleta 3 es el fondo.
FONDO = 0x011
PAL = [[0x031, 0x163, 0x4A4],      # 0 selva
       [0x214, 0x63B, 0xDBF],      # 1 obsidiana (el título)
       [0x211, 0xA86, 0xEDB],      # 2 tierra, camino y texto (el 3 es el texto)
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
# camino de tierra y puente
tile("CAMINO", ["11111111", "11111111", "11222111", "11222111", "11111111", "11111111", "11111111", "11111111"])
tile("PUENTE", ["32222223", "21111112", "32222223", "21111112", "32222223", "21111112", "32222223", "21111112"])


def bloque(nombre, filas):
    """Bloque de varios tiles: NOMBRE_fila_col."""
    h, w = len(filas) // 8, len(filas[0]) // 8
    for ty in range(h):
        for tx in range(w):
            tile("%s_%d%d" % (nombre, ty, tx), [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]])
    return w, h


def anillo(centro, borde):
    g = [["0"] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if 4.5 <= d <= 7.2:
                g[y][x] = borde if d > 6.2 or (x + y) < 13 else "2"
            elif d < 4.5:
                g[y][x] = centro
    return ["".join(f) for f in g]


bloque("NODO_ABIERTO", anillo("1", "3"))
cerrado = anillo("1", "1")
bloque("NODO_CERRADO", cerrado)
hecho = [list(f) for f in anillo("1", "3")]
for k in range(-3, 4):                                  # la marca de la lanza: un aspa
    hecho[7 + k][7 + k] = "3"
    hecho[7 + k][8 - k] = "3"
bloque("NODO_HECHO", ["".join(f) for f in hecho])
# campamento del Cazador: dos tiendas, una hoguera y un cráneo en una estaca
CAMPO = ["..........3.............",
         ".........323............",
         "........32223...........",
         ".......3222223......3...",
         "......322212223....323..",
         ".....3222111222...32223.",
         "....322211111222.3222223",
         "...3222111111122.2221222",
         "...2221111111122.2111122",
         "........................",
         ".........333............",
         "........31113...........",
         "........31313...........",
         ".........313...3...3....",
         ".........111..3.3.3.3...",
         ".........2.2...3.3.3....",
         ".........2.2..32323232..",
         ".........2.2...232232...",
         ".........2.2..2222222...",
         ".........2.2...22.22....",
         "........................",
         "........................",
         "........................",
         "........................"]
bloque("CAMPO", CAMPO)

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
NODOS = [(21, 3), (14, 9), (19, 16), (12, 30), (7, 30)]  # 1-1 .. 1-4 y el campamento (fila, col;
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


def mapa():
    p = pantalla()
    texto(p, 1, 2, "MUNDO 1")
    texto(p, 1, 25, "LA SELVA")
    selva(p, 3, 26)
    # río: baja casi recto por el centro, algo inclinado
    for f in range(3, 26):
        c = 24 - (f - 3) // 6
        for k in range(3):
            pon(p, f, c + k, "AGUA%d" % ((f + k) % 2) if (f * 3 + k) % 11 else "BRILLO", P_AGUA)
    nodos = [(f, c, "NODO_CERRADO") for f, c in NODOS]
    base = [fila[:] for fila in p]                      # sin camino (MAPA.PAN)
    # camino entre los nodos (y al campamento), por tramos: el tramo k va del
    # nodo k al k+1 y se ve cuando el nivel k+1 está superado (menu.s)
    ocupado = {(f + y, c + x) for f, c, _ in nodos for y in (0, 1) for x in (0, 1)}
    ocupado |= {(4 + y, 31 + x) for y in range(3) for x in range(3)}
    puntos = [(n[0] + 1, n[1] + 1) for n in nodos]     # (el último: el campamento)
    del TRAMOS[:]
    vistas = set()
    for (f0, c0), (f1, c1) in zip(puntos, puntos[1:]):
        tramo = []
        pasos = max(abs(f1 - f0), abs(c1 - c0))
        for k in range(pasos + 1):
            f = round(f0 + (f1 - f0) * k / pasos)
            c = round(c0 + (c1 - c0) * k / pasos)
            agua = base[f][c] and base[f][c][0].startswith(("AGUA", "BRILLO"))
            n = "PUENTE" if agua else "CAMINO"
            pon(p, f, c, n, 2)
            if (f, c) not in ocupado and (f, c) not in vistas:
                tramo.append((f, c, n))
                vistas.add((f, c))
        TRAMOS.append(tramo)
    for f, c, n in nodos:
        pon_bloque(p, f, c, n, 2, 2, 2)
        pon_bloque(base, f, c, n, 2, 2, 2)
    pon_bloque(p, 4, 31, "CAMPO", 3, 3, 2)
    pon_bloque(base, 4, 31, "CAMPO", 3, 3, 2)
    texto(p, 28, 2, "FIRE: ENTRAR")                     # el nombre (fila 27), menu.s
    texto(base, 28, 2, "FIRE: ENTRAR")
    BASE[:] = base
    return p, [(16 * 8, 20 * 8 - 16)]                   # Yara de pie sobre el nodo 1-3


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
    # el camino lo pone menu.s; el agua animada va tras la pantalla (CARGA + 1500)
    open("output/sd/MAPA.PAN", "wb").write(
        pan(BASE, idx) + tiles_anim.binario(idx["AGUA0"], agua(), 6, memoria.CARGA + 1500))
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
