"""Direcciones de la RAM del juego, leídas de src/hardware.s (una sola
fuente: si cambia el mapa de memoria, las herramientas y las pruebas lo
siguen solas)."""
import os
import re

_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "hardware.s")
_D = {}
for _l in open(_RUTA, encoding="utf-8"):
    _m = re.match(r"(\w+)\s*=\s*\$([0-9A-Fa-f]+)", _l)
    if _m:
        _D[_m[1]] = int(_m[2], 16)

CARGA = _D["CARGA"]
NIVEL = _D["NIVEL"]
YANI = _D["YANI"]
YANI_MAX = _D["YANI_MAX"]
MANI = _D["MANI"]
MANI_MAX = _D["MANI_MAX"]
MUS = _D["MUS"]
ACT_LISTA = _D["ACT_LISTA"]
