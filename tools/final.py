"""El final del 1-1 (aprobado el 2026-12-05): en lugar del pórtico, la boca de un
sendero en la maleza, un casco del imperio tirado y las pisadas de los
soldados que se pierden dentro. Sus dibujos son los de tools/propuesta_finales.py.

Todo con tiles de 8x8 y una de las 4 paletas de fondo del mundo (como ya hace
el resto del 1-1): el sendero, en f1 (hojas) y f0 (troncos); el casco, en f2
(rojo y crema: el bronce); las pisadas, el pasto de siempre con dos manchas más
oscuras. Los 36 patrones del sendero pisan los del pórtico (178-213), que el 1-1
ya no usa; aldea.exporta los añade a build/aldea.json (tiles, "pisa" y los
metatiles con nombre: SENDERO_rc, CASCO y SUELO_PISADAS, que nivel.py coloca
con las letras E, h y u de niveles/w1l1.txt).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_finales as P  # noqa: E402

animados = []                           # los grupos de tiles animados de construye(2)
SLOTS = list(range(178, 214))           # los 6x6 patrones del pórtico
HUECOS_1_2 = list(range(1, 32)) + [134, 135]   # y, en el 1-2, los que la aldea usa en el 1-1
PAL_CASCO = 2                           # f2 (el bronce de la propuesta era la f4)


# El casco corintio del imperio, de frente, con su cimera (16x14): 1 contorno
# rojo oscuro, 2 bronce, 3 el brillo (los colores de la f2).
CASCO = ["......1111......",
         ".....122221.....",
         "....12233221....",
         "...1223322221...",
         "..122322222221..",
         "..122222222221..",
         "..122222222221..",
         "..121111111121..",
         "..121.1221.121..",
         "..121.1221.121..",
         "..1221.11.1221..",
         "...121....121...",
         "...1211..1121...",
         "....111..111...."]
PISADA = [".1111.", "111111", "111111", ".1111."]       # una sandalia, de 6x4


def limpia_ralas(L, filas, columnas, minimo):
    """Vacía las baldosas (de las filas dadas) con menos de 'minimo' píxeles."""
    for ty in filas:
        for tx in range(columnas):
            n = sum(1 for y in range(ty * 8, ty * 8 + 8) for x in range(tx * 8, tx * 8 + 8)
                    if L.v[y][x])
            if n < minimo:
                for y in range(ty * 8, ty * 8 + 8):
                    for x in range(tx * 8, tx * 8 + 8):
                        L.v[y][x], L.p[y][x] = 0, None


FASES_BANDERA = 4
FRAMES_BANDERA = 10                     # frames de vídeo por fase


def bandera(fase):
    """El estandarte (16x48) con la tela ondeando: cada columna de la tela sube o
    baja 0-1 px según su distancia al asta (más hacia la punta) y la fase."""
    import math
    T = P.Lienzo(16, 48)
    P.estandarte(T, 0, 8)
    L = P.Lienzo(16, 48)
    for y in range(48):
        for x in range(16):
            if T.v[y][x] == 0:
                continue
            if T.p[y][x] == 2:                       # la tela
                off = round(1.4 * (x - 2) / 10 * math.sin(0.9 * x - fase * math.pi / 2))
                L.pon(x, y + off, T.v[y][x], 2)
            else:
                L.pon(x, y, T.v[y][x], T.p[y][x])
    limpia_ralas(L, (0,), 1, 24)
    L.baldosas()
    return L


def baldosa(L, ty, tx):
    """(filas de 8 dígitos, paleta) de la baldosa (ty, tx) de un lienzo."""
    pal, filas = 0, []
    for y in range(ty * 8, ty * 8 + 8):
        f = ""
        for x in range(tx * 8, tx * 8 + 8):
            f += str(L.v[y][x])
            if L.p[y][x] is not None:
                pal = L.p[y][x]
        filas.append(f)
    return tuple(filas), pal


def metatile(L, mr, mc, tiles, nuevos, props, remapa=None, fondo=None, fijos=None):
    """Los 4 tiles (ids de patrón) y las paletas del metatile (mr, mc) de L. Donde
    una baldosa queda vacía va la del fondo (fondo: 4 pares (tile, paleta)): así
    no se ve un cuadro liso del color de fondo en lugar de la pared lejana."""
    ids, pals = [], 0
    for k, (dy, dx) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        if fijos and (2 * mr + dy, 2 * mc + dx) in fijos:     # (un tile animado)
            t, pl = fijos[(2 * mr + dy, 2 * mc + dx)]
            ids.append(t)
            pals |= pl << (2 * k)
            continue
        filas, pal = baldosa(L, 2 * mr + dy, 2 * mc + dx)
        if remapa:
            pal = remapa.get(pal, pal)
        if all(set(f) == {"0"} for f in filas):
            t, pl = fondo[k] if fondo else (0, 0)
            ids.append(t)
            pals |= pl << (2 * k)
            continue
        if filas not in tiles:
            tiles[filas] = nuevos.pop(0)
        ids.append(tiles[filas])
        pals |= pal << (2 * k)
    return [ids[0], ids[1], ids[2], ids[3], pals, props]


def construye(nivel=1):
    """-> (tiles {patrón: filas}, metatiles con nombre {nombre: [t0..t3, pals, props]})
    del final del nivel 1 o 2 (el 1-2 tiene más huecos: la selva no los usa)."""
    nuevos = list(SLOTS) + (HUECOS_1_2 if nivel == 2 else [])
    anim_ids = [nuevos.pop(0) for _ in range(4)] if nivel == 2 else []   # (la tela, 2x2 tiles)
    tiles, nombrados = {}, {}
    animados.clear()
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    sim = {bl[1]: bl[2] for bl in b}
    F, P_ = sim["T_LEJOS_FONDO"], sim["T_LEJOS_PIE"]          # la pared lejana (f3)
    fondos = [[(F, 3), (F + 1, 3), (F, 3), (F + 1, 3)],          # fila 8: MURO
              [(F, 3), (F + 1, 3), (P_, 3), (P_ + 1, 3)],        # fila 9: MURO_PIE
              [(0, 0)] * 4]                                      # fila 10: sin nada
    # el sendero: 3x3 metatiles (48x48); la salida (E) en el centro y bajo él
    L = P.Lienzo(48, 48)
    P.sendero(L, 0, 0)
    limpia_ralas(L, (0,), 6, 48)        # nada de baldosas casi vacías arriba: dejan
    limpia_ralas(L, (1,), 6, 24)        # un recuadro del color de fondo sobre la pared
    L.baldosas()
    for mr in range(3):
        for mc in range(3):
            nombrados["SENDERO_%d%d" % (mr, mc)] = metatile(
                L, mr, mc, tiles, nuevos, "E" if mc == 1 and mr >= 1 else "-",
                fondo=fondos[mr])
    if nivel == 1:
        # el casco, sobre el suelo (fila 10 de metatiles): 16x16, apoyado abajo
        L = P.Lienzo(16, 16)
        for y, f in enumerate(CASCO):
            for x, c in enumerate(f):
                if c != ".":
                    L.pon(x, 2 + y, int(c), 4)
        L.baldosas()
        nombrados["CASCO"] = metatile(L, 0, 0, tiles, nuevos, "-", {4: PAL_CASCO})
    else:
        # el estandarte roto de los soldados (16x48, el asta apoyada abajo) y la
        # antorcha encendida (16x32): la tela en f2, el asta en f0, la llama en f2
        # (sin la punta del asta: dejaría un recuadro sobre la pared); la tela, en 4
        # tiles seguidos (filas de baldosas 1-2) que ondean: 4 fases
        fases = [bandera(f) for f in range(FASES_BANDERA)]
        L = fases[0]
        celdas = [(1, 0), (1, 1), (2, 0), (2, 1)]
        fijos = {}
        for k, (ty, tx) in enumerate(celdas):
            fijos[(ty, tx)] = (anim_ids[k], baldosa(L, ty, tx)[1])
        for k, (ty, tx) in enumerate(celdas):
            tiles[baldosa(L, ty, tx)[0]] = anim_ids[k]          # fase 0
        for mr in range(3):
            nombrados["ESTANDARTE_%d" % mr] = metatile(
                L, mr, 0, tiles, nuevos, "-", {4: 2, 6: 2}, fondos[mr], fijos)
        animados.append({"tile": anim_ids[0], "frames": FRAMES_BANDERA,
                         "fases": [sum((list(baldosa(F, ty, tx)[0]) for ty, tx in celdas), [])
                                   for F in fases]})
        L = P.Lienzo(16, 16)                  # (en la fila sin pared: el asta, sólo 8 px)
        P.antorcha(L, 4, 0, 0, humo=False)
        L.baldosas()
        nombrados["ANTORCHA_0"] = metatile(
            L, 0, 0, tiles, nuevos, "-", {4: 2, 6: 2}, fondos[2])
    # las pisadas: el pasto (T_PASTO) con una sandalia oscura de 6x4, más alta a
    # la izquierda y más baja a la derecha, como pasos alternos
    pasto = [bl for bl in b if bl[1] == "T_PASTO"][0][5]
    top = []
    for k, y0 in ((0, 1), (1, 3)):
        filas = [list(f[k * 8:k * 8 + 8]) for f in pasto]
        for dy, f in enumerate(PISADA):
            for dx, c in enumerate(f):
                if c == "1":
                    filas[y0 + dy][1 + dx] = "1"
        top.append(tuple("".join(f) for f in filas))
    ids = []
    for t in top:
        if t not in tiles:
            tiles[t] = nuevos.pop(0)
        ids.append(tiles[t])
    nombrados["SUELO_PISADAS"] = [ids[0], ids[1], sim["T_TIERRA"], sim["T_TIERRA"] + 1,
                                  0b0000_0101, "S"]       # (pasto f1 arriba, tierra f0 abajo)
    return {v: list(k) for k, v in tiles.items()}, nombrados


def exporta2(ruta_json):
    """El final del 1-2: sus tiles y metatiles, para W1L2.CHR (chr_nivel.py) y nivel.py."""
    import json
    tiles, nombrados = construye(2)
    json.dump({"tiles": tiles, "pisa": SLOTS, "nombrados": nombrados, "anim": animados},
              open(ruta_json, "w"), indent=0)
    return len(tiles), len(nombrados)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".json"):
        print("final 1-2: %d tiles, %d metatiles" % exporta2(sys.argv[1]))
        sys.exit()
    for k in (1, 2):
        t, n = construye(k)
        print("1-%d: %d patrones, %d metatiles" % (k, len(t), len(n)))
