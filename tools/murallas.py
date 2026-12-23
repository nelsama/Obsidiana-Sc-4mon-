"""Los gráficos del 3-3, «Las murallas», en el juego, a partir del arte aprobado
(tools/propuesta_w3_3.py).

Uso: python tools/murallas.py build/murallas.json build/murallas.inc

Escribe:
    output/sd/W3L3.CHR  lo que W3.CHR (el volcán) cambia en este nivel: los tiles
                        de la banda de juego, las llamas, el fondo (banco 1) y
                        las paletas
    output/sd/W3C.SKY   el fondo: 14 filas (3-16) x 64 columnas de tile y otras
                        tantas de atributo (cielo y ciudad ardiendo)
    build/murallas.json los metatiles y los tiles animados, para tools/nivel.py
    build/murallas.inc  la tabla del cielo (IRQ de línea), para src/murallas.s

Pantalla (líneas): HUD 0-23, cielo 24-79 (cam/8), ciudad 80-119 (cam/4) y juego
120-231 (filas 6-12 del nivel). La propuesta empezaba el juego en la 136; aquí
sube 16 para que se vean las cornisas, sus cuentas y el pórtico, y el cielo
pierde esas 16 líneas.

Paletas de fondo: la banda de juego sólo puede usar las 0-3 (0 muro, 1 fuego y
lava, 2 bronce y HUD, 3 madera, con 2 colores: el 3.º es el color de fondo); el
fondo, además, la 4 (cielo), la 5 (humo) y la 6 (lejos).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_w3 as pw  # noqa: E402
import propuesta_w3_3 as p3  # noqa: E402
import propuesta_enemigos3 as e3  # noqa: E402
import enemigos2 as e2  # noqa: E402
import volcan  # noqa: E402

ORDEN = ("muro", "fuego", "bronce", "madera", "cielo", "humo", "rojo", "lejos")
MURO, FUEGO, BRONCE, MADERA = range(4)
COLORES = {n: p3.PALS[n] for n in ORDEN if n not in ("rojo", "lejos")}
COLORES["madera"] = (0x532, 0x975, 0x975)
COLORES["rojo"] = COLORES["fuego"]                 # la 6: los corazones del HUD (como en los demás niveles del 3)
COLORES["lejos"] = (0x102, 0x214, 0xF71)    # el 3.º: las ventanas encendidas
JUEGO = 120                                 # la línea en la que empieza el juego
ALTO_CIELO = 56                             # líneas 24-79
N_LEJOS = 14                                # filas 3-16 del tilemap

T_LAVA, T_LLAMA = volcan.T_LAVA, volcan.T_LLAMA
LIBRES = volcan.HUECOS + list(range(234, 250)) + [215, 254, 255]   # (200-214: llamas)
HONDO = 6                                   # el puente cede hasta 6 px
ROPE_PAIRS = ((0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 1), (1, 0))   # (soga izquierda, derecha)
MAX_COMBA = 4                               # y en reposo baja hasta 4 (la comba)

rejilla = volcan.rejilla
corta = volcan.corta


def caja(g, x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(len(g), y1)):
        for x in range(max(0, x0), min(len(g[0]), x1)):
            g[y][x] = c


# ------------------------------------------------------------ las torres
def sillares(g, y0):
    """Hiladas de 8 px, a matajunta."""
    caja(g, 0, y0, 16, 16, 2)
    for y in range(8, 17, 8):
        if y <= y0:
            continue
        caja(g, 0, y - 1, 16, y, 1)
        x = 8 if (y // 8) % 2 else 0
        caja(g, x, y - 8, x + 1, y - 1, 1)
        caja(g, x + 1, max(y0, y - 8), x + 15, max(y0, y - 8) + 1, 3)


def muro(lado, arriba):
    """lado: 'I' borde izquierdo (claro), 'D' derecho (en sombra), 'C' centro."""
    g = rejilla(16, 16)
    sillares(g, 0)
    if lado == "I":
        caja(g, 0, 0, 3, 16, 1)
    if lado == "D":
        caja(g, 13, 0, 16, 16, 1)
    return g


def almena(lado):
    """El adarve pisable y su zuncho de bronce (paleta del bronce)."""
    g = rejilla(16, 8)
    caja(g, 0, 0, 16, 2, 3)
    caja(g, 0, 2, 16, 6, 2)
    caja(g, 0, 2, 16, 3, 3)
    for x in (4, 12):
        caja(g, x, 4, x + 2, 5, 1)
    caja(g, 0, 6, 16, 8, 1)
    if lado == "I":
        caja(g, 0, 2, 2, 8, 1)
    if lado == "D":
        caja(g, 14, 2, 16, 8, 1)
    return g


def saetera():
    """Una ventana estrecha con luz."""
    g = muro("C", False)
    for y in range(0, 16):
        r = 4 if y > 3 else y + 1
        caja(g, 8 - r, y, 8 + r, y + 1, 1)
    return g


def luz():
    """La luz de la saetera (mitad de abajo de su metatile: paleta del fuego)."""
    g = rejilla(16, 16)
    caja(g, 6, 2, 10, 8, 2)
    caja(g, 7, 1, 9, 2, 2)
    caja(g, 7, 3, 9, 8, 3)
    return g


# ------------------------------------------------------------ puentes y demás
def tablon():
    """El piso del puente: tablones de 8 px y la soga de abajo."""
    g = rejilla(16, 16)
    for x in range(16):
        if x % 8 < 7:
            g[0][x] = 2
            for y in (1, 2, 3):
                g[y][x] = 1
            g[4][x] = 2 if x % 8 in (1, 5) else 1
        g[6][x] = 1
    return g


def poste():
    g = rejilla(16, 16)
    caja(g, 3, 0, 4, 16, 1)
    return g


def baranda():
    """La soga de arriba, a 18 px del piso."""
    g = rejilla(16, 16)
    caja(g, 0, 14, 16, 15, 2)
    caja(g, 0, 15, 16, 16, 1)
    caja(g, 3, 14, 4, 16, 1)
    return g


def cornisa():
    g = rejilla(16, 16)
    caja(g, 0, 0, 16, 2, 3)
    caja(g, 0, 2, 16, 6, 2)
    caja(g, 0, 6, 16, 7, 1)
    for x in (2, 10):
        caja(g, x, 7, x + 4, 9, 1)
    caja(g, 7, 2, 8, 6, 1)
    return g


def cuerda():
    """Soga con nudos, en los 8 px de la izquierda (donde Yara se agarra)."""
    g = rejilla(16, 16)
    for y in range(16):
        x = 3 + (y // 4) % 2
        g[y][x], g[y][x + 1] = 2, 1
        if y % 8 == 6:
            caja(g, 2, y, 7, y + 2, 2)
    return g


def lava(fase):
    """32 x 16: la superficie (como la de la propuesta) y lo hondo."""
    g = rejilla(32, 16)
    for x in range(32):
        ola = int(round(1.5 + 1.5 * math.sin((x + fase * 8) * math.tau / 32)))
        caja(g, x, ola, x + 1, ola + 2, 3)
        caja(g, x, ola + 2, x + 1, 16, 2)
        for y in range(6, 16):
            if math.sin((x + fase * 8) * math.tau / 32 + y * .9) > .7:
                g[y][x] = 1
    return g


def llamas_puente(fase):
    """8 x 16: las llamas de un puente que arde (se repiten de lado a lado)."""
    g = rejilla(8, 16)
    for x, base in enumerate((6, 10, 14, 9, 11, 15, 10, 7)):
        alto = max(3, min(16, int(round(base + 3 * math.sin(x * 1.9 + fase * math.tau / 4)))))
        caja(g, x, 16 - alto, x + 1, 16, 1)
        caja(g, x, 16 - alto * 2 // 3, x + 1, 16, 2)
        caja(g, x, 16 - alto // 3, x + 1, 16, 3)
    return g


# ------------------------------------------------------------ los enemigos
# Arquero y Escudero (arte aprobado, propuesta_enemigos3), como el Lancero y el
# Forjador del 3-2 (tools/forjas.py): cada enemigo en pantalla carga sólo el
# cuadro que muestra. W3L3E.DAT: un trozo de 512 bytes por cuadro y búfer (hay
# E_BUFS búferes de E_POR patrones): en +0 los patrones y en +384 la colocación
# (n y n x (dx, dy, flags)). Los búferes evitan los patrones fijos de Yara
# (155-232), el asta y la brasa de las flechas (48 y 125), los perros (131-154: el búfer que estaba
# en 128 se los pisaba y salían rotos; 2026-12-17) y el 3-1.
E_POR, E_BUFS = 20, 4
E_PATS = (18, 63, 87, 233)
ENE_PAL = {"b": 0x01, "l": 0x02, "i": 0x02, "r": 0x0B}     # s1, s2 y la s7
CARMESI = (0x101, 0x612, 0xB34)
ANDA = [("anda", k / 6) for k in range(6)]
ESC = ANDA + [("bloquea", None), ("prepara", None), ("estocada", None), ("herido", None)]
ARQ = [("quieto1", None), ("quieto2", None), ("tensa1", None), ("tensa2", None), ("tensa3", None),
       ("suelta", None), ("alto", None), ("alto_suelta", None), ("herido", None)]
F_ARQ = len(ESC)                                # el primer cuadro del Arquero
F_MUR = F_ARQ + len(ARQ)                        # y el del murciélago (6 de vuelo y 2 de picada)
T_ASTA, T_BRASA_ = 48, 125


def cuadro_mur(g):
    """El murciélago del mundo 2 (24 x 16, enemigos2.py), con la s7 carmesí:
    sprites por franjas como cuadro_ene; el eje de simetría (x = 12) cae en
    el centro de la caja de actors.s (+8) y la parte de arriba, 8 px bajo su Y."""
    h, w = len(g), len(g[0])

    def celdas(oy):
        out = []
        for y0 in range(oy - 8, h, 8):
            ys = range(max(0, y0), min(h, y0 + 8))
            fin = -1
            for x in range(w):
                if x > fin and any(g[y][x] != "." for y in ys):
                    out.append((x, y0))
                    fin = x + 7
        return out

    res = []
    for x0, y0 in min((celdas(oy) for oy in range(8)), key=len):
        t = ["".join("0" if not (0 <= y < h and x < w) or g[y][x] == "." else g[y][x]
                     for x in range(x0, x0 + 8)) for y in range(y0, y0 + 8)]
        res.append((x0 - 4, y0 + 8, t, ENE_PAL["r"]))
    assert len(res) <= E_POR, len(res)
    return res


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
    cuadros = [cuadro_ene(e3.escudero(p, s), 22) for p, s in ESC]
    cuadros += [cuadro_ene(e3.arquero(p, s), 22) for p, s in ARQ]
    mur = e2.anim_murcielago()
    cuadros += [cuadro_mur(g) for g in mur["VUELA"] + mur["PICA"]]
    for c in cuadros:
        for _buf in range(E_BUFS):
            trozo = bytearray(512)
            trozo[0:16 * len(c)] = b"".join(bytes(gfx.planos(g)) for _x, _y, g, _f in c)
            col = bytes([len(c)]) + b"".join(bytes([x & 255, y & 255, f]) for x, y, _g, f in c)
            trozo[384:384 + len(col)] = col
            out += trozo
    open("output/sd/W3L3E.DAT", "wb").write(out)
    print("enemigos: %d cuadros, hasta %d sprites" % (len(cuadros), max(map(len, cuadros))))
    yara = [int(l.split()[2]) for l in open("build/yara.txt", encoding="utf-8", errors="replace")
            if l.startswith("s YR_")]
    mios = [p + k for p in E_PATS for k in range(E_POR)]
    assert not set(yara) & set(mios), "se pisan los fijos de Yara"
    assert not {T_ASTA, T_BRASA_} & set(mios), "se pisan las flechas"
    assert not set(range(131, 155)) & set(mios), "se pisan los perros"
    assert len(set(mios)) == len(mios) and max(mios) < 256, "patrones repetidos"


# ---- columnas rotas y jirones de humo: por delante de Yara
ROTURA_A = (3, 1, 0, 2, 4, 5, 6, 4, 3, 1, 2, 4, 6, 5, 3, 4)
ROTURA_B = (5, 4, 6, 3, 2, 0, 1, 3, 5, 6, 4, 2, 1, 3, 4, 5)


def junta(a, b, c, d):
    """Cuatro tiles de 8 x 8 (listas de 8 filas) en una rejilla de 16 x 16."""
    return [list(fa) + list(fb) for fa, fb in zip(a, b)] + [list(fc) + list(fd) for fc, fd in zip(c, d)]


def prio_tiles():
    """Los pocos tiles de las columnas y el humo (quedan 15 libres): el fuste de
    14 px (izquierda con raya de luz), su junta, la rotura y el plinto, y tres
    tramas de humo."""
    def t(f):
        return [[f(x, y) for x in range(8)] for y in range(8)]
    sl = t(lambda x, y: 0 if x == 0 else 1 if x == 1 else 3 if x == 3 else 2)   # (más claro que el fondo)
    sr = t(lambda x, y: 0 if x == 7 else 1 if x == 6 else 2)
    sld = t(lambda x, y: sl[y][x] if y < 7 else (1 if x else 0))
    srd = t(lambda x, y: sr[y][x] if y < 7 else (1 if x < 7 else 0))
    def corta_arriba(base, rot, x0):
        return t(lambda x, y: base[y][x] if y >= rot[x0 + x] else 0)
    tla, tra = corta_arriba(sl, ROTURA_A, 0), corta_arriba(sr, ROTURA_A, 8)
    tlb, trb = corta_arriba(sl, ROTURA_B, 0), corta_arriba(sr, ROTURA_B, 8)
    def plinto(base):
        return t(lambda x, y: base[y][x] if y < 4 else 3 if y == 4 else 2 if y == 5 else 1)
    def bola(x, y):             # un jirón: tramado a la mitad en el centro y a un cuarto en el borde
        d = ((x - 7.5) / 8) ** 2 + ((y - 7.5) / 6) ** 2
        if d < .4:
            return (3 if y < 7 else 2) if (x + y) % 2 == 0 else 0
        return 2 if d < 1 and x % 2 == 0 and y % 2 == 0 else 0
    k = [[bola(x, y) for x in range(16)] for y in range(16)]
    ct = lambda x0, y0: [row[x0:x0 + 8] for row in k[y0:y0 + 8]]
    k0, k1, k2, k3 = ct(0, 0), ct(8, 0), ct(0, 8), ct(8, 8)
    return dict(sl=sl, sr=sr, sld=sld, srd=srd, tla=tla, tra=tra, tlb=tlb, trb=trb,
                pl=plinto(sl), pr=plinto(sr), k0=k0, k1=k1, k2=k2, k3=k3)


def prio_col():
    T = prio_tiles()
    return [("PRIO_COL_MID", junta(T["sl"], T["sr"], T["sld"], T["srd"])),
            ("PRIO_COL_TOP_A", junta(T["tla"], T["tra"], T["sl"], T["sr"])),
            ("PRIO_COL_TOP_B", junta(T["tlb"], T["trb"], T["sl"], T["sr"])),
            ("PRIO_COL_BASE", junta(T["sl"], T["sr"], T["pl"], T["pr"]))]


def prio_humo():
    """Tres jirones tramados (se ve a Yara detrás): uno entero y dos sueltos."""
    T = prio_tiles()
    z = T["sl"] and [[0] * 8] * 8
    return [("PRIO_HUMO_0", junta(T["k0"], T["k1"], T["k2"], T["k3"])),
            ("PRIO_HUMO_1", junta(T["k0"], z, z, T["k3"])),
            ("PRIO_HUMO_2", junta(z, z, T["k2"], T["k1"]))]


# ---- el puente cediendo (8 px de ancho; con o sin el poste, en la columna 3)
def tablon_hondo(d, poste):
    """8 x 16: el tablón, d px más abajo, y el poste que baja hasta él."""
    g = rejilla(8, 16)
    piso = tablon()
    for y in range(7):
        g[y + d] = piso[y][0:8]
    if poste:
        caja(g, 3, 0, 4, d, 1)
    return g


def soga_honda(s, poste):
    """8 x 16: la soga (y el arranque del poste), s px más abajo: la mitad de
    arriba es la fila de abajo de su casilla y la de abajo, la de encima del
    tablón."""
    g = rejilla(8, 16)
    caja(g, 0, 6 + s, 8, 7 + s, 2)
    caja(g, 0, 7 + s, 8, 8 + s, 1)
    if poste:
        caja(g, 3, 6 + s, 4, 16, 1)
    return g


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

    def mt(nombre, g, x0, y0, pals, prop):
        ts = [tile(corta(g, x0 + 8 * (q & 1), y0 + 8 * (q >> 1))) for q in range(4)]
        if isinstance(pals, int):
            pals = (pals,) * 4
        meta[nombre] = [ts, "".join(map(str, pals)), prop]

    def pareja(g):
        return [tile(corta(g, 0, 0)), tile(corta(g, 0, 8))]
    tab = [pareja(tablon_hondo(d, p)) for d in range(HONDO + 1) for p in (0, 1)]
    soga = [pareja(soga_honda(s, p)) for s in range((HONDO + 1) // 2 + 1) for p in (0, 1)]
    assert all(n < T_LLAMA or n >= T_LLAMA + 16 for par in tab + soga for n in par)

    for lado in "ICD":
        g = muro(lado, False)
        mt("MURO_" + lado, g, 0, 0, MURO, "S")
        top, a = muro(lado, True), almena(lado)
        top[0:8] = a
        mt("ALMENA_" + lado, top, 0, 0, (BRONCE, BRONCE, MURO, MURO), "S")
    g, l = saetera(), luz()
    g[8:16] = l[0:8]
    mt("SAETERA", g, 0, 0, (MURO, MURO, FUEGO, FUEGO), "S")
    mt("PUENTE", tablon(), 0, 0, MADERA, "A")
    for dl in range(MAX_COMBA + 1):         # el puente con comba: cada mitad de 8 px, su hondura
        for e in range(3):                  # (e = 1 + hondura derecha - izquierda); con el poste a la izquierda
            dr = dl + e - 1
            if 0 <= dr <= MAX_COMBA:
                meta["PV_%d%d" % (dl, e)] = [[tab[2 * dl + 1][0], tab[2 * dr][0], tab[2 * dl + 1][1], tab[2 * dr][1]],
                                             str(MADERA) * 4, "A"]
    mt("POSTE", poste(), 0, 0, MADERA, "-")
    mt("SOGA", baranda(), 0, 0, MADERA, "-")
    mt("CORNISA", cornisa(), 0, 0, MURO, "A")
    g = cornisa()                           # la cornisa sobre un puente: con la soga de arriba debajo
    g[8:16] = baranda()[8:16]
    mt("CORNISA_SOGA", g, 0, 0, (MURO, MURO, MADERA, MADERA), "A")
    # la soga de arriba con comba (baja la mitad que el piso: 0-2 px a cada lado de los 16 px).
    # Variante k de ROPE_PAIRS: PO_k = casilla del poste, SO_k = la de la soga, CS_k = la
    # cornisa con su soga; PN_k y SN_k, las ennegrecidas del puente quemado.
    pb = meta["POSTE"][0][2]                         # el poste entero (su tile de abajo a la izquierda)
    for k, (sl, sr) in enumerate(ROPE_PAIRS):
        ta, tb = soga[2 * sl + 1], soga[2 * sr]       # (a la izquierda, con poste)
        for pal, po, so, cs in ((MADERA, "PO", "SO", "CS"), (MURO, "PN", "SN", None)):
            meta["%s_%d" % (po, k)] = [[ta[1], tb[1], pb, 0], str(pal) * 4, "-"]
            meta["%s_%d" % (so, k)] = [[0, 0, ta[0], tb[0]], str(pal) * 4, "-"]
            if cs:
                meta["%s_%d" % (cs, k)] = [[meta["CORNISA"][0][0], meta["CORNISA"][0][1], ta[0], tb[0]],
                                           str(MURO) * 2 + str(MADERA) * 2, "A"]
    mt("CUERDA", cuerda(), 0, 0, MADERA, "L")
    g = volcan.portico()
    for r in range(3):
        for c in range(3):
            mt("PUERTA_%d%d" % (r, c), g, 16 * c, 16 * r, BRONCE, "E" if c == 1 and r else "-")
    g = [[0 if c == "." else int(c) for c in f] for f in volcan.CUENTA.strip("\n").split("\n")]
    mt("CUENTA", g, 0, 0, BRONCE, "-")
    # lo que va por delante de Yara (prioridad de tile; nivel.py los pone desde 240)
    for nombre, g in prio_col() + prio_humo():
        mt(nombre, g, 0, 0, MURO, "-")

    fases = []                              # la lava: 8 tiles seguidos, 4 pasos
    for f in range(4):
        g = lava(f)
        fases.append([corta(g, 8 * (q % 4), 8 * (q // 4)) for q in range(8)])
    for q in range(8):
        tiles[T_LAVA + q] = list(fases[0][q])
    for m, nombre in enumerate(("LAVA_A", "LAVA_B")):
        meta[nombre] = [[T_LAVA + 2 * m, T_LAVA + 2 * m + 1, T_LAVA + 4 + 2 * m, T_LAVA + 5 + 2 * m],
                        str(FUEGO) * 4, "M"]
    anim = [{"tile": T_LAVA, "frames": 8, "fases": [sum((list(t) for t in f), []) for f in fases]}]

    # ---- el fondo: cielo y ciudad
    pw.PALS.clear()                         # (Capa.ajusta usa las de este nivel)
    pw.PALS.update({n: COLORES[n] for n in ("cielo", "humo", "fuego", "rojo", "lejos")})
    entero = p3.cielo()
    cie = pw.Capa(512, ALTO_CIELO)
    cie.g = [list(f) for f in entero.g[:ALTO_CIELO]]
    cie.ajusta()
    ciu = [p3.ciudad(f) for f in range(4)]
    for c in ciu:
        c.ajusta()

    def dist(a, b):
        return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))

    def celda(c, pal, ty, tx):
        cols = COLORES[pal]
        return tuple("".join("0" if c.g[y][x] is None else
                             str(cols.index(min(cols, key=lambda q: dist(c.g[y][x], q))) + 1)
                             for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))

    fondo = [tuple("0" * 8 for _ in range(8))]      # el banco 1
    mapa_t = {(f, c): 0 for f in range(N_LEJOS) for c in range(64)}
    mapa_a = {k: 0x08 for k in mapa_t}
    llamas = {}
    for capa, fila0, filas, cuadros in ((cie, 0, 7, [cie]), (ciu[0], 7, 5, ciu)):
        for ty in range(filas):
            for tx in range(64):
                sx = tx % (capa.w // 8)
                pal = capa.pal.get((ty, sx))
                if pal is None:
                    continue
                fila, p = fila0 + ty, ORDEN.index(pal)
                seq = tuple(celda(m, pal, ty, sx) for m in cuadros)
                if len(set(seq)) > 1:       # una llama: tile animado, banco 0
                    if seq not in llamas and len(llamas) < 14:    # (2, del puente)
                        llamas[seq] = T_LLAMA + len(llamas)
                        tiles[llamas[seq]] = list(seq[0])
                    if seq in llamas:
                        mapa_t[fila, tx], mapa_a[fila, tx] = llamas[seq], p
                        continue
                if seq[0] not in fondo:
                    fondo.append(seq[0])
                mapa_t[fila, tx], mapa_a[fila, tx] = fondo.index(seq[0]), 0x08 | p
    assert len(fondo) <= 256, len(fondo)
    # las de los puentes, detrás de las de la ciudad (mismo grupo animado)
    fases_p = [llamas_puente(f) for f in range(4)]
    ids = []
    for y0 in (0, 8):
        seq = tuple(tuple(corta(g, 0, y0)) for g in fases_p)
        assert len(llamas) < 16, "no caben las llamas del puente"
        llamas[seq] = T_LLAMA + len(llamas)
        tiles[llamas[seq]] = list(seq[0])
        ids.append(llamas[seq])
    meta["FUEGO"] = [[ids[0], ids[0], ids[1], ids[1]], str(FUEGO) * 4, "-"]
    if llamas:
        grupo = sorted(llamas, key=llamas.get)
        anim.append({"tile": T_LLAMA, "frames": 6,
                     "fases": [sum((list(s[k]) for s in grupo), []) for k in range(4)]})

    # el puente cediendo: los tiles de cada hondura (la soga baja la mitad)

    json.dump({"metatiles": meta, "anim": anim}, open(ruta_json, "w"), indent=0)

    # ---- W3L3.CHR
    os.makedirs("output/sd", exist_ok=True)
    pal = {}
    for p, nombre in enumerate(ORDEN):
        e0 = p * 4 if p < 4 else 32 + (p - 4) * 4
        for k in range(2 if nombre == "madera" else 3):     # (la entrada 15 es el fondo)
            pal[e0 + 1 + k] = COLORES[nombre][k]
    out = b"".join(bytes([0, n] + gfx.planos(tiles[n])) for n in sorted(tiles))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(fondo))
    for k in range(3):                      # la s7: el carmesí del imperio
        pal[61 + k] = CARMESI[k]
    enemigos()
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3L3.CHR", "wb").write(out)

    sky = bytes(mapa_t[f, c] for f in range(N_LEJOS) for c in range(64))
    sky += bytes(mapa_a[f, c] for f in range(N_LEJOS) for c in range(64))
    open("output/sd/W3C.SKY", "wb").write(sky)

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232]:
        v = p3.fondo(y) if y < 232 else 0
        if v != antes:
            cambios.append((y - 1, v))      # (la IRQ, una línea antes)
            antes = v
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/murallas.py\nN_CIELO3 = %d\n" % len(cambios))
        f.write("HONDO = %d\nE_POR = %d\nF_ARQ = %d\nF_MUR = %d\n" % (HONDO, E_POR, F_ARQ, F_MUR))
        f.write(".macro E_PATS\n  .byte %s\n.endmacro\n" % ",".join(map(str, E_PATS)))
        # por hondura d y poste p (índice 2 d + p): el tile de arriba y el de abajo
        for nombre, valores in (("TAB_ARR", [a for a, _ in tab]), ("TAB_ABA", [b for _, b in tab]),
                                ("SOGA_ARR", [a for a, _ in soga]), ("SOGA_ABA", [b for _, b in soga]),
                                ("CIELO3_LINEAS", [c[0] for c in cambios]),
                                ("CIELO3_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO3_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    print("murallas: %d tiles de juego, %d de fondo, %d de llamas, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(fondo), len(llamas), len(meta), len(cambios)))


if __name__ == "__main__":
    main(*sys.argv[1:])
