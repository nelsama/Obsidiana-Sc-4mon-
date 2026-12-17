"""Propuesta de arte (2026-12-17): la Lanza de Obsidiana de Yara en la fase 3 del 3-5.

Compara la lanza de siempre (LANZA_V 3x28 en mano, LANZA_H 16x3 en la estocada y al lanzarla; gfx/yara/
animaciones.txt) con una más grande y de otro diseño: la lanza del General (asta de madera y hoja de
obsidiana de reflejo frío), más grande. Tres colores (a, b, c), como la paleta de sprite 3; el filo parpadea
entre c y c2. Sobre fondo claro. No se usa en el build.

Uso: python tools/propuesta_lanza3.py salida.png
"""
import sys
from PIL import Image, ImageDraw

AHORA = {"a": 0x101, "b": 0x963, "c": 0x86B}
NUEVA = {"a": 0x224, "b": 0x863, "c": 0x68B}          # como la del General: hoja de obsidiana (reflejo frío), asta de madera
FONDO = (232, 232, 224)


def rgb(v, k=17):
    return ((v >> 8) & 15) * k, ((v >> 4) & 15) * k, (v & 15) * k


AHORA_V = """.a.
.c.
aca
aca
.a.
.b.
.b.
.b.
.b.
.b.
3b.
.b.
.b3
.b3
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.
.b.""".replace("3", "b").split("\n")
AHORA_H = ["............aa..", "bbbbbbbbbbbaccca", "............aa.."]


def nueva_h(largo=40):
    """Estocada y vuelo: 40 x 7, la punta a la derecha. La del General: asta larga de madera y hoja de obsidiana
    en forma de hoja (ancha en el medio, reflejo frío en el filo). Las losetas de 8 px se repiten (asta, 8 de periodo)."""
    g = [["."] * largo for _ in range(7)]
    for x in range(0, 26):                                   # el asta, con vetas y un nudo cada 8
        g[3][x] = "a" if x % 8 == 5 else "b"
        if x % 8 == 2:
            g[2][x] = "b"
    for y in (2, 3, 4):                                      # la unión
        g[y][26] = "a"
    perfil = (1, 2, 2, 3, 3, 3, 3, 2, 2, 2, 1, 1, 0)         # media anchura de la hoja, de la base a la punta
    for i, h in enumerate(perfil):
        x = 27 + i
        for dy in range(-h, h + 1):
            g[3 + dy][x] = "c" if dy == -h and h else "a"    # el filo de arriba refleja la luz
        if h >= 2 and i % 4 == 1:
            g[3][x] = "c"
    return ["".join(f) for f in g]


def losetas():
    """Los 6 patrones de sprite del juego (8x8, con 0-3 por 'a b c'): horizontal (asta, empalme, punta) y
    vertical con la punta arriba (punta, empalme, asta). Se devuelven por separado para sala.py."""
    h = [f + "." for f in nueva_h()] + ["." * 41]              # 8 filas x 40 columnas (la 8.ª, vacía)
    h = [f[:40] for f in h]
    col = {".": "0", "a": "1", "b": "2", "c": "3"}
    hor = [tuple("".join(col[c] for c in fila[8 * k:8 * k + 8]) for fila in h) for k in range(5)]
    # vertical: fila = 39 - x, columna = y (la punta arriba)
    ver = [[col[h[y][39 - r]] for y in range(8)] for r in range(40)]
    vert = [tuple("".join(f) for f in ver[8 * k:8 * k + 8]) for k in range(5)]
    return hor, vert


def nueva_v():
    """En mano (vertical), la punta arriba: 7 x 40."""
    h = nueva_h()
    return ["".join(h[y][39 - r] for y in range(7)) for r in range(40)]


def dibuja(d, g, ox, oy, k, pal):
    for y, f in enumerate(g):
        for x, ch in enumerate(f):
            if ch in pal:
                d.rectangle([ox + x * k, oy + y * k, ox + x * k + k - 1, oy + y * k + k - 1], fill=rgb(pal[ch]))


def main(salida):
    k = 8
    img = Image.new("RGB", (900, 780), FONDO)
    d = ImageDraw.Draw(img)
    d.text((10, 8), "AHORA (la lanza de siempre)", fill=(0, 0, 0))
    d.text((10, 368), "PROPUESTA (la Lanza de Obsidiana, fase 3)", fill=(0, 0, 0))
    d.rectangle([20, 30, 20 + 3 * 0 + 24 * 2, 30 + 32 * 2], outline=(150, 150, 150))
    d.text((26, 36 + 32 * 2), "Yara 32 px", fill=(90, 90, 90))
    dibuja(d, AHORA_V, 120, 30, k, AHORA)
    dibuja(d, AHORA_H, 300, 60, k, AHORA)
    dibuja(d, AHORA_H, 300, 140, k, AHORA)
    d.text((300, 40), "estocada / en vuelo (16 px)", fill=(0, 0, 0))
    d.text((100, 6 + 20), "en mano (28 px)", fill=(0, 0, 0))
    d.rectangle([20, 390, 20 + 24 * 2, 390 + 32 * 2], outline=(150, 150, 150))
    d.text((26, 396 + 32 * 2), "Yara 32 px", fill=(90, 90, 90))
    dibuja(d, nueva_v(), 120, 390, k, NUEVA)
    dibuja(d, nueva_h(), 300, 420, k, NUEVA)
    clara = dict(NUEVA, c=0xCDF)
    dibuja(d, nueva_h(), 300, 500, k, clara)
    d.text((300, 398), "estocada / en vuelo (40 px): el filo parpadea", fill=(0, 0, 0))
    d.text((100, 376), "en mano (40 px)", fill=(0, 0, 0))
    if len(sys.argv) > 2:                                    # la lanza del General en el juego, como referencia
        ref = Image.open(sys.argv[2]).convert("RGB")
        img.paste(ref, (560, 60))
        d.text((560, 40), "la del General en el juego", fill=(0, 0, 0))
    img.save(salida)


if __name__ == "__main__":
    main(sys.argv[1])
