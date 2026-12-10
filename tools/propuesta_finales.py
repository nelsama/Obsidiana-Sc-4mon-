"""Propuesta: finales de nivel con sentido en la historia (2026-12-05), en lugar
del pórtico de ruinas. No se usa en el build.

Uso: python tools/propuesta_finales.py carpeta

El final ocupa las mismas casillas que el pórtico (3x3 metatiles: la salida
sigue siendo su centro, donde Yara entra en la oscuridad). Cada nivel añade
algo de la persecución y una frase en pantalla:
  1-1  un sendero que se abre en la maleza, un casco del imperio tirado y
       las huellas de los soldados;
  1-4  el mismo sendero, una canoa del imperio varada y una hoguera que aún
       humea.
Tiles de 8x8 con una paleta cada uno, como en la placa (con las paletas de
fondo 4-7 de la placa nueva); la selva y el suelo, los tiles del juego.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402  (la fuente de la placa)
import nivel  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")
# Paletas de fondo nuevas (placa 8+8): colores 1-3
F_BRONCE = [0x210, 0x853, 0xDB6]          # casco, adornos de la canoa
F_HUMO = [0x211, 0x433, 0x766]
F_FUEGO = [0x410, 0xD40, 0xFD6]
F_AGUA = [0x123, 0x245, 0x7BD]            # agua del 1-4 (f3 azul) y su reflejo
MAS = {4: F_BRONCE, 5: F_HUMO, 6: F_FUEGO, 7: F_AGUA}
rnd = random.Random(5)


def color(p, v):
    if p in MAS:
        return gfx.rgb(MAS[p][v - 1])
    return gfx.rgb(PAL[p * 4 + v])


class Lienzo:
    """Píxeles por capas con su paleta; al final, una paleta por baldosa (la
    de la capa que más ocupa) y el resto de sus píxeles, en silueta."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.v = [[0] * w for _ in range(h)]
        self.p = [[None] * w for _ in range(h)]

    def pon(self, x, y, v, p):
        if 0 <= x < self.w and 0 <= y < self.h and v:
            self.v[y][x], self.p[y][x] = v, p

    def baldosas(self):
        for ty in range(self.h // 8):
            for tx in range(self.w // 8):
                cuenta = {}
                for y in range(ty * 8, ty * 8 + 8):
                    for x in range(tx * 8, tx * 8 + 8):
                        if self.p[y][x] is not None:
                            cuenta[self.p[y][x]] = cuenta.get(self.p[y][x], 0) + 1
                if not cuenta:
                    continue
                pal = max(cuenta, key=cuenta.get)
                for y in range(ty * 8, ty * 8 + 8):
                    for x in range(tx * 8, tx * 8 + 8):
                        if self.p[y][x] is not None and self.p[y][x] != pal:
                            self.v[y][x], self.p[y][x] = 1, pal     # silueta


def sendero(L, x0, y0):
    """48x48: la boca de un sendero en la maleza: matas de hojas en arco,
    dos troncos con raíces y la oscuridad del camino, que se pierde dentro."""
    cx, cy = x0 + 24, y0 + 33
    r = random.Random(11)
    matas = []                                    # matas de hojas a lo largo del arco
    for k in range(16):
        a = math.pi * (k / 15.0)
        matas.append((cx - 19 * math.cos(a) + r.uniform(-2, 2),
                      cy - 25 * math.sin(a) + r.uniform(-2, 2), r.uniform(5, 8)))
    for mx, my, mr in matas:
        for y in range(int(my - mr), int(my + mr) + 1):
            for x in range(int(mx - mr), int(mx + mr) + 1):
                d = math.hypot(x - mx, y - my)
                if d > mr or not (x0 <= x < x0 + 48 and y0 <= y < y0 + 48):
                    continue
                if ((x - cx) / 12.0) ** 2 + ((y - cy) / 21.0) ** 2 <= 1:
                    continue                      # el hueco del camino
                luz = (x - mx) + (y - my) < -mr * 0.4  # luz de arriba a la izquierda
                v = 3 if luz and (x + y) % 2 else (1 if d > mr - 1.2 else 2)
                L.pon(x, y, v, 1)
    for tx, ancho in ((x0 + 1, 7), (x0 + 40, 7)):  # troncos con raíces
        for y in range(y0 + 16, y0 + 48):
            pie = max(0, y - (y0 + 40))           # las raíces se abren abajo
            for dx in range(-pie, ancho + pie):
                if dx < -pie or (dx < 0 and (y + dx) % 2):
                    continue
                v = 1 if dx in (-pie, ancho + pie - 1) else (3 if dx == 2 else 2)
                if (y * 3 + dx) % 7 == 0:
                    v = 1
                L.pon(tx + dx, y, v, 0)
    for lx, largo in ((x0 + 15, 12), (x0 + 31, 9), (x0 + 23, 5)):   # lianas
        for y in range(y0 + 12, y0 + 12 + largo):
            L.pon(lx + (1 if (y // 3) % 2 else 0), y, 2, 1)
    for y in range(y0 + 12, y0 + 48):             # dentro: hojas en penumbra que se apagan
        for x in range(x0 + 12, x0 + 36):
            if L.p[y][x] is not None:
                continue
            d = abs(x - cx) / 12.0
            if d > 0.55 and (x * 3 + y * 5) % 4 == 0:
                L.pon(x, y, 1, 1)


def casco(L, x0, y0):
    """Casco corintio de bronce caído de lado (16x10): calota, rendija de los
    ojos y las carrilleras."""
    g = ["....1111111.....",
         "...123333321....",
         "..12333333321...",
         "..123322222221..",
         "..1231111111....",
         "..12311.1221....",
         "..1231..12321...",
         "..1221..1221....",
         "...111...11.....",
         "................"]
    for y, f in enumerate(g):
        for x, c in enumerate(f):
            if c != ".":
                L.pon(x0 + x, y0 + y, int(c), 4)


def huellas(L, x0, x1, y):
    """Huellas de sandalia en la tierra, hacia el sendero."""
    x = x0
    k = 0
    while x < x1:
        for dx in range(4):
            L.pon(x + dx, y + (k % 2) * 2, 1, 0)
            L.pon(x + dx, y + 1 + (k % 2) * 2, 1, 0)
        x += 8
        k += 1


def estandarte(L, x0, y0):
    """Asta con el estandarte rojo de los soldados, roto (16x40)."""
    for y in range(40):
        L.pon(x0 + 1, y0 + y, 2, 0)
        L.pon(x0 + 2, y0 + y, 3 if y % 7 else 1, 0)
    for dx, dy in ((0, 0), (1, 0), (2, 0), (3, 0), (1, -1), (2, -1), (2, -2)):
        L.pon(x0 + dx, y0 + dy, 3, 4)               # la punta de bronce
    for y in range(2, 14):                          # la tela, desgarrada abajo
        largo = 12 - (3 if y % 5 == 0 else 0) - (y - 2) // 3 * (1 if y > 8 else 0)
        for x in range(3, 3 + largo):
            if y > 9 and (x + y) % 4 == 0:
                continue                            # jirones
            v = 3 if y in (2, 3) else (1 if x == 3 or y == 13 else 2)
            L.pon(x0 + x, y0 + y, v, 2)
    for dx in range(4):                             # el signo pintado en la tela
        L.pon(x0 + 6 + dx, y0 + 6, 3, 2)
    L.pon(x0 + 7, y0 + 5, 3, 2)
    L.pon(x0 + 7, y0 + 7, 3, 2)


def antorcha(L, x0, y0, fase=0, humo=True):
    """Antorcha clavada en el suelo, todavía encendida (8x24)."""
    for y in range(8, 24):
        L.pon(x0 + 3, y0 + y, 2, 0)
        L.pon(x0 + 4, y0 + y, 3 if y % 6 else 1, 0)
    for y in range(0, 9):                           # llama
        ancho = 3 - abs(y - 5) // 2
        for dx in range(-ancho, ancho + 1):
            v = 3 if y > 4 and abs(dx) <= 1 else (2 if y > 1 else 1)
            L.pon(x0 + 4 + dx + (1 if (y + fase) % 3 == 0 and y < 3 else 0), y0 + y, v, 6)
    for k in range(4 if humo else 0):               # un hilo de humo
        L.pon(x0 + 4 + (k + fase) % 3 - 1, y0 - 2 - k * 3, 2, 5)


def puerta(L, x0, y0, fase=0):
    """La gran puerta de los tres sellos, abierta (48x48): el marco de piedra
    del pórtico (bloque T_PORTAL de gfx/fondo/tiles.txt), las dos hojas hundidas
    en las jambas y, por el hueco, el río de noche y la otra orilla."""
    lineas = open("gfx/fondo/tiles.txt", encoding="utf-8").read().splitlines()
    i = next(k for k, l in enumerate(lineas) if l.startswith("b T_PORTAL"))
    g = [list(l.strip()) for l in lineas[i + 1:i + 49]]
    for y in range(48):
        for x in range(48):
            c = g[y][x]
            en_hueco = 14 <= x <= 33 and 14 <= y <= 47
            if c != "." and not en_hueco:
                L.pon(x0 + x, y0 + y, int(c), 2)
    for lado in (14, 30):                           # las hojas, abiertas hacia las jambas
        for y in range(14, 44):
            for dx in range(4):
                v = 1 if dx in (0, 3) else 2
                if y in (20, 30, 40):
                    v = 1
                L.pon(x0 + lado + dx, y0 + y, v, 2)
        for y in (24, 34):
            L.pon(x0 + lado + 1, y0 + y, 3, 2)
            L.pon(x0 + lado + 2, y0 + y, 3, 2)
    for y in range(14, 44):                         # el río al fondo
        for x in range(18, 30):
            if y < 24:                              # la otra orilla, en silueta
                alto = 20 - int(2.5 * math.sin(x * 0.9))
                if y >= alto:
                    L.pon(x0 + x, y0 + y, 1, 7)
            elif y < 28:                            # el cielo bajo del horizonte
                L.pon(x0 + x, y0 + y, 2 if (x + y) % 3 else 1, 7)
            else:                                   # agua con olas que corren
                v = 3 if (x * 2 + y * 3 + fase * 3) % 11 < 2 else (2 if (x + y) % 3 else 1)
                L.pon(x0 + x, y0 + y, v, 7)
    for x in range(18, 30):                         # reflejo de la luna
        if 6 <= x - 18 <= 8:
            L.pon(x0 + x, y0 + 31 + (x + fase) % 2, 3, 7)


def canoa(L, x0, y0):
    """Canoa del imperio varada (40x12): madera oscura y un ojo de bronce."""
    for y in range(12):
        for x in range(40):
            fondo_y = 11 - int(4 * (1 - ((x - 20) / 20.0) ** 2))
            arriba = 3 + (2 if x < 4 or x > 35 else 0)
            if arriba <= y <= fondo_y:
                v = 1 if y in (arriba, fondo_y) else (3 if y == arriba + 1 else 2)
                L.pon(x0 + x, y0 + y, v, 0)
    for dx, dy, v in ((33, 5, 3), (34, 5, 3), (33, 6, 1), (34, 6, 3), (32, 6, 3), (35, 6, 3)):
        L.pon(x0 + dx, y0 + dy, v, 4)              # el ojo pintado en la proa
    for x in range(6, 30, 5):                       # remo apoyado
        pass
    for y in range(0, 10):
        L.pon(x0 + 12 + y // 2, y0 - 6 + y, 2, 0)


def hoguera(L, x0, y0, fase=0):
    """Hoguera apagándose (16x8) y su humo subiendo (columna de 16x40)."""
    for x in range(16):
        y = 6 + (1 if x % 5 == 0 else 0)
        L.pon(x0 + x, y0 + y, 1, 0)
        L.pon(x0 + x, y0 + y + 1, 2 if x % 3 else 1, 0)
    for x in (5, 7, 9, 10):
        L.pon(x0 + x, y0 + 5, 2 + (x + fase) % 2, 6)  # brasas
    for k in range(10):                             # humo
        yy = y0 - 4 - k * 4
        xx = x0 + 6 + int(3 * math.sin(k * 0.8 + fase))
        r = 2 + k // 3
        for y in range(yy - r, yy + r):
            for x in range(xx - r, xx + r):
                if (x - xx) ** 2 + (y - yy) ** 2 <= r * r and (x + y + k) % 3:
                    L.pon(x, y, 3 if k < 3 else (2 if k < 7 else 1), 5)


def selva(ruta_nivel, cols, sin_portico=True):
    """Las últimas 'cols' columnas del nivel (filas 3-12) con los tiles del
    juego; devuelve la imagen y la columna del pórtico (E) en ella."""
    b, _ = gfx.lee_tiles("gfx/fondo/tiles.txt")
    tiles, sim = {}, {}
    for tipo, nombre, idx, a, h, filas, pals in b:
        sim[nombre] = idx
        for ty in range(h):
            for tx in range(a):
                tiles[idx + ty * a + tx] = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
    mts = nivel.lee_metatiles("gfx/fondo/metatiles.txt", sim)
    ind = {nn: k for k, (nn, *_r) in enumerate(mts)}

    class Ind(dict):                              # (los metatiles del río: vacíos)
        def __missing__(self, k):
            return 0
    ancho, ini, m, en = nivel.construye(ruta_nivel, Ind(ind))
    filas_txt = [l.rstrip("\n") for l in open(ruta_nivel, encoding="utf-8")
                 if l.strip() and not l.startswith(";")]
    c0 = ancho - cols
    ce = filas_txt[8].index("E") - c0
    W, H = cols * 16, 10 * 16
    img = [[gfx.rgb(PAL[15])] * W for _ in range(H)]
    for r in range(3, 13):
        for c in range(cols):
            cc = c0 + c
            if sin_portico:
                while filas_txt[r][cc] == "E":          # el fondo de al lado
                    cc -= 1
            nombre, val, pl, prop = mts[m[r][cc]]
            for k in range(4):
                if val[k] and val[k] in tiles:
                    p = (pl >> (2 * k)) & 3
                    for y, f in enumerate(tiles[val[k]]):
                        for x, ch in enumerate(f):
                            if ch not in ".0":
                                img[(r - 3) * 16 + (k >> 1) * 8 + y][c * 16 + (k & 1) * 8 + x] = \
                                    gfx.rgb(PAL[p * 4 + int(ch)])
    return img, ce


def yara(img, x0, y0, frame="QUIETA1_L"):
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("y Y_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    c = [l for l in s if l.startswith("f %s " % frame)][0].split()
    ids, m, dy = c[4:12], int(c[12]), int(c[2])
    for ty in range(4):
        for tx in range(2):
            pal = [0, 0xC42, 0x821, 0xE86] if m >> (ty * 2 + tx) & 1 else [0, 0x310, 0xA53, 0xE86]
            for r, f in enumerate(pats[int(ids[ty * 2 + tx])]):
                for x, ch in enumerate(f):
                    if ch not in ".0":
                        img[y0 + dy + ty * 8 + r][x0 + tx * 8 + x] = gfx.rgb(pal[int(ch)])


def texto(img, s, y):
    x0 = (len(img[0]) - 8 * len(s)) // 2
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for x, c in enumerate(f):
                if c != ".":
                    img[y + r][x0 + k * 8 + x] = gfx.rgb(0xEDB)


def escena(ruta_nivel, que, frase, fase=0, con_texto=True, yara_x=None):
    COLS = 18
    img, ce = selva(ruta_nivel, COLS)
    L = Lienzo(COLS * 16, 10 * 16)
    px, py = ce * 16, (8 - 3) * 16                  # el pórtico: filas 8-10
    suelo = (11 - 3) * 16
    if que == "1-3":
        puerta(L, px, py, fase)
    else:
        sendero(L, px, py)
    if que == "1-1":
        casco(L, px - 40, suelo - 9)
        huellas(L, px - 70, px + 12, suelo + 3)
    elif que == "1-2":
        estandarte(L, px - 52, suelo - 40)
        antorcha(L, px - 30, suelo - 24, fase)
        huellas(L, px - 80, px + 12, suelo + 3)
    elif que == "1-3":
        pass
    else:
        canoa(L, px - 110, suelo - 12)
        hoguera(L, px - 48, suelo - 8, fase)
        huellas(L, px - 30, px + 12, suelo + 3)
    L.baldosas()
    for y in range(L.h):
        for x in range(L.w):
            if L.v[y][x]:
                img[y][x] = color(L.p[y][x], L.v[y][x])
    yara(img, yara_x if yara_x is not None else px - 22, suelo - 32)
    if con_texto:
        texto(img, frase, 12)
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    finales = (("1-1", "niveles/w1l1.txt", "LAS PISADAS SE ADENTRAN EN LA SELVA"),
               ("1-2", "niveles/w1l2.txt", "PASARON POR AQUI HACE POCO"),
               ("1-3", "niveles/w1l3.txt", "TRAS LA PUERTA, EL RUMOR DEL RIO"),
               ("1-4", "niveles/w1l4.txt", "HUMO RIO ARRIBA: EL CAMPAMENTO"))
    for que, ruta, frase in finales:
        gfx.png(os.path.join(carpeta, "final_%s.png" % que), escena(ruta, que, frase), 3)
        img_antes, _ = selva(ruta, 18, sin_portico=False)
        yara(img_antes, 18 * 16 - 7 * 16 - 22, (11 - 3) * 16 - 32)
        texto(img_antes, "SELVA SUPERADA", 12)
        gfx.png(os.path.join(carpeta, "final_%s_antes.png" % que), img_antes, 3)
        # Yara llega y entra en el sendero
        imgs = []
        img0, ce = selva(ruta, 18)
        for k in range(14):
            x = 40 + k * 8
            fin = x >= ce * 16 + 16
            img = escena(ruta, que, frase, fase=k, con_texto=fin, yara_x=None if fin else x)
            imgs.append(animar.escala(img, 2))
        animar.gif(os.path.join(carpeta, "final_%s.gif" % que), imgs, 160)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/finales")
