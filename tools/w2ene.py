"""Enemigos del mundo 2 para el juego.

Uso: python tools/w2ene.py W2.ENE W2S.CHR w2ene.inc

W2.ENE (en el almacén, se queda en la PSRAM): primero los patrones de sprite
de todos los cuadros (16 B cada uno, fila a fila con sus dos planos
seguidos, para vid_spat_i; sin repetir) y después un registro por
cuadro: n, y n x (dx, dy, FLAGS, desplazamiento del patrón en el archivo, 2 B).
(dx, dy) van desde la esquina de la caja de 16x32 del actor ya en la pantalla
(dy incluye las 24 líneas del HUD); mirando a la izquierda dx pasa a 8 - dx.

W2S.CHR: los sprites del mundo 1 con los proyectiles de la escolta en
patrones fijos: las flechas en 36-38 y la antorcha y su fuego en P_FIJOS.

w2ene.inc: la posición de cada registro en W2.ENE, el primer cuadro de cada
animación, las FLAGS de las flechas y los cuadros de la antorcha y el fuego
(TEA_REG: n y n x (dx, dy, FLAGS, patrón), con TEA_POS por cuadro).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import antorchero  # noqa: E402
import arquero2  # noqa: E402
import bestias2  # noqa: E402
import carcelero  # noqa: E402
import gfx  # noqa: E402
import templo  # noqa: E402  (est_grid: el clavo de la estalactita)
import serpiente2 as serpiente  # noqa: E402  (la Serpiente de piedra)
import muerte  # noqa: E402  (tiles(): la rejilla que menos sprites gasta)
import retoques  # noqa: E402  (cuadros retocados a mano: gfx/objetos)

# paleta de sprite de cada material de la escolta (campo de FLAGS): s1 bronce,
# s2 cuero, s4 carmesí, s7 hierro (templo.py las pone en W2.CHR)
FLAGS = {"b": 0x01, "l": 0x02, "r": 0x08, "i": 0x0B, "f": 0x01}  # (f: chispas)
# por enemigo: (prefijo, animaciones, fila del lienzo de 40 que queda en lo alto
# de su caja de 32: la de las suelas - 31)
ESCOLTA = (("ARQ", arquero2.animaciones, 6), ("POR", antorchero.animaciones, 7),
           ("CAR", carcelero.animaciones, 7))
# las bestias: (prefijo, animaciones, columna del lienzo que es la izquierda de
# su caja de 16, paleta de cada material, peso al elegirla). Las 8 paletas de
# sprite están ocupadas: usan las de la escolta (s1 bronce, s2 cuero, s4
# carmesí, s7 hierro)
BESTIAS = (
    ("MUR", bestias2.anim_murcielago, 8, {"p": 0x02, "a": 0x08}, {"p": 1.5}),
    ("PIR", bestias2.anim_pirana, 4, {"l": 0x08, "w": 0x0B}, {}),
    ("CUL", bestias2.anim_culebra, 16, {"c": 0x01, "k": 0x08}, {"k": 4}),
)
# fila del lienzo que queda en lo alto de la caja (negativa: más abajo)
PIE_B = {"MUR": -4, "PIR": -4, "CUL": -8, "PIR_CHAPOTEO": -20}
# patrones fijos libres en el mundo 2 para la antorcha y el fuego
P_FIJOS = list(range(39, 48)) + list(range(53, 63)) + list(range(105, 108))
HUD = 24
P_FLECHA = 36
P_ESTAL = 126                # el clavo de la estalactita que cae: 2 patrones de 8x8
FL_ESTAL = 0x01             # (bronce: el que más se parece a la piedra)
P_SALP = 232                # la salpicadura de la piraña: 3 cuadros de 32x16 (8 patrones)
FL_SALP = 0x0B              # paleta del agua
MAX_SPR = 17
P_SERPC = 240               # el segmento de cuerpo de la Serpiente (8x8, se dibuja al doble)
FL_SERPC = 0x02 | 0x10      # cuero y SCALE2X (los anillos pares)
P_POLVO = 243               # el polvo del impacto de la Serpiente: 2 patrones (nube y nube abierta)
FL_POLVO = 0x01 | 0x10      # bronce y SCALE2X
FL_SERPC2 = 0x08 | 0x10     # carmesí y SCALE2X (los impares)


def material(g, m, x0, y0):
    """La paleta de la celda de 8x8 en (x0, y0): la del material con más píxeles
    (el bronce pesa el triple; el hierro, poco arriba). La rejilla de aquí no es
    la del dibujo: con la regla «un píxel de bronce basta» el torso salía dorado."""
    n = {}
    for y in range(y0, y0 + 8):
        for x in range(x0, x0 + 8):
            if 0 <= y < len(g) and 0 <= x < len(g[0]) and g[y][x] in "23":
                k = m[y][x]
                peso = 3 if k == "b" else .25 if k == "i" and y < 32 else 1
                n[k] = n.get(k, 0) + peso
    return max(n, key=n.get) if n else "l"


def planos(filas):
    return bytes(gfx.planos(["".join("0" if c == "." else c for c in f) for f in filas]))


def salpicadura(k):
    """Cuadro k (0-2) de la salpicadura: 16 filas x 32 columnas, la superficie del
    agua en la fila de abajo. Gotas de 2x2 que suben (0), se abren (1) y caen (2)."""
    W, H = 32, 16
    g = [["."] * W for _ in range(H)]

    def px(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            g[y][x] = c

    t = (3, 6.5, 10)[k]
    for j in range(9):
        d = (j - 4) / 4.0
        vx = d * 2.0
        vy = -3.0 + abs(d) * 1.0 - (j % 2) * .6
        x = W / 2 + vx * t * .9
        y = H - 2 + vy * t + .5 * .32 * t * t
        x, y = int(x), int(y)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            px(x + dx, y + dy, "3")
    if k == 0:                                   # el chorro del centro
        for y in range(H - 6, H):
            px(W // 2 - 1, y, "3")
            px(W // 2, y, "2")
    ancho = (5, 9, 13)[k]
    for x in range(W // 2 - ancho, W // 2 + ancho):
        if (x + k) % 4:
            px(x, H - 1, "3")
        if k < 2 and (x + k) % 3 == 0 and abs(x - W // 2) < ancho - 2:
            px(x, H - 2, "3")
    return ["".join(f) for f in g]


def main(salida, spr, inc):
    pats, orden = {}, bytearray()
    registros = []

    def patron(filas):
        b = planos(filas)
        b = bytes(v for par in zip(b[:8], b[8:]) for v in par)     # entrelazado
        if b not in pats:
            pats[b] = len(orden)
            orden.extend(b)
        return pats[b]

    inicio = []
    for pref, animaciones, pie in ESCOLTA:
        for nombre, frames in retoques.aplica(pref, animaciones()).items():
            inicio.append(("%s_%s" % (pref, nombre), len(registros)))
            for f in frames:
                spr_f = []
                for x, y, filas in muerte.tiles([list(r) for r in f], False):
                    flags = FLAGS[material(f, f.m, x, y)]
                    spr_f.append((x, y - pie + HUD, flags, patron(filas)))
                assert len(spr_f) <= MAX_SPR, (nombre, len(spr_f))
                assert all(0 <= dy < 256 and -128 <= dx < 128 for dx, dy, _, _ in spr_f)
                registros.append(spr_f)

    for pref, animaciones, ox, pals, pesos in BESTIAS:
        for nombre, frames in retoques.aplica(pref, animaciones()).items():
            inicio.append(("%s_%s" % (pref, nombre), len(registros)))
            pie = PIE_B.get("%s_%s" % (pref, nombre), PIE_B[pref])
            for g, m in frames:
                spr_f = []
                for x, y, filas in muerte.tiles([list(r) for r in g], False):
                    n = {}
                    for yy in range(y, y + 8):
                        for xx in range(x, x + 8):
                            if 0 <= yy < len(g) and 0 <= xx < len(g[0]) and g[yy][xx] in "23":
                                n[m[yy][xx]] = n.get(m[yy][xx], 0) + pesos.get(m[yy][xx], 1)
                    flags = pals[max(n, key=n.get)] if n else next(iter(pals.values()))
                    spr_f.append((x - ox, y - pie + HUD, flags, patron(filas)))
                assert len(spr_f) <= MAX_SPR, (nombre, len(spr_f))
                assert all(0 <= dy < 256 and -128 <= dx < 128 for dx, dy, _, _ in spr_f)
                registros.append(spr_f)

    serp0 = len(registros)                      # la cabeza de la Serpiente: 9 cuadros
    for c in serpiente.cuadros():
        registros.append([(dx, dy, fl, patron(filas)) for dx, dy, fl, filas in c])

    datos = bytearray(orden)
    pos = []
    for r in registros:
        pos.append(len(datos))
        datos.append(len(r))
        for dx, dy, flags, ofs in r:
            datos += bytes([dx & 255, dy, flags, ofs & 255, ofs >> 8])
    assert len(datos) < 65536
    open(salida, "wb").write(bytes(datos))

    # las flechas: 2 patrones la horizontal (16x8) y 1 la diagonal
    fl, fl_flags = [], []
    for diag in (False, True):
        f = arquero2.flecha(diag)
        for x in range(0, len(f[0]), 8):
            fl.append(planos([r[x:x + 8] for r in f]))
            fl_flags.append(FLAGS[material(f, f.m, x, 0)])
    # la antorcha girando (4 cuadros) y el fuego en el suelo (3)
    fijos, tea, tea_pos = {}, bytearray(), []
    for f in ([antorchero.antorcha_volando(k) for k in range(4)]
              + [antorchero.fuego_suelo(k) for k in range(3)]):
        trozos = muerte.tiles([list(r) for r in f], False)
        tea_pos.append(len(tea))
        tea.append(len(trozos))
        for x, y, filas in trozos:
            b = planos(filas)
            if b not in fijos:
                fijos[b] = P_FIJOS[len(fijos)]
            tea += bytes([x & 255, y + HUD, FLAGS[material(f, f.m, x, y)], fijos[b]])
    assert len(tea) < 256
    clavo = [[str(v) for v in f] for f in templo.est_grid(8, 16, 3.6)]
    clavo = [planos([r for r in clavo[y:y + 8]]) for y in (0, 8)]
    salp = []                                   # la salpicadura de la piraña
    for k in range(3):
        f = salpicadura(k)
        salp += [planos([r[x:x + 8] for r in f[y:y + 8]]) for y in (0, 8) for x in range(0, 32, 8)]
    # Sus 24 posiciones (3 cuadros de 4x2) repiten patrones y 4 están vacías: una tabla da el
    # patrón de cada una ($FF: no se dibuja) y los distintos van a los huecos que dejan el
    # cuerpo y el polvo de la Serpiente (antes ocupaban 232-255 seguidos y los pisaban).
    huecos = [n for n in range(P_SALP, 256) if not P_SERPC <= n < P_POLVO + 2]
    salp_pat, salp_tab = {}, []
    for b in salp:
        if not any(b):
            salp_tab.append(255)
            continue
        if b not in salp_pat:
            assert len(salp_pat) < len(huecos), "no caben los patrones de la salpicadura"
            salp_pat[b] = huecos[len(salp_pat)]
        salp_tab.append(salp_pat[b])

    cuerpo = b"".join(bytes([1, P_SERPC + k]) + planos(f) for k, f in enumerate(serpiente.cuerpo_patrones()))
    base = open(os.path.join(os.path.dirname(spr), "W1S.CHR"), "rb").read()
    i = 0
    while base[i] != 255:
        i += 18
    extra = b"".join(bytes([1, P_FLECHA + k]) + b for k, b in enumerate(fl))
    extra += b"".join(bytes([1, n]) + b for b, n in fijos.items())
    extra += b"".join(bytes([1, P_ESTAL + k]) + b for k, b in enumerate(clavo))
    extra += b"".join(bytes([1, n]) + b for b, n in salp_pat.items())
    extra += cuerpo
    extra += b"".join(bytes([1, P_POLVO + k]) + planos(f) for k, f in enumerate(serpiente.polvo_patrones()))
    open(spr, "wb").write(base[:i] + extra + base[i:])

    with open(inc, "w") as f:
        f.write("; Generado por tools/w2ene.py: no editar a mano.\n")
        f.write(".macro W2E_SALP_TAB\n    .byte %s\n.endmacro\n" % ",".join(str(v) for v in salp_tab))
        for n, k in inicio:
            f.write("%s = %d\n" % (n, k))
        f.write("P_FLECHA2 = %d\n" % P_FLECHA)
        f.write("P_ESTAL = %d\nFL_ESTAL = $%02X\n" % (P_ESTAL, FL_ESTAL))
        f.write("P_SALP = %d\nFL_SALP = $%02X\n" % (P_SALP, FL_SALP))
        f.write("P_SERPC = %d\nFL_SERPC = $%02X\nFL_SERPC2 = $%02X\nP_POLVO = %d\nFL_POLVO = $%02X\n" % (P_SERPC, FL_SERPC, FL_SERPC2, P_POLVO, FL_POLVO))
        f.write(".macro W2E_SERP_REG\n    .word %s\n.endmacro\n" % ",".join(str(v) for v in pos[serp0:serp0 + 9]))
        for n, v in zip(("FL_COLA", "FL_PUNTA", "FL_DIAG"), fl_flags):
            f.write("%s = $%02X\n" % (n, v))
        f.write(".macro W2E_REGISTROS\n")
        for k in range(0, len(pos), 8):
            f.write("    .word %s\n" % ",".join(str(v) for v in pos[k:k + 8]))
        f.write(".endmacro\n")
        for nombre, v in (("TEA_POS", bytes(tea_pos)), ("TEA_REG", bytes(tea))):
            f.write(".macro W2E_%s\n" % nombre)
            for k in range(0, len(v), 12):
                f.write("    .byte %s\n" % ",".join(str(b) for b in v[k:k + 12]))
            f.write(".endmacro\n")
    print("antorcha y fuego: %d patrones fijos, %d B de registros" % (len(fijos), len(tea)))
    print("W2.ENE: %d B (%d patrones), %d cuadros, hasta %d sprites"
          % (len(datos), len(orden) // 16, len(registros), max(len(r) for r in registros)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
