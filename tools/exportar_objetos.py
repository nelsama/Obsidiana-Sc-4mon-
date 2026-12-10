"""Exporta los cuadros de los sprites que dibujan los generadores a gfx/objetos/ para
retocarlos a mano con el editor (tools/editor_sprites.py). Ver tools/retoques.py.

Uso: python tools/exportar_objetos.py [--forzar] [PREFIJO...]

Un archivo por objeto (ARQ arquero, POR portador de antorcha, CAR carcelero, MUR
murciélago, PIR piraña, CUL culebra), un bloque por cuadro: ANIMACIÓN_k. Si el archivo ya
existe no lo toca (para no perder retoques) salvo con --forzar.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import antorchero  # noqa: E402
import arquero2  # noqa: E402
import bestias2  # noqa: E402
import carcelero  # noqa: E402
import muerte  # noqa: E402
import retoques  # noqa: E402
import w2ene  # noqa: E402

OBJETOS = {
    "ARQ": ("Arquero de las cornisas (de rodillas)", arquero2.animaciones),
    "POR": ("Portador de antorcha", antorchero.animaciones),
    "CAR": ("Carcelero", carcelero.animaciones),
    "MUR": ("Murciélago", bestias2.anim_murcielago),
    "PIR": ("Piraña", bestias2.anim_pirana),
    "CUL": ("Culebra", bestias2.anim_culebra),
}


INV_FLAGS = {v: k for k, v in w2ene.FLAGS.items() if k != "f"}   # FLAGS -> material de la escolta


def materiales_baldosas(pref, f):
    """[(x, y, material)] de las baldosas de 8x8 del cuadro f tal como las corta el juego
    (muerte.tiles) y la paleta que le toca a cada una (b, l, i o r: las de la escolta)."""
    pals = next((b[3] for b in w2ene.BESTIAS if b[0] == pref), None)
    if pals is None:                                  # escolta: f es un Cuadro con .m
        g, m = f, f.m
        return [(x, y, w2ene.material(g, m, x, y)) for x, y, _ in muerte.tiles([list(r) for r in g], False)]
    pesos = next(b[4] for b in w2ene.BESTIAS if b[0] == pref)
    g, m = f
    out = []
    for x, y, _ in muerte.tiles([list(r) for r in g], False):
        n = {}
        for yy in range(y, y + 8):
            for xx in range(x, x + 8):
                if 0 <= yy < len(g) and 0 <= xx < len(g[0]) and g[yy][xx] in "23":
                    n[m[yy][xx]] = n.get(m[yy][xx], 0) + pesos.get(m[yy][xx], 1)
        k = max(n, key=n.get) if n else next(iter(pals))
        out.append((x, y, INV_FLAGS[pals[k]]))
    return out


def main(args):
    forzar = "--forzar" in args
    prefs = [a for a in args if not a.startswith("--")] or list(OBJETOS)
    os.makedirs(retoques.DIR, exist_ok=True)
    for pref in prefs:
        titulo, anim = OBJETOS[pref]
        r = retoques.ruta(pref)
        if os.path.exists(r) and not forzar:
            print(pref, "ya existe: no se toca (--forzar para volver a crearlo)")
            continue
        an = anim()
        cuadros = []
        for nombre, frames in an.items():
            for k, f in enumerate(frames):
                cuadros.append(("%s_%d" % (nombre, k), [list(x) for x in retoques._filas(f)],
                                materiales_baldosas(pref, f)))
        ancho = max(x + 1 for _, g, _t in cuadros for fila in g for x, c in enumerate(fila) if c != ".")
        with open(r, "w", encoding="utf-8", newline="\r\n") as o:
            o.write("# %s. Cuadros retocables (ver tools/retoques.py). 0/. = transparente, 1-3 = tintas.\n" % titulo)
            o.write("# La paleta de cada baldosa de 8x8 la sigue decidiendo el generador.\n")
            o.write("# Las líneas '#=' las usa el editor para pintar con los colores del juego: no tocarlas.\n")
            for k in "bliR".lower():
                o.write("#= mat %s %s\n" % (k, " ".join("%03X" % c for c in carcelero.PALS[k])))
            for nombre, g, tl in cuadros:
                o.write("\nparte %s %dx%d  #= %s\n" % (nombre, ancho, len(g), " ".join("%d,%d,%s" % t for t in tl)))
                for fila in g:
                    o.write("".join(fila[:ancho]) + "\n")
        print(pref, ":", len(cuadros), "cuadros de", ancho, "x", len(cuadros[0][1]), "->", r)


if __name__ == "__main__":
    main(sys.argv[1:])
