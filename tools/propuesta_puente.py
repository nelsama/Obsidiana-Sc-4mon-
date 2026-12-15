"""Propuesta de balanceo para los puentes del 3-3. No se usa en el build.

Uso: python tools/propuesta_puente.py [carpeta]

Escribe puente.gif con las dos opciones, con los dibujos que ya usa el juego
(tools/murallas.py) sobre el primer puente:

  A  ondea solo: cada tablón (8 px) sube y baja hasta 2 px, desfasado.
  B  cede bajo el peso: se hunde donde pisa Yara, la soga lo acompaña, Yara
     baja con él y rebota al caer de un salto.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import murallas as mu  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_w3 as pw  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402
import propuesta_w3_3 as p3  # noqa: E402

W, ARRIBA, ABAJO = 256, 96, 232              # ancho y líneas de pantalla que se ven
ALTO = ABAJO - ARRIBA
TORRE, PISO = 168, 184                       # línea del adarve y del puente
IZQ, DER = 48, 224                           # el puente: 11 casillas


def pinta(img, g, x0, y0, pal):
    for j, fila in enumerate(g):
        for i, v in enumerate(fila):
            x, y = x0 + i, y0 + j - ARRIBA
            if v and 0 <= x < W and 0 <= y < ALTO:
                img[y][x] = gfx.rgb(mu.COLORES[pal][v - 1])


def torre(img, x0, ancho):
    for k in range(ancho // 16):
        lado = "I" if k == 0 else "D" if k == ancho // 16 - 1 else "C"
        x = x0 + 16 * k
        top, a = mu.muro(lado, True), mu.almena(lado)
        top[0:8] = a
        pinta(img, [f for f in top[0:8]], x, TORRE, "bronce")
        pinta(img, [f for f in top[8:16]], x, TORRE + 8, "muro")
        for y in range(TORRE + 16, ABAJO, 16):
            pinta(img, mu.muro(lado, False), x, y, "muro")


def fondo(t, capas):
    cie, ciu = capas
    img = [[gfx.rgb(p3.fondo(y))] * W for y in range(ARRIBA, ABAJO)]
    for capa, y0, scroll in ((cie, 24, 40), (ciu[(t // 2) % 4], 80, 80)):
        for y in range(ARRIBA, ABAJO):
            if 0 <= y - y0 < capa.h and (y0 != 24 or y < 80):
                for x in range(W):
                    c = capa.g[y - y0][(x + scroll) % capa.w]
                    if c is not None:
                        img[y - ARRIBA][x] = gfx.rgb(c)
    g = mu.lava((t // 3) % 4)
    for x in range(0, W, 32):
        pinta(img, g, x, 216, "fuego")
    return img


def yara(t):
    """(x de su casilla de 16 px, y de sus pies sin contar el puente, animación,
    cuadro, saltando)."""
    x = 4 + 2 * t
    if x + 8 < IZQ:                                    # por la torre
        return x, TORRE, "TRENZA_CORRER", t // 2, False
    if x < IZQ + 12:                                   # baja el escalón
        a = (x + 8 - IZQ) / 20
        return x, int(TORRE + (PISO - TORRE) * min(1, a)), "TRENZA_CORRER", t // 2, False
    if 116 <= x < 164:                                 # un salto a mitad del puente
        a = (x - 116) / 48
        return x, int(PISO - 34 * math.sin(math.pi * a)), "SALTAR", 1 + int(a * 5), True
    if x + 8 < DER - 16:
        return x, PISO, "TRENZA_CORRER", t // 2, False
    a = min(1, (x + 8 - (DER - 16)) / 30)              # sube a la otra torre
    y = PISO + (TORRE - PISO) * a - 14 * math.sin(math.pi * a)
    return x, int(y), "SALTAR", 1 + int(a * 5), a < 1


def hundido(t):
    """La opción B: cuánto baja cada tablón (px)."""
    x, pie, _a, _k, aire = yara(t)
    pies = x + 8
    d = [0] * ((DER - IZQ) // 8)
    # el rebote al caer del salto: el tiempo desde que tocó
    caida = next((t - s for s in range(t, max(0, t - 14), -1) if not yara(s)[4] and yara(s - 1)[4]), None)
    extra = 0 if caida is None else 4 * math.cos(caida * .9) * math.exp(-caida / 5)
    if aire:
        desde = next((t - s for s in range(t, 0, -1) if not yara(s)[4]), 0)
        extra = -2 * math.sin(desde * 1.1) * math.exp(-desde / 4)      # se suelta y vibra
        pies = 124
    if not IZQ <= pies < DER:
        return d
    fondo_ = (0 if aire else 4) + extra
    medio = min(1, (pies - IZQ) / 40, (DER - pies) / 40)     # junto a las torres casi no cede
    for k in range(len(d)):
        cx = IZQ + 8 * k + 4
        lado = (cx - IZQ) / (pies - IZQ) if cx < pies else (DER - cx) / (DER - pies)
        d[k] = int(round(fondo_ * medio * max(0, min(1, lado)) ** 1.5))
    return d


def cuadro(t, opcion, capas):
    img = fondo(t, capas)
    n = (DER - IZQ) // 8
    if opcion == "A":
        onda = [(0, 1, 2, 1)[((t // 3) + k) % 4] for k in range(n)]
        soga = [0] * n
    else:
        onda = hundido(t)
        soga = [(v + 1) // 2 for v in onda]
    tab, pos, bar = mu.tablon(), mu.poste(), mu.baranda()
    for k in range(n):
        x = IZQ + 8 * k
        medio = [f[8 * (k % 2):8 * (k % 2) + 8] for f in tab]
        pinta(img, medio, x, PISO + onda[k], "madera")
        if k % 2 == 0:                                       # el poste, de soga a tablón
            y0, y1 = PISO - 18 + soga[k], PISO + onda[k]
            pinta(img, [[1 if i == 3 else 0 for i in range(8)]] * (y1 - y0), x, y0, "madera")
        pinta(img, [f[8 * (k % 2):8 * (k % 2) + 8] for f in bar[14:16]], x, PISO - 18 + soga[k], "madera")
    torre(img, 0, IZQ)
    torre(img, DER, W - DER)
    x, pie, anim, k, aire = yara(t)
    if opcion == "B" and not aire and IZQ <= x + 8 < DER:
        pie += onda[(x + 8 - IZQ) // 8]
    cuadros = t2.yara_cuadros(anim)
    for j, f in enumerate(cuadros[k % len(cuadros)]):
        for i, c in enumerate(f):
            px, py = x + i, pie - 31 + j - ARRIBA
            if c != "." and 0 <= px < W and 0 <= py < ALTO:
                img[py][px] = gfx.rgb(t2.COLOR[c])
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    pw.PALS.clear()
    pw.PALS.update({n: mu.COLORES[n] for n in ("cielo", "humo", "fuego", "lejos")})
    cie = p3.cielo()
    cie.ajusta()
    ciu = [p3.ciudad(f) for f in range(4)]
    for c in ciu:
        c.ajusta()
    capas = (cie, ciu)
    cuadros = []
    for t in range(0, 122):
        img = []
        for opcion, rotulo in (("A", "A - ONDEA SOLO"), ("B", "B - CEDE BAJO SU PESO")):
            c = cuadro(t, opcion, capas)
            pj.etiqueta(c, 6, 4, rotulo, 0xFFF)
            img += c + [[gfx.rgb(0xFFF)] * W] * 2
        cuadros.append(animar.escala(img[:-2], 3))
    t2.gif_lzw(os.path.join(carpeta, "puente.gif"), cuadros, 50)
    gfx.png(os.path.join(carpeta, "puente.png"), cuadro(36, "A", capas) + cuadro(36, "B", capas), 3)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_puente")
