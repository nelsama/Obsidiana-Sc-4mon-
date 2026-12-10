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
import retoques  # noqa: E402

OBJETOS = {
    "ARQ": ("Arquero de las cornisas (de rodillas)", arquero2.animaciones),
    "POR": ("Portador de antorcha", antorchero.animaciones),
    "CAR": ("Carcelero", carcelero.animaciones),
    "MUR": ("Murciélago", bestias2.anim_murcielago),
    "PIR": ("Piraña", bestias2.anim_pirana),
    "CUL": ("Culebra", bestias2.anim_culebra),
}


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
                cuadros.append(("%s_%d" % (nombre, k), [list(x) for x in retoques._filas(f)]))
        ancho = max(x + 1 for _, g in cuadros for fila in g for x, c in enumerate(fila) if c != ".")
        with open(r, "w", encoding="utf-8", newline="\r\n") as o:
            o.write("# %s. Cuadros retocables (ver tools/retoques.py). 0/. = transparente, 1-3 = tintas.\n" % titulo)
            o.write("# La paleta de cada baldosa de 8x8 la sigue decidiendo el generador.\n")
            for nombre, g in cuadros:
                o.write("\nparte %s %dx%d\n" % (nombre, ancho, len(g)))
                for fila in g:
                    o.write("".join(fila[:ancho]) + "\n")
        print(pref, ":", len(cuadros), "cuadros de", ancho, "x", len(cuadros[0][1]), "->", r)


if __name__ == "__main__":
    main(sys.argv[1:])
