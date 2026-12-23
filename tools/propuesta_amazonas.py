"""Propuesta: amazonas variadas (cautivas del 3-2 y aldeanas del final),
2026-12-13. No se usa en el build.

Uso: python tools/propuesta_amazonas.py carpeta

El cuerpo es el de Yara (CARA, TORSO y PIERNAS de gfx/yara/animaciones.txt, el
arte ya aprobado); cambian el peinado, el color del pelo, el tono de piel, la
ropa y los adornos. Escribe amazonas_hoja.png.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

# Peinados: capa de atrás 16x20 (H pelo, D sombra, L brillo, o adorno de oro).
MELENA = """
......HHH.......
....HHLHD.......
...HLHHHD.......
...HHHHD........
..HLHHHD........
..HHHHHD........
..HLHHD.........
.HHHHHD.........
.HLHHHD.........
.HHHHD..........
HHLHHD..........
HHHHHD..........
HLHHD...........
.HHHD...........
.HHD............
..D.............
"""
COLETA = """
....oHH.........
...oHLHD........
..HHHHD.........
.HLHDD..........
.HHHD...........
HLHD............
HHHD............
HLHD............
HHD.............
.HHD............
.HD.............
..D.............
"""
MONO = """
..o.............
...oHHH.........
..HHLHHD........
..HLHHHD........
..HHHHDo........
...HHDD..o......
....HD..........
"""
CORTA = """
......HHH.......
.....HLHHD......
....HLHHHD......
....HHHHHD......
....HLHHHD......
...HHHHHD.......
...HHHHD........
....DDD.........
"""
RIZOS = """
.....HLH.H......
...HHHHHLHH.....
..HLHHDHHHH.....
..HHDHHHLHD.....
.HLHHHLHHHD.....
.HHHDHHHDH......
..HLHHHLHH......
..HHHDHHHD......
...HHHHLD.......
....DHHD........
"""

# Faldas y pareos (C ropa, c sombra, o oro), sobre las caderas (x 8-18, y 16..).
FALDA = """
..oooooooo...
..CCCCCCCCc..
.CCCCcCCCCc..
.CCcCCCCcCCc.
.Cc.CC.Cc.Cc.
"""
PAREO = """
..oooooooo...
..CCCCCCCCc..
..CCCCCCCCc..
.CCCCCCCcCc..
.CCCCCCcCc...
.CCCCCcCc....
.CCCCcCc.....
.CCCcCc......
.CCcCc.......
.Cc.c........
"""
DIADEMA = """
oooooo
.....o
"""
PLUMAS = """
C..C..
.C.CC.
..CCo.
..oooo
"""
COLLAR = """
o.o.o
.ooo.
"""

# Tonos de piel (sombra, luz).
CLARA = (0xA53, 0xE86)
MORENA = (0x842, 0xC74)
OSCURA = (0x531, 0x953)

# nombre, piel, pelo (sombra, medio, brillo), ropa (sombra, medio), peinado, extras
DEFECTO = (
    ("NAIA", CLARA, (0x410, 0x831, 0xB63), (0x155, 0x2A9), MELENA, (("falda", FALDA), ("diadema", DIADEMA))),
    ("IRUPE", MORENA, (0x001, 0x223, 0x558), (0x720, 0xC91), COLETA, (("collar", COLLAR),)),
    ("AMANCAY", CLARA, (0xA60, 0xEB2, 0xFE8), (0x506, 0x83A), MONO, (("pareo", PAREO), ("collar", COLLAR))),
    ("TAINA", OSCURA, (0x000, 0x211, 0x533), (0xA80, 0xEDB), RIZOS, (("falda", FALDA), ("collar", COLLAR))),
)
W, H = 24, 32
ORO = 0xFC3

# ------------------------------------------------------------ los datos propios de cada amazona
# graficos/amazonas/<nombre>.txt (los escribe y lee tools/editor_amazonas.py); si falta el archivo, vale DEFECTO.
CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "graficos", "amazonas")
DONDE = {"falda": (8, 16), "pareo": (8, 16), "diadema": (9, 1), "plumas": (6, 0), "collar": (12, 9)}
PEINADO_XY = (4, 1)
ROPA_FIN = {}                       # k -> (sombra, medio): la ropa que lleva en la animación final (si difiere de la normal)


def lee_datos(ruta):
    """(datos, ropa_fin) de un archivo de amazona; datos = (nombre, piel, pelo, ropa, peinado, extras)."""
    nombre, col, piezas, actual = None, {}, [], None
    for linea in open(ruta, encoding="utf-8").read().split("\n"):
        t = linea.strip()
        if not t:
            actual = None
        elif t.startswith("#"):
            continue
        elif actual is not None:
            actual[1].append(t)
        else:
            d = t.split()
            if d[0] == "nombre":
                nombre = d[1]
            elif d[0] in ("piel", "pelo", "ropa", "ropa_fin"):
                col[d[0]] = tuple(int(c, 16) for c in d[1:])
            elif d[0] == "pieza":
                actual = [d[1] + (" " + d[2] if len(d) > 2 else ""), []]
                piezas.append(actual)
    peinado, extras = "", []
    for cab, filas in piezas:
        art = "\n" + "\n".join(filas) + "\n"
        if cab == "peinado TRENZA":
            peinado = "TRENZA"
        elif cab == "peinado":
            peinado = art
        else:
            extras.append((cab, art))
    return (nombre, col["piel"], col["pelo"], col["ropa"], peinado, tuple(extras)), col.get("ropa_fin")


def escribe_datos(ruta, datos, ropa_fin=None):
    nombre, piel, pelo, ropa, peinado, extras = datos
    h = lambda c: " ".join("%03X" % v for v in c)
    t = ["nombre " + nombre, "piel " + h(piel), "pelo " + h(pelo), "ropa " + h(ropa)]
    if ropa_fin:
        t.append("ropa_fin " + h(ropa_fin))
    t.append("")
    for cab, art in (("peinado TRENZA" if peinado == "TRENZA" else "peinado", None if peinado == "TRENZA" else peinado),) + tuple(extras):
        t.append("pieza " + cab)
        if art is not None:
            t += filas(art)
        t.append("")
    open(ruta, "w", encoding="utf-8", newline="\n").write("\n".join(t))


def carga_todas():
    out = []
    for k, d in enumerate(DEFECTO):
        ruta = os.path.join(CARPETA, d[0].lower() + ".txt")
        if os.path.exists(ruta):
            d, rf = lee_datos(ruta)
            if rf:
                ROPA_FIN[k] = rf
        out.append(d)
    return tuple(out)


def filas(t):
    return [f for f in t.strip("\n").split("\n")]


def pon(g, x0, y0, art, mapa):
    for y, fila in enumerate(art):
        for x, ch in enumerate(fila):
            if ch in mapa and 0 <= x0 + x < W and 0 <= y0 + y < H:
                g[y0 + y][x0 + x] = mapa[ch]


def amazona(cfg, datos):
    nombre, piel, pelo, ropa, peinado, extras = datos
    g = [[None] * W for _ in range(H)]
    p = {"H": pelo[1], "D": pelo[0], "L": pelo[2], "o": ORO}
    carne = {"2": piel[0], "3": piel[1]}
    if peinado == "TRENZA":
        pon(g, 4, 1, cfg["partes"]["TRENZA"], dict(carne, **{"1": pelo[1]}))
    else:
        pon(g, 4, 1, filas(peinado), p)
    pon(g, 4, 0, cfg["partes"]["CARA"], dict(carne, **{"r": pelo[1], "4": pelo[0], "1": pelo[0]}))
    pon(g, 4, 8, cfg["partes"]["TORSO"], dict(carne, **{"1": ropa[1]}))
    pon(g, 4, 18, cfg["partes"]["PIERNAS"], dict(carne, **{"1": ropa[0]}))
    tela = {"C": ropa[1], "c": ropa[0], "o": ORO}
    for tipo, art in extras:
        x, y = DONDE[tipo]
        pon(g, x, y, filas(art), tela)
    return g


AMAZONAS = carga_todas()


def pinta(img, g, x0, y0, z):
    for y in range(H):
        for x in range(W):
            if g[y][x] is not None:
                for dy in range(z):
                    for dx in range(z):
                        pm.pon_libre(img, x0 + x * z + dx, y0 + y * z + dy, g[y][x])


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    cfg = animar.lee("gfx/yara/animaciones.txt")
    img = pm.lienzo(360, 340, 0xBCC)
    for i, datos in enumerate(AMAZONAS):
        g = amazona(cfg, datos)
        x0, y0 = 4 + (i % 3) * 120, 4 + (i // 3) * 168
        pj.etiqueta(img, x0 + 8, y0, datos[0], 0x000)
        pinta(img, g, x0, y0 + 12, 1)                  # tamaño de juego
        pinta(img, g, x0 + 26, y0 + 14, 4)             # ampliada
    gfx.png(os.path.join(carpeta, "amazonas_hoja.png"), img, 3)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_amazonas")
