"""La historia del comienzo (antes del mapa, en una partida nueva): páginas
de 40x30 con una ilustración arriba y el texto abajo. Cada página trae sus
tiles y paletas (H1.CHR...) y su pantalla (H1.PAN...), en los formatos de
tools/menu.py.

Uso: python tools/historia.py [carpeta_vistas]

La fuente de la placa no tiene tildes: á é í ó ú ñ ¡ ¿ son tiles propios
(la letra de la fuente con su tilde en las dos filas de arriba, libres).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import menu  # noqa: E402

FONDO = 0x011
COL_TXT, FILA_TXT = 3, 16

PAGINAS = [
    ["Llegaron por el río, de noche, con",
     "máscaras de bronce y antorchas.",
     "Al amanecer, la aldea de las",
     "amazonas era ceniza."],
    ["Se llevaron la Lanza de Obsidiana,",
     "la piedra negra que su pueblo",
     "guardaba desde antes de los reyes.",
     "Nadie quedó en pie para impedirlo."],
    ["Sólo una sobrevivió: Yara, la última",
     "de las amazonas. Con una azagaya y",
     "la furia de los suyos, siguió su",
     "rastro río arriba, hacia el volcán."],
]

TILDES = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n", "¡": "!", "¿": "?"}


def glifo(ch):
    """Letra con tilde a partir de la fuente de la placa."""
    base = [list(f) for f in menu.letra(TILDES[ch])]
    if ch in "¡¿":                               # la de abrir: la misma, al revés
        return ["".join(f) for f in base[6::-1]] + [base[7] and "........"]
    if ch == "ñ":
        base[0] = list(".3.33...")
        base[1] = list("33.3....")
    else:
        base[0] = list("....33..")
        base[1] = list("...33...")
    if ch == "í":                                # la i pierde su punto
        base[1] = list("...33...")
        base[2] = list("........")
    return ["".join(f) for f in base]


class Pagina:
    def __init__(self, pal):
        self.pal = pal                           # 4 paletas de 3 (la 3: 2 + fondo)
        self.T = {}                              # nombre -> filas
        self.p = [[None] * 40 for _ in range(30)]
        self.anim = []                          # (primer tile, fases, frames)
        self.color = None                        # (entrada de paleta, 16 colores)
        self.juntados = []                       # píxeles cambiados al juntar tiles

    def tile(self, nombre, filas):
        assert len(filas) == 8 and all(len(f) == 8 for f in filas), nombre
        self.T[nombre] = [f.replace(".", "0") for f in filas]

    def pon(self, f, c, nombre, pal):
        if 0 <= f < 30 and 0 <= c < 40:
            self.p[f][c] = (nombre, pal)

    def bitmap(self, nombre, filas, f0, c0, pal):
        """Un dibujo de varios tiles; los vacíos no se ponen."""
        h, w = len(filas) // 8, len(filas[0]) // 8
        for ty in range(h):
            for tx in range(w):
                t = [r[tx * 8:tx * 8 + 8] for r in filas[ty * 8:ty * 8 + 8]]
                if all(set(r) <= set(".0") for r in t):
                    continue
                n = "%s_%d_%d" % (nombre, ty, tx)
                self.tile(n, t)
                self.pon(f0 + ty, c0 + tx, n, pal)

    def texto(self, lineas):
        for k, l in enumerate(lineas):
            for i, ch in enumerate(l):
                if ch in TILDES:
                    self.tile("T_" + ch, glifo(ch))
                    self.pon(FILA_TXT + 2 * k, COL_TXT + i, "T_" + ch, 2)
                elif ch != " ":
                    self.pon(FILA_TXT + 2 * k, COL_TXT + i, "@" + ch, 2)
        self.pon(27, 35, "@F", 2)
        for i, ch in enumerate("FIRE"):
            self.pon(27, 34 + i, "@" + ch, 2)

    # --- archivos
    def indices(self):
        return {n: 128 + k for k, n in enumerate(self.T)}

    def chr_(self):
        idx = self.indices()
        assert len(idx) <= 128, len(idx)
        out = b"".join(bytes([0, k] + gfx.planos(self.T[n])) for n, k in idx.items())
        out += bytes([255])
        for p in range(4):
            for c in range(3):
                if p == 3 and c == 2:
                    continue
                v = self.pal[p][c]
                out += bytes([p * 4 + c + 1, v & 255, v >> 8])
        return out + bytes([15, FONDO & 255, FONDO >> 8]) + gfx.paletas_sprite() + bytes([255])

    def pan(self):
        idx = self.indices()
        t, pal = [], [0] * 300
        for f in range(30):
            for c in range(40):
                k = f * 40 + c
                if not self.p[f][c]:
                    t.append(0x20)
                    continue
                n, pa = self.p[f][c]
                t.append(ord(n[1]) if n[0] == "@" else idx[n])
                pal[k >> 2] |= pa << (2 * (k & 3))
        return bytes(t + pal)

    def vista(self, ruta, yara=None):
        img = [[gfx.rgb(FONDO)] * 320 for _ in range(240)]
        for f in range(30):
            for c in range(40):
                if not self.p[f][c]:
                    continue
                n, pa = self.p[f][c]
                filas = menu.letra(n[1]) if n[0] == "@" else self.T[n]
                for y in range(8):
                    for x in range(8):
                        v = int(filas[y][x].replace(".", "0"))
                        if v:
                            col = FONDO if (pa == 3 and v == 3) else self.pal[pa][v - 1]
                            img[f * 8 + y][c * 8 + x] = gfx.rgb(col)
        if yara:
            x0, y0 = yara
            g = menu.yara_lanza()
            for y in range(32):
                for x in range(16):
                    if g[y][x] != ".":
                        img[y0 + y][x0 + x] = gfx.rgb([0x310, 0xA53, 0xE86][int(g[y][x]) - 1])
        gfx.png(ruta, img, 2)


# ---------------------------------------------------------------- dibujos
def lienzo(w, h):
    return [["."] * w for _ in range(h)]


def a_filas(g):
    return ["".join(f) for f in g]


def pagina1():
    """La aldea ardiendo de noche. Todo en la paleta 1 (silueta, rojo oscuro,
    naranja) para que nada lleve recuadro: el resplandor es una banda de
    tiles que se repiten, las chozas dos modelos con el resplandor detrás y
    las llamas, en sus techos, se animan (tiles de la llama, 4 fases)."""
    pg = Pagina([[0x301, 0xC41, 0xFC6],
                 [0x102, 0x601, 0xE62],          # 1 silueta, rojo, naranja
                 [0x211, 0xA86, 0xEDB],          # 2 texto
                 [0x102, 0x213, FONDO]])
    F0, F1 = 3, 13                               # filas del cuadro
    H = (F1 - F0) * 8

    def fondo(x, y):                             # y en px desde F0: degradado
        k = y / H                                # punteado hacia el horizonte
        x %= 8                                   # (periodos de 2, 4 y 8: la
        if k < 0.35:                             # banda es un tile repetido)
            return "2" if (x + 2 * y) % 8 == 0 and k > 0.15 else "."
        if k < 0.6:
            return "2" if (x + y) % 2 == 0 else "."
        if k < 0.8:
            return "2" if (x + y) % 4 else "3"
        return "3" if (x + y) % 2 else "2"

    for f in range(F0, F1):
        n = "FONDO%d" % f
        pg.tile(n, ["".join(fondo(x, (f - F0) * 8 + y) for x in range(8)) for y in range(8)])
        for c in range(40):
            pg.pon(f, c, n, 1)

    def llama(x, y, fase, alto, cx):
        """¿Pixel de llama? (y desde la base hacia arriba)."""
        ancho = (alto - y) * 0.35 + 1.2 * math.sin((y + fase * 2) * 1.1)
        return abs(x - cx - 1.2 * math.sin(y * 0.6 + fase * 1.5)) < ancho

    def choza(ancho, at, ap, fase):
        w = (ancho + 7) // 8 * 8 + 16
        h = at + ap + 16                         # 16 px de llama sobre el techo
        h8 = (h + 7) // 8 * 8                    # alineada a filas de tile
        f0 = F1 * 8 - h8
        g = []
        for y in range(h8):
            fila = []
            for x in range(w):
                yy = y - 16 - (h8 - h)
                cx = w / 2 - 0.5
                if yy >= 0 and yy < at:
                    dentro = abs(x - cx) <= (ancho / 2) * (yy / at) + 1
                elif yy >= at:
                    dentro = abs(x - cx) <= ancho / 2 - 3 and not (yy > at + ap - 9 and abs(x - cx) < 2.5)
                else:
                    dentro = False
                if dentro:
                    fila.append("1")
                elif yy < 4 and llama(x, 3 - yy + 0, fase, 20, cx):
                    fila.append("3" if (x + y) % 3 else "2")
                else:
                    fila.append(fondo(x, f0 + y - F0 * 8))
            g.append("".join(fila))
        return g, f0 // 8

    # 4 fases de cada choza; los tiles que cambian (las llamas) van primero,
    # seguidos desde el 128, y se animan (video.s, vid_anim)
    cambian, modelos = [], []
    for nombre, ancho, at, ap, cols in (("CHOZA_A", 40, 20, 14, (1, 25)),
                                        ("CHOZA_B", 30, 14, 10, (10, 33))):
        gs = [choza(ancho, at, ap, fase)[0] for fase in range(4)]
        f = choza(ancho, at, ap, 0)[1]
        for ty in range(len(gs[0]) // 8):
            for tx in range(len(gs[0][0]) // 8):
                t = [[r[tx * 8:tx * 8 + 8] for r in gp[ty * 8:ty * 8 + 8]] for gp in gs]
                if any(t[k] != t[0] for k in range(4)):
                    cambian.append(("%s_%d_%d" % (nombre, ty, tx), t))
        modelos.append((nombre, gs[0], f, cols))
    for n, t in cambian:
        pg.tile(n, t[0])
    for nombre, g, f, cols in modelos:
        for c in cols:
            pg.bitmap(nombre, g, f, c, 1)
    if cambian:
        pg.anim = [(cambian[0][0], [sum((t[p] for n, t in cambian), []) for p in range(4)], 8)]
    pg.texto(PAGINAS[0])
    return pg, None


def pagina2():
    """La Lanza de Obsidiana y una máscara de bronce. La lanza cruza la
    pantalla: asta de madera con veta, atadura de cuero y una hoja de
    obsidiana tallada a golpes (lascas con el canto brillante)."""
    pg = Pagina([[0x420, 0x963, 0xEB7],          # 0 bronce
                 [0x103, 0x52A, 0xCAF],          # 1 obsidiana
                 [0x310, 0x853, 0xDB8],          # 2 madera y cuero (y texto)
                 [0x102, 0x213, FONDO]])
    pg.pal[2][2] = 0xEDB                         # (el 3 de la paleta 2 es el texto)
    rnd = random.Random(11)
    W, H = 288, 32
    asta = lienzo(W, H)
    hoja = lienzo(W, H)
    cy = 16
    for x in range(0, 196):                      # asta: 4 px, con veta
        for dy in range(-2, 2):
            y = cy + dy
            asta[y][x] = "3" if dy == -2 else ("1" if dy == 1 else ("2" if (x * 3 + dy) % 11 else "1"))
    for x in range(184, 204):                    # atadura de cuero en espiral
        for dy in range(-4, 4):
            y = cy + dy
            asta[y][x] = "1" if (x + dy) % 4 == 0 else ("2" if dy > -3 else "3")
    for x in range(204, 286):                    # hoja de laurel
        k = (x - 204) / 82
        ancho = 13 * math.sin(math.pi * min(1.0, k * 1.15)) * (1 - 0.45 * k) + 1.2
        for y in range(H):
            d = y - cy + 0.5
            if abs(d) <= ancho:
                hoja[y][x] = "1"
    # lascas: elipses inclinadas hacia el filo; el canto de arriba brilla
    for _ in range(48):
        x0 = rnd.uniform(208, 278)
        lado = rnd.choice((-1, 1))
        k = (x0 - 204) / 82
        ancho = 13 * math.sin(math.pi * min(1.0, k * 1.15)) * (1 - 0.45 * k)
        y0 = cy + lado * rnd.uniform(1, max(1.5, ancho - 1))
        for y in range(H):
            for x in range(204, 286):
                if hoja[y][x] == "." :
                    continue
                dx, dy = x - x0, y - y0
                e = (dx / 3.6) ** 2 + (dy / 1.8) ** 2
                if e < 1:
                    hoja[y][x] = "2"
                if 0.75 < e < 1.25 and dy < 0:
                    hoja[y][x] = "3"
    for x in range(206, 284):                    # nervio central
        if hoja[cy][x] != ".":
            hoja[cy][x] = "1"
    pg.bitmap("ASTA", a_filas(asta), 9, 2, 2)
    pg.bitmap("HOJA", a_filas(hoja), 9, 2, 1)
    # máscara de bronce, 48x56: frente alta, ojos rasgados, nariz y boca
    M = lienzo(48, 56)
    for y in range(56):
        for x in range(48):
            d = ((x - 23.5) / 22) ** 2 + ((y - 27.5) / 27) ** 2
            if d <= 1:
                luz = (x - 13) ** 2 + (y - 13) ** 2 < 40
                M[y][x] = "1" if d > 0.86 else ("3" if luz else "2")
    for y in range(22, 27):                      # ojos rasgados
        for x in range(8, 44):
            ojo = min(abs(x - 15), abs(x - 32))
            if ojo <= 6 - abs(y - 24) * 2.5:
                M[y][x] = "."
    for y in range(27, 38):                      # nariz
        M[y][23] = "1"
        if y > 34:
            M[y][21] = M[y][25] = "1"
    for x in range(16, 32):                      # boca cerrada
        M[43][x] = "1"
    for x in range(10, 38, 4):                   # adornos de la frente
        M[9][x] = M[10][x] = "1"
    pg.bitmap("MASC", a_filas(M), 1, 17, 0)
    pg.texto(PAGINAS[1])
    return pg, None


def pagina3():
    """Yara en la orilla, de noche: la selva en silueta delante de un volcán
    que humea y echa lava, y el río a sus pies."""
    pg = Pagina([[0x021, 0x032, 0x153],          # 0 selva en silueta
                 [0x213, 0x546, 0xE52],          # 1 volcán: roca, humo, lava
                 [0x211, 0xA86, 0xEDB],          # 2 texto
                 [0x136, 0x48B, FONDO]])         # 3 agua
    rnd = random.Random(4)
    # el volcán (filas 1-9): laderas cóncavas, cráter, coladas y humo
    V = lienzo(176, 72)
    cima, base = 22, 71
    for y in range(cima, 72):
        k = (y - cima) / (base - cima)
        medio = 8 + 80 * (k ** 1.7)              # laderas cóncavas
        for x in range(176):
            if abs(x - 88) <= medio:
                V[y][x] = "1"
    for y in range(cima, cima + 3):              # cráter
        for x in range(80, 97):
            if abs(x - 88) < 8 - (y - cima):
                V[y][x] = "3"
    for c in (-1, 1):                            # coladas de lava
        x = 88 + c * 3
        for y in range(cima + 2, 60):
            x += c * rnd.choice((0, 0, 1))
            V[y][x] = "3"
            if y % 3 == 0:
                V[y][x + c] = "3"
    for y in range(0, cima):                     # penacho de humo hacia la derecha
        cx = 88 + (cima - y) * 1.6
        r = 3 + (cima - y) * 0.45
        for x in range(176):
            if (x - cx) ** 2 + ((y - cima / 2) * 0.3) ** 2 < r * r and (x + y) % 2 == 0:
                V[y][x] = "2"
    pg.bitmap("VOLCAN", a_filas(V), 1, 9, 1)
    # selva: una hilera de copas en silueta (filas 8-11), 64 px que se repiten
    S = lienzo(64, 32)
    copas = [(6, 10, 9), (20, 6, 11), (34, 12, 8), (47, 7, 10), (58, 11, 7)]
    for y in range(32):
        for x in range(64):
            for cx, cy_, r in copas:
                for dx in (-64, 0, 64):
                    if (x - cx - dx) ** 2 + (y - cy_) ** 2 < r * r:
                        S[y][x] = "2" if (y - cy_) < -r / 2 and (x + y) % 3 == 0 else "1"
            if y > 18:
                S[y][x] = "1"
    for y in range(4, 32):                       # una palmera alta
        S[y][30] = "1"
    for k in range(-8, 9):
        S[4 + abs(k) // 2][30 + k] = "1"
    for c in range(0, 40, 8):
        pg.bitmap("SELVA", a_filas(S), 8, c, 0)
    # río (filas 12-13) con reflejos; fluye como el del mapa (sus 2 tiles,
    # seguidos, animados)
    pg.tile("AGUA0", menu.T["AGUA0"])
    pg.tile("AGUA1", menu.T["AGUA1"])
    for f in (12, 13):
        for c in range(40):
            pg.pon(f, c, "AGUA%d" % ((c + f) % 2), 3)
    pg.anim = [("AGUA0", menu.agua(("AGUA0", "AGUA1"), True), 6)]     # (corre de lado, como un río)
    pg.texto(PAGINAS[2])
    return pg, (152, 64)                         # Yara en la orilla


def todas():
    return [pagina1(), pagina2(), pagina3()]


# ------------------------------------------------------------ interludio 1 -> 2
def desde_escenas(fases, lineas, grupos):
    """Página a partir de la ilustración aprobada (tools/propuesta_interludio1:
    una Escena por fase). Las celdas que cambian se reparten en grupos de
    animación: grupos = función (fila de la celda, nº de secuencia) -> grupo."""
    esc = fases[0]
    pg = Pagina([list(p) for p in esc.pal])

    def celda(e, f, c):
        return tuple("".join(e.g[f * 8 + y][c * 8:c * 8 + 8]) for y in range(8))
    fijas, anim = [], {}
    for f in range(15):
        for c in range(40):
            sec = tuple(celda(e, f, c) for e in fases)
            if all(set(r) == {"0"} for t in sec for r in t):
                continue
            if len(set(sec)) == 1:
                fijas.append((f, c, sec[0]))
            else:
                anim.setdefault(sec, []).append((f, c))
    por_grupo = {}
    for k, (sec, celdas) in enumerate(anim.items()):
        por_grupo.setdefault(grupos(celdas[0][0], k), []).append((sec, celdas))
    n_anim = sum(len(v) for v in por_grupo.values())
    # si no caben en 128 tiles, se juntan los fijos que menos se distinguen
    libres = 128 - n_anim - len({ch for l in lineas for ch in l if ch in TILDES})
    cambia = {}
    while True:
        usos = {}
        for f, c, t in fijas:
            t = cambia.get(t, t)
            usos[t] = usos.get(t, 0) + 1
        if len(usos) <= libres:
            break
        ts = list(usos)
        d, _, a, b = min((sum(p != q for x, y in zip(a, b) for p, q in zip(x, y)), usos[b], a, b)
                         for i, a in enumerate(ts) for b in ts[i + 1:])
        a, b = (a, b) if usos[a] >= usos[b] else (b, a)
        for k, v in list(cambia.items()):
            if v == b:
                cambia[k] = a
        cambia[b] = a
        pg.juntados.append(d)
    fijas = [(f, c, cambia.get(t, t)) for f, c, t in fijas]
    ya = {}
    for f, c, t in fijas:
        if t not in ya:
            ya[t] = "F%d" % len(ya)
    libres_f = [(n, t) for t, n in ya.items()]         # los fijos, para rellenar huecos

    def fijo():
        n, t = libres_f.pop(0)
        pg.tile(n, list(t))
    # los grupos de animación, seguidos y sin cruzar una página de 32 patrones (los
    # fijos rellenan el hueco hasta la página siguiente)
    for g in sorted(por_grupo):
        n = len(por_grupo[g])
        assert n <= 32, "grupo %d: %d tiles" % (g, n)
        while (len(pg.T) % 32) + n > 32:
            fijo()
        nombres = []
        for k, (sec, celdas) in enumerate(por_grupo[g]):
            nm = "A%d_%d" % (g, k)
            pg.tile(nm, list(sec[0]))
            nombres.append(nm)
            for f, c in celdas:
                pg.pon(f, c, nm, esc.tp[f][c])
        filas = [[r for sec, _ in por_grupo[g] for r in sec[fase]] for fase in range(len(fases))]
        pg.anim.append((nombres[0], filas, 7))
    while libres_f:
        fijo()
    for f, c, t in fijas:
        pg.pon(f, c, ya[t], esc.tp[f][c])
    pg.texto(lineas)
    return pg


def interludio():
    import propuesta_interludio1 as pr
    brillo = [0x753, 0x753, 0x753, 0x864, 0x975, 0xA85, 0xC95, 0xDA6,
              0xEB6, 0xFC7, 0xFC7, 0xEB6, 0xFC7, 0xFD8, 0xFC7, 0xEB6]
    p1 = desde_escenas([pr.pagina1(brillo[0])], pr.TEXTOS[0], None)
    p1.color = (1 * 4 + 3, brillo)               # los grabados se encienden
    # el fuego, en dos grupos (28 tiles de golpe no caben en el VBLANK)
    p2 = desde_escenas([pr.pagina2(k, 0xEA6) for k in range(4)], pr.TEXTOS[1],
                       lambda fila, k: k // 14)
    p2.color = (0 * 4 + 3, [0xEA6, 0xFC7, 0xEA6, 0xD95] * 4)    # la luz en Yara
    p3 = desde_escenas([pr.pagina3(k) for k in range(8)], pr.TEXTOS[2],
                       lambda fila, k: int(fila >= 11))         # antorchas y agua
    for k, p in enumerate((p1, p2, p3)):
        if p.juntados:
            print("interludio %d: %d tiles juntados, %d píxeles como mucho"
                  % (k + 1, len(p.juntados), max(p.juntados)))
    return [p1, p2, p3]


def interludio2():
    """Interludio 2 -> 3 (tools/propuesta_interludio2: la señal, el volcán, el General)."""
    import propuesta_interludio2 as pr
    pulso = [0x253, 0x253, 0x264, 0x375, 0x486, 0x597, 0x6A8, 0x6B9, 0x7CA, 0x6B9, 0x6A8,
             0x597, 0x486, 0x375, 0x264, 0x253]
    lava = [0xC30, 0xD41, 0xE52, 0xF63, 0xF74, 0xF63, 0xE52, 0xD41]
    luz = [0xEC7, 0xFD8, 0xEC7, 0xDB6]
    # 1 la señal: el jade late (entrada 1*4+3, la paleta 1); se pinta con la antorcha fija
    p1 = desde_escenas([pr.pagina1(pulso[0], 0x865)], pr.TEXTOS[0], None)
    p1.color = (1 * 4 + 3, pulso)
    # 2 el volcán: la lava es un color y las antorchas son tiles por fases
    p2 = desde_escenas([pr.pagina2(lava[0], k) for k in range(4)], pr.TEXTOS[1],
                       lambda fila, k: 0)
    p2.color = (0 * 4 + 3, [lava[k % 8] for k in range(16)])
    # 3 el General: la luz de la lava es un color y las chispas, tiles por fases
    p3 = desde_escenas([pr.pagina3(luz[0], 3 * k) for k in range(4)], pr.TEXTOS[2],
                       lambda fila, k: 0)
    p3.color = (0 * 4 + 3, [luz[k % 4] for k in range(16)])
    for k, p in enumerate((p1, p2, p3)):
        if p.juntados:
            print("interludio 2 -> 3, página %d: %d tiles juntados, %d píxeles como mucho"
                  % (k + 1, len(p.juntados), max(p.juntados)))
    return [p1, p2, p3]


def final():
    """El final tras vencer al General (tools/propuesta_final, aprobado el 2026-12-06):
    la máscara partida, las cautivas al amanecer, las canoas y FIN."""
    import propuesta_final as pr
    lava = [0xC30, 0xD41, 0xE52, 0xF63, 0xF74, 0xF63, 0xE52, 0xD41]
    sol = [0xE83, 0xE94, 0xFA5, 0xFB6, 0xFC7, 0xFC7, 0xFC7, 0xFC7]
    filo = [0xFC8, 0xFC8, 0xFC8, 0xFD9, 0xFEB, 0xFFE, 0xFEB, 0xFD9]
    p1 = desde_escenas([pr.pagina1(lava[0])], pr.TEXTOS[0], None)
    p1.color = (1 * 4 + 3, [lava[k % 8] for k in range(16)])       # la lava de las grietas
    p2 = desde_escenas([pr.pagina2(sol[7], k) for k in range(2)], pr.TEXTOS[1],
                       lambda fila, k: 0)
    p2.color = (0 * 4 + 3, [sol[min(k, 7)] for k in range(16)])    # el sol sube
    p3 = desde_escenas([pr.pagina3(k) for k in range(8)], pr.TEXTOS[2],
                       lambda fila, k: k % 2)                      # agua y remos (2 grupos)
    p4 = desde_escenas([pr.pagina4(filo[0], k) for k in range(4)], pr.TEXTOS[3],
                       lambda fila, k: 0)
    p4.color = (0 * 4 + 3, [filo[k % 8] for k in range(16)])       # el filo destella
    for k, p in enumerate((p1, p2, p3, p4)):
        if p.juntados:
            print("final, página %d: %d tiles juntados, %d píxeles como mucho"
                  % (k + 1, len(p.juntados), max(p.juntados)))
    return [p1, p2, p3, p4]


def escribe(inc):
    """H1.CHR/H1.PAN... en output/sd (las 3 del comienzo y las 3 del
    interludio 1 -> 2) y, en inc, lo que necesita src/menu.s: N_PAGINAS, N_INTER,
    cuántos grupos de animación trae cada página (Hn.AN1, Hn.AN2), dónde va Yara
    (o 0) y el color que cambia en cada una (entrada de paleta y 16 colores)."""
    import tiles_anim
    os.makedirs("output/sd", exist_ok=True)
    inter = interludio()
    inter2 = interludio2()
    fin = final()
    out = ["; Generado por tools/historia.py", "N_PAGINAS = %d" % len(PAGINAS),
           "N_INTER = %d" % len(inter), "N_INTER2 = %d" % len(inter2),
           "N_FINAL = %d" % len(fin)]
    anims, ys, entradas, tablas, colores = [], [], [], [], []
    for k, (pg, yara) in enumerate(todas() + [(p, None) for p in inter + inter2 + fin]):
        nom = "H%s" % "0123456789ABCDEFGH"[k + 1]
        open("output/sd/%s.CHR" % nom, "wb").write(pg.chr_())
        pan = pg.pan()
        assert len(pg.anim) <= 2
        for g, (primero, fases, frames) in enumerate(pg.anim):
            open("output/sd/%s.AN%d" % (nom, g + 1), "wb").write(
                tiles_anim.binario(pg.indices()[primero], fases, frames))
        open("output/sd/%s.PAN" % nom, "wb").write(pan)
        anims.append(str(len(pg.anim)))
        ys.append(yara or (0, 0))
        entradas.append(pg.color[0] if pg.color else 0)
        if pg.color:
            assert len(pg.color[1]) == 16
            for i in range(0, len(colores), 1):          # una tabla igual ya escrita se comparte
                if colores[i:i + 16] == pg.color[1]:
                    break
            else:
                i = len(colores)
                colores += pg.color[1]
            tablas.append(i * 2)
        else:
            tablas.append(0)
    fuego = next(i for i in range(len(colores)) if colores[i:i + 4] == [0xEA6, 0xFC7, 0xEA6, 0xD95])
    out.append("TIT_TAB = %d" % (fuego * 2))              # la lava del título (entrada 7): el fuego
    assert len(colores) * 2 <= 256
    for nombre, v in (("hist_anim", anims), ("hist_yara_x", [x for x, y in ys]),
                      ("hist_yara_y", [y for x, y in ys]), ("hist_col_i", entradas),
                      ("hist_col_t", tablas)):
        out.append("%s: .byte %s" % (nombre, ", ".join(str(x) for x in v)))
    out.append("hist_colores: .word " + ", ".join("$%03X" % c for c in colores))
    open(inc, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".inc"):
        escribe(sys.argv[1])
        sys.exit(0)
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "output"
    for k, (pg, yara) in enumerate(todas()):
        pg.vista(os.path.join(carpeta, "historia%d.png" % (k + 1)), yara)
        print("página", k + 1, len(pg.T), "tiles", "(animados: %d)" % sum(len(a[1][0]) // 8 for a in pg.anim) if pg.anim else "")
