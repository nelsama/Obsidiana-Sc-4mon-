"""Hoja de comparación de propuestas de sprite (no se usa en el build).

Uso: python tools/propuestas.py gfx/archivo/propuestas.txt salida.png

Formato:
    paleta NOMBRE fondo=RGB  c1 c2 c3 | c1 c2 c3 | ...   (una por franja de 8 px)
    sprite NOMBRE ANCHOxALTO  bandas=0012...             (paleta de cada franja)
    seguido de ALTO filas de ANCHO caracteres (. 1 2 3)

Cada sprite se pinta con cada paleta, ampliado x6 y a tamaño de pantalla (x2),
sobre el color de fondo de la paleta.
"""
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
import gfx  # noqa: E402

ESC, ESC2 = 6, 2


def lee(ruta):
    paletas, sprites = [], []
    lineas = [l.split("#")[0].rstrip() for l in open(ruta, encoding="utf-8")]
    lineas = [l.strip() for l in lineas if l.strip()]
    i = 0
    while i < len(lineas):
        p = lineas[i].split()
        if p[0] == "paleta":
            fondo = int(p[2].split("=")[1], 16)
            franjas = [[int(c, 16) for c in g.split()] for g in " ".join(p[3:]).split("|")]
            paletas.append((p[1], fondo, franjas))
            i += 1
        elif p[0] == "sprite":
            w, h = map(int, p[2].split("x"))
            bandas = [int(c) for c in p[3].split("=")[1]]
            filas = lineas[i + 1:i + 1 + h]
            for f in filas:
                assert len(f) == w and set(f) <= set(".123"), (p[1], f, len(f))
            assert len(bandas) * 8 >= h, p[1]
            sprites.append((p[1], w, h, bandas, filas))
            i += 1 + h
        else:
            raise SystemExit("línea rara: " + lineas[i])
    return paletas, sprites


def main(origen, destino):
    paletas, sprites = lee(origen)
    celdas = []                                   # (x0, y0, w, h, px)
    x, y, alto = 8, 8, 0
    for _, fondo, franjas in paletas:
        x, alto = 8, 0
        for nombre, w, h, bandas, filas in sprites:
            def px(cx, cy, filas=filas, bandas=bandas, franjas=franjas, fondo=fondo):
                c = filas[cy][cx]
                if c == ".":
                    return gfx.rgb(fondo)
                return gfx.rgb(franjas[bandas[cy // 8]][int(c) - 1])
            celdas.append((x, y, w * ESC, h * ESC, w, h, px, fondo))
            celdas.append((x + w * ESC + 6, y + h * ESC - h * ESC2, w * ESC2, h * ESC2, w, h, px, fondo))
            x += w * ESC + w * ESC2 + 24
            alto = max(alto, h * ESC)
        y += alto + 16
    ancho = max(c[0] + c[2] for c in celdas) + 8
    img = [[(60, 60, 60)] * ancho for _ in range(y)]
    for x0, y0, wp, hp, w, h, px, fondo in celdas:
        for yy in range(-3, hp + 3):              # marco del color de fondo
            for xx in range(-3, wp + 3):
                if 0 <= y0 + yy < len(img) and 0 <= x0 + xx < ancho:
                    img[y0 + yy][x0 + xx] = gfx.rgb(fondo)
        for yy in range(hp):
            for xx in range(wp):
                img[y0 + yy][x0 + xx] = px(xx * w // wp, yy * h // hp)
    gfx.png(destino, img, 1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
