"""Propuesta aprobada: la música del mundo 3, «Volcán» (2026-12-16). Ya está en tools/musica.py.

Uso: python tools/propuesta_musica3.py carpeta
Escribe volcan_a.wav, volcan_b.wav y volcan_jefe.wav tal como los toca el modelo del motor.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import musica as M  # noqa: E402


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    random.seed(7)
    for k, c in enumerate(M.canciones(True)):
        m, fx = M.motor(True)
        m.pon_pista(k)
        frames = len(c.voces[0][1]) * c.fp * 2 + 60
        M.guarda(os.path.join(carpeta, c.nombre + ".wav"), M.S.toca(m, frames))
        print("%-12s %2d frames/paso %5.1f s" % (c.nombre, c.fp, frames / 60))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/musica3")
