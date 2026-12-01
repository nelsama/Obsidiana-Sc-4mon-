"""Genera piernas de caminar y correr con un esqueleto simple y las añade como
partes y animaciones para tools/animar.py.

Uso: python tools/piernas.py salida.txt

Cada pierna: cadera -> rodilla (muslo) -> tobillo (espinilla) -> pie.
Los ángulos salen de curvas de un ciclo de marcha (la otra pierna va media
vuelta detrás). El pie más bajo toca siempre el suelo: el balanceo del cuerpo
sale solo. La pierna cercana va en luz (3) con sombra detrás (2); la lejana,
en sombra (2). Botas (1) en la parte baja de la espinilla y el pie.
"""
import math
import sys

MUSLO, ESPINILLA, PIE = 7.0, 6.6, 2.6
ANCHO, ALTO = 16, 18
CADERA_X = 9.5                   # en la parte (el cuerpo va en x = 4 del marco)
SUELO = 30                       # fila de los pies en el marco de 32 (yara_ani.py los baja a la 31)


def onda(p, centro, ancho, vieja=False):
    """Campana suave en torno a 'centro' (fase circular 0..1): 1 en el
    centro y 0 a 'ancho' de distancia. 'vieja' es la curva con la que se hizo
    correr (vuelve a 1 en los bordes); se conserva porque ese ciclo gustó."""
    d = abs((p - centro + 0.5) % 1.0 - 0.5)
    if d >= ancho:
        return 0.0
    return math.cos(math.pi * d / (ancho if vieja else 2 * ancho)) ** 2


CICLOS = {
    # muslo: amplitud y desplazamiento (grados, + = adelante);
    # rodilla: flexión en apoyo y extra en el vuelo (pico en 'pico').
    # caminar: el talón apoya en p = 0,25 (muslo adelante, rodilla recta), el
    # pie se desliza atrás hasta p = 0,75 y la rodilla se dobla al máximo al
    # cruzar (p = 0), con la punta hacia arriba para no rozar el otro pie.
    "caminar": dict(amp=20, off=3, rod_apoyo=4, rod_vuelo=62, pico=0.0, ancho=0.25, pie_vuelo=-15),
    "correr": dict(amp=36, off=8, rod_apoyo=14, rod_vuelo=100, pico=0.86, ancho=0.36, pie_vuelo=45,
                   vieja=True),
}


def angulos(ciclo, p):
    c = CICLOS[ciclo]
    muslo = c["off"] + c["amp"] * math.sin(2 * math.pi * p)
    v = c.get("vieja", False)
    rodilla = c["rod_apoyo"] + c["rod_vuelo"] * onda(p, c["pico"], c["ancho"], v)
    # pie: plano en el apoyo; en el vuelo, punta arriba (<0) o abajo (>0)
    pie = c["pie_vuelo"] * onda(p, c["pico"], c["ancho"], v)
    return muslo, rodilla, pie


# Poses fijas para el juego: (muslo, rodilla, pie) de la pierna cercana y de
# la lejana, en grados (muslo + = adelante; rodilla = flexión; pie + = punta
# abajo).
POSES = {
    "SALTO":    ((12, 30, 40), (-18, 40, 45)),      # subiendo, piernas estiradas atrás
    "CAE":      ((28, 55, 15), (-6, 18, 30)),       # cayendo, una rodilla arriba
    "ESTOCADA": ((28, 22, 0), (-26, 6, 10)),        # zancada larga en el suelo
    "TREPA":    ((40, 80, 0), (-4, 12, 25)),        # una rodilla subida
    "HERIDA":   ((-10, 22, 0), (16, 12, 5)),        # tropieza hacia atrás
    "RODILLAS": ((75, 140, 0), (60, 145, 10)),      # cae de rodillas
}


def puntos(ciclo, p, angs=None):
    """Cadera, rodilla, tobillo y punta (y hacia abajo, x hacia delante)."""
    m, r, pi = angs if angs else angulos(ciclo, p)
    a1 = math.radians(m)
    a2 = math.radians(m - r)
    cad = (CADERA_X, 0.0)
    rod = (cad[0] + MUSLO * math.sin(a1), cad[1] + MUSLO * math.cos(a1))
    tob = (rod[0] + ESPINILLA * math.sin(a2), rod[1] + ESPINILLA * math.cos(a2))
    a3 = math.radians(90 - pi)            # pie: horizontal hacia delante
    pun = (tob[0] + PIE * math.sin(a3), tob[1] + PIE * math.cos(a3))
    return cad, rod, tob, pun


def dist_seg(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    qx, qy = ax + t * dx, ay + t * dy
    lado = (px - qx) * dy - (py - qy) * dx     # > 0: lado de atrás (izquierda)
    return math.hypot(px - qx, py - qy), t, lado


def pinta(g, pts, cerca):
    cad, rod, tob, pun = pts
    segs = [  # (a, b, radio en a, radio en b, desde t es bota)
        (cad, rod, 2.1, 1.6, None),
        (rod, tob, 1.6, 1.1, 0.35),
        (tob, pun, 1.0, 0.8, 0.0),
    ]
    for y in range(ALTO):
        for x in range(ANCHO):
            px, py = x + 0.5, y + 0.5
            mejor = None
            for a, b, ra, rb, bota in segs:
                d, t, lado = dist_seg(px, py, a, b)
                r = ra + (rb - ra) * t
                if d <= r:
                    es_bota = bota is not None and t >= bota
                    borde = d > r - 0.9 and lado > 0
                    mejor = (es_bota, borde)
            if mejor is None:
                continue
            es_bota, borde = mejor
            if es_bota:
                c = "1"
            elif cerca:
                c = "2" if borde else "3"
            else:
                c = "2"
            g[y][x] = c


def piernas(ciclo, p, pose=None):
    g = [["."] * ANCHO for _ in range(ALTO)]
    if pose:
        cerca = puntos(None, 0, POSES[pose][0])
        lejos = puntos(None, 0, POSES[pose][1])
    else:
        lejos = puntos(ciclo, (p + 0.5) % 1.0)
        cerca = puntos(ciclo, p)
    pinta(g, lejos, False)
    pinta(g, cerca, True)
    filas = ["".join(f) for f in g]
    baja = max(i for i, f in enumerate(filas) if f.strip("."))
    return filas, baja, (POSES[pose][0][0] if pose else angulos(ciclo, p)[0])


def main(salida, n=8):
    out = ["# Generado por tools/piernas.py: no editar a mano.\n"]
    anims = []
    for ciclo, ms, pelo, pelo_b, sube in (("caminar", 120, "TRENZA", "TRENZA_B", 0),
                                          ("correr", 85, "TRENZA_V", "TRENZA_V", 1)):
        frames, dys = [], []
        for k in range(n):                      # primero, el sube y baja
            filas, baja, _ = piernas(ciclo, k / n)
            d = max(-2, min(1, SUELO - (18 + baja)))
            if ciclo == "correr" and min(abs(k / n), abs(k / n - 0.5)) < 0.13:
                d -= sube
            dys.append(d)
        for k in range(n):
            p = k / n
            filas, baja, muslo = piernas(ciclo, p)
            nombre = "G_%s_%d" % (ciclo.upper(), k)
            out.append("parte %s %dx%d" % (nombre, ANCHO, ALTO))
            out += filas
            out.append("")
            dy = SUELO - (18 + baja)            # el pie más bajo toca el suelo
            dy = max(-2, min(1, dy))            # rebote de 3 px como mucho
            if ciclo == "correr" and min(abs(p - 0.0), abs(p - 0.5)) < 0.13:
                dy -= sube                      # un poco de vuelo
            # brazo cercano opuesto a la pierna cercana
            torso = "TORSO_ATRAS" if muslo > 8 else "TORSO_ADELANTE" if muslo < -8 else "TORSO"
            x = 5 if ciclo == "correr" else 4   # al correr, el cuerpo adelantado
            h = pelo if (k // 2) % 2 == 0 else pelo_b
            # busto: va un frame por detrás del cuerpo (si el cuerpo baja, se
            # queda arriba y al revés), 1 px como mucho
            busto = max(-1, min(1, dys[k - 1] - dy))
            # la cabeza no sube por encima de la fila 0 del sprite (de 32 px):
            # si el cuerpo sube, el cuello se acorta ese instante y el pelo no
            # se corta (antes la coronilla salía plana al caminar y correr)
            yc = max(0, dy)
            frames.append("f %s %d %d, CARA %d %d, %s %d %d b%d, %s 4 %d, LANZA_H %d %d"
                          % (h, x, 1 + yc, x, yc, torso, x, 8 + dy, busto, nombre, 18 + dy, x + 2, 13 + dy))
        anims.append("anim TRENZA_%s %d" % (ciclo.upper(), ms))
        anims += frames
        anims.append("")
    for pose in POSES:                          # poses fijas: G_<POSE>
        filas, _, _ = piernas(None, 0, pose)
        out.append("parte G_%s %dx%d" % (pose, ANCHO, ALTO))
        out += filas
        out.append("")
    with open(salida, "w", encoding="utf-8") as f:
        f.write("\n".join(out + anims) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
