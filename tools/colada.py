"""Los gráficos del 3-4, «La colada», en el juego, a partir del arte aprobado
(tools/propuesta_w3_4.py).

Uso: python tools/colada.py build/colada.json build/colada.inc

Escribe:
    output/sd/W3L4.CHR  lo que W3.CHR (el volcán) cambia en este nivel: los tiles
                        de la banda de juego, la lava animada, el fondo (banco 1)
                        y las paletas
    output/sd/W3D.SKY   el fondo: 8 filas (3-10) x 64 columnas de tile y otras
                        tantas de atributo (cráter y ladera)
    build/colada.json   los metatiles y los tiles animados, para tools/nivel.py
    build/colada.inc    la tabla del cielo (IRQ de línea), para src/colada.s

Pantalla (líneas): HUD 0-23, cráter 24-71 (cam/8), ladera 72-87 (cam/4) y juego
88-231 (filas 4-12 del nivel). La propuesta empezaba el juego en la 104; aquí
sube 16 para que se vea la fila 4 (la cuenta de la repisa) y la ladera pierde
sus 16 líneas de arriba (el cielo, vacío).

Paletas de fondo: la banda de juego sólo puede usar las 0-3 (0 roca, 1 lava,
2 bronce y HUD, 3 ascua); el fondo, además, la 4 (humo), la 5 (lejos) y la 6
(fuego, que son también los corazones del HUD: PAL_ROJA).

La lava (fila 12) son 16 tiles: 8 animados (la cresta: 4 pasos, T_LAVA) y 8 de
costra. Hasta la fase 2 está quieta en la fila 12; entonces pasa a la tabla de
scroll en Y.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_4 as p4  # noqa: E402
import volcan  # noqa: E402
import mapa_w3l4 as ml  # noqa: E402
import propuesta_enemigos3 as e3  # noqa: E402
import forjas  # noqa: E402
import murallas  # noqa: E402
import enemigos2 as e2  # noqa: E402

ORDEN = ("roca", "lava", "bronce", "ascua", "humo", "lejos", "fuego", "corteza")
ROCA, LAVA, BRONCE, ASCUA = range(4)
# La 8.ª paleta (antes "hierro", sin uso en el fondo): la lava de la montaña (2026-12-17), con el color del muro
# lejano (0x412) como primero: las celdas del río (lava arriba, muro debajo) y las del filo del cono quepan en una paleta.
COLORES = {n: p4.PALS[n] for n in ORDEN if n != "corteza"}
COLORES["corteza"] = (0x412, 0xF72, 0xFD4)
# La entrada 15 de la paleta (el 3.er color de la paleta 3) es el color de fondo, que la IRQ cambia
# línea a línea: en la 3 (ascua) el color vivo va primero y el rojo, el más parecido al fondo, el último.
_o, _r, _v = COLORES["ascua"]
COLORES["ascua"] = (_v, _o, _r)
L_RIO = 205                                 # la lava en el río: las balsas (a 200) flotan 5 px sobre su cresta
T_BALSA, T_BALSA_B, T_BURBUJA = 245, 249, 53    # patrones de sprite: balsa, balsa al rojo, burbujas y vapor
JUEGO = 88                                  # la línea en la que empieza el juego
T_LAVA, T_LLAMA = volcan.T_LAVA, volcan.T_LLAMA
LIBRES = volcan.HUECOS + list(range(234, 250)) + [214, 215, 254, 255]    # (sin braseros)
F_LEJOS, N_FONDO_F = 3, 8                   # filas 3-10 del tilemap

rejilla = volcan.rejilla
corta = volcan.corta


def dist(a, b):
    return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))


def celda(c, pal, ty, tx):
    """El patrón (8 cadenas de 8 cifras) de la celda (ty, tx) de la capa c, con los colores de pal."""
    cols = COLORES[pal]
    return tuple("".join("0" if c.g[y][x] is None else
                         str(cols.index(min(cols, key=lambda q: dist(c.g[y][x], q))) + 1)
                         for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))


def paleta(nombres):
    """Las paletas de la capa: sólo las de la banda de juego."""
    w3.PALS.clear()
    w3.PALS.update({n: COLORES[n] for n in nombres})


# ------------------------------------------------------------ banda de juego
def muestra_basalto():
    """Una cornisa de 64 px (4 columnas de 16: las 4 variantes del pie) con la losa en y = 0."""
    paleta(("roca", "lava", "bronce", "ascua"))
    p4.CORNISAS = ((0, 64, 0),)
    c = p4.juego(0, 200)                    # (la lava queda fuera de la capa)
    c.ajusta()
    return c


def cadena():
    """16 x 16: la cadena de bronce (eslabones de período 8)."""
    paleta(("bronce",))
    bo, bm, bl = p4.PALS["bronce"]
    c = w3.Capa(16, 16)
    for y in range(16):
        u = y % 8
        if u < 5:
            c.px(5, y, bl)
            c.px(6, y, bm)
            c.px(9, y, bm)
            c.px(10, y, bo)
            if u in (0, 4):
                c.rect(6, y, 10, y + 1, bl if u == 0 else bo)
        if u >= 3 or u == 0:
            c.px(7, y, bl)
            c.px(8, y, bm)
    c.ajusta()
    return c


def repisa():
    """16 x 16: una losa de 8 px de grosor (sólo por arriba)."""
    paleta(("roca", "lava", "bronce", "ascua"))
    ro, rm, rl = p4.PALS["roca"]
    c = w3.Capa(16, 16)
    c.rect(0, 0, 16, 2, rl)
    c.rect(0, 2, 16, 7, rm)
    c.rect(0, 7, 16, 8, ro)
    c.px(5, 3, ro)
    c.px(6, 4, ro)
    c.px(6, 5, rl)
    c.px(12, 3, ro)
    c.px(13, 4, ro)
    c.ajusta()
    return c


def lava_capa(fase):
    """32 de alto por 64 de ancho: arriba la cresta (8) y debajo las 3 filas de la costra (el período de
    las placas de la propuesta es de 24 líneas: se repite cada 3 filas de tiles)."""
    paleta(("lava", "ascua"))
    p4.CORNISAS = ()
    c = p4.juego(fase, 16)                  # la superficie en y = 16; se recorta de la 16 a la 48
    capa = w3.Capa(64, 32)
    capa.g = [[c.g[16 + y][x] for x in range(64)] for y in range(32)]
    capa.ajusta()
    return capa


def caldero(caliente):
    """32 x 32: arriba las dos cadenas (16 de alto) y debajo el caldero de basalto colgado de ellas;
    caliente: la lava de la boca al rojo vivo y el pico del fondo, listo para verter."""
    paleta(("roca", "lava", "bronce", "ascua"))
    ro, rm, rl = p4.PALS["roca"]
    bo, bm, bl = p4.PALS["bronce"]
    l0, l1, l2 = p4.PALS["lava"]
    a0, a1, a2 = p4.PALS["ascua"]
    c = w3.Capa(32, 32)
    for x in (6, 25):                               # las cadenas (eslabones de período 4)
        for y in range(16):
            if y % 4 < 3:
                c.px(x, y, bl)
            c.px(x + 1, y, bm if y % 4 < 3 else bo)
    c.rect(2, 16, 30, 17, rl)                       # el borde y la boca
    c.rect(2, 17, 30, 19, rm)
    c.rect(4, 17, 28, 19, l2 if caliente else a0)
    if caliente:
        for x in range(5, 27, 4):
            c.px(x, 17, l1)
    else:
        for x in range(6, 27, 6):
            c.px(x, 18, a1)
    for y in range(19, 32):                         # el cuerpo, más estrecho hacia abajo
        k = (y - 19) // 3
        c.rect(2 + k, y, 30 - k, y + 1, rm)
        c.px(2 + k, y, rl)
        c.px(29 - k, y, ro)
        if y == 22:
            for x in range(6, 26, 6):
                c.px(x, y, ro)
    c.rect(4, 25, 28, 27, ro)
    c.rect(19, 29, 27, 32, ro)                      # el pico: por él sale el chorro (x 20-25)
    c.rect(20, 31, 26, 32, l1 if caliente else a1)
    c.ajusta()
    return c


def chorro(fase):
    """16 x 16: el chorro (6 de ancho, entre las columnas 4 y 10) con su vaivén; dos cuadros."""
    paleta(("roca", "lava", "bronce", "ascua"))
    l0, l1, l2 = p4.PALS["lava"]
    c = w3.Capa(16, 16)
    for y in range(16):
        x0 = 5 + int(round(1.2 * math.sin((y + fase * 8) * math.tau / 16)))
        c.rect(x0, y, x0 + 6, y + 1, l0)
        c.rect(x0 + 1, y, x0 + 5, y + 1, l1)
        c.rect(x0 + 2, y, x0 + 4, y + 1, l2)
    c.ajusta()
    return c


def gota():
    """16 x 16: la gota que cuelga del pico (el aviso)."""
    paleta(("roca", "lava", "bronce", "ascua"))
    l0, l1, l2 = p4.PALS["lava"]
    c = w3.Capa(16, 16)
    for y, a in ((0, 3), (1, 3), (2, 4), (3, 5), (4, 6), (5, 6), (6, 4), (7, 2)):
        x0 = 8 - a // 2
        c.rect(x0, y, x0 + a, y + 1, l1)
        if a > 2:
            c.rect(x0 + 1, y, x0 + a - 1, y + 1, l2)
    c.ajusta()
    return c


def salpica():
    """16 x 16: el pie del chorro: arriba el chorro y abajo la lava que se abre sobre el suelo."""
    paleta(("roca", "lava", "bronce", "ascua"))
    l0, l1, l2 = p4.PALS["lava"]
    c = w3.Capa(16, 16)
    for y in range(9):
        c.rect(5, y, 11, y + 1, l0)
        c.rect(6, y, 10, y + 1, l1)
        c.rect(7, y, 9, y + 1, l2)
    for y, a in ((9, 8), (10, 10), (11, 12), (12, 14), (13, 16), (14, 16), (15, 16)):
        x0 = 8 - a // 2
        c.rect(x0, y, x0 + a, y + 1, l0 if y < 14 else l1)
        c.rect(x0 + 1, y, x0 + a - 1, y + 1, l1 if y < 15 else l2)
    for x, y in ((1, 7), (14, 6), (3, 4), (12, 3)):   # salpicaduras
        c.px(x, y, l2)
    c.ajusta()
    return c


# ------------------------------------------------------------ los enemigos
# Lancero (11 cuadros: andar 0-5, guardia, carga, estocada, alta y herido) y Escudero
# (10, desde el 11: andar, bloquea, prepara, estocada y herido): el arte aprobado y el
# formato de W3L2E.DAT / W3L3E.DAT (tools/forjas.py, tools/murallas.py), en un solo
# archivo. Cada enemigo en pantalla carga sólo el cuadro que muestra en un búfer de
# E_POR patrones (el cuadro mayor lleva 15); los 4 búferes evitan los fijos de Yara (155-232), el
# Arquero (62, 114-124, 233-244 y 253-255), la brasa y el tiro (125, 126), el asta (48), el humo
# (49-52), las balsas (53-56 y 245-252) y los PERROS (131-154: el último búfer, en 127-146, se los
# pisaba y salían rotos; 2026-12-17).
E_POR, E_BUFS = 15, 4
E_PATS = (18, 33, 63, 78)
F_ESC = len(forjas.LAN)
F_MUR = F_ESC + len(murallas.ESC)               # el murciélago: 6 de vuelo y 2 de picada


def enemigos():
    cuadros = [forjas.cuadro_ene(e3.lancero(p, s), 22) for p, s in forjas.LAN]
    cuadros += [forjas.cuadro_ene(e3.escudero(p, s), 22) for p, s in murallas.ESC]
    mur = e2.anim_murcielago()
    cuadros += [murallas.cuadro_mur(g) for g in mur["VUELA"] + mur["PICA"]]
    out = bytearray()
    for c in cuadros:
        for _buf in range(E_BUFS):
            trozo = bytearray(512)
            trozo[0:16 * len(c)] = b"".join(bytes(gfx.planos(g)) for _x, _y, g, _f in c)
            col = bytes([len(c)]) + b"".join(bytes([x & 255, y & 255, f]) for x, y, _g, f in c)
            trozo[384:384 + len(col)] = col
            out += trozo
    open("output/sd/W3L4E.DAT", "wb").write(out)
    yara = {int(l.split()[2]) for l in open("build/yara.txt", encoding="utf-8", errors="replace")
            if l.startswith("s YR_")}
    ajenos = yara | {48, 62, 125, 126} | set(range(114, 125)) | set(range(233, 245)) | {253, 254, 255} \
        | set(range(53, 57)) | set(range(245, 253)) | set(range(131, 155)) | set(range(49, 53))
    assert max(map(len, cuadros)) <= E_POR, "el cuadro mayor no cabe en el búfer"
    mios = [p + k for p in E_PATS for k in range(E_POR)]
    assert not set(mios) & ajenos, sorted(set(mios) & ajenos)
    assert len(set(mios)) == len(mios) and max(mios) < 256
    print("bat:", [len(c) for c in cuadros[F_MUR:]])
    print("enemigos: %d cuadros, hasta %d sprites" % (len(cuadros), max(map(len, cuadros))))


# ------------------------------------------------------------ la lava sobre la montaña
def crater_lava(fase):
    """El cráter de la propuesta con la costra de lava sobre el filo del cono (8 px hacia dentro por cada
    ladera, con vetas amarillas), el borde rebosando y tres lenguas por el centro."""
    c = p4.crater(fase)
    cx = 264
    ho = p4.PALS["humo"][0]
    for y in range(34, 48):                              # el cono del color del muro lejano: así todas sus celdas
        for x in range(cx - 60, cx + 61):                # (con y sin lava) son de la misma paleta y no se ven a cuadros
            if c.g[y][x] == ho:
                c.g[y][x] = COLORES["corteza"][0]
    nar, ama = COLORES["corteza"][1:]
    for y in range(33, 48):
        k = max(0, y - 34)
        for lado in (-1, 1):
            xe = cx + lado * (18 + 3 * k)
            for d in range(6 if y > 34 else 0):
                c.px(xe - lado * d, y, ama if d in (2, 3, 4) and (y // 2) % 3 else nar)
    for x in range(cx - 18, cx + 18):                    # el cráter rebosa
        c.px(x, 33, nar)
        c.px(x, 34, ama if x % 6 < 3 else nar)
        c.px(x, 35, nar if x % 5 else ama)
    for dx0, inc in ((-11, -1), (2, 0), (11, 1)):        # lenguas por el centro del cono
        for y in range(36, 48):
            x = cx + dx0 + inc * (y - 36) // 3
            c.px(x, y, ama if y % 5 < 2 else nar)
            c.px(x + 1, y, nar)
    return c


def ladera_rio(fase):
    """La ladera con el río de lava por lo alto del muro (líneas 72-74 de la pantalla), de lado a lado."""
    c = p4.ladera(fase)
    _, nar, ama = COLORES["corteza"]
    for x in range(c.w):                                  # (sin fila oscura debajo: la cascada sale del río)
        c.px(x, 16, nar)
        c.px(x, 17, ama if x % 16 < 11 else nar)
        c.px(x, 18, nar)
    return c


# ------------------------------------------------------------ salida
# El fondo se mueve: la columna de lava del cráter (18 tiles) y las llamas de la ladera (4 tiles) cambian
# en 4 cuadros. Son tiles animados del banco 1 (bit 7 de «frames» en el .AN: tiles_anim.binario), con
# ids reservados en el banco (seguidos, dentro de una página de 32 tiles): el cráter desde el 32 y la
# ladera desde el 64. Los demás tiles del fondo se reparten por el resto.
RES = {"crater": 32, "ladera": 64}
FRAMES_FONDO = {"crater": 9, "ladera": 12}


def fondo_anim():
    """{capa: (capa en el cuadro 0, {(ty, tx): (id, cuadros)}, ty mínimo)} de lo que se anima."""
    paleta(("humo", "lejos", "fuego", "corteza"))
    r = {}
    for nombre, fn, ty_min in (("crater", crater_lava, 0), ("ladera", ladera_rio, 2)):
        cuadros = [fn(f) for f in range(4)]
        for c in cuadros:
            c.ajusta()
        c0 = cuadros[0]
        cel = {}
        for ty in range(ty_min, c0.h // 8):
            for tx in range(c0.w // 8):
                pal = c0.pal.get((ty, tx))
                if pal is None:
                    continue
                seq = tuple(celda(c, c.pal.get((ty, tx)) or pal, ty, tx) for c in cuadros)
                if len(set(seq)) > 1:
                    cel[(ty, tx)] = (RES[nombre] + len(cel), seq)
        r[nombre] = (c0, cel)
    return r


def anim_fondo(fa):
    """Las entradas .AN (para tools/nivel.py) de las dos capas animadas del fondo."""
    out = []
    for nombre in ("crater", "ladera"):
        cel = fa[nombre][1]
        celdas = sorted(cel.values())
        fases = [sum((list(seq[f]) for _, seq in celdas), []) for f in range(4)]
        assert [i for i, _ in celdas] == list(range(RES[nombre], RES[nombre] + len(celdas)))
        out.append({"tile": RES[nombre], "frames": FRAMES_FONDO[nombre], "banco": 1, "fases": fases})
    return out


def main(ruta_json, ruta_inc):
    fa = fondo_anim()
    tiles, indice, libres = {}, {}, iter(LIBRES)

    def tile(t):
        if all(f == "0" * 8 for f in t):
            return 0
        if t not in indice:
            indice[t] = next(libres)
            tiles[indice[t]] = list(t)
        return indice[t]

    meta = {}

    def mt_capa(nombre, c, ty0, tx0, prop, pal=None):
        """Un metatile de 2 x 2 celdas de la capa c (celda de arriba a la izquierda: ty0, tx0)."""
        ts, ps = [], []
        for q in range(4):
            ty, tx = ty0 + q // 2, tx0 + q % 2
            p = c.pal.get((ty, tx))
            if p is None:
                ts.append(0)
                ps.append(ORDEN.index("roca"))
            else:
                ts.append(tile(celda(c, p, ty, tx)))
                ps.append(ORDEN.index(p))
        meta[nombre] = [ts, "".join(map(str, ps)), prop]

    def mt(nombre, g, x0, y0, pals, prop):
        ts = [tile(corta(g, x0 + 8 * (q & 1), y0 + 8 * (q >> 1))) for q in range(4)]
        if isinstance(pals, int):
            pals = (pals,) * 4
        meta[nombre] = [ts, "".join(map(str, pals)), prop]

    # el basalto: la losa (4 variantes del pie), el corazón al rojo y la columna
    b = muestra_basalto()
    for k in range(4):
        mt_capa("BASALTO_%d" % k, b, 0, 2 * k, "S")
    mt_capa("BASALTO_NUCLEO", b, 2, 0, "S")
    mt_capa("BASALTO_CUERPO", b, 4, 0, "S")
    mt_capa("REPISA", repisa(), 0, 0, "A")
    mt_capa("CADENA", cadena(), 0, 0, "L")
    for hot, nom in ((False, ""), (True, "V")):         # el caldero (cadenas, y cuerpo frío y al rojo)
        cal = caldero(hot)
        if not hot:
            mt_capa("CAL_CAD_0", cal, 0, 0, "-")
            mt_capa("CAL_CAD_1", cal, 0, 2, "-")
        mt_capa("CAL_I" + nom, cal, 2, 0, "-")
        mt_capa("CAL_D" + nom, cal, 2, 2, "-")
    mt_capa("CHORRO_A", chorro(0), 0, 0, "-")
    mt_capa("CHORRO_B", chorro(1), 0, 0, "-")
    mt_capa("GOTA", gota(), 0, 0, "-")
    mt_capa("SALPICA", salpica(), 0, 0, "-")
    meta["BALSA"] = [[0, 0, 0, 0], "0000", "A"]     # el suelo de una balsa: no se ve (es un sprite)
    g = volcan.portico()
    for r in range(3):
        for c in range(3):
            mt("PUERTA_%d%d" % (r, c), g, 16 * c, 16 * r, BRONCE, "E" if c == 1 and r else "-")
    g = [[0 if c == "." else int(c) for c in f] for f in volcan.CUENTA.strip("\n").split("\n")]
    mt("CUENTA", g, 0, 0, BRONCE, "-")

    # la lava: la cresta (8 tiles animados, 4 pasos) y la costra (8 tiles quietos)
    pasos = [lava_capa(f) for f in range(4)]
    fases = [[[celda(c, c.pal[0, tx], 0, tx) for tx in range(8)] for c in pasos]][0]
    costra = [celda(pasos[0], pasos[0].pal[1, tx], 1, tx) for tx in range(8)]
    pal_cresta = [ORDEN.index(pasos[0].pal[0, tx]) for tx in range(8)]
    pal_costra = [ORDEN.index(pasos[0].pal[1, tx]) for tx in range(8)]
    ids_costra = [tile(t) for t in costra]
    # las otras dos filas de la costra (filas 29 y 30 del tilemap): fuera del nivel, van en W3D.SKY
    extra = []
    for r in (2, 3):
        ids = [tile(celda(pasos[0], pasos[0].pal[r, tx], r, tx)) for tx in range(8)]
        pals = [ORDEN.index(pasos[0].pal[r, tx]) | 0x80 for tx in range(8)]       # (con prioridad)
        extra.append((ids, pals))
    for q in range(8):
        tiles[T_LAVA + q] = list(fases[0][q])
    for m in range(4):
        # (con prioridad: tapa a las balsas que se hunden)
        meta["PRIO_LAVA_%d" % m] = [[T_LAVA + 2 * m, T_LAVA + 2 * m + 1, ids_costra[2 * m], ids_costra[2 * m + 1]],
                               "".join(map(str, (pal_cresta[2 * m], pal_cresta[2 * m + 1],
                                                 pal_costra[2 * m], pal_costra[2 * m + 1]))), "M"]
    anim = [{"tile": T_LAVA, "frames": 20,
             "fases": [sum((list(fases[f][q]) for q in range(8)), []) for f in range(4)]}] + anim_fondo(fa)
    json.dump({"metatiles": meta, "anim": anim}, open(ruta_json, "w"), indent=0)

    # ---- los sprites del nivel: las balsas (W3L4S.CHR; paleta 5 la roca, paleta 6 el fuego)
    CLARO, MEDIO, OSCURO = 0x657, 0x324, 0x112

    def balsa(caliente):
        g = rejilla(32, 8)
        for i in range(32):
            for j in range(8):
                if (j > 5 and (i < 3 or i > 28)) or (j == 0 and (i < 2 or i > 29)):
                    continue
                grieta = i % 11 == 6 and 1 < j < 6
                if caliente:
                    g[j][i] = 1 if (j >= 5 or grieta) else 2 if j >= 2 else 3
                else:
                    g[j][i] = 3 if (j >= 5 or grieta) else 2 if j >= 2 else 1
        return g

    def anillo(r):
        g = rejilla(8, 8)
        for i in range(-r, r + 1):
            for j in range(-r, r + 1):
                if abs(math.hypot(i, j) - r) < .7:
                    g[4 + j][4 + i] = 2 if r == 1 else 1
        return g
    vapor = rejilla(8, 8)
    for x, y in ((3, 1), (4, 2), (3, 3), (4, 4), (3, 5), (4, 6)):
        vapor[y][x] = 3
    os.makedirs("output/sd", exist_ok=True)
    pats = b""
    for base, cal in ((T_BALSA, False), (T_BALSA_B, True)):
        g = balsa(cal)
        for k in range(4):
            pats += bytes([1, base + k] + gfx.planos(corta(g, 8 * k, 0)))
    for k, g in enumerate([anillo(1), anillo(2), anillo(3), vapor]):
        pats += bytes([1, T_BURBUJA + k] + gfx.planos(["".join(map(str, f)) for f in g]))
    pal_s = {49: CLARO, 50: MEDIO, 51: OSCURO}     # la s4 (la s5 es el pelo de Yara)
    pats += bytes([255]) + b"".join(bytes([e, v & 255, v >> 8]) for e, v in sorted(pal_s.items())) + bytes([255])
    open("output/sd/W3L4S.CHR", "wb").write(pats)

    # ---- el fondo: el cráter (cam/8) y la ladera (cam/4)
    paleta(("humo", "lejos", "fuego", "corteza"))
    fondo = {0: tuple("0" * 8 for _ in range(8))}   # el banco 1: id -> patrón
    ids = {fondo[0]: 0}
    reservado = {i for n in RES for i in range(RES[n], RES[n] + len(fa[n][1]))}
    sig = [1]

    def id_de(pat):
        if pat not in ids:
            while sig[0] in reservado:
                sig[0] += 1
            ids[pat] = sig[0]
            fondo[sig[0]] = pat
            sig[0] += 1
        return ids[pat]
    mapa_t = {(f, c): 0 for f in range(N_FONDO_F) for c in range(64)}
    mapa_a = {k: 0x08 for k in mapa_t}
    for nombre, fila0, filas, ty0 in (("crater", 0, 6, 0), ("ladera", 6, 2, 2)):    # (de la ladera, sus 16 líneas de abajo)
        capa, anim_c = fa[nombre]
        for ty in range(filas):
            for tx in range(64):
                sx = tx % (capa.w // 8)
                pal = capa.pal.get((ty0 + ty, sx))
                if pal is None:
                    continue
                if (ty0 + ty, sx) in anim_c:                 # animada: su id reservado y el cuadro 0
                    i, seq = anim_c[(ty0 + ty, sx)]
                    fondo[i] = seq[0]
                else:
                    i = id_de(celda(capa, pal, ty0 + ty, sx))
                mapa_t[fila0 + ty, tx], mapa_a[fila0 + ty, tx] = i, 0x08 | ORDEN.index(pal)
    assert max(fondo) <= 255, max(fondo)

    # ---- W3L4.CHR
    os.makedirs("output/sd", exist_ok=True)
    pal = {}
    for p, nombre in enumerate(ORDEN):
        e0 = p * 4 if p < 4 else 32 + (p - 4) * 4
        for k in range(3):
            pal[e0 + 1 + k] = COLORES[nombre][k]
    out = b"".join(bytes([0, n] + gfx.planos(tiles[n])) for n in sorted(tiles))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in sorted(fondo.items()))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3L4.CHR", "wb").write(out)

    sky = bytes(mapa_t[f, c] for f in range(N_FONDO_F) for c in range(64))
    sky += bytes(e[0][c % 8] for e in extra for c in range(64))         # filas 29 y 30: los tiles...
    sky += bytes(mapa_a[f, c] for f in range(N_FONDO_F) for c in range(64))
    sky += bytes(e[1][c % 8] for e in extra for c in range(64))         # ...y sus atributos
    open("output/sd/W3D.SKY", "wb").write(sky)

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232, 239]:
        v = p4.fondo(min(y, 228)) if y < 239 else 0   # (negro sólo en la última línea, para el HUD del frame siguiente:
                                                       # la entrada 15 es el fondo y las placas lo enseñan)
        if antes is None or y >= 239 or sum(abs(((v >> k) & 15) - ((antes >> k) & 15)) for k in (8, 4, 0)) > 1:
            cambios.append((y - 1, v))      # (la IRQ, una línea antes; los saltos de una sola unidad de color se omiten)
            antes = v
    # la lava: la línea de su borde de arriba cuando Yara va por la columna c
    # (88 = la fila 4 del nivel, 16 líneas por fila; 216 = la fila 12, en reposo)
    lava = [int(round(88 + 16 * (ml.lava(c) - 4))) for c in range(180)]
    lava = [L_RIO if ml.RIO[0] <= c <= ml.RIO[1] else L for c, L in enumerate(lava)]
    balsas = [a for a, b, f in ml.BALSAS]
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/colada.py\nN_CIELO4 = %d\n" % len(cambios))
        f.write("N_BALSAS4 = %d\n.macro BALSA4_COL\n  .byte %s\n.endmacro\n" % (len(balsas), ",".join(map(str, balsas))))
        cal = ml.CALDEROS
        f.write("N_CALD4 = %d\n.macro CALD4_COL\n  .byte %s\n.endmacro\n" % (len(cal), ",".join(map(str, cal))))
        f.write(".macro CALD4_XL\n  .byte %s\n.endmacro\n" % ",".join(str(16 * c & 255) for c in cal))
        f.write(".macro CALD4_XH\n  .byte %s\n.endmacro\n" % ",".join(str(16 * c >> 8) for c in cal))
        f.write(".macro CALD4_PIE\n  .byte %s\n.endmacro\n" % ",".join(str(ml.suelo_de(c)) for c in cal))
        f.write(".macro E_PATS\n  .byte %s\n.endmacro\nF_ESC = %d\nF_MUR = %d\n" % (",".join(map(str, E_PATS)), F_ESC, F_MUR))
        f.write(".macro LAVA4_TAB\n  .byte %s\n.endmacro\n" % ",".join(map(str, lava)))
        for nombre, valores in (("CIELO4_LINEAS", [c[0] for c in cambios]),
                                ("CIELO4_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO4_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    enemigos()
    print("colada: %d tiles de juego (%d libres), %d de fondo, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(LIBRES) - len(tiles), len(fondo), len(meta), len(cambios)))


if __name__ == "__main__":
    main(*sys.argv[1:])
