"""Mide la animación final (tools/propuesta_fin.py) para pasarla al juego.

Uso: python tools/medir_fin.py

Recorre los N cuadros de la propuesta y cuenta, por cuadro y en total, los
sprites de 8x8 y sus patrones distintos (iguales o espejo uno del otro: el
vídeo voltea sprites), para ver si caben en los 48 sprites de la placa y cuántos
patrones de sprite hacen falta, además de los de fondo. No escribe archivos.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import propuesta_fin as pf  # noqa: E402
import propuesta_w3 as w3  # noqa: E402

PATRONES_VRAM = 512            # patrones de 8x8 que admite el vídeo (índice de 9 bits)
FONDO_BASE = 385               # cielo 111 + selva 104 + aldea 170 (propuesta_fin.py)
FONDO_ANIM = 106               # y sus fases/estados (54 + 13 + 39)


def bloques(g, x0, y0, ancho, alto):
    """Los trozos de 8x8 con algo, de la rejilla g (None = transparente)."""
    out = []
    for by in range(y0, y0 + alto, 8):
        for bx in range(x0, x0 + ancho, 8):
            b = tuple(tuple(g[j][i] if 0 <= j < len(g) and 0 <= i < len(g[0]) else None
                            for i in range(bx, bx + 8)) for j in range(by, by + 8))
            if any(v is not None for f in b for v in f):
                out.append(b)
    return out


def canon(b):
    """El patrón o su espejo (el que sea menor): son el mismo sprite volteado."""
    e = tuple(f[::-1] for f in b)
    return min(b, e, key=repr)


class Registro:
    def __init__(self):
        self.cuadro = []

    def figura(self, img, g, x, pie, espejo=False):
        xs = [i for f in g for i, v in enumerate(f) if v is not None]
        ys = [j for j, f in enumerate(g) if any(v is not None for v in f)]
        if not xs:
            return 0
        bl = bloques(g, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
        self.cuadro += bl
        return len(bl)

    def suelto(self, f, *a, **k):
        """Lo que se dibuja con punto(): se pinta en un lienzo vacío y se trocea."""
        lienzo = [[None] * w3.W for _ in range(w3.H)]
        original = w3.gfx.rgb
        w3.gfx.rgb = lambda v: v
        try:
            f(lienzo, *a, **k)
        finally:
            w3.gfx.rgb = original
        xs = [i for fila in lienzo for i, v in enumerate(fila) if v is not None]
        ys = [j for j, fila in enumerate(lienzo) if any(v is not None for v in fila)]
        if xs:
            self.cuadro += bloques(lienzo, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


class CapaVacia:
    h = 0
    w = 1
    g = []


def main():
    r = Registro()
    pf.figura = r.figura
    lanza, chispas, guac = pf.jefe.lanza, pf.jefe.chispas, pf.guacamayo
    pf.jefe.lanza = lambda img, *a, **k: r.suelto(lanza, *a, **k)
    pf.jefe.chispas = lambda img, *a, **k: r.suelto(chispas, *a, **k)
    pf.guacamayo = lambda img, *a, **k: r.suelto(guac, *a, **k)
    vacio = collections.defaultdict(CapaVacia)
    capas = (vacio, vacio, vacio)
    todos, por_cuadro = set(), []
    for t in range(pf.N):
        r.cuadro = []
        pf.escena(capas, t)
        # (los sprites que ya no cambian entre cuadros no se vuelven a subir)
        pats = {canon(b) for b in r.cuadro}
        por_cuadro.append((len(r.cuadro), len(pats), pats))
        todos |= pats
    print("cuadros: %d" % pf.N)
    print("sprites en pantalla: máximo %d (cuadro %d) de 48" %
          max((n, t) for t, (n, _, _) in enumerate(por_cuadro)))
    print("patrones de sprite: %d distintos en total, hasta %d en un cuadro" %
          (len(todos), max(p for _, p, _ in por_cuadro)))
    nuevos = [len(por_cuadro[t][2] - por_cuadro[t - 1][2]) if t else len(por_cuadro[0][2])
              for t in range(pf.N)]
    print("patrones que hay que subir de un cuadro al siguiente: hasta %d (media %.1f)" %
          (max(nuevos[1:]), sum(nuevos[1:]) / (pf.N - 1)))
    print("fondo: %d patrones base + %d de animación = %d; con los de sprite: %d de %d" %
          (FONDO_BASE, FONDO_ANIM, FONDO_BASE + FONDO_ANIM,
           FONDO_BASE + FONDO_ANIM + len(todos), PATRONES_VRAM))
    for a, b in ((0, 72), (72, 88), (88, pf.N)):
        s = set().union(*(por_cuadro[t][2] for t in range(a, b)))
        print("cuadros %3d-%3d: %3d patrones de sprite distintos" % (a, b - 1, len(s)))


if __name__ == "__main__":
    main()
