"""El final del Cazador (aprobado el 2026-12-19): el arte de la caída y del botín.

Lo llama cazador.exporta: añade a W1L5.CHR sus patrones (desde el 89, los del
soldado, que en el 1-5 no hay) y a build/cazador.inc las listas de sprites que
usa src/jefe1.s. Las gemas van en la paleta de sprite 7 (entradas 61-63).

Cada lista es (dx, dy, FLAGS, patrón) por sprite, mirando a la derecha, y acaba
en $80. dx, dy: desde la esquina de arriba a la izquierda de su caja.
"""
import gfx

PRIMER = 89
ULTIMO = 124
PAL_GEMA = (0x031, 0x3C6, 0xDFE)        # sombra, jade, brillo

PIERNAS = ("........................",   # de rodillas: las piernas dobladas (s1)
           "........................",
           "........111111111.......",
           ".......11121112111......",
           "......1112332123321.....",
           ".....11123321123321.....",
           ".....11111111111111111..",
           "......1111111..1111111..")
BALLESTA = ("..........11....",
            "...........121..",
            "............121.",
            "3333333333333121",
            "2222222222221121",
            "......11....121.",
            "......1....121..",
            "..........11....")
BOLSA = (".....1111.......",
         "....133321......",
         ".....1221.......",
         "....333333......",
         ".....1221.......",
         "...11222211.....",
         "..1222222221....",
         ".122222222221...",
         "12233222222221..",
         "12232222222221..",
         "12222222222221..",
         "12222222222221..",
         ".1222222222221..",
         "..11222222211...",
         "....1111111.....",
         "................")
ROTA = ("1..........1....",
        "131..1....131...",
        "13311331.13321..",
        "133322233333221.",
        "132222222233221.",
        "12222222222221..",
        "..1122222222211.",
        "....111111111...")
GEMA = ("..1111..", ".133221.", "13322221", "12222221", "12222211", "12221111", ".122111.", ".121111.",
        "..1111..", "..1111..", "...11...", "........", "........", "........", "........", "........")


def flags(p):
    return (p & 3) | (8 if p > 3 else 0)


def exporta(pats, variantes, PAL):
    """pats: {patrón 8x8: índice} del Cazador; variantes: [(nombre, filas, paletas)]."""
    nuevos = {}

    def pat(t):
        t = tuple(r.replace(".", "0") for r in t)
        if t not in nuevos:
            nuevos[t] = PRIMER + len(nuevos)
            assert nuevos[t] <= ULTIMO, "no caben los patrones del final del Cazador"
        return nuevos[t]

    def vacio(t):
        return all(c in ".0" for r in t for c in r)

    def trozos(f, x0, y0):
        return [(tx * 8 + x0, ty * 8 + y0, tuple(r[tx * 8:tx * 8 + 8] for r in f[ty * 8:ty * 8 + 8]))
                for ty in range(len(f) // 8) for tx in range(len(f[0]) // 8)]

    def arte(f, pal):
        return [(x, y, flags(pal), pat(t)) for x, y, t in trozos(f, 0, 0) if not vacio(t)]

    def de_pose(nombre, fila, dy):              # una fila de 8 px de una pose, con sus patrones
        f, pals = next((f, p) for n, f, p in variantes if n == nombre)
        out = []
        for tx in range(3):
            t = tuple(r[tx * 8:tx * 8 + 8].replace(".", "0") for r in f[fila * 8:fila * 8 + 8])
            if not vacio(t):
                out.append((tx * 8, dy, flags(pals[fila]), pats[t]))
        return out

    # tumbado: la pose quieta sin la capucha, girada 90° (la cabeza, hacia delante)
    f, pals = next((f, p) for n, f, p in variantes if n == "QUIETO")
    alto = 24
    col = {(alto - 1 - (y - 8), x): PAL[16 + pals[y // 8] * 4 + int(f[y][x])]
           for y in range(8, 32) for x in range(24) if f[y][x] not in ".0"}
    bajo = max(y for _, y in col)
    col = {(x, y + 15 - bajo): v for (x, y), v in col.items()}
    tumbado = []

    def dist(a, b):
        return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))

    for ty in (0, 8):
        for tx in (0, 8, 16):
            celda = {(x - tx, y - ty): v for (x, y), v in col.items() if tx <= x < tx + 8 and ty <= y < ty + 8}
            if not celda:
                continue
            p = min((0, 1, 2), key=lambda q: sum(min(dist(v, PAL[16 + q * 4 + k]) for k in (1, 2, 3))
                                                  for v in celda.values()))
            filas = ["".join(str(min((1, 2, 3), key=lambda k: dist(celda[x, y], PAL[16 + p * 4 + k])))
                             if (x, y) in celda else "0" for x in range(8)) for y in range(8)]
            tumbado.append((tx, ty, flags(p), pat(filas)))

    listas = [
        ("VUELO", sum((de_pose("MAREADO", k, k * 8) for k in (1, 2, 3)), [])),
        ("CAPUCHA", de_pose("QUIETO", 0, 0)),
        ("RODILLAS", de_pose("QUIETO", 1, 8) + de_pose("QUIETO", 2, 16)
         + [(x, y + 24, fl, p) for x, y, fl, p in arte(PIERNAS, 1)]),
        ("TUMBADO", tumbado),
        ("BALLESTA", arte(BALLESTA, 1)),
        ("BOLSA", arte(BOLSA, 1)),
        ("ROTA", arte(ROTA, 1)),
        ("GEMA", arte(GEMA, 7)),
    ]
    inc = [".macro MUERTE_LISTAS"]
    for n, l in listas:
        inc.append("mu_%s:" % n.lower())
        inc += ["  .byte %d,%d,%d,%d" % s for s in l]
        inc.append("  .byte $80")
    inc.append(".endmacro")
    sprites = {v: list(k) for k, v in nuevos.items()}
    paletas = {61 + k: v for k, v in enumerate(PAL_GEMA)}
    return sprites, inc, paletas
