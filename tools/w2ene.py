"""Enemigos del mundo 2 para el juego.

Uso: python tools/w2ene.py W2.ENE W2S.CHR w2ene.inc

W2.ENE (en el almacén, se queda en la PSRAM): primero los patrones de sprite
de todos los cuadros (16 B cada uno, fila a fila con sus dos planos
seguidos, para vid_spat_i; sin repetir) y después un registro por
cuadro: n, y n x (dx, dy, FLAGS, desplazamiento del patrón en el archivo, 2 B).
(dx, dy) van desde la esquina de la caja de 16x32 del actor ya en la pantalla
(dy incluye las 24 líneas del HUD); mirando a la izquierda dx pasa a 8 - dx.

W2S.CHR: los sprites del mundo 1 con las flechas del arquero del templo en
los patrones 36-38 (fijos).

w2ene.inc: la posición de cada registro en W2.ENE, el primer cuadro de cada
animación y las FLAGS de las flechas.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arquero2  # noqa: E402
import gfx  # noqa: E402
import muerte  # noqa: E402  (tiles(): la rejilla que menos sprites gasta)

# paleta de sprite de cada material de la escolta (campo de FLAGS): s1 bronce,
# s2 cuero, s4 carmesí, s7 hierro (templo.py las pone en W2.CHR)
FLAGS = {"b": 0x01, "l": 0x02, "r": 0x08, "i": 0x0B}
PIE = 6                     # fila del lienzo (40) que queda en lo alto de la caja
HUD = 24
P_FLECHA = 36
MAX_SPR = 17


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
    for pref, an in (("ARQ", arquero2.animaciones()),):
        for nombre, frames in an.items():
            inicio.append(("%s_%s" % (pref, nombre), len(registros)))
            for f in frames:
                spr_f = []
                for x, y, filas in muerte.tiles([list(r) for r in f], False):
                    flags = FLAGS[material(f, f.m, x, y)]
                    spr_f.append((x, y - PIE + HUD, flags, patron(filas)))
                assert len(spr_f) <= MAX_SPR, (nombre, len(spr_f))
                assert all(0 <= dy < 256 and -128 <= dx < 128 for dx, dy, _, _ in spr_f)
                registros.append(spr_f)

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
    base = open(os.path.join(os.path.dirname(spr), "W1S.CHR"), "rb").read()
    i = 0
    while base[i] != 255:
        i += 18
    extra = b"".join(bytes([1, P_FLECHA + k]) + b for k, b in enumerate(fl))
    open(spr, "wb").write(base[:i] + extra + base[i:])

    with open(inc, "w") as f:
        f.write("; Generado por tools/w2ene.py: no editar a mano.\n")
        for n, k in inicio:
            f.write("%s = %d\n" % (n, k))
        f.write("P_FLECHA2 = %d\n" % P_FLECHA)
        for n, v in zip(("FL_COLA", "FL_PUNTA", "FL_DIAG"), fl_flags):
            f.write("%s = $%02X\n" % (n, v))
        f.write(".macro W2E_REGISTROS\n")
        for k in range(0, len(pos), 8):
            f.write("    .word %s\n" % ",".join(str(v) for v in pos[k:k + 8]))
        f.write(".endmacro\n")
    print("W2.ENE: %d B (%d patrones), %d cuadros, hasta %d sprites"
          % (len(datos), len(orden) // 16, len(registros), max(len(r) for r in registros)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
