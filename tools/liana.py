"""Fases de la liana mecida por el viento (video.s las copia en el VBLANK).

Lee los bloques T_LIANA (cuerpo) y T_LIANA_FIN (punta) de gfx/fondo/tiles.txt y
los balancea de lado a lado: en cada fase el cuerpo entero se corre
round(sen) px (-1..1) y la punta, más suelta, hasta 2 px en su última fila.
(Una onda que bajara por la liana se veía girar: el usuario quería un
vaivén suave, como con un poco de viento.) Cada fase son las 16 filas (cuerpo
y punta); el archivo, en el formato de tools/tiles_anim.py.

Uso: python tools/liana.py gfx/fondo/tiles.txt output/sd/LIANA.ANM
"""
import math
import sys

N_FASES = 8
FRAMES = 12                 # por fase: un vaivén cada 1,6 s


def bloque(lineas, nombre):
    for i, l in enumerate(lineas):
        if l.startswith("b %s " % nombre):
            return [f.split("#")[0].strip() for f in lineas[i + 1:i + 9]]
    raise SystemExit("falta " + nombre)


def mueve(f, k):
    return ("." * k + f)[:8] if k >= 0 else (f + "." * -k)[-k:]


def main(entrada, salida):
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tiles_anim
    lineas = open(entrada, encoding="utf-8").read().splitlines()
    filas = bloque(lineas, "T_LIANA") + bloque(lineas, "T_LIANA_FIN")
    t = [l for l in lineas if l.startswith("b T_LIANA ")][0].split()[2]
    fases = []
    for fase in range(N_FASES):
        s = math.sin(2 * math.pi * fase / N_FASES)
        fases.append([mueve(f, round(s * (1 if y < 8 else 1 + (y - 8) / 4))).replace(".", "0")
                      for y, f in enumerate(filas)])
    os.makedirs(os.path.dirname(salida) or ".", exist_ok=True)
    open(salida, "wb").write(tiles_anim.binario(int(t), fases, FRAMES))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
