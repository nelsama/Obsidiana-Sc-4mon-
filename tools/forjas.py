"""Los gráficos del 3-2, «Las forjas», en el juego, a partir del arte aprobado
(tools/propuesta_w3_2.py).

Uso: python tools/forjas.py build/forjas.json build/forjas.inc

Escribe:
    output/sd/W3L2.CHR  lo que W3.CHR (el volcán) cambia en este nivel: los tiles
                        de la banda de juego, las llamas, el fondo (banco 1) y
                        las paletas
    output/sd/W3L2S.CHR los sprites del lingote y su cadena
    output/sd/W3B.SKY   el fondo: 14 filas (3-16) x 64 columnas de tile y otras
                        tantas de atributo (bóvedas y hornos)
    build/forjas.json   los metatiles y los tiles animados, para tools/nivel.py
    build/forjas.inc    la tabla del cielo (IRQ de línea), para src/mundo3.s

Pantalla (líneas): HUD 0-23, bóvedas 24-55 (cam/4), hornos 56-103 (cam/2) y
juego 104-231 (filas 5-12 del nivel). La propuesta empezaba la viga en la línea
128; aquí el juego sube hasta la 104 para que se vea la fila que hay sobre la
viga (la cadena por la que se llega y los objetos), y las bóvedas pierden sus
16 líneas de arriba.

Paletas de fondo: la banda de juego sólo puede usar las 0-3 (0 hierro, 1 metal
fundido, 2 bronce y HUD, 3 suelo, con 2 colores: el 3.º es el color de fondo);
el fondo, además, la 4 (pared) y la 5 (horno).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_w3 as pw  # noqa: E402
import animar  # noqa: E402
import propuesta_amazonas as am  # noqa: E402
import propuesta_enemigos3 as e3  # noqa: E402
import propuesta_w3_2 as p2  # noqa: E402
import volcan  # noqa: E402

ORDEN = ("hierro", "metal", "bronce", "suelo", "pared", "horno", "rojo")
HIERRO, METAL, BRONCE, SUELO = range(4)
COLORES = {n: p2.PALS[n] for n in ORDEN if n != "rojo"}
COLORES["suelo"] = (0x323, 0x646, 0x646)
FONDO_SUELO = (200, 0x112)                    # desde esa línea, el fondo (cielo) es el azul marino del suelo
COLORES["rojo"] = (0x213, 0xE52, 0xFC4)    # la 6: los corazones del HUD (como la paleta 6 del 3-1)

N_LEJOS = 14                                # filas 3-16 del tilemap
T_CANAL = volcan.T_LAVA                     # 8 tiles animados (4 x 2)
T_LLAMA = volcan.T_LLAMA                    # y las llamas de los hornos (hasta 16)

# tiles libres en este nivel: los del decorado, los que no usan las llamas y los
# de los sellos y la losa del mundo 1/2
LIBRES = volcan.HUECOS + list(range(212, 216)) + list(range(234, 250)) + [254, 255]
T_LINGOTE = volcan.T_CARRO                  # sprites: 3 del lingote y su cadena

# Patrones de sprite en el 3-2. Los del 155 al 232 son los frames fijos de Yara
# (yara_ani.py): no se tocan. Quedan libres los de soldados, arqueros y perros
# (aquí a los enemigos los dibuja forja.s con sus búferes) y del 233 arriba.
T_CAUTIVA = 38                              # sprites: la cautiva quieta (2 x 4)
T_POSES = 131                               # sus otras poses, donde van los perros

rejilla = volcan.rejilla
corta = volcan.corta


# ------------------------------------------------------------ banda de juego
def viga():
    """Las 8 líneas de arriba: la viga de hierro (por encima se camina)."""
    g = rejilla(16, 16)
    for x in range(16):
        for y in range(8):
            g[y][x] = 3 if y < 2 else 1 if y == 7 else 2
    for x in (3, 11):                       # las marcas del piso
        g[1][x] = g[1][x + 1] = 2
    for x0 in (4,):                         # un perno por metatile
        g[3][x0] = g[3][x0 + 1] = g[4][x0] = g[4][x0 + 1] = 3
        g[5][x0 + 2] = 1
    return g


def cadena(y0=0, alto=16):
    """La cadena gruesa de bronce, en los 8 px de la izquierda (donde Yara se
    agarra: la columna del metatile)."""
    g = rejilla(16, 16)
    for y in range(y0, y0 + alto):
        u = y % 8
        if u < 5:                           # eslabón de frente
            g[y][1], g[y][2], g[y][5], g[y][6] = 3, 2, 2, 1
            if u in (0, 4):
                for x in range(2, 6):
                    g[y][x] = 3 if u == 0 else 1
        if u >= 3 or u == 0:                # eslabón de canto
            g[y][3], g[y][4] = 3, 2
    return g


def viga_con_cadena():
    """Donde la cadena pasa por la viga: a la izquierda, la abrazadera de bronce
    y la cadena debajo; a la derecha, la viga."""
    g = cadena(8, 8)
    for y in range(8):
        for x in range(8):
            g[y][x] = 3 if y < 2 else 1 if y == 7 else 2
    for x in (1, 6):                        # remaches
        g[3][x] = g[4][x] = 3
        g[5][x] = 1
    v = viga()
    for y in range(8):
        g[y][8:] = v[y][8:]
    return g


def suelo(zocalo, junta=False):
    """Chapas de basalto de 32 px (fila 11) y su zócalo (fila 12): como en el arte aprobado
    (propuesta_w3_2). La paleta del suelo sólo tiene 2 colores propios (1 cuerpo, 2 canto y
    puntos); el 3 es el color de fondo, que desde la línea 200 es el azul marino de las juntas
    y de la cinta (ver FONDO_SUELO). Una chapa son dos metatiles: el de la izquierda lleva la junta."""
    g = [[1] * 16 for _ in range(16)]
    if zocalo:                              # una cinta azul marino y debajo el mismo cuerpo
        for x in range(16):
            g[0][x] = g[1][x] = 3
        return g
    for x in range(16):
        g[0][x] = g[1][x] = 2               # el canto claro
    if junta:
        for y in range(2, 16):
            g[y][0] = 3                     # junta
        for y in (4, 5):
            g[y][3] = g[y][4] = 2
    return g


def canal(fase):
    """32 x 16: la superficie del canal de metal fundido."""
    g = rejilla(32, 16)
    for x in range(32):
        ola = int(round(1 + math.sin((x + fase * 4) * math.tau / 16)))
        for y in range(4 + ola, 16):
            g[y][x] = 3 if y < 6 + ola else 1 if y >= 13 else 2
    return g


def canal_fondo():
    g = [[1] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            if y < 2 or (y < 5 and (x + y * 3) % 7 < 3):
                g[y][x] = 2 if y >= 2 else 1
            if y in (8, 9) and x % 16 in (5, 6, 7):
                g[y][x] = 2
    return g


def columna(parte):
    """Columna de hierro del fondo de la sala (no es sólida)."""
    g = rejilla(16, 16)
    for y in range(16):
        for x in range(3, 13):
            g[y][x] = 2 if x in (5, 6) else 1
    if parte == 0:                          # capitel
        for y in range(6):
            for x in range(16):
                g[y][x] = 2 if y < 2 else 1
    if parte == 2:                          # basa
        for y in range(8, 16):
            for x in range(16):
                g[y][x] = 2 if y < 10 else 1
    return g


def yunque():
    """32 x 16: el yunque de un forjador."""
    g = rejilla(32, 16)

    def caja(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                g[y][x] = c
    caja(0, 0, 32, 6, 2)
    caja(0, 0, 32, 2, 3)
    caja(8, 6, 24, 12, 1)
    caja(2, 12, 30, 16, 2)
    caja(2, 12, 30, 13, 3)
    return g


# El lingote que cuelga del gancho (24 x 8, con pinchos; paleta s6) y el
# eslabón de su cadena (paleta s1).
def lingote():
    # (2026-12-17, propuesta A de propuesta_lingote.py: el anterior, de extremos retorcidos, parecía un caramelo)
    g = [["0"] * 24 for _ in range(8)]
    anchos = {1: (3, 20), 2: (2, 21), 3: (1, 22), 4: (1, 22), 5: (0, 23), 6: (0, 23)}
    for r, (a, b) in anchos.items():
        for x in range(a, b + 1):
            g[r][x] = "3" if r == 1 else ("2" if r < 5 else "1")
        g[r][a] = "1" if r > 1 else "2"
        g[r][b] = "1" if r > 1 else "2"
    for x in range(5, 19):                       # el brillo del centro y las grietas del calor
        g[2][x] = "3"
    for x, y in ((6, 3), (7, 4), (8, 4), (13, 3), (14, 4), (15, 4), (16, 3)):
        g[y][x] = "3"
    f = ["".join(r) for r in g]
    f = [x.replace(".", "0") for x in f]
    eslabon = ["00032000", "00300200", "00300200", "00032000", "00021000", "00021000", "00021000", "00032000"]
    return [[x[c:c + 8] for x in f] for c in (0, 8, 16)] + [eslabon]


# ------------------------------------------------------------ los enemigos
# Lancero y Forjador (arte aprobado, propuesta_enemigos3): no caben todos a la
# vez en la memoria de sprites, así que cada enemigo en pantalla carga sólo el
# cuadro que muestra. W3L2E.DAT: un trozo de 512 bytes por cuadro y búfer (hay
# E_BUFS búferes de E_POR patrones): en +0 los patrones tal como van en ese
# búfer (16 bytes cada uno) y en +384 la colocación (n y n x (dx, dy, flags)).
E_POR, E_BUFS = 20, 4
E_PATS = (18, 87, 107, 233)                 # el primer patrón de cada búfer
ENE_PAL = {"b": 0x01, "l": 0x02, "i": 0x02, "r": 0x0B}     # s1, s2 y la s7
CARMESI = (0x101, 0x612, 0xB34)
ANDA = [("anda", k / 6) for k in range(6)]
LAN = ANDA + [("guardia", None), ("carga", None), ("estocada", None), ("alta", None), ("herido", None)]
FORJ = ANDA + [("alza1", None), ("alza2", None), ("golpe1", None), ("golpe2", None), ("golpe3", None),
               ("herido", None)]


def cuadro_ene(L, cadera):
    """[(dx, dy, tile, flags)] del cuadro mirando a la derecha: sprites por
    franjas de 8 px (la mejor altura), dx desde la X del enemigo y dy desde su Y."""
    def celdas(oy):
        out = []
        for y0 in range(oy - 8, e3.H, 8):
            ys = range(max(0, y0), min(e3.H, y0 + 8))
            fin = -1
            for x in range(e3.W):
                if x > fin and any(L.g[y][x] != "." for y in ys):
                    out.append((x, y0))
                    fin = x + 7
        return out

    res = []
    for x0, y0 in min((celdas(oy) for oy in range(8)), key=len):
        g, mat = [], {}
        for y in range(y0, y0 + 8):
            f = ""
            for x in range(x0, x0 + 8):
                c = L.g[y][x] if 0 <= y < e3.H and x < e3.W else "."
                if c in "23":
                    k = L.m[y][x]
                    mat[k] = mat.get(k, 0) + (1.6 if k == "b" else 1)
                f += "0" if c == "." else c
            g.append(f)
        res.append((x0 - (cadera - 8), y0 - 24, g, ENE_PAL[max(mat, key=mat.get) if mat else "l"]))
    assert len(res) <= E_POR, len(res)
    return res


def enemigos():
    out = bytearray()
    cuadros = [cuadro_ene(e3.lancero(p, s), 22) for p, s in LAN]
    cuadros += [cuadro_ene(e3.forjador(p, s), 24) for p, s in FORJ]
    for c in cuadros:
        for _buf in range(E_BUFS):
            trozo = bytearray(512)
            trozo[0:16 * len(c)] = b"".join(bytes(gfx.planos(g)) for _x, _y, g, _f in c)
            col = bytes([len(c)]) + b"".join(bytes([x & 255, y & 255, f]) for x, y, _g, f in c)
            trozo[384:384 + len(col)] = col
            out += trozo
    open("output/sd/W3L2E.DAT", "wb").write(out)
    print("enemigos: %d cuadros, hasta %d sprites" % (len(cuadros), max(map(len, cuadros))))


# ------------------------------------------------------------ la celda
LLAVE = """
................
................
.....3333.......
....32..23......
....3....3......
....32..23......
.....3223.......
......32........
......32........
......32........
......3222......
......32........
......3222......
......32........
.......1........
................
"""


def dintel():
    """El dintel de hierro de la celda (16 x 16, macizo)."""
    g = [[2] * 16 for _ in range(16)]
    for x in range(16):
        g[0][x] = 3
        g[7][x] = g[15][x] = 1
    for y, x in ((3, 3), (3, 11), (11, 7), (11, 15)):
        g[y][x] = 3
        g[y + 1][x] = 1
    return g


def barrote(tipo):
    """8 x 8: 0 barrotes, 1 con travesaño, 2 la punta de abajo."""
    g = rejilla(8, 8)
    for y in range(8):
        for x in (2, 3):
            g[y][x] = 3 if x == 2 else 2
    if tipo == 1:
        for x in range(8):
            g[2][x], g[3][x], g[4][x] = 3, 2, 1
    if tipo == 2:
        g[6][3] = g[7][3] = 0
        g[7][2] = 2
    return g


# Las paletas de sprite que no cambian en el mundo 3 (gfx/paletas.txt).
SPRITES = {0: (0x310, 0xA53, 0xE86), 1: (0x211, 0x863, 0xDB6), 5: (0xC42, 0x821, 0xE86)}


# Las piernas a media zancada (mirando a la derecha, como las de Yara).
PASO = """
......2333332...
......2333232...
.....22333233...
.....22...233...
....22.....233..
....22.....233..
...22......233..
...11......111..
...11.......111.
..111.......111.
..11........111.
.111........111.
.11.........1111
................
"""


def cautiva():
    """(patrones, entradas): la amazona NAIA con la paleta de Yara en tres
    poses: quieta, a media zancada (las dos mirando a la izquierda) y abrazada
    con Yara (que va en el mismo dibujo, con su pelo en la paleta s5).
    patrones = [(número, tile)]; entradas[pose] = [(dx, dy, patrón, flags)]."""
    cfg = animar.lee("gfx/yara/animaciones.txt")
    partes = cfg["partes"]
    naia = am.AMAZONAS[0]

    def dist(a, b):
        return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))

    def s0(c):
        return 0 if c is None else SPRITES[0].index(min(SPRITES[0], key=lambda q: dist(c, q))) + 1

    def amazona(cambio):
        otra = dict(cfg, partes=dict(partes, **cambio))
        g = am.amazona(otra, naia)
        return [[s0(c) for c in f[::-1]] for f in g]     # espejo: cuerpo en 4..19

    quieta = [f[4:20] for f in amazona({})]
    paso = [f[4:20] for f in amazona({"PIERNAS": PASO.strip("\n").split("\n")})]

    # el abrazo: un lienzo de 24 x 32; la cautiva detrás y Yara delante
    lienzo = [[0] * 24 for _ in range(32)]
    pelo = [[0] * 24 for _ in range(32)]
    for y, f in enumerate(amazona({"TORSO": partes["TORSO_ADELANTE"]})):
        for x in range(4, 20):
            if f[x]:
                lienzo[y][x + 2] = f[x]              # (columnas 6..21)
    for nombre, y0 in (("TRENZA", 1), ("CARA", 0), ("TORSO_ADELANTE", 8), ("PIERNAS", 18)):
        for y, f in enumerate(partes[nombre]):
            for x, c in enumerate(f):
                if c not in "123r4" or y0 + y > 31:
                    continue
                cab = nombre == "TRENZA" or (nombre == "CARA" and c in "1r4")
                if cab:
                    pelo[y0 + y][x] = 2 if c == "4" else 1
                    lienzo[y0 + y][x] = 0
                else:
                    lienzo[y0 + y][x] = int(c)
                    pelo[y0 + y][x] = 0
    for y, x0, x1, c in ((11, 11, 19, 3), (12, 11, 19, 2),     # el brazo de Yara
                         (14, 4, 10, 3), (15, 4, 10, 2)):      # y el de la cautiva
        for x in range(x0, x1):
            lienzo[y][x] = c
            pelo[y][x] = 0

    def tiles(g, ancho):
        for ty in range(4):
            for tx in range(ancho):
                t = ["".join(str(c) for c in g[ty * 8 + y][tx * 8:tx * 8 + 8]) for y in range(8)]
                yield tx * 8, ty * 8, t

    pats, entradas = [], {}

    def pon(num, tile):
        pats.append((num, tile))
        return num

    entradas["QUIETA"] = [(dx, dy, pon(T_CAUTIVA + k, t), 0) for k, (dx, dy, t) in enumerate(tiles(quieta, 2))]
    libre = T_POSES
    andando = []
    for k, (dx, dy, t) in enumerate(tiles(paso, 2)):
        if dy < 16:                                  # el cuerpo es el mismo
            andando.append((dx, dy, T_CAUTIVA + k, 0))
        else:
            andando.append((dx, dy, pon(libre, t), 0))
            libre += 1
    entradas["PASO"] = andando
    abrazo = []
    for g, flags in ((pelo, 0x09), (lienzo, 0)):     # el pelo, delante
        for dx, dy, t in tiles(g, 3):
            if any(c != "0" for f in t for c in f):
                abrazo.append((dx, dy, pon(libre, t), flags))
                libre += 1
    entradas["ABRAZO"] = abrazo
    assert libre <= 155, libre                       # (los patrones de los perros)
    return pats, entradas


# ------------------------------------------------------------ fondo
def bovedas():
    """La capa de la propuesta sin sus 16 líneas de arriba (256 x 32)."""
    c = p2.bovedas()
    r = pw.Capa(256, 32)
    r.g = [list(f) for f in c.g[16:48]]
    return r


def hornos(fase):
    """La de la propuesta, con las llamas en las 2 filas de abajo (las que caben
    como tiles animados)."""
    c = p2.hornos(fase)
    f0, f1, f2 = p2.PALS["horno"]
    bo = p2.PALS["bronce"][0]
    for x0 in (24, 152):
        for y in range(8, 48):              # la boca, sin las llamas de la propuesta
            r = 24 if y >= 24 else int(math.sqrt(max(0, 24 ** 2 - ((24 - y) * 1.5) ** 2)))
            c.rect(x0 + 24 - r, y, x0 + 24 + r, y + 1, f0)
        for x in range(x0 + 2, x0 + 46):
            u = (x - x0) * .45 + fase * math.tau / 4
            alto = int(11 + 4 * math.sin(u) + 2 * math.sin(u * 2.3 + fase * 2))
            alto = max(3, min(16, alto - max(0, abs(x - x0 - 24) - 14)))
            c.rect(x, 48 - alto, x + 1, 48, f1)
            c.rect(x, 48 - alto // 2, x + 1, 48, f2)
        for x in range(x0 + 4, x0 + 46, 8):
            c.rect(x, 40, x + 2, 48, bo)
        c.rect(x0, 40, x0 + 48, 42, bo)
    return c


# ------------------------------------------------------------ salida
def main(ruta_json, ruta_inc):
    tiles, indice, libres = {}, {}, iter(LIBRES)

    def tile(t):
        if all(f == "0" * 8 for f in t):
            return 0
        if t not in indice:
            indice[t] = next(libres)
            tiles[indice[t]] = list(t)
        return indice[t]

    meta = {}
    fondo = [tuple("0" * 8 for _ in range(8))]      # el banco 1: el fondo y, al
                                                    # final, lo que dibuja el código
    def movil(t):                           # (su atributo lleva el bit de banco)
        if t not in fondo:
            fondo.append(t)
        return fondo.index(t)

    def mt(nombre, g, x0, y0, pals, prop):
        ts = [tile(corta(g, x0 + 8 * (q & 1), y0 + 8 * (q >> 1))) for q in range(4)]
        if isinstance(pals, int):
            pals = (pals,) * 4
        meta[nombre] = [ts, "".join(map(str, pals)), prop]

    mt("VIGA", viga(), 0, 0, HIERRO, "A")
    mt("CADENA", cadena(), 0, 0, BRONCE, "L")
    mt("VIGA_CAD", viga_con_cadena(), 0, 0, (BRONCE, HIERRO, BRONCE, HIERRO), "AL")
    mt("PISO", suelo(False, True), 0, 0, SUELO, "S")
    mt("PISO_B", suelo(False), 0, 0, SUELO, "S")
    mt("ZOCALO", suelo(True), 0, 0, SUELO, "S")
    mt("CANAL_F", canal_fondo(), 0, 0, METAL, "M")
    for k, nombre in enumerate(("COL_TOP", "COL", "COL_PIE")):
        mt(nombre, columna(k), 0, 0, HIERRO, "-")
    g = yunque()
    mt("YUNQUE_I", g, 0, 0, HIERRO, "A")   # se sube a él (sólo por arriba)
    mt("YUNQUE_D", g, 16, 0, HIERRO, "A")
    g = volcan.portico()
    for r in range(3):
        for c in range(3):
            mt("PUERTA_%d%d" % (r, c), g, 16 * c, 16 * r, BRONCE, "E" if c == 1 and r else "-")
    g = [[0 if c == "." else int(c) for c in f] for f in volcan.CUENTA.strip("\n").split("\n")]
    mt("CUENTA", g, 0, 0, BRONCE, "-")

    # ---- las trampas: trozos del arte aprobado (propuesta_w3_2.juego)
    pw.PALS.clear()
    pw.PALS.update({n: COLORES[n] for n in ORDEN[:4]})

    def trozo(capa, x0, y0, w, h, pon=tile, con=None):
        """[(tile, paleta)] del rectángulo, por filas (pon: en qué banco)."""
        c = pw.Capa(w, h)
        c.g = [list(capa.g[y][x0:x0 + w]) for y in range(y0, y0 + h)]
        todas = dict(pw.PALS)               # (con: a la fuerza en esa paleta)
        if con:
            pw.PALS.clear()
            pw.PALS[con] = todas[con]
        c.ajusta()
        pw.PALS.clear()
        pw.PALS.update(todas)
        out = []
        for ty in range(h // 8):
            for tx in range(w // 8):
                n = c.pal.get((ty, tx))
                if n is None:
                    out.append((0, 0))
                    continue
                t = tuple("".join("0" if c.g[y][x] is None else str(COLORES[n].index(c.g[y][x]) + 1)
                                  for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))
                out.append((pon(t), ORDEN.index(n)))
        return out

    alto, bajo = p2.juego(0, 0, False), p2.juego(0, 6, False)
    # el martillo, 7 columnas (guía, cara de 5, guía): 3 filas de la cabeza, el
    # émbolo (lo de encima), sólo las guías (lo de debajo) y el yunque
    mart = [(t, 0x08 | p) for t, p in
            trozo(alto, 136, 8, 56, 16, movil)
            + trozo(alto, 136, 24, 56, 8, movil, "metal")     # la cara, al rojo
            + trozo(bajo, 136, 8, 56, 8, movil)
            + trozo(alto, 136, 40, 56, 8, movil) + trozo(alto, 136, 72, 56, 8, movil)]
    # y 4 filas con la cabeza 2 px más abajo: el temblor de aviso
    temb = p2.juego(0, 0, False)
    for y in range(8, 34):
        temb.g[y][144:184] = bajo.g[y][144:184] if y < 10 else alto.g[y - 2][144:184]
    mart += [(t, 0x08 | p) for t, p in
             trozo(temb, 136, 8, 56, 16, movil)
             + trozo(temb, 136, 24, 56, 16, movil, "metal")]
    assert len(mart) == 10 * 7, len(mart)
    for r, quieta in enumerate((0, 1, 2, 4)):       # las guías no tiemblan
        for c in (0, 6):
            mart[(6 + r) * 7 + c] = mart[quieta * 7 + c]
    # el crisol (3 metatiles): arriba la viga y sus cadenas
    cris = trozo(alto, 304, 8, 48, 40)
    viga_t = [(tile(corta(viga(), 8 * q, 0)), HIERRO) for q in range(2)]
    for k in range(3):
        for r in range(3):
            if r == 0:
                q = viga_t + [cris[2 * k], cris[2 * k + 1]]
            else:
                f = 2 * r - 1               # filas 1-2 y 3-4 del trozo
                q = [cris[f * 6 + 2 * k], cris[f * 6 + 2 * k + 1],
                     cris[(f + 1) * 6 + 2 * k], cris[(f + 1) * 6 + 2 * k + 1]]
            meta["CRIS_%d%d" % (r, k)] = [[t for t, _ in q], "".join(str(p) for _, p in q),
                                          "A" if r == 0 else "-"]
    # el chorro: centrado bajo el crisol (x + 20 = la 2.ª de 3 columnas de
    # tiles que empiezan en x + 8)
    def chorro(fase):
        g = rejilla(8, 8)
        for y in range(8):
            for x in range(1, 7):
                g[y][x] = 1 if x in (1, 6) else 3 if x in (3, 4) and (y + fase * 4) % 8 < 5 else 2
        return (movil(corta(g, 0, 0)), METAL)

    def salpica(fase):
        g = rejilla(24, 8)
        for y in range(8):
            for x in range(9, 15):
                g[y][x] = 3 if x in (11, 12) else 2
        for x in range(4, 20):
            for y in range(5 + abs(2 * x - 23) // 8, 8):
                g[y][x] = 3 if (x + y + fase) % 3 == 0 else 2
        return [(movil(corta(g, 8 * q, 0)), METAL) for q in range(3)]

    gota = rejilla(8, 8)
    for y, x in ((1, 3), (2, 3), (2, 4), (3, 3), (3, 4)):
        gota[y][x] = 3 if y == 2 else 2
    chor = [chorro(0), chorro(1)] + salpica(0) + salpica(1) + [(movil(corta(gota, 0, 0)), METAL)]
    assert len(chor) == 9

    # ---- la celda: la llave, el dintel, el hueco macizo de la reja y sus barrotes
    g = [[0 if c == "." else int(c) for c in f] for f in LLAVE.strip("\n").split("\n")]
    mt("LLAVE", g, 0, 0, BRONCE, "-")
    mt("DINTEL", dintel(), 0, 0, HIERRO, "S")
    meta["REJA"] = [[0, 0, 0, 0], "0000", "S"]     # (los barrotes los dibuja el código)
    rej = [movil(corta(barrote(k), 0, 0)) for k in range(3)]
    caut, poses = cautiva()

    fases = []                              # el canal: 8 tiles seguidos, 4 pasos
    for f in range(4):
        g = canal(f)
        fases.append([corta(g, 8 * (q % 4), 8 * (q // 4)) for q in range(8)])
    for q in range(8):
        tiles[T_CANAL + q] = list(fases[0][q])
    for m, nombre in enumerate(("CANAL_A", "CANAL_B")):
        meta[nombre] = [[T_CANAL + 2 * m, T_CANAL + 2 * m + 1, T_CANAL + 4 + 2 * m, T_CANAL + 5 + 2 * m],
                        str(METAL) * 4, "M"]
    anim = [{"tile": T_CANAL, "frames": 8, "fases": [sum((list(t) for t in f), []) for f in fases]}]

    # ---- el fondo: bóvedas y hornos
    pw.PALS.clear()                         # (Capa.ajusta usa las de este nivel)
    pw.PALS.update({n: COLORES[n] for n in ORDEN if n != "suelo"})
    bov = bovedas()
    bov.ajusta()
    hor = [hornos(f) for f in range(4)]
    for h in hor:
        h.ajusta()

    def dist(a, b):
        return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))

    def celda(c, pal, ty, tx):
        cols = COLORES[pal]
        return tuple("".join("0" if c.g[y][x] is None else
                             str(cols.index(min(cols, key=lambda q: dist(c.g[y][x], q))) + 1)
                             for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))

    mapa_t, mapa_a, llamas = {}, {}, {}
    for f in range(N_LEJOS):
        for c in range(64):
            mapa_t[f, c], mapa_a[f, c] = 0, 0x08
    for capa, fila0, filas, cuadros in ((bov, 0, 4, [bov]), (hor[0], 4, 6, hor)):
        for ty in range(filas):
            for tx in range(64):
                sx = tx % (capa.w // 8)
                pal = capa.pal.get((ty, sx))
                if pal is None:
                    continue
                fila, p = fila0 + ty, ORDEN.index(pal)
                seq = tuple(celda(m, pal, ty, sx) for m in cuadros)
                if len(set(seq)) > 1:       # una llama: tile animado, banco 0
                    if seq not in llamas:
                        llamas[seq] = T_LLAMA + len(llamas)
                        tiles[llamas[seq]] = list(seq[0])
                    mapa_t[fila, tx], mapa_a[fila, tx] = llamas[seq], p
                else:
                    if seq[0] not in fondo:
                        fondo.append(seq[0])
                    mapa_t[fila, tx], mapa_a[fila, tx] = fondo.index(seq[0]), 0x08 | p
    assert len(fondo) <= 256, len(fondo)
    assert len(llamas) <= 16, len(llamas)
    if llamas:
        grupo = sorted(llamas, key=llamas.get)
        anim.append({"tile": T_LLAMA, "frames": 6,
                     "fases": [sum((list(s[k]) for s in grupo), []) for k in range(4)]})

    json.dump({"metatiles": meta, "anim": anim}, open(ruta_json, "w"), indent=0)

    # ---- W3L2.CHR
    os.makedirs("output/sd", exist_ok=True)
    pal = {}
    for p, nombre in enumerate(ORDEN):
        e0 = p * 4 if p < 4 else 32 + (p - 4) * 4
        for k in range(2 if nombre == "suelo" else 3):      # (la entrada 15 es el fondo)
            pal[e0 + 1 + k] = COLORES[nombre][k]
    for k in range(3):                      # la s7: el carmesí del imperio
        pal[61 + k] = CARMESI[k]
    enemigos()
    yara = [int(l.split()[2]) for l in open("build/yara.txt", encoding="utf-8", errors="replace")
            if l.startswith("s YR_")]
    mios = [n for n, _t in caut] + [p + k for p in E_PATS for k in range(E_POR)]
    assert not set(yara) & set(mios), "se pisan los fijos de Yara"
    assert len(set(mios)) == len(mios) and max(mios) < 256, "patrones repetidos"
    out = b"".join(bytes([0, n] + gfx.planos(tiles[n])) for n in sorted(tiles))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(fondo))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3L2.CHR", "wb").write(out)
    # los sprites del lingote, aparte: forja.s los vuelve a leer tras cada muerte
    # (la recarga de W3S.CHR los pisa con los del carro)
    open("output/sd/W3L2S.CHR", "wb").write(
        b"".join(bytes([1, T_LINGOTE + n] + gfx.planos(t)) for n, t in enumerate(lingote()))
        + b"".join(bytes([1, n] + gfx.planos(t)) for n, t in caut)
        + bytes([255, 255]))

    sky = bytes(mapa_t[f, c] for f in range(N_LEJOS) for c in range(64))
    sky += bytes(mapa_a[f, c] for f in range(N_LEJOS) for c in range(64))
    open("output/sd/W3B.SKY", "wb").write(sky)

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232]:
        v = (p2.fondo(y) if y < FONDO_SUELO[0] else FONDO_SUELO[1]) if y < 232 else 0
        if v != antes:
            cambios.append((y - 1, v))      # (la IRQ, una línea antes)
            antes = v
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/forjas.py\nN_CIELO2 = %d\n" % len(cambios))
        f.write("T_LINGOTE = %d\n" % T_LINGOTE)
        f.write("E_POR = %d\nF_FORJ = %d\n" % (E_POR, len(LAN)))
        f.write(".macro E_PATS\n  .byte %s\n.endmacro\n" % ",".join(map(str, E_PATS)))
        # las poses: cada sprite (dx, dy, patrón, flags), una detrás de otra
        datos = []
        for nombre in ("QUIETA", "PASO", "ABRAZO"):
            f.write("C_%s = %d\nN_%s = %d\n" % (nombre, len(datos), nombre, len(poses[nombre])))
            datos += [v for e in poses[nombre] for v in e]
        assert len(datos) <= 256
        f.write(".macro CAUT_T\n%s.endmacro\n" % "".join(
            "  .byte %s\n" % ",".join(str(v) for v in datos[k:k + 16]) for k in range(0, len(datos), 16)))
        for nombre, valores in (("MART_T", [t for t, _ in mart]), ("MART_P", [p for _, p in mart]),
                                ("CHOR_T", [t for t, _ in chor]),
                                ("REJA_T", rej)):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
        for nombre, valores in (("CIELO2_LINEAS", [c[0] for c in cambios]),
                                ("CIELO2_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO2_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    print("forjas: %d tiles de juego, %d de fondo, %d de llamas, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(fondo), len(llamas), len(meta), len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
