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
HUECOS = [n for n in list(range(128, 150)) + list(range(154, 164)) + list(range(178, 234))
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
    g = portico()
    for r in range(3):
        for c in range(3):
            mt("PUERTA_%d%d" % (r, c), g, 16 * c, 16 * r, BRONCE, "E" if c == 1 and r else "-")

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
    open("output/sd/W3S.CHR", "wb").write(
        spr[:fin] + bytes([1, T_BRASA] + gfx.planos(brasa)) + spr[fin:])

    # ---- el cielo: el color de fondo, en las líneas donde cambia
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232]:
        v = pw.cielo(y) if y < 232 else 0
        if v != antes:
            cambios.append((y - 1, v))          # (la IRQ, una línea antes)
            antes = v
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/volcan.py\nT_BRASA = %d\nN_CIELO = %d\n" % (T_BRASA, len(cambios)))
        for nombre, valores in (("CIELO_LINEAS", [c[0] for c in cambios]),
                                ("CIELO_LO", [c[1] & 255 for c in cambios]),
                                ("CIELO_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    print("volcán: %d tiles de juego, %d de fondo, %d de llamas, %d metatiles, %d cambios de cielo"
          % (len(tiles), len(fondo), len(llamas), len(meta), len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
