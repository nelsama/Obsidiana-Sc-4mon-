"""El Cazador, jefe del mundo 1 (fase 7c): propuesta de arte.

Uso: python tools/cazador.py vista.png

Mide 24x32 (Yara y los soldados, 16x32) y, como Yara, lleva una paleta de
sprite por franja de 8 px:
  filas 0-7    s1  la cabeza de jaguar que lleva de capucha;
  filas 8-15   s0  la cara con barba y el manto de piel sobre los hombros;
  filas 16-23  s2  chaleco claro con correa, brazos, cinturón y caderas;
  filas 24-31  s1  piernas: grebas de bronce y botas.
En su campamento no hay soldados ni arqueros: sus patrones (18-47) y el
libre (63) son del jefe, 31 en total; la ballesta apuntando lleva un sprite
más (4.ª columna). Los perros, la flecha (el virote) y el humo se quedan. La
vista cuenta los patrones distintos. (Se probó una máscara de bronce con
cuernos en vez de la capucha: parecía un robot.)

Las poses salen de la figura base cambiando sólo las filas que se mueven.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")

BASE = [
    "........................",
    "..........1..1..........",   # cabeza de jaguar: orejas
    ".........131131.........",
    "........12333332........",
    ".......1231313321.......",   # manchas
    ".......12333333331......",
    ".......121331333331.....",   # el hocico, a la derecha
    ".......1222222221.......",
    ".......1213.3.31........",   # colmillos; la cara (s0)
    ".......12113333.........",
    ".......121131332........",   # el ojo
    ".......1211333332.......",   # la nariz
    "........11123331........",
    ".....22211111111222.....",   # la barba y el manto sobre los hombros
    "....2222211111122222....",
    "...222122111111221222...",
    "...1221.12333331.1221...",   # brazos, chaleco claro con correa (s2)
    "...122..12331331.1221...",
    "...121..12313331..121...",
    "...121..12133331..131...",   # brazales
    "...11...11111111..121...",   # el cinturón; la mano
    "........11131111...1....",   # la hebilla
    "........111111111.......",
    "........1111.1111.......",
    "........1111.1111.......",   # piernas (s1)
    "........1221.1221.......",
    "........1232.1232.......",   # grebas de bronce
    "........1232.1232.......",
    "........1221.1221.......",
    "........1111.1111.......",
    "........11111.11111.....",   # botas
    ".......111111.111111....",
]

PASO = {
    22: "........111111111.......",
    23: ".......1111...1111......",
    24: "......1111.....1111.....",
    25: "......1221.....1221.....",
    26: ".....1232.......1232....",
    27: ".....1232.......1232....",
    28: "....1221.........1221...",
    29: "....1111.........1111...",
    30: "...11111.........11111..",
    31: "..111111.........111111.",
}
MAREADO = {                                 # la mano a la cabeza, el ojo cerrado
    8: ".......1213.3.31.33.....",
    9: ".......12113333.133.....",
    10: ".......121132332.1......",
    11: ".......1211333332.1.....",
    12: "........11123331..1.....",
    16: "...1221.12333331.1......",
    17: "...122..12331331........",
    18: "...121..12313331........",
    19: "...121..12133331........",
    20: "...11...11111111........",
}
SILBA = {                                   # dos dedos a la boca: llama a los perros
    11: ".......1211333333.......",
    12: "........1112333333......",
    13: ".....222111111113222....",
    14: "....22222111111131222...",
    15: "...2221221111113121222..",
    16: "...1221.123333311.1.....",
    17: "...122..12331331........",
    18: "...121..12313331........",
    19: "...121..12133331........",
    20: "...11...11111111........",
}
MACHETE = {                                 # el brazo adelante con el machete
    16: "...1221.12333331.111....",
    17: "...122..12331331111.33..",
    18: "...121..12313331..13333.",
    19: "...121..12133331...1.333",
    20: "...11...11111111......33",
}
def pose(*cambios, corre=0):
    f = list(BASE)
    if corre:
        f = [("." * corre + r)[:24] for r in f[:22]] + f[22:]
    for c in cambios:
        for y, r in c.items():
            f[y] = r
    return f


def ballesta(cargada):
    """La ballesta al frente (32 de ancho: la 4.ª columna es la del arco):
    culata gruesa con su empuñadura, el arco alto y curvo, y la cuerda en
    color claro, tensa en V hasta el gatillo con el virote cargado, o recta
    de punta a punta (con el arco abierto) tras disparar (aprobada el
    2026-11-30: la de antes parecía un palo)."""
    f = [list(r.ljust(32, ".")) for r in pose()]
    for y, r in {16: "...1221.12333331111.....",       # el brazo que la sujeta
                 17: "...122..123313311221....",
                 18: "...121..12313331.1......",
                 19: "...121..12133331........",
                 20: "...11...11111111........"}.items():
        f[y][:24] = list(r)

    def p(x, y, v):
        if 0 <= x < 32:
            f[y][x] = v

    def linea(x0, y0, x1, y1):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            if f[y][x] == ".":
                p(x, y, "3")
    for x in range(15, 28):                         # la culata
        p(x, 17, "3")
        p(x, 18, "1")
    p(19, 19, "1")                                  # la empuñadura
    p(19, 20, "1")
    p(20, 19, "2")
    if cargada:
        arco = {11: 25, 12: 26, 13: 27, 14: 27, 15: 28, 16: 28, 17: 28,
                18: 28, 19: 28, 20: 27, 21: 27, 22: 26, 23: 25}
    else:                                           # suelta: el arco se abre
        arco = {12: 27, 13: 28, 14: 28, 15: 29, 16: 29, 17: 29,
                18: 29, 19: 29, 20: 28, 21: 28, 22: 27}
    for y, x in arco.items():
        p(x, y, "1")
        p(x - 1, y, "2")
    y0, y1 = min(arco), max(arco)
    if cargada:                                     # tensa, en V hasta el gatillo
        linea(arco[y0] - 2, y0, 19, 16)
        linea(arco[y1] - 2, y1, 19, 19)
        p(29, 17, "3")                              # el virote cargado
        p(30, 17, "3")
        p(31, 17, "1")
    else:                                           # recta, de punta a punta
        linea(arco[y0] - 2, y0, arco[y1] - 2, y1)
    return ["".join(r) for r in f]


POSES = [("QUIETO", pose()),
         ("CAMINA", pose(PASO)),
         ("APUNTA", ballesta(True)),
         ("DISPARA", ballesta(False)),
         ("EMBISTE", pose(MACHETE, PASO)),      # (las piernas del paso: 4 patrones menos)
         ("MAREADO", pose(MAREADO)),
         ("SILBA", pose(SILBA))]


def _poses_de_archivo():
    """Las poses de gfx/jefe/cazador.txt (tools/exportar_cazador.py las crea; el editor las
    retoca). Sustituyen a las que dibuja este script; sin archivo, salen del script."""
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "gfx", "jefe", "cazador.txt")
    if not os.path.isfile(ruta):
        return None
    ls = [l.rstrip("\r\n") for l in open(ruta, encoding="utf-8")]
    out, i = {}, 0
    while i < len(ls):
        p = ls[i].split()
        if len(p) == 3 and p[0] == "parte":
            w, h = (int(v) for v in p[2].split("x"))
            filas = [f.replace("0", ".") for f in ls[i + 1:i + 1 + h]]
            assert len(filas) == h and all(len(f) == w and set(f) <= set(".123") for f in filas), \
                "gfx/jefe/cazador.txt: bloque %s mal formado" % p[1]
            out[p[1]] = filas
            i += 1 + h
        else:
            i += 1
    return out


_ARCH = _poses_de_archivo()
if _ARCH:
    POSES = [(n, _ARCH.get(n, f)) for n, f in POSES]


def variante(v):
    out = []
    for n, f in POSES:
        w = 32 if len(f[0]) > 24 else 24
        f = [r.ljust(w, ".")[:w] for r in f]
        out.append((n, f, (1, 0, 2, 1)))
    return out


def patrones(v):
    vistos = set()
    for _, f, pals in variante(v):
        for ty in range(4):
            for tx in range(len(f[0]) // 8):
                t = tuple(r[tx * 8:tx * 8 + 8] for r in f[ty * 8:ty * 8 + 8])
                if any(c != "." for r in t for c in r):
                    vistos.add(t)
    return len(vistos)


def yara():
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    fr = [l for l in s if l.startswith("f QUIETA1_L ")][0].split()[4:]
    return ["".join(pats[int(fr[ty * 2 + tx])][r] for tx in range(2)) for ty in range(4) for r in range(8)]


def vista(ruta):
    SEP, AN = 8, 32
    W, H = (len(POSES) + 1) * (AN + SEP) + SEP, 32 + 2 * SEP
    img = [[gfx.rgb(0x011)] * W for _ in range(H)]

    def pinta(filas, x0, y0, pals):
        for y, f in enumerate(filas):
            for x, c in enumerate(f):
                if c not in ".0":
                    img[y0 + y][x0 + x] = gfx.rgb(PAL[16 + pals[y // 8] * 4 + int(c)])
    ya = yara()
    for k, v in enumerate("A"):
        y0 = SEP + k * (32 + SEP)
        pinta(ya, SEP + 4, y0, (0, 0, 0, 0))
        for n, (_, f, pals) in enumerate(variante(v)):
            pinta(f, SEP + (n + 1) * (AN + SEP), y0, pals)
    gfx.png(ruta, img, 6)


if __name__ == "__main__":
    vista(sys.argv[1] if len(sys.argv) > 1 else "output/cazador.png")
    print("%d patrones (de %d huecos)" % (patrones("A"), len(HUECOS_SPR)))


# ------------------------------------------------------------------ exporta
# Patrones del jefe: en W1L5.CHR (tipo 1, sprite), encima de los del soldado
# y el arquero (18-47; el 63 también está libre) y, si no caben, en los
# nuevos de la placa a partir del 87 (los 64-86 son de los efectos de golpe). Sus frames van tras los de
# los enemigos en en_frames (actors.s): ancho (3, o 4 apuntando), alto 4,
# paletas de las 4 filas empaquetadas (2 bits por fila, la 0 abajo: el
# dibujo lo sabe porque el ancho es 3 o más) y los patrones ($FF = vacío).
HUECOS_SPR = list(range(18, 48)) + [63] + list(range(87, 126))
# Las estrellitas del mareo (aprobadas el 2026-11-30): 3 sprites que giran
# sobre su cabeza mientras está mareado (actors.s, estrellas), grande y
# pequeña para que titilen, en la paleta s1. Patrones fijos 126 y 127.
T_ESTRELLA = 126
ESTRELLAS = [["........",
              "...3....",
              "...3....",
              ".33233..",
              "...3....",
              "...3....",
              "........",
              "........"],
             ["........",
              "........",
              "...3....",
              "..323...",
              "...3....",
              "........",
              "........",
              "........"]]


HUECOS_TAB = list(range(53, 63)) + list(range(245, 256))    # libres en el 1-5


def tablilla(giro, brillo):
    """La tablilla que suelta al caer, 16x16 (paleta s1, bronce): giro 0 de
    frente, 1 inclinada, 2 de canto; brillo: columna del destello o -1."""
    g = [["0"] * 16 for _ in range(16)]
    ancho = (12, 8, 3)[giro]
    x0 = 8 - ancho // 2
    for y in range(2, 15):
        for x in range(x0, x0 + ancho):
            if giro == 0 and (x - x0) + (y - 2) < 2:
                continue                         # esquina rota
            borde = x in (x0, x0 + ancho - 1) or y in (2, 14)
            v = "1" if borde else "2"
            if giro == 0 and not borde:
                if (y in (5, 6) and 4 <= x <= 11 and x % 2 == 0) or (y == 9 and 4 <= x <= 11) \
                        or (y, x) in ((11, 5), (11, 6), (12, 5), (11, 10), (12, 9), (12, 10), (12, 11)):
                    v = "1"                      # los grabados, en miniatura
                if y == 3 and x - x0 < ancho - 1:
                    v = "3"
            if giro == 1 and not borde and x == x0 + 1:
                v = "3"
            g[y][x] = v
    if brillo >= 0:
        for y in range(2, 15):
            x = brillo - (y - 2) // 2
            for dx in (0, 1):
                if 0 <= x + dx < 16 and g[y][x + dx] == "2":
                    g[y][x + dx] = "3"
    return ["".join(r) for r in g]


def exporta(base_frames):
    """Devuelve (patrones {índice: filas}, líneas de build/cazador.inc)."""
    pats, frames = {}, []
    for n, f, pals in variante("A"):
        w = len(f[0]) // 8
        ts = []
        for ty in range(4):
            for tx in range(w):
                t = tuple(r[tx * 8:tx * 8 + 8].replace(".", "0") for r in f[ty * 8:ty * 8 + 8])
                if all(c == "0" for r in t for c in r):
                    ts.append(255)
                    continue
                if t not in pats:
                    assert len(pats) < len(HUECOS_SPR), "no caben los patrones del Cazador"
                    pats[t] = HUECOS_SPR[len(pats)]
                ts.append(pats[t])
        empaq = sum(p << (2 * k) for k, p in enumerate(pals))
        frames.append((n, [w, 4, empaq] + ts))
    out = ["; Generado por tools/cazador.py: no editar a mano.",
           "; El Cazador: %d patrones de sprite." % len(pats)]
    pos = base_frames
    for n, b in frames:
        out.append("EF_CAZ_%s = %d" % (n, pos))
        pos += len(b)
    assert pos <= 256, "en_frames pasa de 256 bytes"
    out.append(".macro CAZ_FRAMES")
    out += ["  .byte %s  ; CAZ_%s" % (",".join(map(str, b)), n) for n, b in frames]
    out.append(".endmacro")
    # las estrellas del mareo: su vuelta (16 posiciones sobre la cabeza)
    dx = [8 + round(11 * math.cos(2 * math.pi * k / 16)) for k in range(16)]
    dy = [-4 + round(3 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
    out.insert(2, "T_ESTRELLA = %d" % T_ESTRELLA)
    out.append(".macro ESTRELLAS_VUELTA")
    out.append("estrella_dx: .byte %s" % ",".join(str(v & 255) for v in dx))
    out.append("estrella_dy: .byte %s" % ",".join(str(v & 255) for v in dy))
    out.append(".endmacro")
    sprites = {v: list(k) for k, v in pats.items()}
    tab, cuadros = {}, []                        # la tablilla: 5 cuadros de 2x2
    for giro, brillo in ((0, -1), (1, -1), (2, -1), (0, 9), (0, 15)):
        f = tablilla(giro, brillo)
        for ty in (0, 8):
            for tx in (0, 8):
                t = tuple(r[tx:tx + 8] for r in f[ty:ty + 8])
                if t not in tab:
                    tab[t] = HUECOS_TAB[len(tab)]
                    sprites[tab[t]] = list(t)
                cuadros.append(tab[t])
    out.append(".macro TAB_FRAMES")
    out.append("  .byte %s" % ",".join(str(v) for v in cuadros))
    out.append(".endmacro")
    for k, f in enumerate(ESTRELLAS):
        sprites[T_ESTRELLA + k] = [r.replace(".", "0") for r in f]
    import muerte_jefe1                          # su caída y el botín
    extra, lineas, paletas = muerte_jefe1.exporta(pats, variante("A"), PAL)
    assert not set(extra) & set(sprites)
    sprites.update(extra)
    out += lineas
    return sprites, out, paletas
