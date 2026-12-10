"""Propuesta de la pantalla de carga (2026-12-07): la Lanza de Obsidiana se
enciende de la contera a la punta mientras OBSIDIAN.DAT pasa a la PSRAM.

Uso: python tools/pantalla_carga.py graficos/propuestas/carga
     python tools/pantalla_carga.py chr output/sd/CARGA.CHR

El segundo escribe CARGA.CHR para el juego (carga.s): el almacén lo pone el
primero en OBSIDIAN.DAT para que llegue en el primer trozo. Formato:
    90 B      la Lanza, 3 filas x 30 columnas: tile del banco 1 (0 = vacía)
    3 x 6 B   colores 1-3 de la paleta de la hoja encendida (bajo, alto) para
              el destello: oro claro, oro y la suya
    tabla de vid_gfx: tipo 2 (fondo, banco 1), índice, 16 B; $FF; paletas
    (entrada, bajo, alto); $FF
Paletas en el juego (la 2 es la del texto y la entrada 15, paleta 3 color 3,
es el color de fondo global, así que la 3 no se usa):

Escribe carga.png (a medio cargar), carga_fin.png, carga.gif y la hoja de
tiles sobre fondo claro (tiles_carga.png).

Cómo funciona en la placa: la Lanza son tiles de fondo (30 columnas x 3
filas) que se dibujan una vez; el .DAT se carga en ~15 trozos de 4 KB y tras
cada trozo se cambia la PALETA de dos columnas más (atributo de la celda):
apagada -> encendida, y las dos del frente en la paleta del resplandor. No
hay que escribir tiles mientras carga: sólo atributos. Al acabar, la hoja
destella entera (un color de paleta) y aparece el título.

Paletas (índices 1-3 con el mismo sentido en el asta y en la hoja: sombra,
cuerpo, luz):
    p1 asta apagada   p2 asta encendida
    p3 hoja apagada   p4 hoja encendida (obsidiana con el reflejo del fuego)
    p5 el frente que se enciende (oro)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402

FONDO = 0x011
PAL = {1: [0x210, 0x321, 0x432], 2: [0x421, 0x853, 0xDA6],
       3: [0x101, 0x213, 0x324], 4: [0x102, 0x437, 0xFB8],
       5: [0x630, 0xC72, 0xFE9], 6: [0xFC8, 0xFE9, 0xFFF]}
TEXTO = 0xBA8
ANCHO, ALTO = 240, 24            # la Lanza: 30 x 3 tiles
COL0, FILA0 = 5, 13              # dónde va en la pantalla (en tiles)
HOJA = 168                       # x donde empieza la hoja (columna 21)
PASOS = 15                       # trozos del .DAT


def lanza():
    """La Lanza en índices 0-3 (240 x 24): contera, asta con la empuñadura
    de cuero, la atadura de cordel y la hoja de obsidiana tallada a lascas."""
    g = [[0] * ANCHO for _ in range(ALTO)]
    def px(x, y, v):
        if 0 <= x < ANCHO and 0 <= y < ALTO:
            g[y][x] = v
    # el asta (y 10-13) con la veta de la madera
    for x in range(4, HOJA):
        px(x, 10, 3)
        px(x, 11, 1 if (x * 7) % 23 == 0 else 2)
        px(x, 12, 2)
        px(x, 13, 1)
    # la contera: punta de hueso redondeada
    for x in range(0, 6):
        m = min(2, x // 2)
        for y in range(11 - m, 13 + m):
            px(x, y, 3 if y == 11 - m else 2 if y < 13 else 1)
    # la empuñadura: tiras de cuero en diagonal (y 9-14)
    for x in range(36, 76):
        for y in range(9, 15):
            v = 3 if (x + y) % 5 == 0 else 2 if (x + y) % 5 in (1, 2) else 1
            px(x, y, 1 if y in (9, 14) and v == 3 else v)
    # la atadura de la hoja: cordel en espiga (y 7-16) con dos vueltas
    for x in range(146, HOJA + 2):
        for y in range(7, 17):
            borde = y in (7, 16)
            v = 1 if borde else 3 if (x - y) % 4 == 0 else 2 if (x + y) % 4 else 1
            px(x, y, v)
    for x in (150, 151, 161, 162):              # las vueltas que sobresalen
        for y in range(6, 18):
            px(x, y, 3 if y < 9 else 2 if y < 15 else 1)
    # la hoja: hoja de laurel, la punta a la derecha
    largo = ANCHO - HOJA - 1
    for x in range(HOJA, ANCHO):
        t = (x - HOJA) / largo
        h = 10.5 * math.sin(math.pi * min(1.0, t ** 0.75)) ** 0.9
        if t < 0.08:
            h = max(h, 4)
        h = int(round(h))
        for y in range(12 - h, 12 + h):
            dy = y - 11.5
            arriba = dy < 0
            hondo = (h - abs(dy)) / max(h, 1)            # 0 en el filo, 1 en el centro
            if abs(dy) >= h - 1:
                v = 3 if arriba else 1                   # filo: arriba con luz
            elif arriba and hondo < 0.75 and (x + int(dy * 1.4)) % 7 in (0, 1):
                v = 2                                    # lascas de arriba (diagonal)
            elif arriba and hondo < 0.4 and (x + int(dy * 1.4)) % 7 == 2:
                v = 3                                    # su borde con luz
            elif not arriba and hondo < 0.6 and (x - int(dy * 1.4)) % 9 == 0:
                v = 2                                    # lascas de abajo, en sombra
            elif -1.5 < dy < 0 and 0.1 < t < 0.8 and x % 6:
                v = 2                                    # la arista central
            else:
                v = 1
            px(x, y, v)
    return g


def tipo(col):
    """La paleta apagada y la encendida de cada columna de tiles."""
    return (3, 4) if col * 8 >= HOJA + 2 else (1, 2)


def pantalla(paso, destello=0):
    """La pantalla con `paso` trozos cargados (0..PASOS). destello: tras
    acabar, 1-2 la hoja en el oro del resplandor y 3 la vuelta a la calma."""
    img = [[gfx.rgb(FONDO)] * 320 for _ in range(240)]
    g = lanza()
    n = ANCHO // 8
    encendidas = paso * n // PASOS
    for y in range(ALTO):
        for x in range(ANCHO):
            v = g[y][x]
            if not v:
                continue
            col = x // 8
            apag, enc = tipo(col)
            if destello in (1, 2) and apag == 3:
                p = 6 if destello == 1 else 5
            elif col < encendidas:
                p = enc
            elif col < encendidas + 2 and paso < PASOS:
                p = 5                                   # el frente que se enciende
            else:
                p = apag
            img[FILA0 * 8 + y][COL0 * 8 + x] = gfx.rgb(PAL[p][v - 1])
    def txt(s, col, fila, c):
        for k, ch in enumerate(s):
            for r, f in enumerate(menu.letra(ch)):
                for x, b in enumerate(f):
                    if b != ".":
                        img[fila * 8 + r][(col + k) * 8 + x] = gfx.rgb(c)
    txt("CARGANDO", 16, 18, TEXTO if paso < PASOS else 0xFE9)
    return img


def hoja_tiles(ruta):
    g = lanza()
    vistos = []
    for ty in range(ALTO // 8):
        for tx in range(ANCHO // 8):
            t = tuple(tuple(g[ty * 8 + y][tx * 8 + x] for x in range(8)) for y in range(8))
            if any(any(f) for f in t) and t not in vistos:
                vistos.append((t, tx))
    cols = 16
    filas = (len(vistos) + cols - 1) // cols
    img = [[gfx.rgb(0xBCC)] * (cols * 10 + 2) for _ in range(filas * 10 + 2)]
    for i, (t, tx) in enumerate(vistos):
        x0, y0 = 2 + (i % cols) * 10, 2 + (i // cols) * 10
        p = tipo(tx)[1]
        for y in range(8):
            for x in range(8):
                if t[y][x]:
                    img[y0 + y][x0 + x] = gfx.rgb(PAL[p][t[y][x] - 1])
    gfx.png(ruta, img, 4)
    return len(vistos)


# paleta de la propuesta -> paleta del juego
PAL_JUEGO = {1: 1, 2: 4, 3: 5, 4: 6, 5: 7}
HOJA_COL = 22                    # primera columna de la hoja (carga.s)
PAL_TEXTO = 2


def color(c):
    return bytes([c & 0xFF, c >> 8])


def entrada(p, c):
    return (p * 4 + c) if p < 4 else (32 + (p - 4) * 4 + c)


def chr_juego(ruta):
    g = lanza()
    n = ANCHO // 8
    assert all((tipo(c)[0] == 3) == (c >= HOJA_COL) for c in range(n))
    tiles, mapa = [], bytearray()
    for ty in range(ALTO // 8):
        for tx in range(n):
            t = tuple("".join(str(g[ty * 8 + y][tx * 8 + x]) for x in range(8)) for y in range(8))
            if not any(int(c) for f in t for c in f):
                mapa.append(0)
                continue
            if t not in tiles:
                tiles.append(t)
            mapa.append(tiles.index(t) + 1)
    assert len(tiles) <= 255
    out = bytearray(mapa)
    for p in (6, 5, 4):                                   # el destello de la hoja
        out += b"".join(color(c) for c in PAL[p])
    for i, t in enumerate(tiles):
        out += bytes([2, i + 1]) + bytes(gfx.planos(t))
    out.append(0xFF)
    for p, pj in PAL_JUEGO.items():
        for k, c in enumerate(PAL[p]):
            out += bytes([entrada(pj, k + 1)]) + color(c)
    out += bytes([entrada(PAL_TEXTO, 3)]) + color(TEXTO)
    out.append(0xFF)
    open(ruta, "wb").write(bytes(out))
    print("CARGA.CHR: %d B, %d tiles" % (len(out), len(tiles)))


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "carga.png"), pantalla(7), 3)
    gfx.png(os.path.join(carpeta, "carga_fin.png"), pantalla(PASOS, 1), 3)
    cuadros = [pantalla(k) for k in range(PASOS + 1)]
    cuadros += [pantalla(PASOS, 1), pantalla(PASOS, 2), pantalla(PASOS, 3)] + [pantalla(PASOS)] * 3
    animar.gif(os.path.join(carpeta, "carga.gif"), cuadros, 180)
    n = hoja_tiles(os.path.join(carpeta, "tiles_carga.png"))
    print("tiles de la Lanza: %d" % n)


if __name__ == "__main__":
    if sys.argv[1] == "chr":
        chr_juego(sys.argv[2])
    else:
        main(sys.argv[1])
