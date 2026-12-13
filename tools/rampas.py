"""Rampas 1:2: sus 4 metatiles (sube A y B, baja A y B) y, para el nivel de
prueba, unos tiles provisionales con los colores del suelo de la selva. El arte
del 3-1 traerá los suyos.

Uso: python tools/rampas.py output/sd/W1.CHR output/sd/RAMPAS.CHR

El motor reconoce una rampa por su índice (MT_RAMPA..MT_RAMPA+3, player.s) y
calcula la altura: en la columna de píxeles x (0..15), con h = x // 2, la
superficie está a 16-h, 8-h, h y 8+h px bajo el borde de arriba del metatile.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

MT_RAMPA = 252
TILE = 234                  # 8 tiles (los de los sellos: el nivel de prueba no los tiene)


def altura(k, x):
    h = x // 2
    return (16 - h, 8 - h, h, 8 + h)[k]


def metatiles(sim):
    """(nombre, [AI, AD, BI, BD], paletas, propiedades): sin propiedades."""
    r = sim["T_TIERRA"]
    t = [[0, 0, TILE, TILE + 1], [TILE + 2, TILE + 3, r, r + 1],
         [TILE + 4, TILE + 5, r, r + 1], [0, 0, TILE + 6, TILE + 7]]
    return [("RAMPA%d" % k, t[k], 0, 0) for k in range(4)]


def tiles():
    out = {}
    for k in range(4):
        fila0 = 8 if k in (0, 3) else 0         # las filas donde va la superficie
        for h in range(2):
            filas = []
            for y in range(fila0, fila0 + 8):
                f = ""
                for x in range(h * 8, h * 8 + 8):
                    d = y - altura(k, x)
                    f += "0" if d < 0 else "3" if d == 0 else "2" if d < 3 else "1" if (x + 2 * y) % 7 else "2"
                filas.append(f)
            out[TILE + 2 * k + h] = filas
    return out


if __name__ == "__main__":
    import chr_nivel
    ruta = "build/rampas.json"
    os.makedirs("build", exist_ok=True)
    with open(ruta, "w") as f:
        json.dump({"tiles": {str(k): v for k, v in tiles().items()}}, f)
    chr_nivel.main(sys.argv[1], ruta, sys.argv[2])
