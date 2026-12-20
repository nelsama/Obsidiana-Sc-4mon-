"""El final de la Serpiente (aprobado el 2026-12-19): el arte del tesoro, los
cascotes y el agua.

Uso: python tools/muerte_jefe2.py build/serpfin.inc

Escribe las listas de sprites que usa src/serpfin.s. barra2.py llama a
datos() para meter los patrones (desde el 126: los de la escolta, que en el
2-5 no hay) y las paletas s6 (oro) y s7 (agua) en W2L5.CHR.
"""
import sys

PRIMER = 126
ORO = (0x420, 0xC81, 0xFD3)             # s6
AGUA = (0x267, 0x6CC, 0xEFF)            # s7
F_ORO, F_AGUA, F_JADE, F_PIEDRA = 0x0A, 0x0B, 0x02, 0x02    # (la s2: cuero; luego jade)
X2 = 0x10                               # el sprite al doble (16x16)

COPA = ("1111111111111111", "1333333333333221", "1333333333333221", ".13333223333221.", ".13332112333221.",
        "..133322333221..", "...1333333221...", ".....132221.....", "......1321......", "......1321......",
        ".....133221.....", "......1321......", "....11333211....", "..113333332211..", ".13333333332221.",
        ".11111111111111.")
CORONA = ("................", "................", "......11......11", ".11..1331..11...", "1331.1221.1331..",
          "1221..11..1221..", ".12211221122....", ".122122122122...", ".133333333221...", ".133333333221...",
          ".131331133121...", ".133333333221...", ".122222222221...", ".111111111111...", "................",
          "................")
COLLAR = ("1..........1....", "31........13....", "131......131....", ".31......13.....", ".13......31.....",
          "..131..131......", "...131131.......", "....1331........", "...132231.......", "...122221.......",
          "....1221........", ".....11.........", "................", "................", "................",
          "................")
GEMA = ("..1111..", ".133221.", "13322221", "12222221", "12222211", "12221111", ".122111.", ".121111.",
        "..1111..", "..1111..", "...11...", "........", "........", "........", "........", "........")
CASCOTE = ("........", "..1111..", ".133221.", "13322221", "13222211", ".1222111", "..11111.", "........")
CASCOTE2 = ("........", "........", "...11...", "..1321..", "..12221.", "...111..", "........", "........")
CHORRO = (".233332.", ".233321.", "1233321.", ".233332.", ".123332.", ".233321.", "1233321.", ".233332.")
ESPUMA = ("...3....", ".3....3.", "...33...", "3.3333.3", ".333333.", "33322333", "23322332", ".233332.")


def datos():
    """(patrones {n: filas}, líneas del .inc, paletas {entrada: color})."""
    pats, listas, n = {}, [], PRIMER

    def pon(nombre, arte, fl):
        nonlocal n
        lista = []
        for y in range(0, len(arte), 8):
            for x in range(0, len(arte[0]), 8):
                t = [r[x:x + 8].replace(".", "0") for r in arte[y:y + 8]]
                if any(c != "0" for r in t for c in r):
                    pats[n] = t
                    lista.append((x, y, fl, n))
                    n += 1
        listas.append((nombre, lista))

    pon("copa", COPA, F_ORO)
    pon("corona", CORONA, F_ORO)
    pon("collar", COLLAR, F_ORO)
    pon("gema", GEMA, F_JADE)
    pon("cascote", CASCOTE, F_PIEDRA)
    pon("cascote2", CASCOTE2, F_PIEDRA)
    pon("chorro", CHORRO, F_AGUA | X2)
    pon("espuma", ESPUMA, F_AGUA | X2)
    inc = [".macro SERPFIN_LISTAS"]
    for nom, l in listas:
        inc.append("sf_%s:" % nom)
        inc += ["  .byte %d,%d,%d,%d" % s for s in l]
        inc.append("  .byte $80")
    inc.append(".endmacro")
    paletas = {base + k: v for base, cols in ((57, ORO), (61, AGUA)) for k, v in enumerate(cols)}
    assert n <= 155
    return pats, inc, paletas


if __name__ == "__main__":
    pats, inc, _ = datos()
    open(sys.argv[1], "w", encoding="utf-8").write("; Generado por tools/muerte_jefe2.py: no editar a mano.\n"
                                                   + "\n".join(inc) + "\n")
    print("serpfin.inc: %d patrones" % len(pats))
