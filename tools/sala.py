"""Los gráficos del 3-5, «La sala de la máscara», en el juego, a partir del arte
aprobado (tools/propuesta_w3_5.py). Fase 1: la sala quieta (sin General, sin
losas que caen, sin llamas animadas).

Uso: python tools/sala.py build/sala.json build/sala.inc

Escribe:
    output/sd/W3L5.CHR  los tiles de la sala (banco 1, 256 como mucho), los de
                        las losas y la lava (banco 0) y las paletas
    output/sd/W3L5.SKY  la sala: 22 filas (3-24) x 64 columnas de tile y otras
                        tantas de atributo (la pantalla enseña 40 columnas)
    build/sala.json     los metatiles (losa y lava), para tools/nivel.py
    build/sala.inc      la tabla del cielo (IRQ de línea), para src/sala.s

Pantalla fija, sin scroll: HUD 0-23, sala 24-199 (filas de tile 3-24), suelo de
losas 200-215 (fila 11 del nivel) y lava 216-231 (fila 12).

Paletas de fondo (el motor fija dos): la 2 es la del HUD (el oro) y la 6 la de
los corazones (el fuego). La 3 (sombra) tiene 2 colores: su 3.er color es la
entrada 15, el color de fondo que la IRQ cambia línea a línea.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import muerte_jefe3  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_5 as p5  # noqa: E402
import propuesta_lanza3 as lanza3  # noqa: E402
import volcan  # noqa: E402

ORDEN = ("piedra", "lava", "oro", "sombra", "muro", "rojo", "fuego", "hierro")
COLORES = {n: p5.PALS[n] for n in ORDEN}
LIBRES = volcan.HUECOS + list(range(234, 250)) + [254, 255]
T_LAVA5 = volcan.T_LAVA                         # la cresta de la lava: 4 tiles animados (192-195)
FRAMES_LLAMA = (0, 1, 3)                        # los cuadros de las llamas (la ida y vuelta: 0 1 2 1)
LLAMAS_F = range(4)                             # filas de tile (de la sala) de las llamas
LLAMAS_C = ((4, 5, 6, 7), (33, 34, 35, 36))     # y sus columnas (dos braseros: 16 celdas cada uno)
CELDAS_LLAMA = [(ty, tx) for g in LLAMAS_C for ty in LLAMAS_F for tx in g]
T_BARRA = {254: ["........", "11111111", "33333331", "22222221", "22222221", "22222221", "11111111", "........"],
           255: ["........", "11111111", ".......1", ".......1", ".......1", ".......1", "11111111", "........"]}
FRAMES_LAVA = 24                                # frames por paso de la lava (despacio)
FILAS_SALA = 22                                 # filas de tile 3-24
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
    w3.PALS.clear()
    w3.PALS.update({n: COLORES[n] for n in nombres})


def cielo():
    """El color de fondo, en las líneas donde cambia (la IRQ, una línea antes)."""
    cambios, antes = [], None
    for y in list(range(24, 232, 4)) + [232, 239]:
        v = p5.fondo(min(y, 228)) if y < 239 else 0       # (negro sólo en la última línea: el HUD del frame siguiente)
        if antes is None or y >= 239 or sum(abs(((v >> k) & 15) - ((antes >> k) & 15)) for k in (8, 4, 0)) > 1:
            cambios.append((y - 1, v))
            antes = v
    return cambios


def main(ruta_json, ruta_inc):
    tiles, indice, libres = {}, {}, iter(LIBRES)

    def tile(t):
        if all(f == "0" * 8 for f in t):
            return 0
        if t not in indice:
            indice[t] = next(libres)
            tiles[indice[t]] = list(t)
        return indice[t]

    # ---- el suelo: la losa y los dos trozos de lava (sólo paletas 0-3: la banda de juego)
    paleta(ORDEN[:4])
    s = p5.suelo(0)
    s.ajusta()
    meta = {}

    def mt(nombre, ty0, tx0, prop, capa=s):
        ts, ps = [], []
        for q in range(4):
            ty, tx = ty0 + q // 2, tx0 + q % 2
            p = capa.pal.get((ty, tx))
            if p is None:
                ts.append(0)
                ps.append(0)
            else:
                ts.append(tile(celda(capa, p, ty, tx)))
                ps.append(ORDEN.index(p))
        meta[nombre] = [ts, "".join(map(str, ps)), prop]

    mt("LOSA", 0, 0, "S")
    meta["REPISA"] = [[0, 0, 0, 0], "0000", "A"]        # los salientes de las columnas: suelo invisible, sólo por arriba
    mt("LAVA_0", 2, 0, "M")
    mt("LAVA_1", 2, 2, "M")
    # la lava: la cresta (fila de tile 2 del suelo) son 4 tiles animados, uno por columna
    # (el viento de la ola corre 8 px por paso, es decir, un tile); la costra, quieta
    pasos = []
    for f in range(4):
        sf = p5.suelo(f)
        sf.ajusta()
        pasos.append(sf)
    pal_c = ["lava"] * 4                            # (la del oro dejaba la cresta de un verde sucio)
    fases = [sum(([f for f in celda(pasos[k], pal_c[tx], 2, tx)] for tx in range(4)), []) for k in range(4)]
    meta["LAVA_0"][0][:2] = [T_LAVA5, T_LAVA5 + 1]
    for n in ("LAVA_0", "LAVA_1"):
        meta[n][1] = "11" + meta[n][1][2:]
    meta["LAVA_1"][0][:2] = [T_LAVA5 + 2, T_LAVA5 + 3]
    tiles.update({T_LAVA5 + tx: list(celda(pasos[0], pal_c[tx], 2, tx)) for tx in range(4)})
    anim = [{"tile": T_LAVA5, "frames": FRAMES_LAVA, "fases": fases}]
    # la losa que se rompe: la grieta, y luego dos trozos que ceden (ya no sostienen)
    sg = p5.suelo(0, grietas=(0,))
    paleta(("piedra",))                             # (sólo la piedra: la grieta naranja volvía de oro la losa)
    sg.ajusta()
    mt("LOSA_G", 0, 0, "S", sg)
    rota = w3.Capa(16, 16)
    for y in range(16):
        for x in range(16):
            ny = y + (4 if x < 8 else 8)
            if ny < 16 and sg.g[y][x] is not None and x not in (7, 8):
                rota.g[ny][x] = sg.g[y][x]
    rota.ajusta()
    mt("LOSA_R", 0, 0, "-", rota)
    paleta(ORDEN[:4])
    g = [[0 if c == "." else int(c) for c in f] for f in volcan.CUENTA.strip("\n").split("\n")]
    meta["CUENTA"] = [[tile(corta(g, 8 * (q & 1), 8 * (q >> 1))) for q in range(4)], "2222", "-"]   # (las cuentas: tabla_w3 la pide)
    # la Lanza de Obsidiana en el suelo (fase 2): la misma de las propuestas (propuesta_lanza3.losetas),
    # tumbada: el asta (en oro), el empalme y la hoja (en piedra)
    hor, vert = lanza3.losetas()
    meta["LANZA_A"] = [[0, 0, tile(hor[0]), tile(hor[0])], "0022", "-"]
    meta["LANZA_B"] = [[0, 0, tile(hor[3]), tile(hor[4])], "0020", "-"]
    # la barra de vida del General en el HUD (sala.s: un segmento lleno y uno vacío; como
    # en el campamento, tiles 254 y 255, pero con la paleta del fuego: roja)
    for v, f in T_BARRA.items():
        assert v not in tiles
        tiles[v] = [r.replace(".", "0") for r in f]
    json.dump({"metatiles": meta, "anim": anim}, open(ruta_json, "w"), indent=0)

    # ---- la sala (banco 1)
    paleta(ORDEN)
    c = p5.sala(0, 0, False)
    c.ajusta()
    fondo = [tuple("0" * 8 for _ in range(8))]
    mapa_t = [[0] * 64 for _ in range(FILAS_SALA)]
    mapa_a = [[0x08] * 64 for _ in range(FILAS_SALA)]
    for ty in range(FILAS_SALA):
        for tx in range(40):
            pal = c.pal.get((ty, tx))
            if pal is None:
                continue
            pat = celda(c, pal, ty, tx)
            if pat not in fondo:
                fondo.append(pat)
            mapa_t[ty][tx], mapa_a[ty][tx] = fondo.index(pat), 0x08 | ORDEN.index(pal)
    # el nicho de la Lanza (columnas 0-1 de la fila 10 = tiles 0-3 de las filas 20-21): vacío, como lo deja
    # sala.s al quitarla (tile 0)
    for ty in (20, 21):
        for tx in range(4):
            mapa_t[ty][tx], mapa_a[ty][tx] = 0, 0x08
    # las llamas de los braseros: cada cuadro (0, 1 y 3 de la propuesta) cambia unas celdas
    llamas = []
    for fr in FRAMES_LLAMA:
        cf = p5.sala(fr, 0, False)
        cf.ajusta()
        ts, As = [], []
        for ty, tx in CELDAS_LLAMA:
            if True:
                pal = cf.pal.get((ty, tx))
                if pal is None:
                    ts.append(0)
                    As.append(0x08)
                    continue
                pat = celda(cf, pal, ty, tx)
                if pat not in fondo:
                    fondo.append(pat)
                ts.append(fondo.index(pat))
                As.append(0x08 | ORDEN.index(pal))
        llamas.append((ts, As))
    assert len(fondo) <= 256, len(fondo)

    # ---- los efectos de la máscara: ojos encendidos (aviso) y grietas (golpes 2 y 3). Cambian
    # unas celdas del fondo; los patrones nuevos van al banco 0 (el del fondo está lleno).
    # Variante v = grietas * 2 + ojos (grietas: 0 ninguna, 1 dos, 2 cinco). La partida en dos
    # de la propuesta (55 patrones más) no cabe.
    def cel(cf, ty, tx):
        pal = cf.pal.get((ty, tx))
        return None if pal is None else (celda(cf, pal, ty, tx), pal)

    var = []
    for r in (0, 1, 2):
        for o in (False, True):
            cf = p5.sala(0, r, o)
            cf.ajusta()
            var.append({(ty, tx): cel(cf, ty, tx) for ty in range(FILAS_SALA) for tx in range(40)})
    efc = sorted({k for v in var for k in v if v[k] != var[0][k]})
    ef_t, ef_a = [], []
    for v in var:
        for k in efc:
            x = v[k]
            if x is None:
                ef_t.append(0)
                ef_a.append(0x08)
            elif x[0] in fondo:
                ef_t.append(fondo.index(x[0]))
                ef_a.append(0x08 | ORDEN.index(x[1]))
            else:
                ef_t.append(tile(x[0]))
                ef_a.append(ORDEN.index(x[1]))
    EMBER = ("00000000", "00011000", "00122100", "01233210", "01233210", "00122100", "00011000", "00000000")

    # ---- W3L5.CHR
    os.makedirs("output/sd", exist_ok=True)
    pal = {}
    for p, nombre in enumerate(ORDEN):
        e0 = p * 4 if p < 4 else 32 + (p - 4) * 4
        for k in range(3):
            pal[e0 + 1 + k] = COLORES[nombre][k]
    out = b"".join(bytes([0, n] + gfx.planos(tiles[n])) for n in sorted(tiles))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(fondo))
    CHISPA = ("00000000", "00030000", "00030000", "03323300", "00030000", "00030000", "00000000", "00000000")
    out += bytes([1, 111] + gfx.planos(list(CHISPA)))      # el patrón de sprite 111: la chispa del choque
    out += bytes([1, 110] + gfx.planos(list(EMBER)))      # el patrón de sprite 110: la brasa
    for n, filas in muerte_jefe3.datos()[0].items():      # y los del final del General
        out += bytes([1, n] + gfx.planos(filas))
    # la Lanza de Obsidiana de Yara (fase 3; player.s pon_lanza): horizontal (asta, empalme, punta) y
    # vertical con la punta arriba (punta, empalme, asta), patrones de sprite 112-117
    for n, t in zip(range(112, 118), (hor[0], hor[3], hor[4], vert[0], vert[1], vert[2])):
        out += bytes([1, n] + gfx.planos(list(t)))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W3L5.CHR", "wb").write(out)
    sky = bytes(v for f in mapa_t for v in f) + bytes(v for f in mapa_a for v in f)
    open("output/sd/W3L5.SKY", "wb").write(sky)

    cambios = cielo()
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/sala.py\nN_CIELO5 = %d\n" % len(cambios))
        dirs = [((3 + ty) * 64 + tx) for ty, tx in CELDAS_LLAMA]
        f.write("N_LLAMAS = %d\n" % len(dirs))
        for k, (ts, As) in enumerate(llamas):
            f.write(".macro LLAMA_T%d\n  .byte %s\n.endmacro\n" % (k, ",".join(map(str, ts))))
            f.write(".macro LLAMA_A%d\n  .byte %s\n.endmacro\n" % (k, ",".join(map(str, As))))
        f.write("N_EF = %d\n" % len(efc))
        f.write(".macro EF_T\n  .byte %s\n.endmacro\n" % ",".join(map(str, ef_t)))
        f.write(".macro EF_A\n  .byte %s\n.endmacro\n" % ",".join(map(str, ef_a)))
        efd = [((3 + ty) * 64 + tx) for ty, tx in efc]
        f.write(".macro EF_LO\n  .byte %s\n.endmacro\n" % ",".join(str(d & 255) for d in efd))
        f.write(".macro EF_HI\n  .byte %s\n.endmacro\n" % ",".join(str(d >> 8) for d in efd))
        for nombre, valores in (("LLAMA_LO", [d & 255 for d in dirs]), ("LLAMA_HI", [d >> 8 for d in dirs]),
                                ("CIELO5_LINEAS", [x[0] for x in cambios]),
                                ("CIELO5_LO", [x[1] & 255 for x in cambios]),
                                ("CIELO5_HI", [x[1] >> 8 for x in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, valores))))
    print("sala: %d tiles de juego, %d de fondo, %d cambios de cielo" % (len(tiles), len(fondo), len(cambios)))


if __name__ == "__main__":
    main(*sys.argv[1:])
