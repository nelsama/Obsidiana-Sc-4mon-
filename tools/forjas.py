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
import propuesta_w3_2 as p2  # noqa: E402
import volcan  # noqa: E402

ORDEN = ("hierro", "metal", "bronce", "suelo", "pared", "horno")
HIERRO, METAL, BRONCE, SUELO = range(4)
COLORES = {n: p2.PALS[n] for n in ORDEN}
COLORES["suelo"] = (0x323, 0x646, 0x646)

N_LEJOS = 14                                # filas 3-16 del tilemap
T_CANAL = volcan.T_LAVA                     # 8 tiles animados (4 x 2)
T_LLAMA = volcan.T_LLAMA                    # y las llamas de los hornos (hasta 16)

# tiles libres en este nivel: los del decorado, los que no usan las llamas y los
# de los sellos y la losa del mundo 1/2
LIBRES = volcan.HUECOS + list(range(212, 216)) + list(range(234, 250)) + [254, 255]
T_LINGOTE = volcan.T_CARRO                  # sprites: 3 del lingote y su cadena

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


def suelo(zocalo):
    """Chapas de basalto (fila 11) y su zócalo (fila 12)."""
    g = [[1] * 16 for _ in range(16)]
    if zocalo:
        for x in range(16):
            g[0][x] = g[1][x] = 0
            g[2][x] = 2 if x % 8 < 6 else 1
        return g
    for x in range(16):
        g[0][x] = g[1][x] = 2
    for y in range(2, 16):
        g[y][0] = 0                         # junta
    for y in (4, 5):
        g[y][3] = g[y][4] = 2
        g[y][11] = 2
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
    f = (".....3333333333333......",
         "3...333333333333333....3",
         ".32.222222222222222..23.",
         "..3322222222222222223...",
         ".32.222222222222222..23.",
         "3...111111111111111....3",
         "....111111111111111.....",
         "........................")
    f = [x.replace(".", "0") for x in f]
    eslabon = ["00032000", "00300200", "00300200", "00032000", "00021000", "00021000", "00021000", "00032000"]
    return [[x[c:c + 8] for x in f] for c in (0, 8, 16)] + [eslabon]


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
    mt("PISO", suelo(False), 0, 0, SUELO, "S")
    mt("ZOCALO", suelo(True), 0, 0, SUELO, "S")
    mt("CANAL_F", canal_fondo(), 0, 0, METAL, "M")
    for k, nombre in enumerate(("COL_TOP", "COL", "COL_PIE")):
        mt(nombre, columna(k), 0, 0, HIERRO, "-")
    g = yunque()
    mt("YUNQUE_I", g, 0, 0, HIERRO, "-")
    mt("YUNQUE_D", g, 16, 0, HIERRO, "-")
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
    assert len(mart) == 6 * 7, len(mart)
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
    out = b"".join(bytes([0, n] + gfx.planos(tiles[n])) for n in sorted(tiles))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(fondo))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3L2.CHR", "wb").write(out)
    # los sprites del lingote, aparte: forja.s los vuelve a leer tras cada muerte
    # (la recarga de W3S.CHR los pisa con los del carro)
    open("output/sd/W3L2S.CHR", "wb").write(
        b"".join(bytes([1, T_LINGOTE + n] + gfx.planos(t)) for n, t in enumerate(lingote()))
        + bytes([255, 255]))

    sky = bytes(mapa_t[f, c] for f in range(N_LEJOS) for c in range(64))
    sky += bytes(mapa_a[f, c] for f in range(N_LEJOS) for c in range(64))
    open("output/sd/W3B.SKY", "wb").write(sky)

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232]:
        v = p2.fondo(y) if y < 232 else 0
        if v != antes:
            cambios.append((y - 1, v))      # (la IRQ, una línea antes)
            antes = v
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/forjas.py\nN_CIELO2 = %d\n" % len(cambios))
        f.write("T_LINGOTE = %d\n" % T_LINGOTE)
        for nombre, valores in (("MART_T", [t for t, _ in mart]), ("MART_P", [p for _, p in mart]),
                                ("CHOR_T", [t for t, _ in chor])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
        for nombre, valores in (("CIELO2_LINEAS", [c[0] for c in cambios]),
                                ("CIELO2_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO2_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    print("forjas: %d tiles de juego, %d de fondo, %d de llamas, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(fondo), len(llamas), len(meta), len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
