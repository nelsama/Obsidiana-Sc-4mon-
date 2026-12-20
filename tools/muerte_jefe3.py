"""El final del General (aprobado el 2026-12-19): la Lanza, la máscara partida y
los géiseres de lava.

Uso: python tools/muerte_jefe3.py build/genfin.inc

Escribe las listas de sprites de src/generalfin.s. sala.py llama a datos()
para meter los patrones (desde el 200: en el 3-5 no hay actores) en
W3L5.CHR.
"""
import sys

PRIMER = 200
F_LANZA, F_ORO, F_LAVA = 0x03, 0x01, 0x0A      # s3 (la de la Lanza), s1 (el oro del General) y s6
X2 = 0x10

# la Lanza clavada, de pie: la hoja hundida en la losa (1 obsidiana, 2 asta, 3 filo)
LANZA_V = ("...22...", "..2222..", "...22...", "...21...", "...21...", "...21...", "...21...", "...21...",
           "...21...", "...21...", "...21...", "...21...", "...21...", "...21...", "...21...", "...21...",
           "...21...", "...21...", "...21...", "...21...", "...21...", "...21...", "..2222..", "..2222..",
           "..3113..", ".331113.", ".311113.", "3311111.", "3111111.", "3111111.", ".311111.", ".311111.",
           "..3111..", "..3111..", "..311...", "...31...", "...31...", "...3....", "........", "........")
ASTA_H = ("........", "........", "........", "22222222", "11111111", "........", "........", "........")
# media máscara de oro (la izquierda; la derecha es su espejo)
MASCARA = ("........333.....", "......33322.....", "....333222......", "..3333222221....",
           ".332222222221...", ".32222222221....", ".3211112222 1...", ".321..11222 1...",
           ".321..1122 1....", ".3211112222 1...", ".32222222221....", "..322233222 1...",
           "..32222222 1....", "...3131313 1....", "...33333321.....", "....1111111.....")
CHORRO = (".233332.", ".233321.", "1233321.", ".233332.", ".123332.", ".233321.", "1233321.", ".233332.")
ESPUMA = ("...3....", ".3....3.", "...33...", "3.3333.3", ".333333.", "33322333", "23322332", ".233332.")


def datos():
    """(patrones {n: filas}, líneas del .inc)."""
    pats, listas, n = {}, [], PRIMER

    def limpio(t):
        return ["".join(c if c in "123" else "0" for c in r) for r in t]

    def trozos(arte, ancho):
        out = []
        for y in range(0, len(arte), 8):
            for x in range(0, ancho, 8):
                out.append((x, y, limpio([r.ljust(ancho, ".")[x:x + 8] for r in arte[y:y + 8]])))
        return out

    def pon(nombre, arte, fl, ancho=8, espejo=False):
        nonlocal n
        lista, lado = [], []
        for x, y, t in trozos(arte, ancho):
            if any(c != "0" for r in t for c in r):
                pats[n] = t
                lista.append((x, y, fl, n))
                lado.append((ancho - 8 - x, y, fl | 0x40, n))
                n += 1
        listas.append((nombre, lista))
        if espejo:
            listas.append((nombre + "_der", lado))

    pon("lanza", LANZA_V, F_LANZA)
    pon("asta", ASTA_H, F_LANZA)
    pon("mascara", MASCARA, F_ORO, 16, espejo=True)
    pon("chorro", CHORRO, F_LAVA | X2)
    pon("espuma", ESPUMA, F_LAVA | X2)
    inc = [".macro GENFIN_LISTAS"]
    for nom, l in listas:
        inc.append("gf_%s:" % nom)
        inc += ["  .byte %d,%d,%d,%d" % s for s in l]
        inc.append("  .byte $80")
    inc.append(".endmacro")
    return pats, inc


if __name__ == "__main__":
    pats, inc = datos()
    open(sys.argv[1], "w", encoding="utf-8").write("; Generado por tools/muerte_jefe3.py: no editar a mano.\n"
                                                   + "\n".join(inc) + "\n")
    print("genfin.inc: %d patrones" % len(pats))
