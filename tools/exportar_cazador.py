"""Exporta los cuadros del Cazador (jefe del mundo 1) a gfx/jefe/cazador.txt para
retocarlos a mano con el editor (tools/editor_sprites.py).

Uso: python tools/exportar_cazador.py [--forzar]

Un bloque por pose (QUIETO, CAMINA, APUNTA, DISPARA, EMBISTE, MAREADO, SILBA). Si el
archivo ya existe no lo toca salvo con --forzar. tools/cazador.py lo lee al compilar.
La paleta va por franjas de 8 filas: cabeza s1, cara s0, torso s2, piernas s1.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cazador  # noqa: E402

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "jefe", "cazador.txt")


def main(args):
    if os.path.exists(RUTA) and "--forzar" not in args:
        print(RUTA, "ya existe: no se toca (--forzar para volver a crearlo)")
        return
    os.makedirs(os.path.dirname(RUTA), exist_ok=True)
    pal = cazador.PAL
    def tres(n):
        return " ".join("%03X" % pal[16 + n * 4 + k] for k in (1, 2, 3))
    with open(RUTA, "w", encoding="utf-8", newline="\r\n") as o:
        o.write("# El Cazador, jefe del mundo 1. Antes lo dibujaba tools/cazador.py; ahora esto es la fuente.\n")
        o.write("# 1-3 = tintas de la franja (cabeza s1, cara s0, torso s2, piernas s1). Fondo claro sólo para revisar.\n")
        o.write("# La ballesta (APUNTA, DISPARA) mide 32 de ancho: la 4.ª columna es la del arco.\n\n")
        o.write("paleta fondo=999  %s | %s | %s | %s\n" % (tres(1), tres(0), tres(2), tres(1)))
        o.write("bandas 0120\n")
        o.write("marco 24x32\n")
        for n, f in cazador.POSES:
            o.write("\nparte %s %dx%d\n" % (n, len(f[0]), len(f)))
            for fila in f:
                o.write(fila + "\n")
    print(len(cazador.POSES), "poses ->", RUTA)


if __name__ == "__main__":
    main(sys.argv[1:])
