"""Vuelca a gfx/yara/muerte.txt los cuadros de la muerte de Yara (los que dibuja tools/morir.py)
para retocarlos a mano en el editor. tools/muerte.py los usa al compilar.

Uso: python tools/exportar_muerte.py [--forzar]

Cada cuadro son dos piezas de 52x36: MA1 (el cuerpo: 1, 2, 3 y el pelo: r rojo, 4 su sombra) y
MA1_L (la lanza: a, b, c). A = cae hacia delante; C = se apoya en la lanza y se arrodilla.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morir as M  # noqa: E402
import muerte as U  # noqa: E402

SALIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "yara", "muerte.txt")


def main(forzar=False):
    if os.path.exists(SALIDA) and not forzar:
        sys.exit("%s ya existe (--forzar para volver a crearlo)" % SALIDA)
    out = ["# La muerte de Yara (cuadros de tools/morir.py), para retocarlos a mano; tools/muerte.py los lee al compilar.",
           "# Cada cuadro: MA1 = cuerpo (1, 2, 3; r = pelo rojo, 4 = su sombra) y MA1_L = la lanza (a, b, c).",
           "# A = cae hacia delante, C = se apoya en la lanza y se arrodilla. Las baldosas de 8x8 las corta",
           "# muerte.py sobre la marcha: cuanto menos distintas, menos patrones.",
           "arma 101 963 86B", ""]
    for var in "AC":
        fuente = {"A": M.SEC_A, "C": M.SEC_C}[var]
        for k, _fin in U.SEC[var]:
            _n, _ms, pose = fuente[k]
            cuerpo, lanza = M.capas(pose)
            for nombre, g in (("M%s%d" % (var, k), cuerpo), ("M%s%d_L" % (var, k), lanza)):
                out.append("parte %s %dx%d" % (nombre, len(g[0]), len(g)))
                out += ["".join(f) for f in g]
                out.append("")
    open(SALIDA, "w", encoding="utf-8", newline="").write("\r\n".join(out))
    print("escrito", SALIDA, "(%d líneas)" % len(out))


if __name__ == "__main__":
    main("--forzar" in sys.argv)
