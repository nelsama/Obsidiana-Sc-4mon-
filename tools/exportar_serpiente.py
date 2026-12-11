"""Exporta los 9 cuadros de la cabeza de la Serpiente de piedra a gfx/objetos/SERP.txt para
retocarlos a mano con el editor (tools/editor_sprites.py). tools/serpiente2.py los lee al compilar.

Uso: python tools/exportar_serpiente.py [--forzar]

Cuadro SERP_k (k = pose * 3 + fase; poses: reposo, ataque, aturdida), 32x24. 0/. transparente,
1-3 tintas. El material de cada baldosa de 8x8 (b bronce, l cuero, r carmesí) va en la línea `#=`.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serpiente2 as S  # noqa: E402

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "objetos", "SERP.txt")


def main(args):
    if os.path.exists(RUTA) and "--forzar" not in args:
        print(RUTA, "ya existe: no se toca (--forzar para volver a crearlo)")
        return
    cuadros = S.cuadros_script()
    with open(RUTA, "w", encoding="utf-8", newline="\r\n") as o:
        o.write("# Cabeza de la Serpiente de piedra. Cuadros retocables (ver tools/serpiente2.py). 0/. = transparente, 1-3 = tintas.\n")
        o.write("# Las líneas '#=' las usa el editor para pintar con los colores del juego: no tocarlas.\n")
        for k, c in S.PALS.items():
            o.write("#= mat %s %s\n" % (S.INV_MAT[k], " ".join("%03X" % v for v in c)))
        for n, spr in enumerate(cuadros):
            g = [["."] * 32 for _ in range(24)]
            tl = []
            for dx, dy, fl, filas in spr:
                dy -= S.HUD
                tl.append("%d,%d,%s" % (dx, dy, S.INV_MAT[fl]))
                for y, f in enumerate(filas):
                    for x, ch in enumerate(f):
                        g[dy + y][dx + x] = "." if ch == "0" else ch
            o.write("\nparte SERP_%d 32x24  #= %s\n" % (n, " ".join(tl)))
            for f in g:
                o.write("".join(f) + "\n")
    print(len(cuadros), "cuadros ->", RUTA)


if __name__ == "__main__":
    main(sys.argv[1:])
