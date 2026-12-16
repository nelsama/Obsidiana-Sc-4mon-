"""Propuesta: el mapa del mundo 3, «Volcán» (2026-12-16). No se usa en el build.

Uso: python tools/propuesta_mapa3.py carpeta

Mismo esquema que los mapas de los mundos 1 y 2 (tools/menu.py, propuesta_mapa2.py):
40x30 celdas, título arriba («MUNDO 3» y el nombre), zona de mapa en las filas 3-25,
«FIRE: ENTRAR» abajo, cuatro nodos de 2x2 celdas, un camino entre ellos y el jefe en
un edificio de 3x3 (aquí, la sala de la máscara) arriba a la derecha. El mapa es un
mar de lava: islas de basalto, el volcán humeante al fondo y un camino de bronce.
Estados que se ven: nodo 1 superado (jade), nodo 2 abierto (oro, con Yara), resto
cerrados. Nombres: LA CANTERA, LA FORJA, LAS MURALLAS, LA COLADA, LA SALA DE LA MASCARA.

Escribe mapa_3.png y mapa_3.gif (la lava se desliza, igual que el agua del 2).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_mapa2 as m  # noqa: E402

# Los colores del volcán, en el módulo del mapa 2 (sus funciones los leen de allí)
m.FONDO = 0x100
m.C_AGUA = (0x600, 0xB31, 0xF93)            # lava: oscura, base, cresta
m.C_LOSA = (0x211, 0x434, 0x877)            # basalto
m.C_MUSGO = (0x321, 0x542, 0x965)           # ceniza
m.C_CALZ = (0x530, 0xA73, 0xED8)            # camino de bronce
ORO, JADE = m.ORO, m.JADE
FUEGO = (0xA20, 0xF71, 0xFC4)

W, H = m.W, m.H
NODOS = [(4, 22), (14, 22), (24, 22), (30, 13)]
SANT = (31, 4)
ISLAS = [(5, 23, 6, 4), (15, 23, 6, 4), (25, 23, 6, 4), (30, 14, 6, 4), (32, 5, 7, 4),
         (9, 12, 9, 5), (20, 14, 4, 3), (36, 21, 3, 3), (22, 6, 4, 3), (2, 17, 3, 3)]
CAMINO = [((4, 22), (14, 22)), ((14, 22), (24, 22)), ((24, 22), (24, 18)),
          ((24, 18), (30, 18)), ((30, 18), (30, 13)), ((30, 13), (30, 4)), ((30, 4), (31, 4))]
m.ISLAS, m.CAMINO = ISLAS, CAMINO
VOLCAN = (9, 13)                            # (centro col, base fila) del cono
NOMBRES = ("LA CANTERA", "LA FORJA", "LAS MURALLAS", "LA COLADA")


def llama(img, cx, cy, glifo, ph):
    for dy in range(-5, 5):
        ancho = max(0, int(3.2 - abs(dy + 1) * .6)) if dy > -4 else 0
        if dy == -5:
            ancho = 0
        for dx in range(-ancho, ancho + 1):
            m.pon(img, cx + dx, cy + dy, glifo)
    m.pon(img, cx, cy + 3, 0xFFF)


def nodo(img, col, r, estado, ph=0):
    cx, cy = col * 8 + 8, r * 8 + 8
    anillo = {"cerrado": m.C_LOSA[2], "abierto": ORO, "superado": JADE}[estado]
    glifo = {"cerrado": 0x59B, "abierto": 0xF71, "superado": 0x2A5}[estado]
    for y in range(-8, 8):
        for x in range(-8, 8):
            d = math.hypot(x + .5, y + .5)
            if d <= 7.6:
                m.pon(img, cx + x, cy + y, m.C_LOSA[0] if d < 6.4 else anillo)
    llama(img, cx, cy, glifo, ph)
    if estado == "abierto" and ph % 2:
        for k in range(16):
            m.pon(img, cx - 8 + k, cy - 9, 0xFC4)


def mascara(img):
    """La sala de la máscara: un edificio de basalto con la máscara dorada sobre la puerta."""
    col, r = SANT
    x0, y0 = col * 8, r * 8
    for k, (mm, v) in enumerate(((24, m.C_LOSA[1]), (20, m.C_LOSA[2]), (16, m.C_LOSA[1]), (12, m.C_LOSA[0]))):
        o = (24 - mm) // 2
        for y in range(mm):
            for x in range(mm):
                borde = x == 0 or y == 0 or x == mm - 1 or y == mm - 1
                m.pon(img, x0 + o + x, y0 + o + y, m.C_LOSA[0] if (borde and k) else v)
    for y in range(4, 16):                                   # la máscara: cuernos, cara y colmillos
        for x in range(4, 20):
            dx = x - 12
            cara = abs(dx) <= 6 - max(0, (y - 9)) * .8 and 6 <= y <= 15
            cuerno = (y <= 9 and 4 <= abs(dx) + (9 - y) * .5 <= 6.2 and abs(dx) >= 4) or (y <= 7 and abs(dx) in (6, 7))
            if cara or cuerno:
                m.pon(img, x0 + x, y0 + y, ORO if (x + y) % 5 else 0xFFC)
    for sx in (-3, 3):                                       # los ojos
        m.pon(img, x0 + 12 + sx, y0 + 9, 0xF71)
        m.pon(img, x0 + 12 + sx + 1, y0 + 9, 0xF71)
    for x in range(9, 16):                                   # colmillos
        if x % 2:
            m.pon(img, x0 + x, y0 + 14, 0x211)
    for y in range(19, 24):                                  # la puerta
        for x in range(10, 14):
            m.pon(img, x0 + x, y0 + y, 0x100)
    for k in range(24):
        m.pon(img, x0 + 24, y0 + 2 + k, m.C_LOSA[0])


def volcan(img, ph):
    """El cono del volcán sobre su isla, con la lava en el cráter, las vetas y el humo."""
    cx, base = VOLCAN[0] * 8 + 4, VOLCAN[1] * 8
    alto = 58
    for y in range(base - alto, base):
        t = (y - (base - alto)) / alto
        mitad = 10 + t * 46
        for x in range(int(cx - mitad), int(cx + mitad)):
            v = m.C_LOSA[1] if (x + y) % 11 else m.C_LOSA[0]
            if x < cx - mitad + 3:
                v = m.C_LOSA[2]
            m.pon(img, x, y, v)
    for k in range(5):                                       # vetas de lava por la ladera
        x = cx - 6 + k * 3
        for y in range(base - alto + 6, base - 6):
            xx = x + int((y - base) * (k - 2) * .25) + int(2 * math.sin(y * .3 + k))
            if (y + k * 5 + ph * 2) % 14 < 9:
                m.pon(img, xx, y, FUEGO[1] if (y + ph) % 4 else FUEGO[2])
    for x in range(cx - 11, cx + 12):                        # el cráter
        for y in range(base - alto - 2, base - alto + 4):
            if abs(x - cx) < 10 - (y - (base - alto - 2)) * 1.2:
                m.pon(img, x, y, FUEGO[2] if (x + ph) % 3 == 0 else FUEGO[1])
    for i in range(14):                                      # el humo: sube y se ensancha
        t = (i + ph * .5) / 14
        for dx in (-3, 0, 3):
            for dy in (0, 1):
                col = 0x544 if i % 3 else 0x655
                m.pon(img, int(cx + dx + math.sin(i * .9) * 5 + t * 16), int(base - alto - 4 - t * 20 + dy), col)


def pantalla(ph):
    img = [[m.c(m.FONDO)] * W for _ in range(H)]
    m.agua(img, ph)
    isla = m.es_isla()
    for (col, r) in sorted(isla):
        m.losa(img, col, r, isla)
    m.bordes(img, isla)
    volcan(img, ph)
    for col, r in ((19, 12), (22, 5), (36, 20), (13, 22)):
        if (col, r) in isla:
            m.pilar(img, col, r)
    m.camino(img, isla)
    for k, (col, r) in enumerate(NODOS):
        nodo(img, col, r, ("superado", "abierto", "cerrado", "cerrado")[k], ph)
    mascara(img)
    n2 = NODOS[1]
    m.yara(img, n2[0] * 8, n2[1] * 8 - 16)
    rect = lambda x0, y0, x1, y1: [m.pon_libre(img, x, y, 0x000) for y in range(y0, y1) for x in range(x0, x1)]
    rect(0, 0, W, 24)
    rect(0, 208, W, H)
    m.texto(img, 2, 1, "MUNDO 3")
    m.texto(img, 24, 1, "VOLCAN")
    m.texto(img, 2, 28, "FIRE: ENTRAR")
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "mapa_3.png"), pantalla(0), 2)
    animar.gif(os.path.join(carpeta, "mapa_3.gif"),
               [animar.escala(pantalla(k), 2) for k in range(8)], 140)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo3")
