"""Los gráficos del mundo 3 en el juego, a partir del arte aprobado del 3-1
(tools/propuesta_w3.py).

Uso: python tools/volcan.py build/volcan.json build/volcan.inc

Escribe:
    output/sd/W3.CHR    los patrones del mundo 1 con los de la banda de juego en
                        los huecos del decorado, el fondo en el banco 1 y las
                        paletas
    output/sd/W3.SKY    el fondo: 14 filas (3-16) x 64 columnas de tile y otras
                        tantas de atributo (nubes, volcán y murallas)
    output/sd/W3S.CHR   los sprites del mundo 1 más la brasa
    build/volcan.json   los metatiles y los tiles animados, para tools/nivel.py
    build/volcan.inc    la tabla del cielo (IRQ de línea), para src/mundo3.s

Pantalla (líneas): HUD 0-23, nubes 24-47 (cam/8), volcán y fortaleza 48-103
(cam/4), murallas 104-135 (cam/2) y juego 136-231 (filas 7-12 del nivel). Es el
reparto de la propuesta con el volcán y las murallas 8 px más arriba, para que
el juego empiece en la rejilla de metatiles.

Paletas de fondo: 0 roca, 1 lava, 2 bronce (también el HUD), 3 madera (2
colores: el 3.º es el color de fondo), 4 nube, 5 monte, 6 fuego, 7 muro. La
banda de juego sólo puede usar las 0-3 (el nivel guarda 2 bits por tile).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_w3 as pw  # noqa: E402

ORDEN = ("roca", "lava", "bronce", "madera", "nube", "monte", "fuego", "muro")
pw.PALS["madera"] = (0x631, 0xB74, 0xB74)
ROCA, LAVA, BRONCE, MADERA = range(4)

F_LEJOS, N_LEJOS = 3, 14                    # filas 3-16 del tilemap
T_LAVA = 192                                # 8 tiles animados (4 de ancho, 2 de alto)
T_LLAMA = 200                               # y las llamas de los braseros
T_BRASA = 125                               # patrón de sprite
T_LOSA_S = 245                              # la losa que cae: 8 patrones (4 x 2)
T_CARRO = 53                                # el carro de mineral: 9 patrones
T_TIRO = 126                                # el tiro por donde salen: la mitad izquierda
HUECOS = [n for n in list(range(128, 150)) + [154, 155, 156, 157, 160, 161, 162, 163]   # (158-159: la mata)
                                  + list(range(178, 234))
          if not T_LAVA <= n < T_LLAMA + 16]


def rejilla(w, h):
    return [[0] * w for _ in range(h)]


def corta(g, x0, y0):
    return tuple("".join(str(v) for v in g[y][x0:x0 + 8]) for y in range(y0, y0 + 8))


# ------------------------------------------------------------ banda de juego
def columna(sup, pie):
    """Basalto: con la losa de arriba (sup) y, en la fila 11, el pie que ilumina
    la lava."""
    g = rejilla(16, 16)
    for y in range(16):
        for x in range(16):
            g[y][x] = 2 if 2 <= x < 10 else 1
            if x == 2:
                g[y][x] = 3
    if sup:
        for x in range(16):
            for y, c in enumerate((3, 3, 2, 2, 2, 2, 1)):
                g[y][x] = 1 if x == 0 and 2 <= y < 6 else c
            if x == 2:
                g[7][x] = 2
    if pie:
        for x in range(16):
            g[15][x] = 3
            if 2 <= x < 10:
                g[14][x] = 3 if x % 2 else 2
                g[12][x] = 3 if x % 4 == 0 else g[12][x]
    return g


def cornisa():
    g = rejilla(16, 16)
    for x in range(16):
        for y, c in enumerate((3, 3, 2, 2, 2, 2, 1)):
            g[y][x] = 1 if x == 0 and 2 <= y < 6 else c
        if x % 8 in (2, 3):
            g[7][x] = 1
    return g


def superficie(k, x):
    """La altura de la rampa (como en player.s y tools/rampas.py): x 0..31 del
    par; k = 0 sube, 2 baja."""
    return 16 - x // 2 if k == 0 else x // 2


def par_rampa(k):
    """32 x 48: el par de metatiles de la rampa, lo de debajo y el caballete."""
    g = rejilla(32, 48)
    for x in range(32):
        s = superficie(k, x)
        for y in range(s, 48):
            d = y - s
            if d < 2:
                c = 2                                           # raíl
            elif d < 7:
                c = 0 if x % 8 >= 6 else 1                      # tablones
            elif d == 7:
                c = 0
            elif 16 <= x < 19:
                c = 2 if x == 16 else 1                         # poste
            elif (x + y) % 16 == 0 or (x + y) % 16 == 1:
                c = 1                                           # riostra
            else:
                c = 0
            g[y][x] = c
    return g


def caballete():
    g = rejilla(32, 16)
    for y in range(16):
        for x in range(32):
            g[y][x] = (2 if x == 16 else 1) if 16 <= x < 19 else 1 if (x + y) % 16 < 2 else 0
    return g


def losa():
    """La losa que se derrumba (32 x 16): piedra agrietada con zuncho."""
    g = rejilla(32, 16)
    for y in range(14):
        for x in range(32):
            if y > 9 and (x < y - 9 or x > 40 - y - 1):
                continue
            c = 3 if y < 2 else 2 if y < 9 else 1
            if y in (4, 5):
                c = 3 if x % 4 else 1
            if y == 13:
                c = 2
            if x == 10 + (y % 5) // 2 or (y > 6 and x == 22 - (y - 7) // 2):
                c = 1
            g[y][x] = c
    return g


def portico():
    """La salida (48 x 48): arco de bronce con la máscara en el dintel."""
    g = rejilla(48, 48)

    def caja(x0, y0, x1, y1, c):
        for y in range(y0, y1):
            for x in range(x0, x1):
                g[y][x] = c
    caja(2, 8, 46, 48, 2)
    caja(2, 8, 46, 10, 3)
    caja(0, 12, 48, 14, 3)
    caja(2, 14, 4, 48, 3)
    caja(44, 14, 46, 48, 1)
    caja(14, 18, 34, 48, 1)
    caja(12, 16, 36, 18, 3)
    for y in range(20, 46, 8):                                  # remaches
        for x in (7, 39):
            caja(x, y, x + 2, y + 2, 3)
    for k in range(8):                                          # frontón
        caja(24 - 2 * k - 2, k, 24 + 2 * k + 2, k + 1, 3 if k % 3 == 0 else 2)
    caja(20, 7, 28, 15, 3)
    caja(21, 9, 23, 11, 1)
    caja(25, 9, 27, 11, 1)
    caja(21, 13, 27, 14, 1)
    return g


def lava(fase):
    """32 x 16: la cresta que ondula y las vetas."""
    g = rejilla(32, 16)
    for x in range(32):
        a = (x + fase * 8) * math.tau / 32
        ola = int(round(1.5 + 1.5 * math.sin(a)))
        for y in range(ola, 16):
            g[y][x] = 3 if y < ola + 2 else 1 if y >= 5 and math.sin(a + y * .9) > .72 else 2
    return g


# El carro de mineral: el arte aprobado (propuesta_w3.CARRO, 20 x 12) en 3 x 2
# sprites de 24 x 16. Arriba, las 3 filas de carga (paleta s6, la de las
# brasas); abajo, 8 filas de caja y ruedas (s1, bronce y cuero; se quita una
# fila de la caja). Las ruedas, en dos pasos.
def carro():
    """9 patrones: los 3 de la carga y 2 x 3 de la caja (las ruedas giran)."""
    arte = ["..%s.." % f for f in pw.CARRO.strip("\n").split("\n")]
    assert len(arte) == 12 and all(len(f) == 24 for f in arte)
    arriba = ["." * 24] * 5 + [f.translate(str.maketrans("23", "12")) for f in arte[:3]]
    abajo = arte[3:6] + arte[7:]
    giro = abajo[:6] + [abajo[6].replace("132231", "123321")] + abajo[7:]
    return [[f[x:x + 8].replace(".", "0") for f in g] for g in (arriba, abajo, giro) for x in (0, 8, 16)]


# El tiro por donde salen los carros: una tolva colgada de cadenas, de 16 x 16
# que el juego dibuja al doble (32 x 32, 4 sprites; paleta s1).
TIRO = """
...3........3...
...1........1...
...3........3...
..333......333..
3333333333333333
1222222222222221
1111111111111111
.12212212212221.
.12212212212221.
.12212212212221.
.12212212212221.
3333333333333333
1222222222222221
.11111111111111.
..111111111111..
..11........11..
"""


def tiro():
    f = TIRO.strip("\n").split("\n")
    assert len(f) == 16 and all(len(x) == 16 for x in f)
    return [[x[c:c + 8].replace(".", "0") for x in f[r:r + 8]] for r in (0, 8) for c in (0, 8)]


# Una cuenta del cordón (16 x 16, bronce): los 3 secretos de cada nivel.
CUENTA = """
................
.....2....2.....
......2..2......
.......22.......
.....111111.....
....13333221....
...1333322221...
...1332112221...
...1321111221...
...1322112211...
...1222222211...
....12222111....
.....111111.....
.......22.......
......2..2......
................
"""


# El Arquero de las murallas (arte aprobado, propuesta_enemigos3.arquero): 3
# cuadros (espera, arco tensado, disparo) en sprites sueltos, cada uno con su
# paleta: bronce s1 y cuero y hierro s2 (las de los soldados y el humo, las más
# parecidas) y el carmesí del imperio en la s7.
ARQ_POSES = ("quieto1", "tensa3", "suelta")
ARQ_PAL = {"b": 0x01, "l": 0x02, "i": 0x02, "r": 0x0B}
CARMESI = (0x101, 0x612, 0xB34)
# Los patrones libres de W1S en el mundo 3: primero los que nadie más pisa (el
# 62, los del arquero del mundo 1 y los 3 del final), que se lleva el cuadro de
# espera; después el búfer de la muerte de Yara (se vuelven a leer tras ella;
# mientras dura, el arquero se queda en la espera).
ARQ_FIJOS = [62] + list(range(114, 125)) + [253, 254, 255]
ARQ_LIBRES = ARQ_FIJOS + list(range(233, 245))


def arquero():
    """(patrones {n: filas}, cuadros [[(dx, dy, tile, flags)]]): dx desde la X
    del enemigo y dy desde su Y, mirando a la derecha."""
    import propuesta_enemigos3 as e3
    ls = [e3.arquero(p) for p in ARQ_POSES]

    def celdas(L, ox, oy, umbral):
        for y0 in range(oy - 8, e3.H, 8):
            for x0 in range(ox - 8, e3.W, 8):
                g, mat = [], {}
                for y in range(y0, y0 + 8):
                    f = ""
                    for x in range(x0, x0 + 8):
                        c = L.g[y][x] if 0 <= y < e3.H and 0 <= x < e3.W else "."
                        if c in "23":
                            k = L.m[y][x]
                            mat[k] = mat.get(k, 0) + (1.6 if k == "b" else 1)
                        f += "0" if c == "." else c
                    g.append(f)
                if sum(c != "0" for f in g for c in f) >= umbral:
                    yield x0, y0, tuple(g), max(mat, key=mat.get) if mat else "l"

    def unicos(ox, oy, umbral):
        u = []
        for L in ls:
            for _x, _y, g, _m in celdas(L, ox, oy, umbral):
                if g not in u and tuple(f[::-1] for f in g) not in u:
                    u.append(g)
        return u

    for umbral in range(1, 12):             # (quitando las celdas casi vacías)
        u, ox, oy = min(((unicos(ox, oy, umbral), ox, oy) for ox in range(8) for oy in range(8)),
                        key=lambda t: len(t[0]))
        if len(u) <= len(ARQ_LIBRES):
            break
    assert len(u) <= len(ARQ_LIBRES), len(u)
    pats = dict(zip(ARQ_LIBRES, u))
    num = {g: n for n, g in pats.items()}
    cuadros = []
    for L in ls:
        c = []
        for x0, y0, g, m in celdas(L, ox, oy, umbral):
            espejo = tuple(f[::-1] for f in g)
            t, fl = (num[g], ARQ_PAL[m]) if g in num else (num[espejo], ARQ_PAL[m] | 0x40)
            c.append((x0 - 14, y0 - 24, t, fl))     # (la cadera, x 22; los pies, fila 55)
        cuadros.append(c)
    assert all(t in ARQ_FIJOS for _x, _y, t, _f in cuadros[0])
    return pats, cuadros


# ------------------------------------------------------------ salida
def main(ruta_json, ruta_inc):
    tiles, indice, libres = {}, {}, iter(HUECOS)

    def tile(t):
        if all(f == "0" * 8 for f in t):
            return 0
        if t not in indice:
            indice[t] = next(libres)
            tiles[indice[t]] = list(t)
        return indice[t]

    meta = {}

    def mt(nombre, g, x0, y0, pal, prop):
        ts = [tile(corta(g, x0 + 8 * (q & 1), y0 + 8 * (q >> 1))) for q in range(4)]
        meta[nombre] = [ts, str(pal) * 4, prop]

    mt("BAS_TOP", columna(True, False), 0, 0, ROCA, "S")
    mt("BAS", columna(False, False), 0, 0, ROCA, "S")
    mt("BAS_TOPP", columna(True, True), 0, 0, ROCA, "S")
    mt("BASP", columna(False, True), 0, 0, ROCA, "S")
    mt("CORN", cornisa(), 0, 0, ROCA, "A")
    for k, base in ((0, 0), (2, 2)):
        g = par_rampa(k)
        for m in range(2):
            mt("RAMPA%d" % (base + m), g, 16 * m, 0, MADERA, "-")
            mt("RBAJO%d" % (base + m), g, 16 * m, 16, MADERA, "S")
    g = caballete()
    mt("CAB_I", g, 0, 0, MADERA, "S")
    mt("CAB_D", g, 16, 0, MADERA, "S")
    g = losa()
    mt("LOSA_I", g, 0, 0, BRONCE, "A")
    mt("LOSA_D", g, 16, 0, BRONCE, "A")
    t = [[0] + f[:-1] for f in g]                               # temblando: 1 px a un lado
    mt("LOSAT_I", t, 0, 0, BRONCE, "A")
    mt("LOSAT_D", t, 16, 0, BRONCE, "A")
    cayendo = [corta(g, 8 * (q % 4), 8 * (q // 4)) for q in range(8)]   # y en sprites
    g = portico()
    for r in range(3):
        for c in range(3):
            mt("PUERTA_%d%d" % (r, c), g, 16 * c, 16 * r, BRONCE, "E" if c == 1 and r else "-")

    g = [[0 if c == "." else int(c) for c in f] for f in CUENTA.strip("\n").split("\n")]
    mt("CUENTA", g, 0, 0, BRONCE, "-")

    fases = []                                  # la lava: 8 tiles seguidos, 4 pasos
    for f in range(4):
        g = lava(f)
        fases.append([corta(g, 8 * (q % 4), 8 * (q // 4)) for q in range(8)])
    for q in range(8):
        tiles[T_LAVA + q] = list(fases[0][q])
    for m, nombre in enumerate(("LAVA_A", "LAVA_B")):
        meta[nombre] = [[T_LAVA + 2 * m, T_LAVA + 2 * m + 1, T_LAVA + 4 + 2 * m, T_LAVA + 5 + 2 * m],
                        str(LAVA) * 4, "M"]
    anim = [{"tile": T_LAVA, "frames": 8, "fases": [sum((list(t) for t in f), []) for f in fases]}]

    # ---- el fondo: nubes, volcán y murallas (arte de la propuesta)
    def capa_pals(c):
        c.ajusta()
        return c

    nub, vol = capa_pals(pw.nubes()), capa_pals(pw.volcan())
    mur = [pw.murallas(f) for f in (0, 1, 2, 1)]
    mur[0].ajusta()

    def dist(a, b):
        return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))

    def celda(c, pal, ty, tx):
        cols = pw.PALS[pal]
        return tuple("".join("0" if c.g[y][x] is None else
                             str(cols.index(min(cols, key=lambda q: dist(c.g[y][x], q))) + 1)
                             for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))

    fondo, mapa_t, mapa_a, llamas = [], {}, {}, {}
    fondo.append(tuple("0" * 8 for _ in range(8)))
    for capa, fila0, filas in ((nub, 0, 3), (vol, 3, 7), (mur[0], 10, 4)):
        ancho = capa.w // 8
        for ty in range(filas):
            for tx in range(64):
                sx = tx % ancho
                pal = capa.pal.get((ty, sx))
                fila = fila0 + ty
                if pal is None:
                    mapa_t[fila, tx], mapa_a[fila, tx] = 0, 0x08
                    continue
                t = celda(capa, pal, ty, sx)
                seq = tuple(celda(m, pal, ty, sx) for m in mur) if capa is mur[0] else (t,)
                p = ORDEN.index(pal)
                if len(set(seq)) > 1:           # una llama: tile animado, banco 0
                    if seq not in llamas:
                        llamas[seq] = T_LLAMA + len(llamas)
                        tiles[llamas[seq]] = list(seq[0])
                    mapa_t[fila, tx], mapa_a[fila, tx] = llamas[seq], p
                else:
                    if t not in fondo:
                        fondo.append(t)
                    mapa_t[fila, tx], mapa_a[fila, tx] = fondo.index(t), 0x08 | p
    assert len(fondo) <= 256, len(fondo)
    assert len(llamas) <= 16, len(llamas)
    if llamas:
        grupo = sorted(llamas, key=llamas.get)
        anim.append({"tile": T_LLAMA, "frames": 6,
                     "fases": [sum((list(s[k]) for s in grupo), []) for k in range(4)]})

    json.dump({"metatiles": meta, "anim": anim}, open(ruta_json, "w"), indent=0)

    # ---- W3.CHR
    base = open("output/sd/W1.CHR", "rb").read()
    pats, pal, i = {}, {}, 0
    while base[i] != 255:
        pats[base[i], base[i + 1]] = list(base[i + 2:i + 18])
        i += 18
    i += 1
    while base[i] != 255:
        pal[base[i]] = base[i + 1] | base[i + 2] << 8
        i += 3
    for n, filas in tiles.items():
        pats[0, n] = gfx.planos(filas)
    for p, nombre in enumerate(ORDEN):
        cols = pw.PALS[nombre]
        e0 = p * 4 if p < 4 else 32 + (p - 4) * 4
        for k in range(2 if nombre == "madera" else 3):     # (la entrada 15 es el fondo)
            pal[e0 + 1 + k] = cols[k]
    pal[15] = 0
    for k in range(3):                      # la s7: el carmesí del arquero
        pal[61 + k] = CARMESI[k]
    out = b"".join(bytes([t, n] + pats[t, n]) for t, n in sorted(pats))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(fondo))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3.CHR", "wb").write(out)

    sky = bytes(mapa_t[f, c] for f in range(N_LEJOS) for c in range(64))
    sky += bytes(mapa_a[f, c] for f in range(N_LEJOS) for c in range(64))
    open("output/sd/W3.SKY", "wb").write(sky)

    spr = open("output/sd/W1S.CHR", "rb").read()                # más la brasa (2x2 px)
    fin = 0
    while spr[fin] != 255:
        fin += 18
    brasa = ["00000000"] * 3 + ["00033000", "00022000"] + ["00000000"] * 3
    arq_pats, arq = arquero()
    open("output/sd/W3S.CHR", "wb").write(
        spr[:fin] + bytes([1, T_BRASA] + gfx.planos(brasa))
        + b"".join(bytes([1, T_LOSA_S + k] + gfx.planos(t)) for k, t in enumerate(cayendo))
        + b"".join(bytes([1, T_CARRO + k] + gfx.planos(t)) for k, t in enumerate(carro()))
        + b"".join(bytes([1, T_TIRO + k] + gfx.planos(t)) for k, t in enumerate(tiro()[::2]))
        + b"".join(bytes([1, n] + gfx.planos(g)) for n, g in arq_pats.items()) + spr[fin:])

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232]:
        v = pw.cielo(y) if y < 232 else 0
        if v != antes:
            cambios.append((y - 1, v))          # (la IRQ, una línea antes)
            antes = v
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/volcan.py\nT_BRASA = %d\nT_LOSA_S = %d\nT_CARRO = %d\nT_TIRO = %d\nN_CIELO = %d\n" % (T_BRASA, T_LOSA_S, T_CARRO, T_TIRO, len(cambios)))
        for nombre, valores in (("CIELO_LINEAS", [c[0] for c in cambios]),
                                ("CIELO_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
        datos = []                          # los cuadros del arquero: n y n x (dx, dy, tile, flags)
        for nombre, c in zip(("AQ_ESPERA", "AQ_TENSA", "AQ_SUELTA"), arq):
            f.write("%s = %d\n" % (nombre, len(datos)))
            datos.append(len(c))
            for dx, dy, t, fl in c:
                datos += [dx & 255, dy & 255, t, fl]
        assert len(datos) < 256, len(datos)
        f.write(".macro ARQ_CUADROS\n  .byte %s\n.endmacro\n" % ",".join(map(str, datos)))
        print("arquero: %d patrones, %s sprites por cuadro" % (len(arq_pats), [len(c) for c in arq]))
    print("volcán: %d tiles de juego, %d de fondo, %d de llamas, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(fondo), len(llamas), len(meta), len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
