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


# ------------------------------------------------------------ Yara
# Dibujada a mano (tools/editor_titulo.py) en gfx/titulo/yara.txt: 80x128 desde
# (48, 64), un carácter por píxel ('.' = se ve el fondo). Donde una celda de 8x8
# mezcla dos gamas, la mayoritaria va en el fondo y cada otra en un sprite.
YARA_X, YARA_Y, YARA_W, YARA_H = 48, 64, 80, 128
SPR_TILE = 32                                # patrones de sprite libres en el título
CLAVES = {str(1 + p * 3 + k): (p, k) for p in range(3) for k in range(3)}   # '1'-'9'
YARA_TXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gfx", "titulo", "yara.txt")


def rejilla():
    with open(YARA_TXT) as f:
        g = f.read().split()
    assert len(g) == YARA_H and all(len(r) == YARA_W for r in g), "yara.txt: no es de 80x128"
    return g


def yara():
    """Los píxeles de Yara: (x, y, color) en pantalla."""
    for y, fila in enumerate(rejilla()):
        for x, ch in enumerate(fila):
            if ch != ".":
                p, k = CLAVES[ch]
                yield YARA_X + x, YARA_Y + y, PAL[p][k]


def reparte(img):
    """Quita de img las gamas minoritarias de cada celda de Yara y las devuelve
    como sprites: ({(fila, col): paleta del fondo}, [(x, y, paleta, 64 índices)])."""
    g, forzadas, sprites = rejilla(), {}, []
    for cy in range(YARA_H // 8):
        for cx in range(YARA_W // 8):
            gamas = {}
            for j in range(64):
                ch = g[cy * 8 + j // 8][cx * 8 + j % 8]
                if ch != ".":
                    gamas.setdefault(CLAVES[ch][0], {})[j] = CLAVES[ch][1]
            if not gamas:
                continue
            orden = sorted(gamas, key=lambda p: -len(gamas[p]))
            fondo = orden[0]
            x0, y0 = YARA_X + cx * 8, YARA_Y + cy * 8
            forzadas[(y0 // 8, x0 // 8)] = fondo
            for p in orden[1:]:
                sprites.append((x0, y0, p, [gamas[p].get(j, -1) + 1 for j in range(64)]))
                for j in gamas[p]:
                    px = (x0 + j % 8, y0 + j // 8)
                    img.putpixel(px, min((rgb(c) for c in PAL[fondo]), key=lambda c: error(img.getpixel(px), c)))
    assert len(sprites) <= 48, "Yara pide %d sprites (hay 48)" % len(sprites)
    assert all(sum(s[1] == y for s in sprites) <= 16 for _x, y, _p, _t in sprites), "más de 16 sprites en una línea"
    return forzadas, sprites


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


def a_placa(img, lim, forzadas={}):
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
                if forzadas.get((ty, tx), p) != p:
                    continue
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
    fijos = {t for (ty, tx), (_p, t) in celdas.items() if 1 <= ty <= 6 or ty == 29
             or (ty, tx) in forzadas}        # las letras y Yara no se tocan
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
    img = composicion()
    forzadas, sprites = reparte(img)
    celdas, tocados = a_placa(img, len(sitios), forzadas)
    idx = {}
    for _k, (_p, t) in sorted(celdas.items()):
        if t not in idx:
            idx[t] = sitios[len(idx)]
    chr_ = b""
    for t, n in idx.items():
        chr_ += bytes([0, n] + planos(t))
    chr_ += bytes([0, ord(">")] + gfx.planos([f.replace(".", "0") for f in CURSOR]))
    for n, (_x, _y, _p, t) in enumerate(sprites):
        chr_ += bytes([1, SPR_TILE + n] + planos(t))
    chr_ += bytes([255])
    for p in range(4):
        for c, v in enumerate(PAL[p]):
            if v is not None:
                chr_ += bytes([p * 4 + c + 1, v & 255, v >> 8])
    chr_ += bytes([15, BGC & 255, BGC >> 8]) + gfx.paletas_sprite()
    for p in range(3):                       # las de sprite 0-2 = las de fondo 0-2
        for c, v in enumerate(PAL[p]):
            chr_ += bytes([16 + p * 4 + c + 1, v & 255, v >> 8])
    chr_ += bytes([255])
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
    lista = [len(sprites)]
    for n, (x, y, p, _t) in enumerate(sprites):
        lista += [x, y, SPR_TILE + n, p]
    return chr_, bytes(pan + atr + lista), len(idx), tocados, celdas


def vista(ruta, chr_, pan):
    """La pantalla como la vería la placa (a 2x), con el cursor."""
    tiles, sprites, i = {}, {}, 0
    for n in range(33, 127):
        filas = menu.letra(chr(n))
        tiles[n] = [0 if v == "." else 3 for f in filas for v in f]
    while chr_[i] != 255:
        b = chr_[i + 2:i + 18]
        (sprites if chr_[i] == 1 else tiles)[chr_[i + 1]] = [((b[y] >> (7 - x)) & 1) | (((b[8 + y] >> (7 - x)) & 1) << 1)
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
    for k in range(pan[1500]):
        x, y, n, p = pan[1501 + k * 4:1505 + k * 4]
        for j, v in enumerate(sprites[n]):
            if v:
                img.putpixel((x + j % 8, y + j // 8), rgb(PAL[p][v - 1]))
    img.resize((W * 2, H * 2), Image.NEAREST).save(ruta)


# ------------------------------------------------------------ la composición
def composicion():
    img = lienzo()
    cielo(img)
    resplandor(img, 120, 80, 192)
    humo(img, 254, 90, 56)
    volcan(img, 246, 96, 192, 1)
    for x, y, c in yara():
        img.putpixel((x, y), rgb(c))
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
