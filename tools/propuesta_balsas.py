"""Propuesta de arte de las balsas hundibles del 3-4 (2026-12-15). No se usa en el build.

Uso: python tools/propuesta_balsas.py [carpeta]

Cada balsa es una losa de roca de 32x8 (4 sprites). Al pisarla cede 2 px, avisa (tiembla y se
pone al rojo por debajo), se hunde en la lava (cuadros recortados por la línea de la lava), queda
una burbuja y vuelve a subir. Escribe balsas_3-4.png (hoja sobre fondo claro con todos los
cuadros), balsas_3-4_escena.png y balsas_3-4.gif (la escena con el arte aprobado del 3-4).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402
import propuesta_w3_4 as p4  # noqa: E402

W, H = w3.W, w3.H
punto = w3.punto
BANDA = p4.BANDA
NIVEL = 112                                   # la lava, quieta (fila de su superficie en la banda)
SUPERFICIE = BANDA + NIVEL                    # línea de la cresta de la lava
REPOSO = SUPERFICIE - 5                       # y de la balsa a flote
BALSAS = (104, 168)                           # x de cada una
PISADA = (10, 22)                             # cuadro en el que Yara pisa cada una

# colores de la roca (los de p4.balsa) y del aviso
CLARO, MEDIO, OSCURO, BRASA, ROJO, AMARILLO = 0x657, 0x324, 0x112, 0xC52, 0xF72, 0xFD4


def pinta_balsa(pon, x, y, corte=None, brillo=0, grieta=False):
    """Una balsa con la esquina de arriba en (x, y). corte: línea desde la que ya está hundida.
    brillo: 0 normal, 1 borde de abajo al rojo, 2 al amarillo (el aviso)."""
    for i in range(32):
        for j in range(8):
            if (j > 5 and (i < 3 or i > 28)) or (j == 0 and (i < 2 or i > 29)):
                continue
            if corte is not None and y + j >= corte:
                continue
            col = CLARO if j < 2 else MEDIO if j < 5 else BRASA if j == 7 else OSCURO
            if i % 11 == 6 and 1 < j < 6:
                col = OSCURO
            if brillo and j >= 6:
                col = AMARILLO if brillo == 2 else ROJO
            if brillo and j == 5 and i % 4 == 1:
                col = ROJO
            if grieta and j in (2, 3) and 12 < i < 20:
                col = ROJO if (i + j) % 2 else OSCURO
            pon(x + i, y + j, col)


def borde_lava(pon, x, corte, t):
    """La lava que se cierra sobre la balsa: un lomo de cresta clara en el corte."""
    for i in range(34):
        h = 1 + int(round(1.2 * math.sin((i + t * 2) * .7)))
        for k in range(h + 1):
            pon(x - 1 + i, corte - k, AMARILLO if k == h else ROJO if k else 0xFD4)


def burbujas(pon, x, t):
    """Burbujas y una voluta de vapor tras hundirse (tres sprites de 8x8)."""
    for n, dx in enumerate((6, 15, 24)):
        f = (t * 2 + n * 5) % 12
        if f < 7:
            r = 1 + f // 3
            for i in range(-r, r + 1):
                for j in range(-r, r + 1):
                    if abs(math.hypot(i, j) - r) < .7:
                        pon(x + dx + i, SUPERFICIE - 1 - f // 2 + j, AMARILLO if f < 3 else ROJO)
        else:
            for k in range(3):
                pon(x + dx + (k % 2), SUPERFICIE - 6 - f + k * 2, 0x755)


def estado(t, ts):
    """(dy, corte, x extra, brillo, grieta, burbujas, borde) de la balsa pisada en el cuadro ts."""
    ex = 0
    if ts is None or t < ts:
        return int(round(math.sin(t * .8))), None, 0, 0, False, False, False
    d = t - ts
    if d < 2:                                                       # cede al pisarla
        return 2, None, 0, 0, False, False, False
    if d < 8:                                                       # el aviso: tiembla y se pone al rojo
        return 2, None, (1, -1)[d % 2], 1 + d % 2, d > 4, False, False
    if d < 14:                                                      # se hunde, 2 px por cuadro
        k = d - 8
        return 2 + 2 * k, SUPERFICIE + 2, 0, 2, True, False, True
    if d < 28:                                                      # bajo la lava
        return 8, SUPERFICIE + 2, 0, 0, False, True, False
    if d < 34:                                                      # vuelve a subir
        k = 33 - d
        return 2 * k, SUPERFICIE + 2, 0, 0, False, False, True
    return int(round(math.sin(t * .8))), None, 0, 0, False, False, False


# recorrido de Yara: (cuadro, x, pies, animación) por tramos
def ruta(t):
    """(x, y de los pies, animación, cuadro)."""
    top = lambda i: REPOSO + (estado(t, PISADA[i])[0] if True else 0)
    if t < 6:
        return 40 + t * 8, BANDA + 96, "TRENZA_CORRER", t
    if t < PISADA[0]:                                               # salta de la orilla a la balsa 1
        a = (t - 6) / (PISADA[0] - 6)
        return 88 + int(30 * a), BANDA + 96 + int((REPOSO - BANDA - 96) * a) - int(24 * math.sin(math.pi * a)), "SALTAR", min(6, 1 + int(a * 6))
    if t < PISADA[0] + 8:                                           # espera encima, con el aviso
        return 118, top(0), "TRENZA_QUIETA", t
    if t < PISADA[1]:                                               # salta a la balsa 2
        a = (t - PISADA[0] - 8) / (PISADA[1] - PISADA[0] - 8)
        return 118 + int(66 * a), top(0) + int((REPOSO - top(0)) * a) - int(28 * math.sin(math.pi * a)), "SALTAR", min(6, 1 + int(a * 6))
    if t < PISADA[1] + 8:
        return 184, top(1), "TRENZA_QUIETA", t
    if t < PISADA[1] + 14:                                          # salta a la orilla de la derecha
        a = (t - PISADA[1] - 8) / 6
        return 184 + int(68 * a), top(1) + int((BANDA + 96 - top(1)) * a) - int(30 * math.sin(math.pi * a)), "SALTAR", min(6, 1 + int(a * 6))
    return min(300, 252 + (t - PISADA[1] - 14) * 8), BANDA + 96, "TRENZA_CORRER", t


def escena(capas, t, cuenta=None):
    cra, lad, jue = capas
    img = [[gfx.rgb(p4.fondo(y))] * W for y in range(H)]
    w3.pon_capa(img, cra[t % 4], 24, 0)
    calor = lambda y: int(round(.9 * math.sin(y / 2.0 + t * 1.4)))
    w3.pon_capa(img, lad[t % 4], 72, 0, calor)
    w3.pon_capa(img, jue[t % 4], BANDA, 0)
    pon = lambda x, y, c: punto(img, x, y, c)
    sprites = 8
    for i, bx in enumerate(BALSAS):
        dy, corte, ex, brillo, grieta, bur, borde = estado(t, PISADA[i])
        visibles = corte is None or REPOSO + dy < corte
        if visibles:
            pinta_balsa(pon, bx + ex, REPOSO + dy, corte, brillo, grieta)
            sprites += 4
        if borde:
            borde_lava(pon, bx + ex, corte, t)
        if bur:
            burbujas(pon, bx, t)
            sprites += 3
    x, pie, anim, k = ruta(t)
    cuadros = t2.yara_cuadros(anim)
    for j, f in enumerate(cuadros[k % len(cuadros)]):
        for i, c in enumerate(f):
            if c != ".":
                punto(img, x + i, pie - 31 + j, t2.COLOR[c])
    if cuenta is not None:
        cuenta.append(sprites)
    for y in range(24):
        img[y] = [gfx.rgb(0x000)] * W
    pj.etiqueta(img, 16, 12, "VIDAS 3   JADE 73   3-4", 0xFD7)
    for y in range(232, H):
        img[y] = [gfx.rgb(0x000)] * W
    return img


def hoja(carpeta):
    """Todos los cuadros de la balsa sobre fondo claro (la línea gris es la cresta de la lava)."""
    cuadros = (("REPOSO", dict()), ("MECE", dict(dy=1)), ("PISADA", dict(dy=2)),
               ("AVISO A", dict(dy=2, brillo=1)), ("AVISO B", dict(dy=2, brillo=2, grieta=True, ex=1)),
               ("HUNDE 5", dict(dy=2, corte=True, brillo=2)), ("HUNDE 3", dict(dy=4, corte=True, brillo=2)),
               ("HUNDE 1", dict(dy=6, corte=True, brillo=2)), ("BAJO LA LAVA", dict(hundida=True)))
    ancho, alto, esc, linea = 44, 44, 3, 30
    img = [[gfx.rgb(0xEEE)] * (ancho * 5) for _ in range(alto * 2)]
    for n, (nombre, o) in enumerate(cuadros):
        cx, cy = (n % 5) * ancho, (n // 5) * alto

        def pon(x, y, c, cx=cx, cy=cy):
            if 0 <= x < ancho and 0 <= y < alto:
                img[cy + y][cx + x] = gfx.rgb(c)
        for x in range(ancho):
            pon(x, linea, 0xBBB)
        if o.get("hundida"):
            for tt in (0, 3):
                burbujas(lambda x, y, c: pon(x - 100, y - SUPERFICIE + linea, c), 104, tt)
        else:
            corte = linea + 2 if o.get("corte") else None
            pinta_balsa(pon, 6 + o.get("ex", 0), linea - 5 + o.get("dy", 0), corte,
                        o.get("brillo", 0), o.get("grieta", False))
            if corte:
                borde_lava(lambda x, y, c: pon(x - 100 + 6, y - SUPERFICIE + linea, c), 100, corte, 3)
    img = [[px for px in fila for _ in range(esc)] for fila in img for _ in range(esc)]
    for n, (nombre, _) in enumerate(cuadros):
        pj.etiqueta(img, (n % 5) * ancho * esc + 8, (n // 5) * alto * esc + 6, nombre, 0x333)
    gfx.png(os.path.join(carpeta, "balsas_3-4.png"), img, 1)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(p4.PALS)
    p4.CORNISAS = ((0, 88, 96), (232, 320, 96))                    # sólo las dos orillas
    cra = [p4.crater(f) for f in range(4)]
    lad = [p4.ladera(f) for f in range(4)]
    jue = [p4.juego(f, NIVEL, False) for f in range(4)]
    for lista in (cra, lad, jue):
        for c in lista:
            c.ajusta()
    capas = (cra, lad, jue)
    n = PISADA[1] + 14 + 34 - 6
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(n)]
    print("sprites en pantalla: máximo %d de 48" % max(cuenta))
    gfx.png(os.path.join(carpeta, "balsas_3-4_escena.png"), escena(capas, PISADA[0] + 5), 3)
    hoja(carpeta)
    t2.gif_lzw(os.path.join(carpeta, "balsas_3-4.gif"), [animar.escala(f, 2) for f in cuadros], 110)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_w3")
