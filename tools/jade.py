"""El jade flota: las fases de la piedra que sube y baja 2 px (video.s las copia
en el VBLANK, hueco 3). Lee el bloque T_JADE_G (16x16) de gfx/fondo/tiles.txt,
que deja 2 filas libres arriba y abajo; el archivo, en el formato de
tools/tiles_anim.py.

Uso: python tools/jade.py gfx/fondo/tiles.txt output/sd/JADE.ANM
"""
import math
import os
import sys

N_FASES = 8
FRAMES = 8                  # por fase: un vaivén de ~1 s
ALTO = 2                    # px arriba y abajo


def main(entrada, salida):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tiles_anim
    lineas = open(entrada, encoding="utf-8").read().splitlines()
    i = next(k for k, l in enumerate(lineas) if l.startswith("b T_JADE_G "))
    tile = int(lineas[i].split()[2])
    g = [f.split("#")[0].strip() for f in lineas[i + 1:i + 17]]
    vacia = "." * 16
    assert all(f == vacia for f in g[:ALTO] + g[-ALTO:]), "el jade se recortaría"
    fases = []
    for fase in range(N_FASES):
        d = round(ALTO * math.sin(2 * math.pi * fase / N_FASES))    # + = sube
        m = g[d:] + [vacia] * d if d >= 0 else [vacia] * -d + g[:d]
        # los 4 tiles: arriba izquierda, arriba derecha, abajo izquierda y derecha
        fases.append([m[y][x:x + 8].replace(".", "0")
                      for y0 in (0, 8) for x in (0, 8) for y in range(y0, y0 + 8)])
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    open(salida, "wb").write(tiles_anim.binario(tile, fases, FRAMES))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
