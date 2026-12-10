"""Propuesta de arte del mundo 2, «Templo hundido» (2026-12-06). No se usa en el build.

Uso: python tools/propuesta_mundo2.py carpeta

Genera, en la carpeta:
  paleta.png       las paletas propuestas (RGB444) junto a las del mundo 1
  tiles.png        el juego de tiles del mundo (sillar, musgo, glifos, agua...)
  escena_2-1.png   una pantalla del 2-1 con Yara (320x240, x3)
  escena_2-1.gif   la cámara avanza: tres capas de parallax a distinta
                   velocidad, olas, haz de luz y un dardo en vuelo
  serpiente.png    la Serpiente de piedra (jefe): cuerpo, cabeza y sus fases

Todos los colores son RGB444 (la paleta de la placa). Mundo de frío y piedra
verdeazulada, con oro viejo en los glifos y luz dorada que cae por las grietas
del techo: lo contrario de la selva (tierra, verde y madera).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_finales as pf  # noqa: E402  (yara(), texto())

W, H = 320, 240

# --- Paletas del mundo 2 (tres colores, el 0 es transparente) --------------
PAL = {
    "piedra":  [0x012, 0x245, 0x79A],      # sillar azulado
    "musgo":   [0x021, 0x153, 0x4A5],
    "oro":     [0x210, 0x962, 0xFD7],      # glifos y detalles
    "lejos1":  [0x011, 0x023, 0x134],      # arcos lejanos
    "lejos2":  [0x012, 0x134, 0x257],      # columnas medias
    "agua":    [0x024, 0x36B, 0x8DF],
    "espuma":  [0x25A, 0x9DF, 0xEFF],
    "ladrillo": [0x201, 0x624, 0xA67],     # losas y trampas (rojo apagado)
}
FONDO = 0x001                              # color de fondo de la placa
LUZ = 0xFEA                                # haz de luz (se mezcla con tramado)


def c(v):
    return gfx.rgb(v)


def lienzo(w=W, h=H, v=FONDO):
    return [[c(v)] * w for _ in range(h)]


def pon(img, x, y, v):
    if 0 <= x < len(img[0]) and 0 <= y < len(img):
        img[y][x] = c(v)


def rect(img, x0, y0, x1, y1, v):
    for y in range(y0, y1):
        for x in range(x0, x1):
            pon(img, x, y, v)


def tramado(x, y, nivel):
    """Tramado ordenado 4x4: nivel 0..16."""
    m = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    return m[y & 3][x & 3] < nivel


# --- Capas --------------------------------------------------------------
def techo(img, cam):
    """Sillares oscuros con raíces colgando; dos grietas dejan pasar la luz."""
    p = PAL["piedra"]
    rnd = random.Random(3)
    rect(img, 0, 16, W, 44, p[0])
    for fila, y in enumerate(range(16, 44, 8)):
        for x in range(-(cam % 32) - (16 if fila % 2 else 0), W, 32):
            rect(img, x, y, x + 31, y + 1, 0x001)            # juntas
            rect(img, x + 31, y, x + 32, y + 8, 0x001)
            if rnd.random() < .5:
                rect(img, x + 3, y + 3, x + 9, y + 4, p[1])
    raiz = PAL["musgo"]
    for k in range(9):
        x = (k * 47 + 13 - cam) % W
        largo = 8 + (k * 7) % 22
        for y in range(44, 44 + largo):
            pon(img, x + int(math.sin(y / 5 + k)), y, raiz[1] if y % 5 else raiz[2])
    # borde inferior del techo, irregular
    for x in range(W):
        for y in range(40, 44 + ((x + cam) * 7 % 5)):
            pon(img, x, y, p[0] if y < 43 else p[1])


def lejos(img, cam):
    """Capa lejana (banda 1): arcos y columnas en la bruma, muy oscuros."""
    p = PAL["lejos1"]
    base = 48
    paso = 56
    for k in range(-1, W // paso + 3):
        x = k * paso - cam % paso
        rect(img, x + 18, base + 4, x + 30, 150, p[1])         # columna
        rect(img, x + 16, base + 2, x + 32, base + 6, p[2])    # capitel
        for dx in range(-paso // 2 + 10, paso // 2 - 10):      # arco hacia la siguiente
            yy = base + 18 - int(math.sqrt(max(0, (paso // 2 - 10) ** 2 - dx * dx)) * .45)
            for y in range(yy, yy + 4):
                pon(img, x + 24 + paso // 2 + dx, y, p[2] if y == yy else p[1])


def medio(img, cam):
    """Capa media (banda 2): columnas con friso de serpientes, en oro viejo."""
    p, o = PAL["lejos2"], PAL["oro"]
    paso = 96
    for k in range(-1, W // paso + 3):
        x = k * paso - cam % paso + 40
        rect(img, x, 52, x + 22, 150, p[1])
        rect(img, x, 52, x + 3, 150, p[2])                     # luz por la izquierda
        rect(img, x + 19, 52, x + 22, 150, p[0])               # sombra
        rect(img, x - 3, 48, x + 25, 56, p[2])
        rect(img, x - 3, 56, x + 25, 58, p[0])
        for i in range(4):                                     # ondas de serpiente
            for yy in range(66, 112):
                px_ = x + 11 + int(5 * math.sin((yy + i * 3) / 4.5))
                if i == 0:
                    pon(img, px_, yy, o[1] if yy % 9 else o[2])
        pon(img, x + 11, 64, o[2])                              # ojo
        rect(img, x - 2, 150, x + 24, 154, p[0])


def haz(img, x0, ancho, t, fuerza=7):
    """Haz de luz diagonal desde una grieta: tramado, parpadea con t."""
    for y in range(44, 176):
        izq = x0 + (y - 44) * 0.55
        for x in range(int(izq), int(izq + ancho + (y - 44) * .18)):
            n = fuerza - (y - 44) * fuerza / 150 + math.sin(t + y / 9) * 1.2
            if 0 <= x < W and tramado(x, y, max(0, int(n))):
                v = img[y][x]
                img[y][x] = tuple(min(255, (a * 3 + b) // 4) for a, b in zip(v, c(LUZ)))


def sillar(img, x, y, w=16, h=16, musgo=False, seed=0):
    p = PAL["piedra"]
    rnd = random.Random(seed)
    rect(img, x, y, x + w, y + h, p[1])
    rect(img, x, y, x + w, y + 1, p[2])                        # luz arriba
    rect(img, x, y, x + 1, y + h, p[2])
    rect(img, x, y + h - 1, x + w, y + h, p[0])                # sombra abajo
    rect(img, x + w - 1, y, x + w, y + h, p[0])
    for _ in range(3):                                         # grano
        pon(img, x + rnd.randrange(2, w - 2), y + rnd.randrange(3, h - 2), p[0])
    if rnd.random() < .35:                                     # grieta
        gx = x + rnd.randrange(4, w - 4)
        for k in range(rnd.randrange(4, 8)):
            pon(img, gx + (k % 2), y + 3 + k, p[0])
    if musgo:
        m = PAL["musgo"]
        for dx in range(w):
            for dy in range(1 + (dx * 5 + seed) % 4):
                pon(img, x + dx, y + dy, m[1] if dy else m[2])


def suelo(img, x0, x1, y, cam, sem=1):
    for x in range(x0, x1, 16):
        for fila in range(0, 4):
            sillar(img, x - cam % 16 * 0 + 0, y + fila * 16, musgo=(fila == 0),
                   seed=(x // 16) * 5 + fila * 11 + sem)


def agua(img, y0, t, cam):
    """Agua: banda de olas (scroll por línea) y fondo con ruina sumergida."""
    a, e = PAL["agua"], PAL["espuma"]
    for y in range(y0, H):
        prof = (y - y0) / (H - y0)
        for x in range(W):
            base = img[y][x]
            fx = x + int(3 * math.sin(t * 1.3 + y / 3.0) * (1 - prof) + cam * .1)
            if y < y0 + 3:
                v = e[2] if tramado(fx, y, 6 + int(4 * math.sin(fx / 7 + t))) else e[1]
            else:
                v = a[0] if prof > .55 else (a[1] if tramado(fx, y, 7) else a[0])
            # translucidez: mezcla con lo que había debajo (la ruina sumergida)
            m = 4 if y < y0 + 3 else 3
            img[y][x] = tuple((b * (4 - m) + u * m) // 4 for b, u in zip(base, c_(v)))
        if (y - y0) % 7 == 3:                                  # reflejo de las olas
            for x in range(0, W, 5):
                pon(img, x + (y * 3 + int(t * 2)) % 5, y, e[0])


def c_(v):
    return gfx.rgb(v)


def ruina_sumergida(img, y0, cam):
    p = PAL["lejos2"]
    for k in range(-1, 6):
        x = k * 80 - cam % 80 + 20
        rect(img, x, y0 + 12, x + 18, H, p[0])
        rect(img, x, y0 + 12, x + 5, H, p[1])
        rect(img, x - 4, y0 + 8, x + 22, y0 + 14, p[1])


def dardos(img, x, y, fase):
    """Boca de dardos en la pared y el dardo en vuelo."""
    l, o = PAL["ladrillo"], PAL["oro"]
    rect(img, x, y, x + 10, y + 12, l[1])
    rect(img, x, y, x + 10, y + 1, l[2])
    rect(img, x + 2, y + 4, x + 8, y + 8, 0x000)               # la boca
    if fase is not None:
        dx = x - 6 - fase * 14
        rect(img, dx, y + 5, dx + 9, y + 6, o[2])              # cuerpo del dardo
        pon(img, dx - 1, y + 5, o[1])
        pon(img, dx + 9, y + 4, l[2])
        pon(img, dx + 9, y + 6, l[2])
        if fase < 2:
            pon(img, x - 1, y + 5, 0xFFF)                      # fogonazo


def losa(img, x, y):
    """Losa de presión del suelo (se hunde) y su aviso."""
    l, o = PAL["ladrillo"], PAL["oro"]
    rect(img, x, y + 2, x + 16, y + 6, l[1])
    rect(img, x, y + 2, x + 16, y + 3, l[2])
    for i in range(2, 14, 3):
        pon(img, x + i, y + 4, o[1])


def piedra_apoyo(img, x, y, ancho, seed):
    for dx in range(0, ancho, 16):
        sillar(img, x + dx, y, musgo=True, seed=seed + dx)
    rect(img, x, y + 16, x + ancho, y + 20, PAL["piedra"][0])


# --- HUD: el mismo del mundo 1 (src/hud.s: filas 1 y 2 sobre fondo negro) ---
_TILES = None


def tile(img, col, fila, nombre, pal, k=0):
    """Un tile de gfx/fondo/tiles.txt en la celda (col, fila), con su paleta fN."""
    global _TILES
    if _TILES is None:
        _TILES = {b[1]: b for b in gfx.lee_tiles("gfx/fondo/tiles.txt")[0]}
    filas = _TILES[nombre][5]
    pal1 = gfx.lee_paletas("gfx/paletas.txt")
    for r in range(8):
        for x in range(8):
            v = int(filas[r][k * 8 + x])
            if v:
                pon(img, col * 8 + x, fila * 8 + r, pal1[pal * 4 + v])


def texto_celda(img, col, fila, s):
    for k, ch in enumerate(s):
        for r, f in enumerate(menu.letra(ch)):
            for x, cc in enumerate(f):
                if cc != ".":
                    pon(img, (col + k) * 8 + x, fila * 8 + r, 0xEDB)


def hud(img, nivel="TEMPLO 2-1", vidas=3, jade=12):
    rect(img, 0, 0, W, 24, 0x000)                  # la banda fija: filas 0-2
    for k, n in enumerate(("T_CORAZON",) * 3 + ("T_CORAZON_V",)):
        tile(img, 1 + k, 1, n, 2)
    tile(img, 7, 1, "T_JADE", 1)
    texto_celda(img, 8, 1, "%02d" % jade)
    texto_celda(img, 14, 1, "VIDAS %d" % vidas)
    texto_celda(img, 1, 2, nivel)
    tile(img, 14, 2, "T_LANZA", 2)
    for col, pal in ((17, 2), (18, 0), (19, 1)):   # huecos de los sellos
        tile(img, col, 2, "T_SELLO_HUD", pal)


# --- Escena ---------------------------------------------------------------
def escena(cam, t, yara_x, frame, dardo, con_texto=True):
    img = lienzo()
    lejos(img, cam // 4)                       # banda lejana: 1/4
    medio(img, cam // 2)                       # banda media: 1/2
    techo(img, cam)
    haz(img, 70 - cam // 4, 22, t)
    haz(img, 230 - cam // 3, 18, t + 2, 6)
    suelo_y = 160
    # El suelo del juego (camina con la cámara completa)
    for x0, x1 in ((-64, 112), (176, 224), (272, 400), (448, 640)):
        for x in range(x0, x1, 16):
            sx = x - cam
            if -16 <= sx < W:
                for fila in range(0, 2):
                    sillar(img, sx, suelo_y + fila * 16, musgo=(fila == 0), seed=x // 16 * 5 + fila)
    for sx, sy in ((148 - cam, 176), (240 - cam, 184)):        # columnas rotas
        if -20 <= sx < W:
            piedra_apoyo(img, sx, sy, 16, 7)
    losa(img, 92 - cam, suelo_y - 6)
    dardos(img, 308 - cam, 124, dardo)
    ruina_sumergida(img, 190, cam // 2)
    agua(img, 192, t, cam)
    # Yara sobre el suelo
    pf.yara(img, yara_x, suelo_y - 32, frame)
    # HUD de maqueta
    hud(img)
    if con_texto:
        pf.texto(img, "EL AGUA SUBIO. LA PIEDRA RECUERDA.", 32)
    return img


# --- Exterior (2-1 y 2-2): ruinas inundadas al aire libre ------------------
def cielo(img, cam, t):
    """Atardecer: degradado por bandas (el color de fondo por franja del
    hardware) con tramado entre ellas, sol bajo y nubes en la banda lenta."""
    cols = ((0x012, 0), (0x246, .45), (0x9A8, .8), (0xFB6, 1.0))
    for y in range(16, 200):
        u = min(1.0, (y - 16) / 160)
        for (c0, u0), (c1, u1) in zip(cols, cols[1:]):
            if u0 <= u <= u1:
                k = (u - u0) / (u1 - u0)
                comp = [((c0 >> sh & 15) * (1 - k) + (c1 >> sh & 15) * k) for sh in (8, 4, 0)]
                break
        for x in range(W):
            v = 0
            for ch, sh in zip(comp, (8, 4, 0)):
                b = int(ch)
                v |= min(15, b + (1 if tramado(x, y, int((ch - b) * 16)) else 0)) << sh
            img[y][x] = c(v)
    sx = 141 - cam // 8
    for y in range(80, 150):                                    # el sol y su halo
        for x in range(sx - 40, sx + 40):
            d = math.hypot(x - sx, (y - 128) * 1.1)
            if d < 13:
                pon(img, x, y, 0xFFE)
            elif d < 30 and tramado(x, y, int(9 - (d - 13) / 2)):
                pon(img, x, y, 0xFD9)
    nube = 0x57A
    for k in range(5):                                          # nubes alargadas
        x0 = (k * 97 - cam // 6 + int(t * 2)) % (W + 80) - 40
        y0 = 40 + (k * 23) % 40
        for dy in range(4):
            for dx in range(int(40 - dy * 7)):
                pon(img, x0 + dx + dy * 3, y0 + dy, nube if dy < 3 else 0x346)


def templos(img, cam):
    """Capa lejana: templos escalonados medio hundidos, en silueta."""
    p = PAL["lejos1"]
    paso = 170
    for k in range(-1, W // paso + 3):
        x = k * paso - cam % paso
        for nivel in range(5):                                  # pirámide en gradas
            ancho = 96 - nivel * 16
            rect(img, x + 48 - ancho // 2, 150 - (nivel + 1) * 10, x + 48 + ancho // 2, 150 - nivel * 10, p[1] if nivel % 2 else p[0])
        rect(img, x + 40, 90, x + 56, 100, p[1])               # santuario
        rect(img, x + 36, 86, x + 60, 90, p[0])
        rect(img, x + 46, 78, x + 50, 86, p[0])                 # remate
        for j in range(5):                                      # ventanas: luz del ocaso
            pon(img, x + 42 + j * 3, 94, 0xFD8)
        rect(img, x + 100, 110, x + 112, 150, p[0])             # torre rota
        rect(img, x + 100, 110, x + 104, 118, p[1])
        rect(img, x + 108, 104, x + 112, 110, p[1])


def niebla(img, y0, y1, nivel, cam, t):
    for y in range(y0, y1):
        for x in range(W):
            k = int(nivel * (1 - abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2))))
            if tramado(x + int(cam * .3 + t * 3), y, k):
                v = img[y][x]
                img[y][x] = tuple((a * 2 + b) // 3 for a, b in zip(v, c(0x9BB)))


def columnas_ext(img, cam):
    """Capa media: columnas y arcos rotos con enredaderas, sobre la niebla."""
    p, m = PAL["lejos2"], PAL["musgo"]
    paso = 110
    rnd = random.Random(8)
    for k in range(-1, W // paso + 3):
        x = k * paso - cam % paso + 30
        alto = 60 + (k * 37) % 40
        top = 160 - alto
        rect(img, x, top, x + 18, 160, p[1])
        rect(img, x, top, x + 3, 160, p[2])
        rect(img, x + 15, top, x + 18, 160, p[0])
        for dx in range(18):                                    # rotura dentada
            rect(img, x + dx, top - (dx * 7 + k) % 5, x + dx + 1, top, p[1])
        for i in range(0, alto, 11):                            # juntas
            rect(img, x, top + i, x + 18, top + i + 1, p[0])
        for j in range(3):                                      # enredadera
            xx = x + 3 + j * 6
            for y in range(top, top + 14 + (k * 5 + j * 9) % 24):
                pon(img, xx + int(math.sin(y / 4 + j)), y, m[1] if y % 4 else m[2])
        if k % 2 == 0:                                          # arco roto a la siguiente
            for dx in range(18, paso - 18):
                yy = top + 6 - int(math.sin((dx - 18) / (paso - 36) * math.pi) * 16)
                if dx < paso * .55:
                    rect(img, x + dx, yy, x + dx + 1, yy + 5, p[1] if dx % 9 else p[0])


def escena_ext(cam, t, yara_x, frame, dardo, con_texto=True):
    img = lienzo()
    cielo(img, cam, t)
    templos(img, cam // 4)
    niebla(img, 118, 170, 7, cam, t)
    columnas_ext(img, cam // 2)
    suelo_y = 160
    for x0, x1 in ((-64, 112), (176, 224), (272, 400), (448, 640)):
        for x in range(x0, x1, 16):
            sx = x - cam
            if -16 <= sx < W:
                for fila in range(0, 2):
                    sillar(img, sx, suelo_y + fila * 16, musgo=(fila == 0), seed=x // 16 * 5 + fila)
    for sx, sy in ((148 - cam, 176), (240 - cam, 184)):
        if -20 <= sx < W:
            piedra_apoyo(img, sx, sy, 16, 7)
    losa(img, 92 - cam, suelo_y - 6)
    dardos(img, 308 - cam, 124, dardo)
    ruina_sumergida(img, 190, cam // 2)
    agua(img, 192, t, cam)
    pf.yara(img, yara_x, suelo_y - 32, frame)
    hud(img)
    if con_texto:
        pf.texto(img, "EL AGUA SUBIO. LA PIEDRA RECUERDA.", 32)
    return img


# --- Hoja de paletas ------------------------------------------------------
def hoja_paleta(ruta):
    img = lienzo(300, 150, 0x111)
    pal1 = gfx.lee_paletas("gfx/paletas.txt")
    y = 6
    for etiqueta, cols in (("MUNDO 1", [pal1[i * 4 + k] for i in range(4) for k in (1, 2, 3)]),
                           ("MUNDO 2", [v for p in PAL.values() for v in p])):
        for k, ch in enumerate(etiqueta):
            for r, f in enumerate(menu.letra(ch)):
                for x, cc in enumerate(f):
                    if cc != ".":
                        pon(img, 4 + k * 8 + x, y + r, 0xEDB)
        for i, v in enumerate(cols):
            rect(img, 4 + i * 11, y + 12, 4 + i * 11 + 10, y + 34, v)
        y += 52
    for k, n in enumerate(PAL):
        for i, ch in enumerate(n.upper()[:7]):
            for r, f in enumerate(menu.letra(ch)):
                for x, cc in enumerate(f):
                    if cc != ".":
                        pon(img, 4 + k * 33 + i * 4 + x // 2, y + r // 2, 0xAAA)
    gfx.png(ruta, img, 3)


# --- Tiles ------------------------------------------------------------------
def hoja_tiles(ruta):
    img = lienzo(256, 96, 0x001)
    sillar(img, 8, 8, musgo=False, seed=1)
    sillar(img, 28, 8, musgo=True, seed=2)
    sillar(img, 48, 8, seed=3)
    # sillar con friso de oro
    sillar(img, 68, 8, seed=4)
    o = PAL["oro"]
    for x in range(70, 82):
        pon(img, x, 14, o[1])
        pon(img, x, 18, o[1])
        pon(img, x, 16 + int(2 * math.sin(x)), o[2])
    # columna con capitel
    p = PAL["lejos2"]
    rect(img, 92, 8, 108, 12, p[2])
    rect(img, 95, 12, 105, 24, p[1])
    rect(img, 95, 12, 97, 24, p[2])
    # boca de dardos y losa
    dardos(img, 116, 12, None)
    losa(img, 136, 12)
    # techo: raíz, estalactita
    for y in range(8, 24):
        pon(img, 160 + int(math.sin(y / 3)), y, PAL["musgo"][1])
    for i in range(8):
        rect(img, 172 + i, 8, 173 + i, 8 + 16 - i * 2, PAL["piedra"][1 + i % 2])
    # agua
    for y in range(8, 24):
        for x in range(192, 208):
            pon(img, x, y, PAL["agua"][1] if tramado(x, y, 7) else PAL["agua"][0])
    for x in range(192, 208):
        pon(img, x, 8, PAL["espuma"][2])
    # cascada
    for y in range(8, 24):
        for x in range(216, 224):
            pon(img, x, y, PAL["espuma"][1 + ((x + y * 2) // 3) % 2])
    # etiquetas
    for k, (x, tx) in enumerate(((8, "SILLAR"), (28, "MUSGO"), (48, "ROTO"), (68, "FRISO"), (92, "COLUMNA"),
                                 (116, "DARDOS"), (136, "LOSA"), (160, "RAIZ"), (172, "ESTAL."),
                                 (192, "AGUA"), (216, "CASC."))):
        for i, ch in enumerate(tx):
            for r, f in enumerate(menu.letra(ch)):
                for xx, cc in enumerate(f):
                    if cc != ".":
                        pon(img, x + i * 4 + xx // 2, 30 + r // 2, 0xAAA)
    gfx.png(ruta, img, 3)


# --- La Serpiente de piedra ----------------------------------------------
def elipse(img, cx, cy, rx, ry, pal, luz=(-1, -1)):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            dx, dy = (x - cx) / rx, (y - cy) / ry
            r2 = dx * dx + dy * dy
            if r2 <= 1:
                s = dx * luz[0] + dy * luz[1]
                v = pal[2] if s > .45 else (pal[1] if s > -.35 else pal[0])
                if r2 > .8:
                    v = pal[0]
                pon(img, x, y, v)


def serpiente_img(t=0.0, boca=0.0):
    img = lienzo(320, 150, 0x011)
    p, o, m = PAL["piedra"], PAL["oro"], PAL["musgo"]
    # cuerpo: bloques solapados en S, de la cola a la cabeza, con bandas de oro
    pts = []
    for k in range(26):
        pts.append((300 - k * 9.5, 112 + 17 * math.sin(k * .42 - t) + 1.5 * k * math.sin(t)))
    for k, (x, y) in reversed(list(enumerate(pts))):
        r = 8 + k * .28
        elipse(img, x, y, r * .8, r, p)
        if k % 2 == 0:
            for yy in range(int(y - r * .8), int(y + r * .8)):
                pon(img, int(x - 1), yy, o[1])
        elif k % 4 == 1:
            pon(img, int(x + r * .3), int(y - r * .5), m[1])
    # cabeza: cuña plana, mirando a la izquierda, mandíbula abierta
    hx, hy = 70, 58 + int(5 * math.sin(-t + 0))
    ab = int(boca * 8)
    elipse(img, hx + 6, hy, 30, 15, p)                          # cráneo
    elipse(img, hx - 22, hy + 2, 17, 8, p)                      # hocico
    rect(img, hx - 38, hy + 6, hx - 6, hy + 14 + ab, 0x100)          # boca
    elipse(img, hx - 6, hy + 21 + ab, 28, 6, p)                      # mandíbula inferior
    for i in range(3):                                          # colmillos
        for j in range(8 - i * 2):
            for w_ in range(max(1, (8 - i * 2 - j) // 3)):
                pon(img, hx - 34 + i * 10 + w_, hy + 6 + j, 0xEEE)
                pon(img, hx - 30 + i * 10 + w_, hy + 20 + ab - j, 0xCCC)
    largo = int(4 + 6 * max(0, math.sin(t * 2)))                 # lengua bífida
    for k in range(largo):
        pon(img, hx - 38 - k, hy + 10 + (k // 3), 0xC24)
    pon(img, hx - 38 - largo, hy + 8 + largo // 3, 0xC24)
    pon(img, hx - 38 - largo, hy + 12 + largo // 3, 0xC24)
    for k in range(7):                                          # cresta de piedra
        for j in range(5 + k % 3 * 3):
            pon(img, hx + 2 + k * 5, hy - 14 - j + k, p[2] if j % 3 else p[1])
    elipse(img, hx - 14, hy - 4, 6, 4, [0x031, 0x4C7, 0xBFC] if math.sin(t * 3) > 0 else [0x042, 0x6EA, 0xFFF])   # ojo de jade
    pon(img, hx - 14, hy - 5, 0xFFF)
    for i in range(8):                                          # glifos de oro
        pon(img, hx + i * 3, hy - 8 + int(2 * math.sin(i)), o[2])
    for k in range(14):                                         # grieta con luz
        pon(img, hx + 14 + k // 2, hy - 8 + k, 0xFE8 if k % 3 else 0xFB4)
    return img


def serpiente(ruta):
    gfx.png(ruta, serpiente_img(), 3)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    hoja_paleta(os.path.join(carpeta, "paleta.png"))
    hoja_tiles(os.path.join(carpeta, "tiles.png"))
    serpiente(os.path.join(carpeta, "serpiente.png"))
    gfx.png(os.path.join(carpeta, "escena_2-3_interior.png"), escena(0, 0.0, 70, "QUIETA1_L", None), 3)
    gfx.png(os.path.join(carpeta, "escena_2-1.png"), escena_ext(0, 0.0, 70, "QUIETA1_L", None), 3)
    # GIF: Yara camina hacia la derecha y la cámara la sigue
    cuadros = []
    for k in range(24):
        cam = k * 6
        frame = "CAMINA%d_L" % (k % 8 + 1)
        dardo = k // 2 % 6 if 8 <= k < 20 else None
        cuadros.append(animar.escala(escena_ext(cam, k * .5, 100, frame, dardo, con_texto=False), 2))
    animar.gif(os.path.join(carpeta, "escena_2-1.gif"), cuadros, 90)
    cs = []
    for k in range(24):
        a = k / 24 * 2 * math.pi
        cs.append(animar.escala(serpiente_img(a, .5 - .5 * math.cos(a * 2)), 3))
    animar.gif(os.path.join(carpeta, "serpiente.gif"), cs, 80)
    print("listo:", carpeta)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2")
