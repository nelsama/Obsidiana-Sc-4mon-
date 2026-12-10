"""Propuesta: enemigos y trampas del mundo 2, «Templo hundido» (2026-12-06).
No se usa en el build.

Uso: python tools/propuesta_enemigos2.py carpeta

Enemigos nuevos (el soldado del imperio sigue apareciendo: persigue a Yara):
  Guardián de piedra  16x32  el «escudero» del plan: estatua en un nicho que
                             despierta al pasar Yara; el escudo tapa el frente,
                             se le hiere por detrás o con la lanza desde arriba
  Murciélago          16x8   vuela en onda, ignora el suelo (techo del templo)
  Piraña saltarina    16x8   salta del agua en arco entre las islas
  Culebra de agua     16x8   nada por la superficie y patrulla una losa
Trampas (elemento propio del mundo): boca de dardos, losa de presión, losa que
se hunde, colmillos de piedra y estalactita.

Cada celda de 8x8 de un sprite respeta el límite de 3 colores. Escribe:
  enemigos_hoja.png / enemigos.gif   poses y movimiento
  trampas_hoja.png                   cada trampa en sus estados
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

pm.pon_libre = pm.pon
W = 320
PIEDRA = (0x123, 0x469, 0xACE)
ORO, JADE = 0xFD7, 0x7F9


# --- Utilidades de dibujo de sprites (caracteres) ---------------------------
def nuevo(w, h):
    return [["."] * w for _ in range(h)]


def rect(g, x0, y0, x1, y1, ch="2"):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if 0 <= y < len(g) and 0 <= x < len(g[0]):
                g[y][x] = ch


def elip(g, cx, cy, rx, ry, ch="2"):
    for y in range(len(g)):
        for x in range(len(g[0])):
            if ((x + .5 - cx) / rx) ** 2 + ((y + .5 - cy) / ry) ** 2 <= 1:
                g[y][x] = ch


def poligono(g, pts, ch="2"):
    n = len(pts)
    for y in range(len(g)):
        for x in range(len(g[0])):
            dentro = False
            j = n - 1
            for i in range(n):
                xi, yi = pts[i]
                xj, yj = pts[j]
                if (yi > y + .5) != (yj > y + .5) and x + .5 < (xj - xi) * (y + .5 - yi) / (yj - yi) + xi:
                    dentro = not dentro
                j = i
            if dentro:
                g[y][x] = ch


def linea(g, x0, y0, x1, y1, ch="2"):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for k in range(n + 1):
        x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
        if 0 <= y < len(g) and 0 <= x < len(g[0]):
            g[y][x] = ch


def sombrea(g, luz=True):
    """Contorno oscuro y luz en el borde de arriba, sobre los píxeles «2»."""
    h, w = len(g), len(g[0])
    base = [r[:] for r in g]

    def vacio(y, x):
        return not (0 <= y < h and 0 <= x < w) or base[y][x] == "."
    for y in range(h):
        for x in range(w):
            if base[y][x] != "2":
                continue
            if any(vacio(y + dy, x + dx) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[y][x] = "1"
    out = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            if luz and out[y][x] == "2" and y > 0 and out[y - 1][x] in "1.":
                g[y][x] = "3"
    return g


def normaliza(g):
    """3 colores por celda de 8x8: si hay más, la luz pasa al tono medio."""
    for cy in range(0, len(g), 8):
        for cx in range(0, len(g[0]), 8):
            celda = [(y, x) for y in range(cy, min(cy + 8, len(g))) for x in range(cx, min(cx + 8, len(g[0])))]
            if len({g[y][x] for y, x in celda} - {"."}) > 3:
                for y, x in celda:
                    if g[y][x] == "3":
                        g[y][x] = "2"
    return g


def pinta(img, x0, y0, g, col, z=1, flip=False):
    w = len(g[0])
    for y, fila in enumerate(g):
        for x, ch in enumerate(fila):
            if ch == ".":
                continue
            xx = x0 + ((w - 1 - x) if flip else x) * z
            for dy in range(z):
                for dx in range(z):
                    pm.pon(img, xx + dx, y0 + y * z + dy, col[ch])


# --- Guardián de piedra (16x32) -------------------------------------------
COL_G = {"1": PIEDRA[0], "2": PIEDRA[1], "3": PIEDRA[2], "E": JADE, "G": ORO}


def guardian(despierto=True, paso=0):
    g = nuevo(16, 32)
    rect(g, 5, 1, 10, 7)                         # yelmo
    rect(g, 7, 0, 8, 0)                          # cimera
    rect(g, 4, 8, 11, 10)                        # hombros
    rect(g, 5, 11, 10, 17)                       # torso
    rect(g, 5, 18, 10, 21)                       # faldón
    if paso % 2 == 0:                            # piernas juntas
        rect(g, 5, 22, 6, 30)
        rect(g, 9, 22, 10, 30)
        rect(g, 4, 31, 7, 31)
        rect(g, 8, 31, 11, 31)
    else:                                        # zancada
        rect(g, 3, 22, 5, 30)
        rect(g, 10, 22, 12, 29)
        rect(g, 2, 31, 6, 31)
        rect(g, 10, 30, 13, 30)
    rect(g, 2, 9, 3, 15)                         # brazo de atrás
    linea(g, 1, 3, 1, 30)                        # lanza
    sombrea(g)
    poligono(g, [(0, 3), (1, 0), (2, 3)], "G")   # punta de la lanza
    for x in range(6, 10):                       # juntas de sillar en el torso
        g[13][x] = "1"
        g[16][x] = "1"
    cx, cy = 12.5, 15.0                          # escudo redondo, bien separado del torso
    for y in range(32):
        for x in range(16):
            d = ((x + .5 - cx) / 3.4) ** 2 + ((y + .5 - cy) / 6.8) ** 2
            if d <= 1:
                g[y][x] = "1" if d > .62 else ("3" if x + y < 24 else "2")
    g[14][12] = g[14][13] = g[15][12] = g[15][13] = "G"
    g[4][7] = g[4][9] = "E" if despierto else "1"
    for x in range(6, 11):
        g[5][x] = "1" if despierto else g[5][x]
    return normaliza(g)


# --- Murciélago (16x8) ----------------------------------------------------
COL_M = {"1": 0x103, "2": 0x436, "3": 0x97B, "R": 0xF54}


def murcielago(f=0):
    g = nuevo(16, 8)
    ala = [[(6, 3), (1, 0), (0, 2), (2, 3), (1, 5), (4, 5), (5, 6)],
           [(6, 3), (2, 4), (0, 7), (3, 6), (4, 7), (6, 6)]][f % 2]
    poligono(g, ala)
    poligono(g, [(15 - x, y) for x, y in ala])
    elip(g, 8, 4, 2.6, 3)
    rect(g, 6, 1, 6, 1)
    rect(g, 9, 1, 9, 1)
    sombrea(g)
    g[3][7] = g[3][8] = "R"
    return g


# --- Piraña saltarina (16x8) -----------------------------------------------
COL_P = {"1": 0x012, "2": 0x3A8, "3": 0xCEE, "R": 0xE35}


def pirana(f=0):
    g = nuevo(16, 8)
    elip(g, 7, 4, 5.4, 3)
    poligono(g, [(11, 4), (15, 0), (15, 8)])
    poligono(g, [(5, 0), (8, 0), (9, 1)])
    if f >= 1:
        for x in range(0, 5):                    # boca abierta
            g[4][x] = "."
            g[3][x] = "." if x < 3 else g[3][x]
    sombrea(g)
    if f >= 1:
        for x in range(1, 5):
            g[4][x] = "R"
        g[3][1] = g[5][1] = "3"
    g[3][5] = "R"
    if f == 2:
        g = g[::-1]
    return g


# --- Culebra de agua (16x8) ------------------------------------------------
COL_C = {"1": 0x031, "2": 0x2A6, "3": 0xDB5, "R": 0xE35}


def culebra(ph=0.0):
    g = nuevo(16, 8)
    for i in range(34):
        t = i / 33
        x = 3 + 12.5 * t
        y = 4 + 2.3 * math.sin(t * 2 * math.pi * 1.1 + ph)
        r = 1.3 if t > .1 else 1.9
        elip(g, x, y, r, r, "3" if i % 8 in (4, 5) else "2")
    sombrea(g, luz=False)
    g[3][1] = "R"
    g[4][0] = "R"
    return g


# --- Hoja de enemigos ---------------------------------------------------------
def texto(img, x, y, s, v=0xEDB):
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for xx, cc in enumerate(f):
                if cc != ".":
                    pm.pon(img, x + k * 8 + xx, y + r, v)


def lienzo(h):
    return [[gfx.rgb(0x011)] * W for _ in range(h)]


def escena_enemigos(t):
    """Una hoja con todos los enemigos; t mueve las animaciones."""
    img = lienzo(240)
    texto(img, 4, 4, "GUARDIAN DE PIEDRA")
    estados = (("DORM", False, 0), ("ALZA", True, 0), ("ANDA", True, 0), ("ANDA", True, 1))
    for i, (n, des, paso) in enumerate(estados):
        x0 = 8 + i * 36
        pinta(img, x0, 16, guardian(des, paso), COL_G, 2)
        texto(img, x0, 82, n, 0xAAA)
    # a tamaño real y la vida de la animación
    paso = (t // 2) % 2
    pinta(img, 170, 20, guardian(True, paso), COL_G, 1)
    pinta(img, 200, 20, guardian(True, paso), COL_G, 1, flip=True)
    texto(img, 160, 56, "TAMANO REAL", 0xAAA)
    texto(img, 160, 68, "ESCUDO AL FRENTE:", 0xBBB)
    texto(img, 160, 78, "SE HIERE POR", 0xBBB)
    texto(img, 160, 88, "ATRAS O DE ARRIBA", 0xBBB)
    y = 100
    texto(img, 4, y, "MURCIELAGO")
    for k in range(2):
        pinta(img, 8 + k * 38, y + 14, murcielago(k), COL_M, 2)
    texto(img, 124, y + 12, "VUELA EN ONDA", 0xBBB)
    texto(img, 124, y + 24, "IGNORA EL SUELO", 0xBBB)
    y = 142
    texto(img, 4, y, "PIRANA")
    for k in range(3):
        pinta(img, 8 + k * 38, y + 14, pirana(k), COL_P, 2)
    texto(img, 124, y + 12, "SALTA DEL AGUA", 0xBBB)
    texto(img, 124, y + 24, "EN ARCO, ENTRE ISLAS", 0xBBB)
    y = 184
    texto(img, 4, y, "CULEBRA DE AGUA")
    for k in range(3):
        pinta(img, 8 + k * 38, y + 14, culebra(k * 2.1 + t * .5), COL_C, 2)
    texto(img, 124, y + 12, "PATRULLA UNA LOSA", 0xBBB)
    texto(img, 124, y + 24, "SE ENROSCA TRAS GOLPEAR", 0xBBB)
    return img


# --- Trampas -----------------------------------------------------------------
P, M, O = pm.PAL["piedra"], pm.PAL["musgo"], pm.PAL["oro"]
L = pm.PAL["ladrillo"]
AG = pm.PAL["agua"]


def bloque(img, x, y, w=16, h=16, musgo=False, seed=1):
    pm.sillar(img, x, y, w, h, musgo=musgo, seed=seed)


def dardos(img, x, y, estado):
    bloque(img, x, y, seed=3)
    rect_(img, x + 3, y + 5, x + 12, y + 10, 0x001)                  # la boca
    if estado == 1:                                                   # aviso: brilla
        rect_(img, x + 4, y + 7, x + 11, y + 8, 0xF73)
        for k in range(3):
            pm.pon(img, x + 5 + k * 3, y + 4, 0xFB6)
    if estado == 2:                                                   # disparo
        rect_(img, x - 14, y + 7, x - 3, y + 7, ORO_)
        pm.pon(img, x - 15, y + 6, L[2])
        pm.pon(img, x - 15, y + 8, L[2])
        for k in range(4):
            pm.pon(img, x + 1 - k, y + 5 + k % 2 * 4, 0xFFF)


def rect_(img, x0, y0, x1, y1, v):
    pm.rect(img, x0, y0, x1 + 1, y1 + 1, v)


ORO_ = 0xFD7


def losa_presion(img, x, y, estado):
    bloque(img, x, y + 6, h=10, seed=5)
    h = 6 - (4 if estado else 0)
    rect_(img, x + 2, y + 6 - h + 0, x + 13, y + 5 + (0 if estado else 0), L[1])
    rect_(img, x + 2, y + 6 - h, x + 13, y + 6 - h, L[2])
    for i in range(3, 13, 3):
        pm.pon(img, x + i, y + 7 - h + (1 if h > 2 else 0), ORO_)
    if estado:
        for k in range(3):                                            # onda: acciona las bocas
            rect_(img, x + 16 + k * 3, y + 3, x + 17 + k * 3, y + 4, 0xF73)


def hundiente(img, x, y, estado):
    for xx in range(x - 4, x + 20):
        for yy in range(y + 8, y + 16):
            pm.pon(img, xx, yy, AG[1] if (xx + yy) % 3 else AG[2] if yy == y + 8 else AG[0])
    dy = (0, 0, 4)[estado]
    bloque(img, x, y + 4 + dy, h=8, seed=9, musgo=True)
    if estado == 1:                                                   # temblando: grietas y polvo
        for k in range(4):
            pm.pon(img, x + 3 + k * 3, y + 6 + k % 2, 0x012)
        for k in range(5):
            pm.pon(img, x - 3 + k * 5, y + 2 - k % 2 * 2, 0xBBB)
    if estado == 2:
        for xx in range(x - 4, x + 20):
            pm.pon(img, xx, y + 8, AG[2])


def colmillos(img, x, y, estado):
    bloque(img, x, y + 8, h=8, seed=2)
    for k in range(4):
        h = (0, 3, 8)[estado]
        for j in range(h):
            for w in range(max(1, 3 - j * 3 // max(h, 1))):
                pm.pon(img, x + 2 + k * 4 + w, y + 7 - j, P[2] if j % 3 else P[1])
        pm.pon(img, x + 2 + k * 4, y + 8, P[0])
    if estado == 0:
        for k in range(4):
            pm.pon(img, x + 3 + k * 4, y + 8, 0x001)


def estalactita(img, x, y, estado):
    rect_(img, x - 2, y, x + 18, y + 3, P[0])
    for xx in range(x - 2, x + 18):
        pm.pon(img, xx, y + 4, P[1])
    dy = (0, 0, 9, 22)[estado]
    if estado < 3:
        for k in range(10):
            ancho = max(1, 6 - k // 2)
            for w in range(ancho):
                pm.pon(img, x + 8 - ancho // 2 + w, y + 5 + k + dy, P[2] if w == 0 else P[1])
    if estado == 1:                                                   # gota: aviso
        pm.pon(img, x + 8, y + 18, AG[2])
        pm.pon(img, x + 8, y + 19, AG[2])
    if estado == 2:                                                   # cae: rayas de velocidad
        for k in range(3):
            pm.pon(img, x + 5 + k * 3, y + 8 + k, 0x9BD)
    if estado == 3:                                                   # rota
        for k in range(8):
            pm.pon(img, x + 2 + k * 2, y + 24 + k % 3, P[1 + k % 2])


def hoja_trampas():
    img = lienzo(262)
    items = (("BOCA DE DARDOS", dardos, ("REPOSO", "AVISO", "DISPARO"), "AVISA ANTES: BRILLA"),
             ("LOSA DE PRESION", losa_presion, ("ARMADA", "PISADA"), "ACTIVA LAS BOCAS"),
             ("LOSA QUE SE HUNDE", hundiente, ("FIRME", "TIEMBLA", "HUNDIDA"), "SE HUNDE AL PISARLA"),
             ("COLMILLOS", colmillos, ("OCULTOS", "ASOMAN", "FUERA"), "MORTAL: SALTALOS"),
             ("ESTALACTITA", estalactita, ("COLGANDO", "GOTEA", "CAE", "ROTA"), "CAE AL PASAR YARA"))
    y = 4
    for nombre, fn, estados, nota in items:
        texto(img, 4, y, nombre)
        texto(img, 150, y, nota[:21], 0x999)
        for k, e in enumerate(estados):
            x = 28 + k * 72
            fn(img, x, y + 28, k)
            texto(img, x - 8, y + 12, e, 0xAAA)
        y += 50 if fn is not estalactita else 58
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "enemigos_hoja.png"), escena_enemigos(0), 3)
    animar.gif(os.path.join(carpeta, "enemigos.gif"),
               [animar.escala(escena_enemigos(t), 2) for t in range(8)], 150)
    gfx.png(os.path.join(carpeta, "trampas_hoja.png"), hoja_trampas(), 3)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2")
