"""Tiles propios de un nivel, que se cargan DESPUÉS de los del mundo y pisan
sus huecos (carga.s, carga_juego).

Uso: python tools/chr_nivel.py W1.CHR nivel.json SALIDA.CHR

nivel.json: build/aldea.json (1-1), build/rio.json (1-4) o
build/campamento.json (1-5, el jefe: trae además patrones de sprite, que van
encima de los del soldado y el arquero). Para el 1-1: los tiles de la aldea (tools/aldea.py) en los huecos que eligió:
1-31, los libres de la selva, los de los sellos y las puertas (234-249: el
1-1 no los usa) y las letras de la fuente que el nivel no necesita. Formato
de W1.CHR: entradas tipo, índice, 16 bytes hasta $FF; sin paletas (sólo el
$FF final): las del mundo se quedan, salvo las que traiga el json
("paletas": entrada -> RGB444; el 1-4 cambia la f3 a azul).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402


def main(chr_mundo, ruta_json, salida):
    d = open(chr_mundo, "rb").read()
    i, del_mundo = 0, set()
    while d[i] != 0xFF:
        if d[i] == 0:
            del_mundo.add(d[i + 1])
        i += 18
    aldea = json.load(open(ruta_json))
    out = b""
    for k, filas in aldea["tiles"].items():
        k = int(k)
        assert k not in del_mundo or 234 <= k <= 249 or k in aldea.get("pisa", []),             ("pisaría un tile del 1-1", k)
        out += bytes([0, k] + gfx.planos(filas))
    for k, filas in aldea.get("sprites", {}).items():   # patrones de sprite (el jefe)
        out += bytes([1, int(k)] + gfx.planos(filas))
    out += bytes([255])
    for e, c in sorted(aldea.get("paletas", {}).items(), key=lambda kv: int(kv[0])):
        out += bytes([int(e), c & 255, c >> 8])
    out += bytes([255])
    assert len(out) <= 4096
    open(salida, "wb").write(out)
    print("%s: %d tiles, %d bytes" % (salida, len(aldea["tiles"]), len(out)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
