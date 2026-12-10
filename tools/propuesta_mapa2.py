"""Propuesta: el mapa del mundo 2, «Templo hundido» (2026-12-06). No se usa en el build.

Uso: python tools/propuesta_mapa2.py carpeta

Mismo esquema que el mapa del mundo 1 (tools/menu.py): 40x30 celdas, título
arriba («MUNDO 2» y el nombre), zona de mapa en las filas 3-25, «FIRE: ENTRAR»
abajo, cuatro nodos de 2x2 celdas, un camino entre ellos y el jefe en un
edificio de 3x3 arriba a la derecha. Aquí el mapa es un llano inundado: el
agua rodea islas de losas con ruinas y el camino es una calzada de piedra.
Estados que se ven: nodo 1 superado (jade), nodo 2 abierto (oro, con Yara) y el
resto cerrados.

Escribe mapa_2.png y mapa_2.gif (el agua se desliza, igual que el río del 1).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402

W, H = 320, 240
FONDO = 0x011
C_AGUA = (0x013, 0x024, 0x36B)             # agua: oscuro, base, brillo
C_LOSA = (0x012, 0x245, 0x79A)             # losas
C_MUSGO = (0x021, 0x153, 0x4A5)
C_CALZ = (0x432, 0xA96, 0xDC9)             # calzada de arenisca
ORO, JADE, TXT = 0xFD7, 0x4C7, 0xEDB

# Nodos (columna, fila) de la esquina de arriba a la izquierda; 2x2 celdas
NODOS = [(4, 22), (15, 24), (20, 16), (10, 9)]
SANT = (31, 4)                              # el santuario: 3x3
# Islas: (centro col, centro fila, radio col, radio fila)
ISLAS = [(5, 23, 7, 4), (16, 24, 7, 3), (21, 17, 7, 4), (11, 10, 6, 4), (32, 5, 7, 4),
         (10, 19, 3, 2), (28, 12, 4, 3), (34, 18, 5, 4), (3, 12, 3, 3), (26, 22, 4, 3),
         (20, 6, 4, 2), (37, 23, 3, 2)]
# Camino: segmentos de celdas (col, fila), de nodo a nodo
CAMINO = [((4, 22), (15, 22)), ((15, 22), (15, 24)),
          ((15, 24), (20, 24)), ((20, 24), (20, 16)),
          ((20, 16), (10, 16)), ((10, 16), (10, 4)), ((10, 4), (31, 4))]


def c(v):
    return gfx.rgb(v)


def hsh(a, b, s=0):
    return ((a * 73856093) ^ (b * 19349663) ^ (s * 83492791)) & 0xFFFF


def pon(img, x, y, v):
    if 0 <= x < W and 24 <= y < 208:
        img[y][x] = c(v)


def pon_libre(img, x, y, v):
    if 0 <= x < W and 0 <= y < H:
        img[y][x] = c(v)


def agua(img, ph):
    for y in range(24, 208):
        for x in range(W):
            v = C_AGUA[1]
            if y % 8 == 3 and (x + ph * 2 + (y // 8) * 5) % 12 < 4:
                v = C_AGUA[2]
            elif y % 8 == 7 and (x + ph * 2 + (y // 8) * 3) % 10 < 3:
                v = C_AGUA[0]
            elif y % 8 == 5 and (x - ph + (y // 8) * 7) % 17 == 0:
                v = C_AGUA[2]
            img[y][x] = c(v)


def es_isla():
    m = set()
    for r in range(3, 26):
        for col in range(40):
            for cx, cy, rx, ry in ISLAS:
                d = ((col - cx) / rx) ** 2 + ((r - cy) / ry) ** 2
                if d + (hsh(col, r) % 100) / 100 * .45 < 1:
                    m.add((col, r))
    return m


def losa(img, col, r, isla):
    x0, y0 = col * 8, r * 8
    h = hsh(col, r)
    for y in range(8):
        for x in range(8):
            v = C_LOSA[1]
            if y == 0:
                v = C_LOSA[2]
            if y == 7 or x == (7 if (col + r) % 2 else 3):
                v = C_LOSA[0]
            if h % 9 == 0 and (x + y) % 5 == 0 and 1 < x < 6:
                v = C_LOSA[0]                                  # grieta
            if h % 5 == 1 and y < 3 + (x * 5 + h) % 3:
                v = C_MUSGO[1 + (x + y) % 2]                   # musgo
            pon(img, x0 + x, y0 + y, v)


def bordes(img, isla):
    for (col, r) in isla:
        if (col, r + 1) not in isla:
            for y in range(5, 8):
                for x in range(8):
                    pon(img, col * 8 + x, r * 8 + y, C_LOSA[0])
            for x in range(8):                              # sombra en el agua
                for y in range(0, 3):
                    if (x + y) % 2 == 0:
                        pon(img, col * 8 + x, (r + 1) * 8 + y, C_AGUA[0])
        if (col - 1, r) not in isla:
            for y in range(8):
                pon(img, col * 8, r * 8 + y, C_LOSA[2])
        if (col + 1, r) not in isla:
            for y in range(8):
                pon(img, col * 8 + 7, r * 8 + y, C_LOSA[0])


def pilar(img, col, r):
    x0, y0 = col * 8, r * 8
    for y in range(16):
        for x in range(16):
            if 0 <= x < 16:
                v = C_LOSA[2] if (x < 2 or y < 2) else C_LOSA[1]
                if x > 11 or y > 11:
                    v = C_LOSA[0]
                if 3 <= x <= 12 and 3 <= y <= 12:
                    v = C_LOSA[1] if (x + y) % 7 else C_LOSA[0]
                pon(img, x0 + x, y0 + y, v)
    for k in range(16):                                     # sombra sobre las losas
        pon(img, x0 + 16, y0 + 2 + k, C_LOSA[0])
        pon(img, x0 + 2 + k, y0 + 16, C_LOSA[0])


def columna_caida(img, col, r):
    x0, y0 = col * 8, r * 8
    for y in range(8):
        for x in range(32):
            v = C_LOSA[2] if y < 2 else (C_LOSA[1] if y < 6 else C_LOSA[0])
            if x % 8 == 0:
                v = C_LOSA[0]
            pon(img, x0 + x, y0 + y, v)
    for x in range(32):
        pon(img, x0 + x + 1, y0 + 8, C_LOSA[0])


def camino(img, isla):
    celdas = set()
    for (a, b) in CAMINO:
        (c0, r0), (c1, r1) = a, b
        for col in range(min(c0, c1), max(c0, c1) + 1):
            for r in range(min(r0, r1), max(r0, r1) + 1):
                celdas.add((col, r))
    for (col, r) in celdas:
        sobre_agua = (col, r) not in isla
        x0, y0 = col * 8, r * 8
        for y in range(8):
            for x in range(8):
                v = C_CALZ[1]
                if y == 0:
                    v = C_CALZ[2]
                if y == 7 or x == 7:
                    v = C_CALZ[0]
                if sobre_agua and y == 7:
                    v = C_AGUA[0]                           # sombra en el agua
                pon(img, x0 + x, y0 + y, v)
    return celdas


def nodo(img, col, r, estado, ph=0):
    cx, cy = col * 8 + 8, r * 8 + 8
    anillo = {"cerrado": C_LOSA[2], "abierto": ORO, "superado": JADE}[estado]
    glifo = {"cerrado": 0x59B, "abierto": 0x962, "superado": 0x2A5}[estado]
    for y in range(-8, 8):
        for x in range(-8, 8):
            d = math.hypot(x + .5, y + .5)
            if d <= 7.6:
                pon(img, cx + x, cy + y, C_LOSA[0] if d < 6.4 else anillo)
    for i in range(80):                                     # espiral: la serpiente
        t = i / 80 * 4.2 * math.pi
        rr = 1 + t * .95
        if rr < 5.6:
            pon(img, int(cx + rr * math.cos(t)), int(cy + rr * math.sin(t)), glifo)
    pon(img, cx - 1, cy - 1, anillo)
    if estado == "abierto" and ph % 2:                      # late
        for k in range(16):
            pon(img, cx - 8 + k, cy - 9, 0x962)


def santuario(img):
    col, r = SANT
    x0, y0 = col * 8, r * 8
    for k, (m, v) in enumerate(((24, C_LOSA[1]), (20, C_LOSA[2]), (16, C_LOSA[1]), (12, C_LOSA[0]))):
        o = (24 - m) // 2
        for y in range(m):
            for x in range(m):
                borde = x == 0 or y == 0 or x == m - 1 or y == m - 1
                pon(img, x0 + o + x, y0 + o + y, C_LOSA[0] if (borde and k) else v)
    for i in range(70):                                     # la serpiente enroscada
        t = i / 70 * 3.4 * math.pi
        rr = .6 + t * .75
        pon(img, int(x0 + 12 + rr * math.cos(t)), int(y0 + 12 + rr * math.sin(t)), ORO if i > 5 else 0xFFF)
    pon(img, x0 + 10, y0 + 10, JADE)
    pon(img, x0 + 14, y0 + 10, JADE)
    for y in range(18, 24):                                 # la puerta
        for x in range(10, 14):
            pon(img, x0 + x, y0 + y, 0x001)
    for k in range(24):                                     # sombra
        pon(img, x0 + 24, y0 + 2 + k, C_LOSA[0])


def yara(img, x0, y0):
    ani = menu.yara_lanza()
    for y in range(32):
        for x in range(16):
            if ani[y][x] != ".":
                pon_libre(img, x0 + x, y0 + y, [0x310, 0xA53, 0xE86][int(ani[y][x]) - 1])


def texto(img, col, fila, s):
    for k, ch in enumerate(s):
        for rr, f in enumerate(menu.letra(ch)):
            for x, cc in enumerate(f):
                if cc != ".":
                    pon_libre(img, (col + k) * 8 + x, fila * 8 + rr, TXT)


def pantalla(ph):
    img = [[c(FONDO)] * W for _ in range(H)]
    agua(img, ph)
    isla = es_isla()
    for (col, r) in sorted(isla):
        losa(img, col, r, isla)
    bordes(img, isla)
    for col, r in ((8, 19), (24, 19), (13, 7), (32, 8), (33, 19), (22, 4)):
        if (col, r) in isla:
            pilar(img, col, r)
    columna_caida(img, 17, 20)
    columna_caida(img, 24, 11)
    camino(img, isla)
    for k, (col, r) in enumerate(NODOS):
        nodo(img, col, r, ("superado", "abierto", "cerrado", "cerrado")[k], ph)
    santuario(img)
    n2 = NODOS[1]
    yara(img, n2[0] * 8, n2[1] * 8 - 16)
    rect = lambda x0, y0, x1, y1: [pon_libre(img, x, y, 0x000) for y in range(y0, y1) for x in range(x0, x1)]
    rect(0, 0, W, 24)
    rect(0, 208, W, H)
    texto(img, 2, 1, "MUNDO 2")
    texto(img, 24, 1, "TEMPLO HUNDIDO")
    texto(img, 2, 28, "FIRE: ENTRAR")
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "mapa_2.png"), pantalla(0), 2)
    animar.gif(os.path.join(carpeta, "mapa_2.gif"),
               [animar.escala(pantalla(k), 2) for k in range(8)], 140)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2")
