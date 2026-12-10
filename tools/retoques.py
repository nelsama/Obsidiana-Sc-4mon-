"""Retoques a mano de los sprites que dibujan los generadores (tools/arquero2.py...).

Cada objeto con generador (ARQ, POR, CAR, MUR, PIR, CUL) puede tener un archivo
gfx/objetos/PREFIJO.txt con un bloque `parte ANIM_k WxH` por cuadro (ver
tools/exportar_objetos.py, que los crea). Al compilar, w2ene.py llama a aplica(): los
cuadros que están en el archivo sustituyen los píxeles que dibujó el generador; lo
demás (el material de cada píxel, que decide la paleta de su baldosa, y los cuadros
que no aparecen) sigue saliendo del generador. Sin archivo no cambia nada.

Se editan con tools/editor_sprites.py (carpeta gfx/objetos).
"""
import os
import re

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "objetos")
_CAB = re.compile(r"^parte\s+(\w+)\s+(\d+)x(\d+)\s*(#.*)?$")


def ruta(pref):
    return os.path.join(DIR, pref + ".txt")


def lee(pref):
    """{nombre: [filas]} del archivo de retoques de pref ({} si no existe)."""
    r = ruta(pref)
    if not os.path.isfile(r):
        return {}
    lineas = [l.rstrip("\r\n") for l in open(r, encoding="utf-8")]
    out, i = {}, 0
    while i < len(lineas):
        m = _CAB.match(lineas[i])
        if m:
            w, h = int(m[2]), int(m[3])
            filas = [l.replace("0", ".") for l in lineas[i + 1:i + 1 + h]]
            assert len(filas) == h and all(len(f) == w and set(f) <= set(".123") for f in filas), \
                "%s: bloque %s mal formado" % (r, m[1])
            out[m[1]] = filas
            i += 1 + h
        else:
            i += 1
    return out


def _filas(f):
    """Las filas de píxeles de un cuadro: Cuadro de cadenas, o (g, m) de las bestias."""
    return f[0] if isinstance(f, tuple) else f


def aplica(pref, animaciones):
    """Sustituye en animaciones ({ANIM: [cuadro]}) los cuadros retocados. Devuelve el mismo dict."""
    ret = lee(pref)
    if not ret:
        return animaciones
    for anim, frames in animaciones.items():
        for k, f in enumerate(frames):
            nuevo = ret.get("%s_%d" % (anim, k))
            if nuevo is None:
                continue
            filas = _filas(f)
            assert len(nuevo) == len(filas), "%s %s_%d: alto %d, no %d" % (pref, anim, k, len(nuevo), len(filas))
            for y, fila in enumerate(nuevo):
                ancho = len(filas[y])
                assert len(fila) <= ancho, "%s %s_%d: más ancho que el lienzo (%d)" % (pref, anim, k, ancho)
                filas[y] = fila + "." * (ancho - len(fila))
    return animaciones
