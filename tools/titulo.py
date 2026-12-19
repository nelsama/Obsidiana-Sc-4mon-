"""La pantalla de título (aprobada el 2026-12-19): Yara de espaldas con la Lanza,
mirando al volcán, el logo de obsidiana y NELSOFT.

Uso: python tools/titulo.py [vista.png]      (necesita Pillow y la fuente Georgia)

Escribe gfx/titulo/TITULO.CHR y TITULO.PAN (formatos de tools/menu.py); van al
repositorio y el build sólo los copia (no depende de Pillow). Se dibuja libre y
se pasa por las reglas de la placa: 4 paletas de fondo de 3 colores + el fondo
común (la 3 sólo con 2) y una paleta por tile. Los tiles propios van en los
patrones que la pantalla no usa: 128-255, 1-31 y los de las letras de la fuente
que no salen en el menú (vid_init la repone al cambiar de pantalla). Las
opciones del menú son letras de la fuente (menu.s pone CONTINUAR y el cursor);
la punta de lanza del cursor es el dibujo del '>'. La lava late con un color
de paleta (tools/historia.py).
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import menu  # noqa: E402

W, H = 320, 240
BGC = 0x011

# colores con nombre (RGB444)
SH, SM, SL = 0xA52, 0xE86, 0xFCA             # piel: sombra, media, luz
HD, HM, HL = 0x622, 0xC32, 0xFA3             # pelo / roca / lava: oscuro, medio, claro
OB, GO, WH = 0x547, 0xC96, 0xFEC             # obsidiana, oro, luz (logo y texto)
C1, C2 = 0x224, 0x99B                        # cielo (paleta 3: sólo 2 colores) y luna
PAL = [[SH, SM, SL], [HD, HM, HL], [OB, GO, WH], [C1, C2, None]]


def rgb(c):
    return ((c >> 8) & 15) * 17, ((c >> 4) & 15) * 17, (c & 15) * 17


def lienzo():
    return Image.new("RGB", (W, H), rgb(BGC))


def mascara(f):
    m = Image.new("L", (W, H), 0)
    f(ImageDraw.Draw(m))
    return m


# ------------------------------------------------------------ piezas comunes
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def punteado(img, x, y, k, color):
    """Pone el píxel si k (0..1) supera el umbral del tramado ordenado."""
    if 0 <= x < W and 0 <= y < H and k * 16 > BAYER[y % 4][x % 4]:
        img.putpixel((x, y), rgb(color))


def cielo(img, estrellas=26, semilla=3):
    """Cielo por bandas (el tramado se repite por filas de tile) y estrellas
    en celdas fijas de 3 patrones: pocos tiles distintos."""
    for ty in range(0, 19):
        k = 0.62 * (1 - ty / 19) ** 1.3
        k = round(k * 8) / 8
        for y in range(ty * 8, ty * 8 + 8):
            for x in range(W):
                punteado(img, x, y, k, C1)
    r = random.Random(semilla)
    pat = [(2, 3), (5, 1), (3, 5)]
    for _ in range(estrellas):
        tx, ty = r.randrange(40), r.randrange(0, 11)
        if 1 <= ty <= 6 and 5 <= tx <= 35:
            continue
        x, y = pat[(tx * 7 + ty) % 3]
        img.putpixel((tx * 8 + x, ty * 8 + y), rgb(C2))


def luna(img, cx, cy, rad):
    d = ImageDraw.Draw(img)
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=rgb(C2))
    for ox, oy, q in ((-6, -5, 5), (7, 4, 4), (-2, 9, 3)):      # mares: el tramado del cielo
        for yy in range(cy + oy - q, cy + oy + q):
            for xx in range(cx + ox - q, cx + ox + q):
                if math.hypot(xx - cx - ox, yy - cy - oy) < q:
                    punteado(img, xx, yy, .8, C1)


def volcan(img, cx, cima, base, pend=2):
    """Cono de laderas rectas (pendiente 2:1, así los tiles del borde se repiten), ríos de
    lava en S de período 16 y cráter encendido."""
    d = ImageDraw.Draw(img)
    for y in range(cima, base):
        h = 12 + pend * (y - cima)
        for x in range(max(0, cx - h), min(W, cx + h)):
            lado = x >= cx
            k = .0
            if lado:
                k = .5 if (x + y) % 2 == 0 else 0
                if (y - cima) < 20:
                    k = .85 if (x + y) % 2 == 0 else .35
            img.putpixel((x, y), rgb(HM if k and (x + y) % 2 == 0 else HD))
    for sx, w, fase in ((-10, 2, 0), (14, 3, 5)):
        for y in range(cima + 4, base):
            t = y - cima
            x = cx + sx + 2 * (t // 2) * sx / 30 + round(3 * math.sin(2 * math.pi * (y + fase) / 16))
            for dx in range(-w, w + 1):
                if 0 <= int(x + dx) < W:
                    img.putpixel((int(x + dx), y), rgb(HM if abs(dx) == w else HL))
    d.polygon([(cx - 13, cima), (cx + 13, cima), (cx + 9, cima + 5), (cx - 9, cima + 5)], fill=rgb(HL))
    d.line((cx - 13, cima, cx + 13, cima), fill=rgb(HM))


def resplandor(img, x0, y0, y1):
    """La luz del cráter sobre el cielo: tramado por celdas de tile (sin ruido)."""
    for ty in range(y0 // 8, y1 // 8):
        for tx in range(x0 // 8, 40):
            kv = ((ty * 8 - y0) / (y1 - y0)) ** 1.3
            kh = min(1, (tx - x0 // 8) / 7)
            k = round(.8 * kv * kh * 8) / 8
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    if img.getpixel((x, y)) in (rgb(BGC), rgb(C1)):
                        punteado(img, x, y, k, HD)


def humo(img, cx, y0, alto):
    """Penacho: bolas de tramado en celdas de 4 px."""
    r = random.Random(11)
    for k in range(26):
        t = k / 25
        x = cx + 26 * math.sin(t * 4 + 1) * t
        y = y0 - t * alto
        rad = 5 + 13 * t
        for yy in range(int(y - rad) // 4 * 4, int(y + rad) + 4, 4):
            for xx in range(int(x - rad) // 4 * 4, int(x + rad) + 4, 4):
                if math.hypot(xx - x, (yy - y) * 1.2) < rad:
                    for j in range(4):
                        for i in range(4):
                            punteado(img, xx + i, yy + j, .5 * (1 - t * .7), C2 if t > .5 else C1)


def logo(img, y0=14, texto="OBSIDIANA", tam=30):
    """Letras de 24x24 (3x3 tiles), las repetidas idénticas; bisel claro arriba-izquierda
    y de oro abajo-derecha."""
    f = ImageFont.truetype(r"C:\Windows\Fonts\georgiab.ttf", tam)
    celdas = {}
    for ch in set(texto):
        m = Image.new("L", (24, 24), 0)
        bb = f.getbbox(ch)
        ImageDraw.Draw(m).text(((24 - (bb[2] - bb[0])) // 2 - bb[0], (24 - (bb[3] - bb[1])) // 2 - bb[1] + 1),
                               ch, font=f, fill=255)
        celdas[ch] = m.point(lambda v: 255 if v > 120 else 0)
    x0 = (W - 24 * len(texto)) // 2
    for n, ch in enumerate(texto):
        px = celdas[ch].load()
        for y in range(24):
            for x in range(24):
                if px[x, y]:
                    arr = y == 0 or x == 0 or not px[x, y - 1] or not px[x - 1, y]
                    aba = y == 23 or x == 23 or not px[x, y + 1] or not px[x + 1, y]
                    img.putpixel((x0 + n * 24 + x, y0 + y), rgb(WH if arr else (GO if aba else OB)))
    d = ImageDraw.Draw(img)
    for x in list(range(8, x0 - 4)) + list(range(W - x0 + 4, W - 8)):   # cenefas de oro a los lados
        d.point((x, y0 + 11), fill=rgb(GO))
        d.point((x, y0 + 12), fill=rgb(OB))


def texto(img, x, y, s, color):
    """La fuente de la placa (8x8) en píxeles sueltos."""
    for k, ch in enumerate(s):
        for j, fila in enumerate(menu.letra(ch)):
            for i, v in enumerate(fila):
                if v != ".":
                    img.putpixel((x + k * 8 + i, y + j), rgb(color))


def marco_menu(img, y0=192):
    d = ImageDraw.Draw(img)
    d.rectangle((0, y0, W, H), fill=rgb(BGC))
    for x in range(W):                                  # greca de oro
        d.point((x, y0), fill=rgb(GO))
        d.point((x, y0 + 1), fill=rgb(OB))
        if x % 8 < 4:
            d.point((x, y0 + 2), fill=rgb(GO))
    texto(img, 80, 48, "LA LANZA DE OBSIDIANA", GO)
    texto(img, 8 * 32, 8 * 29, "NELSOFT", GO)            # la casa de software


# ------------------------------------------------------------ Yara, cuerpo entero
SS = 5                                       # sobremuestreo: se dibuja grande y se reduce
LZ = (0.62, -0.30, 0.72)                     # la luz de la lava: de la derecha, algo arriba, de frente
_n = math.sqrt(sum(v * v for v in LZ))
LZ = tuple(v / _n for v in LZ)


def mezcla(paradas, i):
    """Color (RGB444) interpolado en las paradas [(posición, color)]."""
    i = max(0.0, min(1.0, i))
    for (a, ca), (b, cb) in zip(paradas, paradas[1:]):
        if i <= b:
            t = (i - a) / (b - a)
            ra, rb = rgb(ca), rgb(cb)
            return tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))
    return rgb(paradas[-1][1])


PIEL = [(0, SH), (.40, SM), (.85, SL), (1, SL)]
PELO = [(0, HD), (.5, HM), (1, HL)]
CUERO = [(0, BGC), (.5, HD), (1, HM)]
ORO = [(0, HD), (.45, HM), (1, HL)]


class Cuerpo:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        self.px = self.im.load()

    def _caja(self, x0, y0, x1, y1):
        return (max(0, int(x0 * SS)), max(0, int(y0 * SS)),
                min(self.w * SS, int(x1 * SS) + 1), min(self.h * SS, int(y1 * SS) + 1))

    def elipse(self, cx, cy, rx, ry, rampa, giro=0.0, estria=None):
        X0, Y0, X1, Y1 = self._caja(cx - rx, cy - ry, cx + rx, cy + ry)
        for y in range(Y0, Y1):
            for x in range(X0, X1):
                ox, oy = (x / SS - cx) / rx, (y / SS - cy) / ry
                q = ox * ox + oy * oy
                if q <= 1:
                    nz = math.sqrt(1 - q)
                    i = ox * LZ[0] + oy * LZ[1] + nz * LZ[2]
                    if estria:
                        i += estria(x / SS, y / SS)
                    self.px[x, y] = mezcla(rampa, i) + (255,)

    def capsula(self, p0, r0, p1, r1, rampa, estria=None):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        m = max(r0, r1)
        X0, Y0, X1, Y1 = self._caja(min(x0, x1) - m, min(y0, y1) - m, max(x0, x1) + m, max(y0, y1) + m)
        for y in range(Y0, Y1):
            for x in range(X0, X1):
                fx, fy = x / SS, y / SS
                t = max(0, min(1, ((fx - x0) * dx + (fy - y0) * dy) / L2))
                cx, cy, r = x0 + dx * t, y0 + dy * t, r0 + (r1 - r0) * t
                ox, oy = (fx - cx) / r, (fy - cy) / r
                q = ox * ox + oy * oy
                if q <= 1:
                    nz = math.sqrt(1 - q)
                    i = ox * LZ[0] + oy * LZ[1] + nz * LZ[2]
                    if estria:
                        i += estria(fx, fy)
                    self.px[x, y] = mezcla(rampa, i) + (255,)

    def poli(self, pts, color):
        ImageDraw.Draw(self.im).polygon([(x * SS, y * SS) for x, y in pts], fill=rgb(color) + (255,))

    def linea(self, pts, color, ancho=1.0):
        ImageDraw.Draw(self.im).line([(x * SS, y * SS) for x, y in pts], fill=rgb(color) + (255,),
                                     width=max(1, int(ancho * SS)))

    def reducido(self):
        r = self.im.convert("RGBa").resize((self.w, self.h), Image.BOX).convert("RGBA")
        r.putalpha(r.getchannel("A").point(lambda v: 255 if v >= 140 else 0))   # bordes limpios, sin halo rojizo
        return r


def yara(w=64, h=124):
    """Yara de pie, de espaldas, mirando al volcán: una mano en la cadera, la otra en la Lanza.
    Las formas son cápsulas y elipses con luz de la lava (sombreado continuo)."""
    global LZ
    LZ0 = LZ
    LZ = LZ                                  # (el volteo final cambia el lado de la luz: queda a la derecha)
    c = Cuerpo(w, h)                         # Yara mira al volcán (a la derecha) y la lava la ilumina
    madera = [(0, HD), (.5, HM), (1, HL)]
    # la Lanza: asta y filo de obsidiana (detrás de la mano)
    c.capsula((46, 12), .9, (46, 121), .9, madera)
    c.poli([(46, 0), (48.8, 8), (46, 15), (43.2, 8)], OB)
    c.linea([(46, 0), (43.2, 8), (46, 15)], WH, .7)
    # el pelo largo, a la espalda
    mecha = lambda x, y: .22 * math.sin((x * .9 + y * .5) * 1.6)
    c.elipse(27, 12, 8.6, 9.4, PELO, estria=mecha)
    c.poli([(19, 12), (35, 12), (36.5, 27), (33, 36), (27, 40), (21, 36), (17.5, 27)], HM)
    c.elipse(27, 24, 9.4, 14, PELO, estria=mecha)
    # piernas (largas) y botas
    c.capsula((20.4, 62), 6.6, (18.6, 84), 4.0, PIEL)               # la pierna libre: rodilla adelantada
    c.capsula((18.6, 84), 4.0, (15.2, 104), 2.7, PIEL)
    c.capsula((31.6, 62), 6.6, (31.4, 84), 4.0, PIEL)               # la de apoyo, recta
    c.capsula((31.4, 84), 4.0, (31.6, 104), 2.7, PIEL)
    c.capsula((15.6, 96), 3.5, (14.2, 115), 3.0, CUERO)
    c.capsula((31.6, 96), 3.5, (31.4, 116), 3.0, CUERO)
    c.elipse(13.6, 118.8, 4.6, 2.0, CUERO)
    c.elipse(30.8, 119.5, 4.6, 2.0, CUERO)
    c.linea([(12, 97), (18, 97)], HL, 1)
    c.linea([(28.5, 97), (34.5, 97)], HL, 1)
    # caderas, cintura, pecho
    c.elipse(26, 57, 14.2, 8.2, PIEL)
    c.capsula((27.6, 41), 7.8, (27.2, 49), 7.2, PIEL)
    c.elipse(26.5, 34, 9.2, 7.6, PIEL)
    c.capsula((26.5, 21), 2.5, (26.5, 27), 3.4, PIEL)                  # el cuello
    # brazos: la izquierda (de la vista) en la cadera; la derecha, en la Lanza
    c.capsula((17, 25), 3.1, (9.4, 36.5), 2.5, PIEL)
    c.capsula((9.4, 36.5), 2.5, (19.2, 46.2), 2.0, PIEL)
    c.capsula((36, 25), 3.1, (42.6, 37.5), 2.5, PIEL)
    c.capsula((42.6, 37.5), 2.5, (45.6, 49.4), 2.1, PIEL)
    c.elipse(21, 46.6, 2.3, 2.2, PIEL)                                # mano en la cintura
    c.elipse(46, 50.5, 2.3, 2.6, PIEL)                                # mano en el asta
    # la espalda: omóplatos, columna y las correas de cuero cruzadas con su aro de oro
    c.elipse(22.4, 30.5, 3.6, 4.6, PIEL)
    c.elipse(30.6, 30.5, 3.6, 4.6, PIEL)
    c.linea([(26.5, 22), (26.5, 50)], SH, .5)
    c.poli([(17.4, 31.5), (35.6, 31.5), (35.2, 35), (17.8, 35)], HD)
    c.linea([(17.4, 31.5), (35.6, 31.5)], HL, .8)
    c.linea([(19.5, 26), (33.5, 42)], HD, 1.2)
    c.linea([(33.5, 26), (19.5, 42)], HD, 1.2)
    c.elipse(26.5, 34, 1.5, 1.5, ORO)
    # cinturón, nalgas, braguita y faldón corto por detrás
    c.elipse(20.6, 60.5, 7, 6.2, PIEL)
    c.elipse(31.8, 59.5, 7, 6.2, PIEL)
    c.poli([(12.4, 55.4), (39.6, 52.6), (39.6, 56.2), (12.4, 58.6)], HD)
    c.linea([(12.4, 55.4), (39.6, 52.6)], HL, .9)
    c.poli([(14, 58.4), (38.6, 56.2), (35.6, 63.4), (26, 66.4), (17.6, 63.6)], HD)
    c.poli([(21.4, 59.6), (30.6, 58.6), (31, 74), (26, 78), (21, 74.6)], HM)
    c.linea([(21, 74.6), (26, 78), (31, 74)], HL, .9)
    c.linea([(26, 59), (26, 76)], HD, .6)
    # brazaletes de oro
    c.capsula((12.6, 40), 2.4, (15.4, 42.8), 2.2, ORO)
    c.capsula((43.9, 43.6), 2.4, (44.8, 47.4), 2.2, ORO)
    c.capsula((11, 19), 0.1, (11, 19), 0.1, ORO)
    # la cabeza, de nuca: el pelo la cubre, y la mejilla asoma hacia el volcán
    c.elipse(27, 11.6, 5.4, 6.6, PELO, estria=mecha)
    c.elipse(27, 21, 8.4, 12, PELO, estria=mecha)
    c.elipse(22.4, 12.6, 1.5, 3.4, PIEL)                                # la mejilla y la oreja
    c.linea([(21.2, 7.6), (23, 8.8)], HL, .8)                           # la diadema, de lado
    c.linea([(22, 8.4), (32, 7.6)], HL, .5)
    for k in range(13):                                                 # la trenza, por la espalda
        cy = 24 + k * 3.3
        cx = 24.6 + 1.3 * math.sin(k * .8) + k * .12
        c.elipse(cx, cy, 2.6 - k * .08, 2.2, PELO if k % 2 else [(0, HD), (.6, HD), (1, HM)])
    LZ = LZ0
    return c.reducido().transpose(Image.FLIP_LEFT_RIGHT)


# ------------------------------------------------------------ las reglas de la placa
def error(c1, c2):
    return sum((a - b) ** 2 for a, b in zip(c1, c2))


OPCIONES = {(menu.FILA_MENU, "NUEVA PARTIDA"), (menu.FILA_MENU + 4, "SALIR")}   # col 14
MENU_LETRAS = "NUEVA PARTIDACONTINUARSALIR >"
CURSOR = ["........", "........", ".....3..", "22222333", "22222333", ".....3..", "........", "........"]


def libres():
    """Los patrones de fondo que la pantalla puede usar."""
    usados = {ord(c) for c in MENU_LETRAS}
    return list(range(128, 256)) + list(range(1, 32)) + [n for n in range(33, 128) if n not in usados]


def a_placa(img, lim):
    """Cuantiza a 4 paletas por tile y, si no caben, junta los tiles más parecidos.
    Devuelve ({(fila, col): (paleta, tile de 64 índices)}, píxeles tocados)."""
    pals = [[rgb(BGC)] + [rgb(c) for c in p if c is not None] for p in PAL]
    px = img.load()
    celdas, usos = {}, {}
    for ty in range(30):
        for tx in range(40):
            pix = [px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)]
            mejor = None
            for p, cols in enumerate(pals):
                tot, sel = 0, []
                for c in pix:
                    e = [error(c, k) for k in cols]
                    s = e.index(min(e))
                    tot += e[s]
                    sel.append(s)
                if mejor is None or tot < mejor[0]:
                    mejor = (tot, p, sel)
            _, p, sel = mejor
            t = tuple(sel)
            if any(t):
                celdas[(ty, tx)] = (p, t)
                usos[t] = usos.get(t, 0) + 1
    fijos = {t for (ty, tx), (_p, t) in celdas.items() if 1 <= ty <= 6 or ty == 29}   # las letras no se tocan
    tocados, cambia = 0, {}
    while len(usos) > lim:
        t = min((k for k in usos if k not in fijos), key=lambda k: usos[k])
        o = min((u for u in usos if u != t and u not in fijos), key=lambda u: sum(a != b for a, b in zip(t, u)))
        tocados = max(tocados, sum(a != b for a, b in zip(t, o)))
        usos[o] += usos.pop(t)
        cambia[t] = o
    for k, (p, t) in celdas.items():
        while t in cambia:
            t = cambia[t]
        celdas[k] = (p, t)
    return celdas, tocados


def planos(t):
    return gfx.planos(["".join(str(v) for v in t[y * 8:y * 8 + 8]) for y in range(8)])


def genera():
    """(TITULO.CHR, TITULO.PAN, nº de tiles, píxeles tocados, celdas)."""
    sitios = libres()
    celdas, tocados = a_placa(composicion(), len(sitios))
    idx = {}
    for _k, (_p, t) in sorted(celdas.items()):
        if t not in idx:
            idx[t] = sitios[len(idx)]
    chr_ = b""
    for t, n in idx.items():
        chr_ += bytes([0, n] + planos(t))
    chr_ += bytes([0, ord(">")] + gfx.planos([f.replace(".", "0") for f in CURSOR]))
    chr_ += bytes([255])
    for p in range(4):
        for c, v in enumerate(PAL[p]):
            if v is not None:
                chr_ += bytes([p * 4 + c + 1, v & 255, v >> 8])
    chr_ += bytes([15, BGC & 255, BGC >> 8]) + gfx.paletas_sprite() + bytes([255])
    pan, atr = [0x20] * 1200, [0] * 300

    def pon(f, c, tile, pal):
        k = f * 40 + c
        pan[k] = tile
        atr[k >> 2] |= pal << (2 * (k & 3))
    for (f, c), (p, t) in celdas.items():
        pon(f, c, idx[t], p)
    for fila, s in sorted(OPCIONES):
        for k, ch in enumerate(s):
            if ch != " ":
                assert (fila, 14 + k) not in celdas
                pon(fila, 14 + k, ord(ch), 2)
    return chr_, bytes(pan + atr), len(idx), tocados, celdas


def vista(ruta, chr_, pan):
    """La pantalla como la vería la placa (a 2x), con el cursor."""
    tiles, i = {}, 0
    for n in range(33, 127):
        filas = menu.letra(chr(n))
        tiles[n] = [0 if v == "." else 3 for f in filas for v in f]
    while chr_[i] != 255:
        b = chr_[i + 2:i + 18]
        tiles[chr_[i + 1]] = [((b[y] >> (7 - x)) & 1) | (((b[8 + y] >> (7 - x)) & 1) << 1)
                              for y in range(8) for x in range(8)]
        i += 18
    img = Image.new("RGB", (W, H), rgb(BGC))
    for k in range(1200):
        f, c = divmod(k, 40)
        n, p = pan[k], (pan[1200 + (k >> 2)] >> (2 * (k & 3))) & 3
        if (f, c) == (menu.FILA_MENU, 12):
            n, p = ord(">"), 2
        for j, v in enumerate(tiles.get(n, [])):
            if v:
                img.putpixel((c * 8 + j % 8, f * 8 + j // 8), rgb(PAL[p][v - 1]))
    img.resize((W * 2, H * 2), Image.NEAREST).save(ruta)


# ------------------------------------------------------------ la composición
def composicion():
    img = lienzo()
    cielo(img)
    resplandor(img, 120, 80, 192)
    humo(img, 254, 90, 56)
    volcan(img, 246, 96, 192, 1)
    fig = yara()
    img.paste(fig, (52, 69), fig)
    logo(img)
    marco_menu(img)
    return img


def main(ruta_vista=None):
    chr_, pan, n, tocados, _ = genera()
    os.makedirs("gfx/titulo", exist_ok=True)
    open("gfx/titulo/TITULO.CHR", "wb").write(chr_)
    open("gfx/titulo/TITULO.PAN", "wb").write(pan)
    if ruta_vista:
        vista(ruta_vista, chr_, pan)
    print("título: %d tiles de %d; el peor tile juntado cambia %d píxeles" % (n, len(libres()), tocados))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
