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
import memoria  # noqa: E402  (direcciones de src/hardware.s)

FONDO = 0x011
COL_TXT, FILA_TXT = 3, 16
CARGA = memoria.CARGA                           # (hardware.s)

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
        self.anim = None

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
        pg.anim = (cambian[0][0], [sum((t[p] for n, t in cambian), []) for p in range(4)], 8)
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
    pg.anim = ("AGUA0", menu.agua(("AGUA0", "AGUA1"), True), 6)     # (corre de lado, como un río)
    pg.texto(PAGINAS[2])
    return pg, (152, 64)                         # Yara en la orilla


def todas():
    return [pagina1(), pagina2(), pagina3()]


def escribe(inc):
    """H1.CHR/H1.PAN... en output/sd y, en inc, lo que necesita src/menu.s:
    N_PAGINAS, si la página trae animación (va tras su pantalla, en CARGA +
    1500) y dónde va Yara (o 0)."""
    import tiles_anim
    os.makedirs("output/sd", exist_ok=True)
    out = ["; Generado por tools/historia.py", "N_PAGINAS = %d" % len(PAGINAS)]
    anims, ys = [], []
    for k, (pg, yara) in enumerate(todas()):
        open("output/sd/H%d.CHR" % (k + 1), "wb").write(pg.chr_())
        pan = pg.pan()
        if pg.anim:                              # la animación, tras la pantalla:
            primero, fases, frames = pg.anim     # en CARGA + 1500 (video.s)
            pan += tiles_anim.binario(pg.indices()[primero], fases, frames, CARGA + 1500)
        assert len(pan) <= 4096
        open("output/sd/H%d.PAN" % (k + 1), "wb").write(pan)
        anims.append("1" if pg.anim else "0")
        ys.append(yara or (0, 0))
    out.append("hist_anim: .byte " + ", ".join(anims))
    out.append("hist_yara_x: .byte " + ", ".join(str(x) for x, y in ys))
    out.append("hist_yara_y: .byte " + ", ".join(str(y) for x, y in ys))
    open(inc, "w").write("\n".join(out) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".inc"):
        escribe(sys.argv[1])
        sys.exit(0)
    carpeta = sys.argv[1] if len(sys.argv) > 1 else "output"
    for k, (pg, yara) in enumerate(todas()):
        pg.vista(os.path.join(carpeta, "historia%d.png" % (k + 1)), yara)
        print("página", k + 1, len(pg.T), "tiles", "(animados: %d)" % (len(pg.anim[1][0]) // 8) if pg.anim else "")
