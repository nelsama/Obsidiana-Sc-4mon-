"""Propuesta: el mapa del mundo 1, «La selva» (2026-12-18). No se usa en el build.

Uso: python tools/propuesta_mapa1.py carpeta

Mismo esquema que los mapas del 2 y el 3 (tools/propuesta_mapa2.py): 40x30
celdas, título arriba, zona de mapa en las filas 3-25, «FIRE: ENTRAR» abajo,
nodos de 2x2 celdas con medallón y una calzada de tierra de una celda de
ancho entre ellos. Aquí es selva vista desde arriba: copas de árbol densas,
claros de hierba alrededor de cada nodo, el río que baja desde una cascada y
se cruza por un puente de tablones, y el campamento del Cazador arriba a la
derecha (la tienda, la hoguera y el cráneo en su estaca).
Estados que se ven: nodo 1 superado (jade), nodo 2 abierto (oro, con Yara) y
el resto cerrados.

Escribe mapa_1.png y mapa_1.gif (el agua corre, la hoguera late).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402

W, H = 320, 240
FONDO = 0x021
HOJA = (0x010, 0x131, 0x252, 0x4A3)            # copas: sombra, oscuro, medio, luz
HIERBA = (0x142, 0x373, 0x5A4)                 # claros: sombra, base, brillo
TIERRA = (0x742, 0xB95, 0xDC8)                 # calzada: sombra, base, brillo
AGUA = (0x024, 0x25A, 0x7CE)                   # río: oscuro, base, brillo
ROCA = (0x222, 0x555, 0x999)
MADERA = (0x421, 0x852, 0xB84)
ORO, JADE, TXT = 0xFD7, 0x4C7, 0xEDB

# Nodos (columna, fila) de la esquina de arriba a la izquierda; 2x2 celdas
NODOS = [(3, 22), (10, 15), (17, 21), (31, 15)]
CAMPO = (31, 4)                                 # el campamento: 3x3
RIO_COL = 25                                    # centro del río (ondula un poco)
# Calzada: segmentos de celdas (col, fila), de nodo a nodo
CAMINO = [((4, 23), (4, 24)), ((4, 24), (11, 24)), ((11, 24), (11, 16)),
          ((11, 16), (18, 16)), ((18, 16), (18, 22)), ((18, 22), (24, 22)),
          ((29, 22), (32, 22)), ((32, 22), (32, 16)), ((32, 16), (32, 7))]
PUENTE = [(col, 22) for col in range(24, 30)]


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


def rio_x(fila):
    return RIO_COL + round(1.6 * math.sin(fila / 2.6))


def es_rio(col, fila):
    return 3 <= fila <= 25 and abs(col - rio_x(fila)) <= 1


def celdas_camino():
    s = set()
    for (c0, r0), (c1, r1) in CAMINO:
        for col in range(min(c0, c1), max(c0, c1) + 1):
            for r in range(min(r0, r1), max(r0, r1) + 1):
                s.add((col, r))
    s |= set(PUENTE)
    return s


def claros():
    """Celdas de hierba: un óvalo irregular alrededor de cada nodo y del campamento."""
    m = set()
    sitios = [(c0 + 1, r0 + 1, 4.2, 3.2) for c0, r0 in NODOS] + [(CAMPO[0] + 1.5, CAMPO[1] + 1.5, 4.4, 3.8)]
    for col in range(40):
        for r in range(3, 26):
            for cx, cy, rx, ry in sitios:
                d = ((col - cx) / rx) ** 2 + ((r - cy) / ry) ** 2
                if d + (hsh(col, r) % 100) / 100 * .5 < 1:
                    m.add((col, r))
    return m


def selva(img):
    """Copas de árbol: coronas de ~7 px de radio en una rejilla de 12 px con sacudida."""
    for y in range(24, 208):
        for x in range(W):
            mejor, mx, my = 9.0, 0, 0
            for gy in (y // 12 - 1, y // 12, y // 12 + 1):
                for gx in (x // 12 - 1, x // 12, x // 12 + 1):
                    h = hsh(gx, gy)
                    ccx = gx * 12 + 3 + h % 7
                    ccy = gy * 12 + 3 + (h >> 4) % 7
                    rad = 6.2 + (h >> 8) % 3
                    d = math.hypot(x - ccx, (y - ccy) * 1.1) / rad
                    if d < mejor:
                        mejor, mx, my = d, ccx, ccy
            if mejor >= 1:
                v = HOJA[0]                                    # hueco entre copas
            else:
                luz = (mx - x) * .5 + (my - y) * .7            # luz de arriba a la izquierda
                v = HOJA[2]
                if mejor > .82:
                    v = HOJA[1]
                elif luz > 2.5 and mejor < .6:
                    v = HOJA[3]
                if (x * 3 + y * 5 + hsh(mx, my)) % 11 == 0:
                    v = HOJA[1] if v != HOJA[1] else HOJA[2]   # hojas sueltas
            pon(img, x, y, v)


def hierba(img, cel):
    for (col, r) in cel:
        h = hsh(col, r, 3)
        for y in range(8):
            for x in range(8):
                v = HIERBA[1]
                if (x * 5 + y * 3 + h) % 9 == 0:
                    v = HIERBA[2]
                elif (x * 7 + y + h) % 13 == 0:
                    v = HIERBA[0]
                pon(img, col * 8 + x, r * 8 + y, v)
        if h % 7 == 0:                                         # florecilla
            pon(img, col * 8 + 3, r * 8 + 4, 0xFD7)
            pon(img, col * 8 + 4, r * 8 + 4, 0xF86)


def rio(img, ph):
    for r in range(3, 26):
        cx = rio_x(r)
        for col in range(cx - 1, cx + 2):
            for y in range(8):
                for x in range(8):
                    v = AGUA[1]
                    yy = (y + ph) % 8
                    if yy == 2 and (x + r * 3) % 8 < 3:
                        v = AGUA[2]
                    elif yy == 6 and (x + r * 5) % 7 < 2:
                        v = AGUA[0]
                    if col == cx - 1 and x < 2 or col == cx + 1 and x > 5:
                        v = AGUA[2] if (y + r) % 4 == 0 else AGUA[1]   # espuma en la orilla
                    pon(img, col * 8 + x, r * 8 + y, v)
        for y in range(8):                                     # orillas de piedra
            pon(img, (cx - 1) * 8 - 1, r * 8 + y, ROCA[0])
            pon(img, (cx + 2) * 8, r * 8 + y, ROCA[0])
    # la cascada: un risco de roca y el agua que cae desde arriba
    cx = rio_x(3)
    for col in range(cx - 3, cx + 4):
        for y in range(3 * 8, 4 * 8):
            for x in range(8):
                v = ROCA[1] if (x + y * 2 + col * 3) % 5 else ROCA[0]
                if y == 3 * 8:
                    v = ROCA[2]
                pon(img, col * 8 + x, y, v)
    for col in range(cx - 1, cx + 2):
        for y in range(3 * 8, 4 * 8):
            for x in range(8):
                v = AGUA[2] if (x + y + ph * 2) % 6 < 2 else AGUA[1]
                pon(img, col * 8 + x, y, v)


def calzada(img, cel):
    for (col, r) in cel:
        if (col, r) in PUENTE:
            continue
        x0, y0 = col * 8, r * 8
        h = hsh(col, r, 5)
        for y in range(8):
            for x in range(8):
                v = TIERRA[1]
                if y < 2 and (x + h) % 3:
                    v = TIERRA[2]
                if y >= 6 and (x + y + h) % 2 == 0:
                    v = TIERRA[0]                              # borde pisado, sin contorno duro
                if (x * 3 + y * 7 + h) % 13 == 0:
                    v = TIERRA[2] if y < 5 else TIERRA[0]      # guijarros
                pon(img, x0 + x, y0 + y, v)


def puente(img):
    for col, r in PUENTE:
        x0, y0 = col * 8, r * 8
        for y in range(8):
            for x in range(8):
                v = MADERA[1]
                if x in (0, 7):
                    v = MADERA[0]                              # junta del tablón
                elif y in (0, 1):
                    v = MADERA[2]                              # barandilla de arriba
                elif y == 7:
                    v = MADERA[0]
                elif (x + col) % 4 == 0 and y % 2:
                    v = MADERA[0]                              # veta
                pon(img, x0 + x, y0 + y, v)
        for x in range(8):                                     # sombra sobre el agua
            if (x + col) % 2:
                pon(img, x0 + x, y0 + 8, AGUA[0])
    for col in (PUENTE[0][0], PUENTE[-1][0]):                  # postes
        for y in range(10):
            for x in range(3):
                pon(img, col * 8 + x - (1 if col == PUENTE[0][0] else -6), 22 * 8 - 1 + y, MADERA[0] if x == 2 else MADERA[2])


def roca(img, col, r, grande=True):
    x0, y0 = col * 8, r * 8
    m = 16 if grande else 10
    for y in range(m):
        for x in range(m):
            d = math.hypot((x - m / 2 + .5) / (m / 2), (y - m / 2 + .5) / (m / 2 - 1))
            if d < 1:
                v = ROCA[1]
                if d > .8:
                    v = ROCA[0]
                if (x < m / 2 and y < m / 2 and d < .6):
                    v = ROCA[2]
                if (x * 3 + y * 5) % 11 == 0:
                    v = HIERBA[1]                              # musgo
                pon(img, x0 + x, y0 + y, v)


def nodo(img, col, r, estado, ph=0):
    cx, cy = col * 8 + 8, r * 8 + 8
    anillo = {"cerrado": ROCA[2], "abierto": ORO, "superado": JADE}[estado]
    glifo = {"cerrado": 0x689, "abierto": 0x962, "superado": 0x2A5}[estado]
    for y in range(-8, 8):
        for x in range(-8, 8):
            d = math.hypot(x + .5, y + .5)
            if d <= 7.6:
                pon(img, cx + x, cy + y, ROCA[0] if d < 6.4 else anillo)
    for k in range(-5, 6):                                     # la hoja: el glifo de la selva
        ancho = 3.2 * math.sin((k + 5) / 10 * math.pi)
        for dx in range(-3, 4):
            if abs(dx + .5 * (k % 2)) <= ancho * .6:
                pon(img, cx + dx, cy + k // 1 - 1 + 0, glifo)
    for k in range(-6, 6):                                     # nervio central
        pon(img, cx, cy + k, anillo if estado != "cerrado" else ROCA[1])
    if estado == "abierto" and ph % 2:                         # late
        for k in range(16):
            pon(img, cx - 8 + k, cy - 9, 0x962)


def campamento(img, ph):
    col, r = CAMPO
    x0, y0 = col * 8, r * 8
    for y in range(24):                                        # suelo pisado
        for x in range(24):
            if math.hypot(x - 11.5, (y - 11.5) * 1.05) < 12.3:
                pon(img, x0 + x, y0 + y, TIERRA[1] if (x + y * 2) % 7 else TIERRA[0])
    for i in range(11):                                        # la tienda: lona roja
        for x in range(i + 1):
            for sx in (-1, 1):
                px = x0 + 7 + 5 * 0 + (4 - i // 3 if False else 0)
        ancho = 1 + i
        for x in range(-ancho // 2 - 1, ancho // 2 + 2):
            v = 0xA42 if x < 0 else 0x732
            if i == 10 or abs(x) == ancho // 2 + 1:
                v = 0x311
            pon(img, x0 + 8 + x, y0 + 2 + i, v)
    for y in range(3, 8):                                      # la puerta de la tienda
        pon(img, x0 + 8, y0 + 7 + y // 2, 0x100)
    for k in range(5):                                         # estaca con cráneo
        pon(img, x0 + 19, y0 + 8 + k, MADERA[1])
    for dx, dy in ((18, 5), (19, 5), (20, 5), (18, 6), (19, 6), (20, 6), (19, 7)):
        pon(img, x0 + dx, y0 + dy, 0xEEC)
    pon(img, x0 + 18, y0 + 6, 0x100)
    pon(img, x0 + 20, y0 + 6, 0x100)
    # hoguera: llama que late
    for dx in range(-2, 3):
        pon(img, x0 + 13 + dx, y0 + 18, ROCA[1])
    alto = 4 + (ph % 3)
    for i in range(alto):
        w = 2 - i // 2
        for dx in range(-w, w + 1):
            pon(img, x0 + 13 + dx, y0 + 17 - i, 0xFD2 if i < 2 else (0xF82 if i < 4 else 0xE42))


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
    selva(img)
    cel = celdas_camino()
    cl = claros() - {(col, r) for col in range(40) for r in range(3, 26) if es_rio(col, r)}
    hierba(img, cl)
    rio(img, ph)
    calzada(img, cel - set(PUENTE))
    puente(img)
    for col, r in ((7, 18), (14, 20), (20, 17), (36, 20), (6, 10), (28, 10)):
        if (col, r) not in cl and (col, r) not in cel:
            roca(img, col, r)
    for k, (col, r) in enumerate(NODOS):
        nodo(img, col, r, ("superado", "abierto", "cerrado", "cerrado")[k], ph)
    campamento(img, ph)
    n2 = NODOS[1]
    yara(img, n2[0] * 8, n2[1] * 8 - 16)
    rect = lambda x0, y0, x1, y1: [pon_libre(img, x, y, 0x000) for y in range(y0, y1) for x in range(x0, x1)]
    rect(0, 0, W, 24)
    rect(0, 208, W, H)
    texto(img, 2, 1, "MUNDO 1")
    texto(img, 25, 1, "LA SELVA")
    texto(img, 2, 28, "FIRE: ENTRAR")
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "mapa_1.png"), pantalla(0), 2)
    animar.gif(os.path.join(carpeta, "mapa_1.gif"),
               [animar.escala(pantalla(k), 2) for k in range(8)], 140)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo1")
