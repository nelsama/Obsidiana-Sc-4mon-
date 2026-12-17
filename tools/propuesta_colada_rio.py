"""Propuesta de arte del 3-4 (2026-12-17): un río de lava amarilla en el horizonte.

Parte de una captura del juego (320x240): la lava rebosa del cráter, baja por las dos
laderas del cono, corre por lo alto del muro lejano y cae por las dos cascadas.
Estática. No se usa en el build.

Uso: python tools/propuesta_colada_rio.py captura.png salida.png
"""
import sys
from PIL import Image

OSC, NAR, AMA = (0xC3, 0x31, 0x11), (0xFF, 0x77, 0x22), (0xFF, 0xDD, 0x44)


def rio(im):
    p = im.load()

    def pon(x, y, c):
        if 0 <= x < 320 and 0 <= y - 20 < 80:       # (la imagen es la franja y 20-100 de la pantalla)
            p[x, y - 20] = c
    # 1. sobre la montaña: una costra de lava por todo el filo del cono (del borde del cráter,
    #    x 145-181 a y 58, a la base, x 106 y 220 a y 72), con dos lenguas por las laderas
    for y in range(58, 73):
        k = (y - 58) * 40 // 14
        for lado, xb in ((-1, 146), (1, 180)):
            xe = xb + lado * k                       # el filo de la ladera en esa fila
            for d in range(0, 8):                    # 8 px hacia dentro del cono
                x = xe - lado * d
                c = (AMA if d in (2, 3, 4) and (y // 2) % 3 else NAR) if d < 6 else OSC
                pon(x, y, c)
    for x in range(145, 182):                        # el cráter rebosa
        pon(x, 57, NAR)
        pon(x, 58, AMA if x % 6 < 3 else NAR)
        pon(x, 59, NAR if x % 5 else AMA)
    for x0, dx in ((152, -1), (165, 0), (174, 1)):   # lenguas por el centro del cono
        for y in range(60, 72):
            x = x0 + dx * (y - 60) // 3
            pon(x, y, AMA if y % 5 < 2 else NAR)
            pon(x + 1, y, NAR)
            pon(x - 1, y, OSC)
    # 2. y el río de lo alto del muro, de lado a lado
    for x in range(320):
        pon(x, 72, NAR)
        pon(x, 73, AMA if (x // 5) % 3 else NAR)
        pon(x, 74, OSC)
    return im


def main(captura, salida):
    a = Image.open(captura).convert("RGB").crop((0, 20, 320, 100))
    b = rio(a.copy())
    out = Image.new("RGB", (320 * 3, 80 * 3 * 2 + 12), (255, 255, 255))
    out.paste(a.resize((960, 240), Image.NEAREST), (0, 0))
    out.paste(b.resize((960, 240), Image.NEAREST), (0, 252))
    out.save(salida)


if __name__ == "__main__":
    main(*sys.argv[1:3])
