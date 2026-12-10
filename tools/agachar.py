"""Yara agachada y su estocada baja, para alcanzar a los perros (propuesta del
2026-11-30).

Uso: python tools/agachar.py salida.txt

El cuerpo de pie (cabeza, trenza, torso de gfx/yara/animaciones.txt) baja 5 px y
las piernas, con el esqueleto de tools/piernas.py, se doblan en cuclillas con
los pies en el suelo. La estocada: recoge el brazo (TORSO_ATRAS) y lo lanza
adelante (TORSO_ADELANTE) con la lanza a la altura del lomo de un perro;
en la estocada la pierna de delante avanza.

Escribe las partes A_PIERNAS_* y las animaciones AGACHARSE (de pie ->
agachada), AGACHADA y GOLPE_BAJO para tools/animar.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piernas as P  # noqa: E402

BAJA = 8                        # lo que baja el cuerpo agachada (8: los
                                # patrones de arriba son los de estar de pie)
HONDA = 0                       # y lo que baja de más en la estocada
# (muslo, rodilla, pie) de la pierna cercana y la lejana
POSES = {
    "MEDIA": ((25, 50, 0), (18, 45, 5)),          # bajando: el torso de pie, las rodillas dobladas
    "CUCLILLAS": ((75, 142, -5), (60, 138, 0)),  # agachada
    "ESTOCADA": ((85, 150, 0), (50, 150, 10)),    # más baja aún, la de atrás casi de rodilla
}


def piernas(pose):
    g = [["."] * P.ANCHO for _ in range(P.ALTO)]
    P.pinta(g, P.puntos(None, 0, POSES[pose][1]), False)
    P.pinta(g, P.puntos(None, 0, POSES[pose][0]), True)
    filas = ["".join(f) for f in g]
    baja = max(i for i, f in enumerate(filas) if f.strip("."))
    return filas, baja


def main(salida):
    out = ["# Generado por tools/agachar.py: no editar a mano.", ""]
    y_pies = {}
    for pose in POSES:
        filas, baja = piernas(pose)
        out.append("parte A_PIERNAS_%s %dx%d" % (pose, P.ANCHO, P.ALTO))
        out += filas
        out.append("")
        y_pies[pose] = baja
    # cada pose, con el pie más bajo en la fila 31 del marco
    def y_de(pose):
        return 31 - y_pies[pose]

    def cuerpo(dy, torso, extra=""):
        return "TRENZA 4 %d, CARA 4 %d, %s 4 %d%s" % (1 + dy, dy, torso, 8 + dy, extra)
    out.append("anim AGACHARSE 90")
    out.append("f %s, PIERNAS 4 18" % cuerpo(0, "TORSO"))
    out.append("f %s, A_PIERNAS_MEDIA 4 %d" % (cuerpo(0, "TORSO_LANZA"), y_de("MEDIA")))
    out.append("f %s, A_PIERNAS_CUCLILLAS 4 %d" % (cuerpo(BAJA, "TORSO_LANZA"), y_de("CUCLILLAS")))
    out.append("")
    out.append("anim AGACHADA 300")
    out.append("f %s, A_PIERNAS_CUCLILLAS 4 %d" % (cuerpo(BAJA, "TORSO_LANZA"), y_de("CUCLILLAS")))
    out.append("")
    out.append("anim GOLPE_BAJO 120")
    out.append("f %s, A_PIERNAS_CUCLILLAS 4 %d" % (cuerpo(BAJA, "TORSO_ATRAS"), y_de("CUCLILLAS")))
    out.append("f TRENZA_RB 5 %d, CARA 5 %d, TORSO_ADELANTE 5 %d b1, A_PIERNAS_ESTOCADA 4 %d"
               % (2 + BAJA + HONDA, 1 + BAJA + HONDA, 9 + BAJA + HONDA, y_de("ESTOCADA")))
    open(salida, "w", encoding="utf-8").write("\n".join(out) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
