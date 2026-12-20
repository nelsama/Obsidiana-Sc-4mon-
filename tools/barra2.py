"""Los tiles de la barra de vida del jefe del mundo 2 (2-5): los segmentos
lleno y vacío del HUD (hud.s: T_BARRA 254 y T_BARRA_V 255), iguales a los del
campamento del Cazador, en W2L5.CHR (se cargan encima de los de W2.CHR).

Uso: python tools/barra2.py W2.CHR SALIDA.CHR
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chr_nivel  # noqa: E402
import muerte_jefe2  # noqa: E402

LLENO = ["........", "11111111", "33333331", "22222221",
         "22222221", "22222221", "11111111", "........"]
VACIO = ["........", "11111111", ".......1", ".......1",
         ".......1", ".......1", "11111111", "........"]

if __name__ == "__main__":
    tmp = os.path.join("build", "barra2.json")
    sprites, _, paletas = muerte_jefe2.datos()        # (y el final de la Serpiente)
    json.dump({"tiles": {k: [f.replace(".", "0") for f in v] for k, v in (("254", LLENO), ("255", VACIO))},
               "sprites": sprites, "paletas": paletas}, open(tmp, "w"))
    chr_nivel.main(sys.argv[1], tmp, sys.argv[2])
