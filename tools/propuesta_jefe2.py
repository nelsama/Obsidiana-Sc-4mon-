"""Propuesta: la Serpiente de piedra, jefe del mundo 2, pensada para el juego
(2026-12-06). No se usa en el build.

Uso: python tools/propuesta_jefe2.py carpeta

Presupuesto de sprites (OAM sombra de 32; Yara 0-7, lanza 8-10, enemigos desde
el 13): el jefe usa 20.
  cabeza   32x24 = 4x3 sprites de 8x8, cada uno con su paleta de sprite
           (el ojo de jade y los colmillos de hueso tienen la suya)
  cuerpo   8 segmentos: el MISMO dibujo de 8x8 con SCALE2X (16x16, 1 sprite
           cada uno), en cadena desde la poza hasta el cuello
Todo a tamaño de juego. Escribe:
  jefe_hoja.png    poses de la cabeza (reposo, ataque, aturdida), las 3 fases
                   (entera, grietas al rojo, rota), la rejilla de sprites y
                   el segmento de cuerpo
  jefe_combate.gif un ciclo de combate en el santuario: acecha, embiste,
                   se clava en el suelo (aturdida), Yara la hiere y se retira
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_finales as pf  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

pm.pon_libre = pm.pon
W, H = 320, 240
PIEDRA = (0x123, 0x469, 0xACE)            # oscuro, medio, luz
BRASA = (0x620, 0x357, 0x8AC)             # fase 2: las grietas y los bordes, al rojo
JADE = (0x012, 0x2A5, 0xAFC)              # ojo de jade
ROJO = (0x210, 0xC32, 0xFB8)              # ojo rojo (fase 3)
HUESO = (0x012, 0x357, 0xEDB)             # colmillos


# --- La cabeza: 32x24, de perfil, mirando a la izquierda ---------------------
# Se construye a partir de la silueta (rangos de x por fila) y se sombrea con
# reglas: contorno oscuro, luz en el borde de arriba, escamas en la mejilla y
# el cuello. Caracteres: 1 oscuro, 2 medio, 3 luz, E ojo, F colmillo, R lengua,
# C grieta al rojo, I interior de la boca.
SUPERIOR = {3: (14, 23), 4: (10, 26), 5: (7, 28), 6: (4, 29), 7: (2, 30), 8: (1, 31),
            9: (0, 31), 10: (0, 31)}
CERRADA = {11: (0, 31), 12: (1, 31), 13: (2, 31), 14: (3, 31), 15: (4, 31),
           16: (5, 31), 17: (6, 31)}
ABIERTA = {11: (0, 31)}
MAND = {18: (4, 25), 19: (5, 27), 20: (7, 29), 21: (10, 30), 22: (14, 31)}
CUERNO = [(x, 2) for x in range(20, 26)] + [(x, 1) for x in range(23, 29)] + [(x, 0) for x in range(26, 31)]
GRIETA_A = [(22, 5), (22, 6), (23, 7), (23, 8), (24, 9), (24, 10), (25, 11)]
GRIETA_B = [(6, 8), (7, 9), (8, 9), (9, 10)]


def cabeza(boca=0, fase=0, aturdida=False):
    """32x24 caracteres. boca >= 3: abierta (con colmillos y lengua)."""
    abierta = boca >= 3
    g = [["."] * 32 for _ in range(24)]

    def fila(y, x0, x1, ch="2"):
        for x in range(x0, x1 + 1):
            g[y][x] = ch
    for y, (x0, x1) in SUPERIOR.items():
        fila(y, x0, x1)
    for x, y in CUERNO:
        g[y][x] = "2"
    for y, (x0, x1) in (ABIERTA if abierta else CERRADA).items():
        fila(y, x0, x1)
    for y in range(12 if abierta else 18, 24):          # cuello hacia el cuerpo
        fila(y, 22, 31)
    if abierta:
        for y in range(12, 18):                         # interior de la boca
            fila(y, 1, 21, "I")
        for y, (x0, x1) in MAND.items():
            fila(y, x0, x1)
    base = [r[:] for r in g]

    def vacio(y, x):
        return not (0 <= y < 24 and 0 <= x < 32) or base[y][x] in (".",)
    for y in range(24):                                 # contorno y luz
        for x in range(32):
            if base[y][x] != "2":
                continue
            if any(vacio(y + dy, x + dx) or base[y + dy][x + dx] == "I"
                   for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                g[y][x] = "1"
    out = [r[:] for r in g]
    for y in range(24):
        for x in range(32):
            if out[y][x] != "2":
                continue
            if y > 0 and out[y - 1][x] in ("1", ".") and (y < 12 or abierta):
                g[y][x] = "3"
            elif y > 1 and out[y - 2][x] == "." and y < 9:
                g[y][x] = "3"
            elif x >= 16 and y >= 6 and y % 2 == 0 and (x + y) % 4 == 0:
                g[y][x] = "3"                           # escamas
    for x in range(9, 15):                              # ceja
        if g[5][x] in "23":
            g[5][x] = "1"
    if aturdida:
        for k in (11, 12, 13):
            g[6][k] = "1"
        g[7][12] = "1"
    else:
        for y in (6, 7):                                # el ojo: jade con pupila de rendija
            g[y][11], g[y][12], g[y][13] = "E", "1", "E"
    if g[9][2] in "23":
        g[9][2] = "1"                                   # fosa nasal
    if abierta:
        for y, xs in ((11, (5, 6, 7)), (12, (5, 6)), (13, (5, 6)), (14, (5, 6)), (15, (5,)), (16, (4,))):
            for x in xs:
                g[y][x] = "F"
        for y, xs in ((11, (11, 12, 13)), (12, (11, 12)), (13, (11, 12)), (14, (11,)), (15, (10,))):
            for x in xs:
                g[y][x] = "F"
        for k in range(10):                             # lengua bífida que sale hacia abajo
            g[17 + k // 3][10 - k] = "R"
        for x, y in ((0, 21), (1, 21), (0, 19), (0, 20), (2, 21), (3, 21), (2, 22), (3, 22)):
            g[y][x] = "R"
    elif aturdida:
        for y in range(12, 19):                         # lengua colgando
            g[y][2] = "R"
        g[19][1] = g[19][3] = "R"
    if fase >= 1:
        for x, y in GRIETA_A + GRIETA_B:
            if g[y][x] in "23":
                g[y][x] = "C"
    if fase >= 2:                                       # rota: falta un trozo del cráneo
        for y in range(0, 8):
            for x in range(22 + y // 2, 32):
                if y < 7 - (x % 3):
                    g[y][x] = "."
        for y in range(1, 9):
            for x in range(21 + y // 2, 25):
                if g[y][x] in "123":
                    g[y][x] = "C"
    return normaliza(g)


def normaliza(g):
    """Una paleta de sprite son 3 colores por celda de 8x8: si hay más, las
    luces se pasan al tono medio (el ojo y los colmillos mandan)."""
    for cy in range(3):
        for cx in range(4):
            celda = [(y, x) for y in range(cy * 8, cy * 8 + 8) for x in range(cx * 8, cx * 8 + 8)]
            while len({g[y][x] for y, x in celda} - {"."}) > 3:
                for y, x in celda:
                    if g[y][x] in "3I":
                        g[y][x] = "2" if g[y][x] == "3" else "1"
                if len({g[y][x] for y, x in celda} - {"."}) > 3:
                    for y, x in celda:
                        if g[y][x] == "C":
                            g[y][x] = "1"
                    break
    return g


def colores_cabeza(fase, aturdida, boca):
    """Color de cada carácter (el ojo cambia de color en la fase 3)."""
    return {"1": PIEDRA[0], "I": PIEDRA[0], "2": PIEDRA[1], "3": PIEDRA[2],
            "E": 0xFB8 if fase >= 2 else 0x7F9, "F": 0xEDB, "R": 0xD24, "C": 0xF73}


def pinta_cabeza(img, x0, y0, g, pal, flip=False, flash=False, z=1):
    for y in range(24):
        for x in range(32):
            ch = g[y][x]
            if ch == ".":
                continue
            rgb = pal[ch]
            if flash:
                rgb = 0xFFF if ch != "1" else 0xBBB
            xx = x0 + (31 - x if flip else x) * z
            for dy in range(z):
                for dx in range(z):
                    pm.pon(img, xx + dx, y0 + y * z + dy, rgb)


# --- Segmento de cuerpo: 8x8 al doble --------------------------------------
def segmento():
    g = [[0] * 8 for _ in range(8)]
    for y in range(8):
        for x in range(8):
            d = math.hypot(x - 3.5, y - 3.5)
            if d <= 3.9:
                luz = (x - 3.5) * -.6 + (y - 3.5) * -.8
                g[y][x] = 1 if d > 3.2 else (3 if luz > 1.6 else (1 if luz < -1.8 else 2))
    for y in range(8):                                  # banda de oro del segmento
        if g[y][3]:
            g[y][3] = 6
    return g


def pinta_segmento(img, cx, cy, fase=0):
    g = segmento()
    pal = PIEDRA
    for y in range(8):
        for x in range(8):
            v = g[y][x]
            if not v:
                continue
            rgb = (0xF73 if fase >= 1 else 0xFD7) if v == 6 else pal[v - 1]
            for dy in (0, 1):
                for dx in (0, 1):
                    pm.pon(img, cx - 8 + x * 2 + dx, cy - 8 + y * 2 + dy, rgb)


# --- Hoja de poses ----------------------------------------------------------
def rejilla(img, x0, y0, filas=3, cols=4):
    for r in range(filas + 1):
        for x in range(cols * 8 + 1):
            pm.pon_libre(img, x0 + x, y0 + r * 8, 0x6A8) if x % 2 == 0 else None
    for c in range(cols + 1):
        for y in range(filas * 8 + 1):
            pm.pon_libre(img, x0 + c * 8, y0 + y, 0x6A8) if y % 2 == 0 else None


def etiqueta(img, x, y, s, v=0xEDB):
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for xx, cc in enumerate(f):
                if cc != ".":
                    pm.pon_libre(img, x + k * 8 + xx, y + r, v)


def hoja(ruta):
    h = 244
    img = [[gfx.rgb(0x011)] * W for _ in range(h)]
    poses = (("REPOSO", 0, 0, False), ("ATAQUE", 5, 0, False), ("ATURDIDA", 2, 0, True))
    for i, (n, boca, fase, at) in enumerate(poses):
        x0 = 4 + i * 104
        etiqueta(img, x0, 4, n)
        g = cabeza(boca, fase, at)
        pinta_cabeza(img, x0 + 12, 20, g, colores_cabeza(fase, at, boca), z=2)
        pinta_cabeza(img, x0 + 36, 74, g, colores_cabeza(fase, at, boca))      # tamaño real
        if i == 0:
            rejilla(img, x0 + 36, 74)
    for i, (n, fase) in enumerate((("ENTERA", 0), ("GRIETAS", 1), ("ROTA", 2))):
        x0 = 4 + i * 104
        etiqueta(img, x0, 108, n)
        g = cabeza(5, fase, False)
        pinta_cabeza(img, x0 + 12, 124, g, colores_cabeza(fase, False, 5), z=2)
    etiqueta(img, 4, 180, "CUERPO")
    for k in range(5):
        pinta_segmento(img, 90 + k * 14, 192, 0 if k < 4 else 1)
    pinta_segmento(img, 190, 192, 0)
    etiqueta(img, 4, 214, "20 SPRITES: 12 CAB + 8 CUERPO", 0xEDB)
    etiqueta(img, 4, 226, "CUERPO = 1 SPRITE X2 (SCALE2X)", 0xBBB)
    gfx.png(ruta, img, 3)


# --- Combate en el santuario ------------------------------------------------
SUELO = 160
POZA_X0, POZA_X1 = 176, 240                      # la poza de la que sale
PIE = (208, 186)                                  # base del cuerpo en la poza


def yara_dibuja(img, x0, y0, frame, flip=False):
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith(("y Y_", "s YR_")):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    cfg = [l for l in s if l.startswith("f %s " % frame)][0].split()
    ids, dy = cfg[4:12], int(cfg[2])
    pal = [0, 0xC42, 0x821, 0xE86]
    for ty in range(4):
        for tx in range(2):
            for r, f in enumerate(pats[int(ids[ty * 2 + tx])]):
                for x, ch in enumerate(f):
                    if ch not in ".0":
                        xx = x0 + (15 - (tx * 8 + x) if flip else tx * 8 + x)
                        pm.pon_libre(img, xx, y0 + dy + ty * 8 + r, pal[int(ch)])


def trayecto(t):
    """Posición (x, y) de la cabeza, boca, aturdida y flash por cuadro t (0-47)."""
    if t < 8:                                       # acecha
        return 140 + int(3 * math.sin(t)), 78 + int(2 * math.sin(t * .8)), 0, False, False
    if t < 14:                                      # se echa atrás
        k = (t - 8) / 6
        return 140 + int(30 * k), 78 - int(8 * k), 2 + int(3 * k), False, False
    if t < 18:                                      # embiste
        k = (t - 14) / 4
        return int(170 - 106 * k), int(70 + 66 * k * k), 6, False, False
    if t < 36:                                      # clavada, aturdida
        return 64, SUELO - 24, 2, True, t in (28, 29)
    k = (t - 36) / 12                               # se retira
    return int(64 + 76 * k), int(136 - 58 * k), 1, False, False


def cuerpo(cuello, n=8):
    """n posiciones a lo largo de una curva desde la poza hasta el cuello."""
    p0, p2 = PIE, cuello
    ctrl = (p0[0] + 4, min(p0[1], p2[1]) - 40 + abs(p2[0] - p0[0]) * .15)
    pts = []
    for k in range(n):
        t = .08 + .92 * k / (n - 1)
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t * t * p2[1]
        pts.append((int(x), int(y)))
    return pts


def escena(t):
    img = pm.lienzo()
    pm.lejos(img, 0)
    pm.medio(img, 0)
    pm.techo(img, 0)
    pm.haz(img, 60, 22, t * .4)
    pm.haz(img, 250, 18, t * .4 + 2, 6)
    for x in range(0, W, 16):                    # suelo del santuario con la poza
        if POZA_X0 <= x < POZA_X1:
            continue
        for fila in range(2):
            pm.sillar(img, x, SUELO + fila * 16, musgo=(fila == 0), seed=x // 16 * 5 + fila)
    pm.ruina_sumergida(img, 190, 0)
    pm.agua(img, 184, t * .5, 0)
    # la poza entre los bordes del suelo: agua más alta, hasta el nivel del suelo
    for y in range(SUELO + 10, 184):
        for x in range(POZA_X0, POZA_X1):
            pm.pon_libre(img, x, y, pm.PAL["agua"][0 if (x + y) % 4 else 1])
    for x in range(POZA_X0, POZA_X1):
        pm.pon_libre(img, x, SUELO + 10, pm.PAL["espuma"][2])
    # Yara
    hx, hy, boca, aturd, flash = trayecto(t)
    yx = 24
    frame = "QUIETA%d_L" % (t // 3 % 8 + 1)
    yy = SUELO - 32
    if 13 <= t < 20:                                # salta para esquivar la embestida
        k = (t - 13) / 6
        yy -= int(math.sin(k * math.pi) * 34)
        frame = "SJ%d_L" % (1 + int(min(5, k * 6)))
    if 20 <= t < 31:                                # avanza y hiere a la cabeza
        k = min(1, (t - 20) / 6)
        yx = 24 + int(30 * k)
        frame = "CAMINA%d_L" % (t % 8 + 1) if t < 26 else "QUIETA1_L"
    if 31 <= t < 40:                                # retrocede
        yx = 54 - int(30 * (t - 31) / 9)
        frame = "CAMINA%d_L" % (t % 8 + 1)
    yara_dibuja(img, yx, yy, frame)
    # el cuerpo de la Serpiente: del suelo de la poza al cuello
    fase = 1 if t >= 30 else 0
    cu = cuerpo((hx + 28, hy + 14))
    for (cx, cy) in cu:
        pinta_segmento(img, cx, cy, fase)
    g = cabeza(boca, fase, aturd)
    pinta_cabeza(img, hx, hy, g, colores_cabeza(fase, aturd, boca), flash=flash)
    if aturd:                                        # estrellitas como las del Cazador
        for k in range(3):
            a = t * .5 + k * 2.1
            pm.pon_libre(img, int(hx + 14 + 9 * math.cos(a)), int(hy - 6 + 3 * math.sin(a)), 0xFD7)
    if t in (18, 19):                                # polvo y grieta del impacto
        for k in range(10):
            pm.pon_libre(img, hx + 6 + k * 3 - (t - 18) * 2, SUELO - 2 - k % 3 * 2, 0xBBB)
    if t in (28, 29):                                # chispa del golpe de lanza
        for k in range(8):
            a = k * math.pi / 4
            pm.pon_libre(img, int(hx + 28 + 5 * math.cos(a)), int(hy + 4 + 5 * math.sin(a)), 0xFFF)
    pm.hud(img, nivel="TEMPLO 2-5")
    # barra de vida del jefe (8 segmentos) como la del Cazador: columnas 22-29
    vida = 8 if t < 29 else 6
    for k in range(8):
        pm.rect(img, 22 * 8 + k * 8 + 1, 17, 22 * 8 + k * 8 + 7, 22, 0xC32 if k < vida else 0x321)
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hoja(os.path.join(carpeta, "jefe_hoja.png"))
    gfx.png(os.path.join(carpeta, "jefe_combate.png"), escena(20), 3)
    animar.gif(os.path.join(carpeta, "jefe_combate.gif"),
               [animar.escala(escena(t), 2) for t in range(48)], 100)
    print("listo")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2")
