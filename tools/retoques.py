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


def lee_materiales(pref):
    """{nombre: [(x, y, material)]}: las baldosas cuyo material cambió el editor (marcadas con
    «!» al final en la línea `#=` del bloque). Las demás las sigue decidiendo el generador."""
    r = ruta(pref)
    out = {}
    if not os.path.isfile(r):
        return out
    for l in open(r, encoding="utf-8"):
        m = _CAB.match(l.rstrip("\r\n"))
        if not m or not m[4] or "#=" not in m[4]:
            continue
        for t in m[4].split("#=", 1)[1].split():
            if t.endswith("!"):
                x, y, k = t[:-1].split(",")
                out.setdefault(m[1], []).append((int(x), int(y), k))
    return out


def _filas(f):
    """Las filas de píxeles de un cuadro: Cuadro de cadenas, o (g, m) de las bestias."""
    return f[0] if isinstance(f, tuple) else f


def aplica(pref, animaciones):
    """Sustituye en animaciones ({ANIM: [cuadro]}) los cuadros retocados. Devuelve el mismo dict."""
    ret = lee(pref)
    mats = lee_materiales(pref)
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
            # material elegido a mano para una baldosa: todos sus píxeles de color lo toman
            mm = f[1] if isinstance(f, tuple) else getattr(f, "m", None)
            for x0, y0, mat in mats.get("%s_%d" % (anim, k), []):
                for y in range(y0, min(y0 + 8, len(filas))):
                    for x in range(x0, min(x0 + 8, len(filas[y]))):
                        if filas[y][x] in "23":
                            mm[y][x] = mat
    return animaciones
