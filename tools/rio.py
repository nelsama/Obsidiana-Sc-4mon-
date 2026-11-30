"""El río del 1-4: tiles, metatiles y animaciones (W1L4.CHR y build/rio.json).

Uso: python tools/rio.py build/rio.json

Todo va por tiles de 8x8 con una sola paleta, como en la placa:
  - agua (f3, que en el 1-4 es azul): superficie con olas que corren a la
    derecha (animada, 4 fases) y agua honda; mata (propiedad M);
  - puente de cuerda (f0): tablones «sólo por arriba», un poste en cada punta
    de tramo y cada 4 columnas, y la cuerda colgando en curva entre postes
    (con colgantes hasta los tablones). La cuerda va en celdas transparentes:
    Yara pasa por detrás (bit PRIO de sus sprites, objetos.s);
  - troncos de 32x16: la mitad de arriba, fuera del agua, en madera (f0); la
    de abajo en la paleta del agua (f3): el agua con la parte sumergida del
    tronco como una sombra oscura. Se mecen (se anima la mitad de abajo: la
    línea del agua ondea y la sombra sube y baja; 4 tiles, para no llenar el
    VBLANK) y se hunden 1-4 px al pisarlos (metatiles aparte, objetos.s
    los cambia). Bajo los tablones del puente, también agua.
  La línea del agua está a 6-7 px de lo alto de la fila 11, la misma en el
  agua, bajo los troncos y bajo el puente.

Los tiles van a los huecos libres del mundo (los mismos que la aldea del
1-1, tools/aldea.py) y los metatiles se añaden tras los del mundo en el
orden de METATILES (nivel.py exporta sus índices).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aldea  # noqa: E402

PALETAS = {13: 0x123, 14: 0x245}           # f3 del 1-4: azul nocturno
FASES_OLA = 4
TOPE_CUERDA, CAIDA = 11, 6                  # y de la cuerda en la fila 9; flecha


def ola(f):
    """Mitad de arriba del agua (8x8): cresta y rizos, corriendo a la derecha."""
    g = []
    for y in range(8):
        fila = ""
        for x in range(8):
            cresta = 6 + round(math.sin(2 * math.pi * (x - 2 * f) / 8))
            if y < cresta:
                fila += "0"
            elif y <= cresta + 1:
                fila += "2"
            else:
                fila += "2" if (x - 2 * f + 3 * y) % 8 == 0 else "1"
        g.append(fila)
    return g


def cuerpo(f):
    """Mitad de abajo de la superficie (8x8): reflejos que se mueven."""
    return ["".join("2" if y % 3 == 1 and (x - 2 * f + y) % 8 == 0 else "1"
                    for x in range(8)) for y in range(8)]


def honda():
    return ["".join("2" if y % 4 == 1 and (3 * x + 5 * y) % 8 == 0 else "1"
                    for x in range(8)) for y in range(8)]


def tabla():
    """Tablones (8x8, arriba de la fila 11): 5 px de madera y cuerdas debajo."""
    g = []
    for y in range(8):
        if y < 5:
            g.append("".join("1" if x == 7 else ("3" if y == 0 else "2") for x in range(8)))
        elif y < 7:
            g.append("".join("1" if x in (2, 5) else "0" for x in range(8)))
        else:
            g.append("0" * 8)
    return g


def tronco(baja):
    """Mitad de arriba (32x8, f0) del tronco bajado 'baja' px: la madera que
    asoma del agua."""
    g = [["0"] * 32 for _ in range(8)]
    for y in range(12):
        if y + baja >= 8:
            break
        for x in range(32):
            if (x < 1 or x > 30) and y == 0:
                continue                            # puntas redondeadas
            borde = x < 2 or x > 29
            if borde:
                v = "1" if y == 0 or x in (0, 31) else ("3" if (x + y) % 3 == 0 else "2")
            else:
                v = "3" if y == 1 else ("1" if y == 0 or (x * 5 + y) % 11 == 0 else "2")
            g[y + baja][x] = v
    return ["".join(f) for f in g]


def sumergido(baja, f=0):
    """Mitad de abajo (32x8, f3): el agua, con la línea del agua arriba y la
    parte sumergida del tronco (hasta la fila 11 + baja) como sombra (color
    3, el más oscuro). f = 1: la línea ondea y la sombra sube 1 px."""
    g = []
    fondo = baja + 11 - f                       # última fila del tronco
    for y in range(8):
        r = 8 + y
        fila = ""
        for x in range(32):
            punta = x < 1 or x > 30
            if y == 0:
                fila += "1" if (x + 2 * f) % 5 == 4 else "2"
            elif r <= fondo and not (punta and r == fondo):
                fila += "3"
            else:
                fila += "2" if y % 3 == 1 and (x - 2 * f + y) % 8 == 0 else "1"
        g.append(fila)
    return g


def puente(n):
    """Un tramo de n columnas (4k+1): filas 9-11 en píxeles (48 x 16n)."""
    assert n % 4 == 1 and n >= 5, n
    W = n * 16
    g = [["0"] * W for _ in range(48)]
    for c in range(n):                              # tablones
        for y, f in enumerate(tabla()):
            for x in range(16):
                g[32 + y][c * 16 + x] = f[x % 8]
    for p in range(0, n - 1, 4):                    # cuerda entre postes
        x0, x1 = p * 16 + 8, (p + 4) * 16 + 8
        for x in range(x0, x1):
            y = TOPE_CUERDA + round(CAIDA * math.sin(math.pi * (x - x0) / (x1 - x0)))
            g[y][x], g[y + 1][x] = "2", "1"
            if (x - x0) % 8 == 4:
                for yy in range(y + 2, 32):
                    g[yy][x] = "1"
    for p in range(0, n, 4):                        # postes (16x32 desde y 8)
        for y in range(32):
            for x in range(5, 11):
                g[8 + y][p * 16 + x] = "1" if x in (5, 10) else ("3" if x == 6 else "2")
    return ["".join(f) for f in g]


def celdas(img, c, r):
    """Las 4 celdas de 8x8 del metatile (columna c, fila r) de una imagen."""
    return [[img[r * 16 + dy * 8 + y][c * 16 + dx * 8:c * 16 + dx * 8 + 8] for y in range(8)]
            for dy in (0, 1) for dx in (0, 1)]


def exporta(ruta):
    libres = aldea.huecos()
    vacio = ["0" * 8] * 8
    tiles, idx = {}, {tuple(vacio): 0}

    def pon(pat):
        k = tuple(pat)
        if k not in idx:
            assert libres, "no caben los tiles del río"
            idx[k] = libres.pop(0)
            tiles[idx[k]] = list(pat)
        return idx[k]

    def grupo(n):
        """n huecos seguidos que no cruzan una página de la VRAM."""
        for k, t in enumerate(libres):
            if t % 32 + n <= 32 and libres[k:k + n] == list(range(t, t + n)):
                del libres[k:k + n]
                return t
        raise SystemExit("no hay %d huecos seguidos" % n)

    # animados primero: superficie del agua (2) y tronco que se mece (8)
    t_ola = grupo(2)
    tiles[t_ola], tiles[t_ola + 1] = ola(0), cuerpo(0)
    anim = [{"tile": t_ola, "frames": 8,
             "fases": [ola(f) + cuerpo(f) for f in range(FASES_OLA)]}]
    t_tr = grupo(4)                                 # la mitad sumergida, animada

    def trozos(g):
        return [[f[tx * 8:tx * 8 + 8] for f in g] for tx in range(4)]
    for k, p in enumerate(trozos(sumergido(0))):
        tiles[t_tr + k] = p
    anim.append({"tile": t_tr, "frames": 20,
                 "fases": [sum(trozos(sumergido(0, f)), []) for f in (0, 1)]})
    arriba = [pon(p) for p in trozos(tronco(0))]

    mts = []                                        # (nombre, 4 tiles, paletas, prop)

    def mt(nombre, t, pal, prop):
        pals = sum((pal if t[k] else 0) << (2 * k) for k in range(4))
        mts.append((nombre, t, pals, prop))

    def mt2(nombre, t, prop):                      # arriba f0, abajo f3 (agua)
        mts.append((nombre, t, sum((0 if k < 2 else 3) << (2 * k) for k in range(4)), prop))

    # 1) la barandilla (filas 9 y 10): el grupo «detrás» va primero
    img = puente(9)
    tipos = {"INI": 0, "R1": 1, "R2": 2, "R3": 3, "MED": 4, "FIN": 8}
    for fila in (9, 10):
        for nom, c in tipos.items():
            mt("BAR%d_%s" % (fila, nom), [pon(p) for p in celdas(img, c, fila - 9)], 0, "-")
    # 2) los tablones (fila 11): con el pie del poste o sin él
    for nom, c in (("TABLA_POSTE", 0), ("TABLA", 1)):
        mt2(nom, [pon(p) for p in celdas(img, c, 2)[:2]] + [t_ola + 1] * 2, "A")
    # 3) el agua
    mt("AGUA", [t_ola, t_ola, t_ola + 1, t_ola + 1], 3, "M")
    th = pon(honda())
    mt("HONDA", [th] * 4, 3, "M")
    # 4) troncos: normal (animado), hundido 2 y hundido 4 (izquierda, derecha)
    mt2("TRONCO_I", [arriba[0], arriba[1], t_tr, t_tr + 1], "A")
    mt2("TRONCO_D", [arriba[2], arriba[3], t_tr + 2, t_tr + 3], "A")
    for b in (1, 2, 3, 4):
        q = [pon(p) for p in trozos(tronco(b))] + [pon(p) for p in trozos(sumergido(b))]
        mt2("TRONCO%d_I" % b, [q[0], q[1], q[4], q[5]], "A")
        mt2("TRONCO%d_D" % b, [q[2], q[3], q[6], q[7]], "A")
    json.dump({"tiles": tiles, "metatiles": mts, "anim": anim, "paletas": PALETAS,
               "detras": 12}, open(ruta, "w"), indent=0)
    return len(tiles), len(mts)


if __name__ == "__main__":
    print("río: %d tiles, %d metatiles" % exporta(sys.argv[1] if len(sys.argv) > 1 else "build/rio.json"))
