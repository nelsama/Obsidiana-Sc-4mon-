"""Propuesta: la animación final, después de las cuatro páginas (2026-12-13).
No se usa en el build.

Uso: python tools/propuesta_fin.py [carpeta]

Amanece. Yara vuelve con la Lanza y las cautivas a la aldea levantada de
nuevo; las reciben, Yara alza la Lanza y aparece FIN. Pantalla entera, sin HUD.

  líneas   0-87   cielo (degradado por IRQ de línea), sol, volcán dormido   cam/8
  líneas  88-135  selva y cascada                                           cam/3
  líneas 136-239  la aldea y el suelo                                       cam 1

Sprites: Yara, la Lanza, cuatro amazonas y dos guacamayos. Las otras dos
amazonas son fondo (dos fases). Escribe fin_1.png, fin_2.png, fin_3.png y
fin.gif.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_amazonas as am  # noqa: E402
import propuesta_w3 as w3  # noqa: E402
import propuesta_w3_2 as t2  # noqa: E402
import propuesta_w3_5 as jefe  # noqa: E402

W, H = w3.W, w3.H
Capa, punto = w3.Capa, w3.punto

# Fondo. La 4.ª ("sombra") usa 2 colores: la entrada 15 es el color de fondo.
PALS = {
    "lejos":  (0x354, 0x576, 0x9A8),
    "selva":  (0x132, 0x274, 0x6B4),
    "madera": (0x421, 0x853, 0xDA5),
    "sombra": (0x211, 0x531, 0x531),
    "sol":    (0xE73, 0xFB4, 0xFEA),
    "gente":  (0x421, 0x6B4, 0xDA5),      # (los pies de las dos mujeres: hierba, madera oscura y piel/paja)
    "monte":  (0x546, 0x879, 0xC9A),
    "agua":   (0x47A, 0x8CD, 0xFFF),
}
CIELO = ((0, 0x347), (32, 0x759), (64, 0xC77), (88, 0xFA7), (112, 0xFD9), (136, 0x243), (164, 0x476), (192, 0x8A8), (212, 0xBC9), (240, 0xBC9))
# Sprites: 8 paletas de 3 colores; cada sprite de 8x8 usa la que menos lo cambia.
SPR = (
    (0x310, 0xA53, 0xE86),      # piel clara
    (0x821, 0xC42, 0xE86),      # pelo rojo
    (0x421, 0xC74, 0xEDB),      # piel morena y tela clara (el top de Irupe: con la tercera piel se volvía color piel)
    (0x531, 0x953, 0xEDB),      # piel oscura y tela clara (con la falda de Taina, el bloque entero cabe en una paleta)
    (0x2A9, 0xE86, 0xFC3),      # turquesa, piel clara y oro (con la piel oscura, la piel clara del torso se volvía amarilla)
    (0x83A, 0xEB2, 0xFE8),      # malva y pelo claro
    (0x720, 0xC91, 0xEDB),      # ocre y hueso
    (0x224, 0x68B, 0xCDF),      # obsidiana y guacamayo azul
)
ORILLA = 80                                     # donde acaban las montañas y empieza el lago
SUELO = 214                                     # los pies, en la franja de la aldea


def cielo(y):
    y = y // 4 * 4
    for (y0, a), (y1, b) in zip(CIELO, CIELO[1:]):
        if y0 <= y < y1:
            t = (y - y0) / (y1 - y0)
            return sum(int(round(((a >> s) & 15) * (1 - t) + ((b >> s) & 15) * t)) << s for s in (8, 4, 0))
    return CIELO[-1][1]


# ------------------------------------------------------------ fondo
def olas(c, y0, ya, yb):
    """El lago bajo las montañas. c = la capa, que empieza en la línea y0 del mundo; el agua va
    desde la línea ya hasta yb(x) (donde empieza la selva lejana). Con los tres tonos de las
    montañas: clara junto a la orilla (el reflejo) y cada vez más oscura, con rayas de brillo
    que crecen y se separan hacia abajo (perspectiva). Se repite cada 32 px (pocos patrones distintos)."""
    mo, mm, ml = PALS["monte"]
    for y in range(ya, y0 + c.h):
        d = y - ya
        for x in range(512):
            if y >= yb(x):
                continue
            if d < 3:
                col = ml if (x + d) % (2 << d) == 0 else mm               # la bruma de la orilla
            elif d < 10:
                col = mm
            elif d < 14:
                col = mm if (x + y) % 2 == 0 else mo                  # se oscurece (tramado)
            else:
                col = mo
            c.px(x, y - y0, col)
        paso = 2 + d // 4
        if d >= 3 and d % paso == 0:                                  # rayas de brillo
            rnd = random.Random(7 + y)
            largo = 3 + d // 2
            for k in range(1 + d // 12):
                x0 = rnd.randrange(32)
                for x in range(x0, x0 + largo):
                    for rep in range(0, 512, 32):
                        if y < yb((x + rep) % 512) - 1:
                            c.px(x + rep, y - y0, ml if d < 14 else mm)


def cima_lejana(x):
    u = x % 64
    return 10 + int(5 * abs(math.sin(u * math.pi / 32)) + 3 * math.sin(u * math.tau / 16))


def alto(sube, fin):
    """Líneas 0-87 (cam/8). sube 0-8: el sol; fin: las letras."""
    c = Capa(512, 88)
    so, sm, sl = PALS["sol"]
    mo, mm, ml = PALS["monte"]
    cy = 60 - sube * 8                                                # el sol
    for y in range(c.h):
        for x in range(30, 130):
            d = math.hypot(x - 80, y - cy)
            if d < 17:
                c.px(x, y, sl if d < 13 else sm)
            elif d < 25 and (x + y) % 2 == 0:
                c.px(x, y, so)
    for x in range(512):                                              # sierra
        u = x % 128
        cima = 70 + int(6 * math.sin(u * math.tau / 128) + 3 * math.sin(u * math.tau / 32))
        c.rect(x, cima, x + 1, ORILLA, mm)
        c.rect(x, cima, x + 1, cima + 2, ml)
    olas(c, 0, ORILLA, lambda x: 88 + cima_lejana(x))
    for y in range(38, ORILLA):                                       # el volcán, dormido
        medio = 12 + (y - 38) * 1.5
        for x in range(int(268 - medio), int(268 + medio)):
            c.px(x, y, mo if x > 268 + (y % 8) else mm)
        c.rect(int(268 - medio), y, int(268 - medio) + 2, y + 1, ml)
    c.rect(256, 38, 280, 42, mo)
    for x0, y0, rx in ((278, 30, 11), (290, 22, 9), (304, 17, 13)):   # su último humo
        c.elipse(x0, y0, rx, rx * .45, mm)
        c.elipse(x0 - 2, y0 - 2, rx - 4, rx * .25, ml)
    for x0, y0, r in ((88, 10, .8), (384, 42, .8), (464, 18, .8), (24, 42, .8)):
        for dx, dy, rx, ry in ((0, 0, 24, 5), (-12, -3, 12, 5), (9, -4, 14, 6), (24, 1, 13, 3)):
            c.elipse(x0 + dx * r, y0 + dy * r, rx * r, ry * r, so)
            c.elipse(x0 + dx * r, y0 + dy * r + 2, rx * r - 3, ry * r - 2, sm)
    if fin:                                                           # FIN, a sillares de oro
        x0 = 24 + 160 - 60
        trazos = ((0, 0, 8, 40), (8, 0, 32, 8), (8, 16, 26, 24),                      # F
                  (48, 0, 56, 40),                                                      # I
                  (72, 0, 80, 40), (112, 0, 120, 40))                                   # N
        diag = [(80 + i * 8, i * 8, 88 + i * 8, i * 8 + 16) for i in range(4)]
        for a, b, d, e in list(trazos) + diag:
            c.rect(x0 + a + 3, 19 + b, x0 + d + 3, 19 + e, so)
        for a, b, d, e in list(trazos) + diag:
            c.rect(x0 + a, 16 + b, x0 + d, 16 + e, sm)
            c.rect(x0 + a, 16 + b, x0 + d, 18 + b, sl)
            c.rect(x0 + a, 16 + b, x0 + a + 2, 16 + e, sl)
    return c


def media(fase):
    """Líneas 88-135 (cam/3): copas, palmeras y la cascada."""
    c = Capa(512, 48)
    lo, lm, ll = PALS["lejos"]
    so, sm, sl = PALS["selva"]
    ao, am_, al = PALS["agua"]
    rnd = random.Random(11)
    olas(c, 88, 88, lambda x: 88 + cima_lejana(x))                    # el lago, hasta las copas
    for x in range(512):                                              # copas lejanas
        u = x % 64
        cima = cima_lejana(x)
        c.rect(x, cima, x + 1, 48, lm)
        c.rect(x, cima, x + 1, cima + 2, ll)
    for x0 in range(0, 512, 64):                                      # copas cercanas (se repiten)
        for cx, cy, r in ((14, 38, 15), (40, 42, 17), (56, 34, 11)):
            c.elipse(x0 + cx, cy, r, r * .8, so)
            c.elipse(x0 + cx - 2, cy - 3, r - 4, r * .55, sm)
            for _ in range(7):
                c.rect(x0 + cx - r // 2 + (_ * 5) % r, cy - r // 2 + (_ * 3) % 7, x0 + cx - r // 2 + (_ * 5) % r + 2,
                       cy - r // 2 + (_ * 3) % 7 + 1, sl)
        c.rect(x0, 44, x0 + 64, 48, so)
    for x0 in (104, 232):                                             # la cascada entre peñas
        c.rect(x0 - 8, 12, x0, 48, lo)
        c.rect(x0 + 24, 12, x0 + 32, 48, lo)
        for y in range(12, 48):
            for x in range(x0, x0 + 24):
                k = (y - fase * 4 + (x * 7) % 16) % 16
                c.px(x, y, al if k < 3 else am_ if k < 10 else ao)
        for dx in range(-4, 30, 6):
            c.elipse(x0 + dx, 45 - (fase + dx) % 2 * 2, 4, 3, al)
    for x0, h in ((40, 34), (184, 40), (330, 36), (420, 42), (492, 30)):   # palmeras
        for y in range(48 - h, 48):
            dx = int(round(math.sin((y - 48 + h) / 14) * 3))
            c.rect(x0 + dx, y, x0 + dx + 3, y + 1, so)
        for ang in (-70, -35, 0, 35, 70):
            for i in range(18):
                x = x0 + 1 + int(math.sin(math.radians(ang)) * i)
                y = 48 - h - int(math.cos(math.radians(ang)) * i * .5) + i * i // 30
                c.rect(x, y, x + 2, y + 2, sm if i < 12 else so)
                c.px(x, y, sl)
    return c


def choza(c, x0, ancho, base):
    mo, mm, ml = PALS["madera"]
    so = PALS["sombra"][0]
    cx = x0 + ancho // 2
    for y in range(base - 34, base):                                  # pared de cañas
        for x in range(x0 + 6, x0 + ancho - 6):
            c.px(x, y, mo if x % 8 == 0 else ml if x % 8 == 1 else mm)
    c.rect(x0 + 6, base - 34, x0 + ancho - 6, base - 31, mo)
    for y in range(base - 66, base - 32):                             # techo de paja
        medio = int((y - (base - 66)) * (ancho / 2) / 34) + 3
        for x in range(cx - medio, cx + medio):
            v = (x + 2 * y) % 8
            c.px(x, y, mo if v == 0 else ml if (x - y) % 8 == 0 else mm)
        c.rect(cx - medio, y, cx - medio + 2, y + 1, ml)
    c.rect(cx - ancho // 2, base - 33, cx + ancho // 2, base - 31, mo)
    c.rect(cx - 2, base - 74, cx + 2, base - 66, mo)                  # remate
    for y in range(base - 24, base):                                  # la puerta
        r = 9 if y > base - 18 else int(math.sqrt(max(0, 81 - ((base - 18 - y) * 1.5) ** 2)))
        c.rect(cx - r, y, cx + r, y + 1, so)


def aldea(fase, gente):
    """Líneas 136-239 (cam 1). Base de las chozas en la línea 204 (68 aquí)."""
    c = Capa(512, 104)
    mo, mm, ml = PALS["madera"]
    so, sm, sl = PALS["selva"]
    fo, fm, fl = PALS["sol"]
    base = 68
    for x0 in (112, 196, 396, 470):                                   # plátanos y helechos
        for ang in (-60, -25, 15, 50, 80):
            for i in range(28):
                x = x0 + int(math.sin(math.radians(ang)) * i)
                y = base - int(math.cos(math.radians(ang)) * i) + i * i // 40
                ancho_ = max(1, 4 - abs(i - 14) // 4)
                c.rect(x, y, x + ancho_, y + 3, so if i % 6 == 0 else sm)
                c.px(x, y, sl)
    for x0 in (128, 240, 408):
        choza(c, x0, 64, base)
    for x0 in (210, 392):                                             # postes con estandarte
        c.rect(x0, 8, x0 + 3, base, mo)
        onda = int(round(math.sin(fase * math.pi) * 1.5))
        for y in range(12, 34):
            c.rect(x0 + 3, y, x0 + 15 + (onda if y % 8 < 4 else -onda), y + 1, PALS["gente"][1] if y % 6 else ml)
        c.rect(x0 - 2, 5, x0 + 5, 9, ml)
    for x in range(512):                                              # el suelo
        v = x % 32
        c.rect(x, base, x + 1, base + 3, sl if v % 5 else sm)
        c.rect(x, base + 3, x + 1, base + 6, sm if (v * 3) % 7 else so)
        c.rect(x, base + 6, x + 1, 104, mm)
    for y in range(base + 6, 104):                                    # tierra pisada
        for x in range(512):
            if (x * 3 + y * 5) % 32 < 2:
                c.px(x, y, mo)
            elif (x * 5 - y * 3) % 64 == 0:
                c.px(x, y, ml)
    for x0 in (40, 120, 232, 300, 460):                               # flores
        for dx, dy in ((0, 0), (9, 4), (18, -1)):
            c.rect(x0 + dx, base + dy, x0 + dx + 3, base + dy + 3, fm)
            c.px(x0 + dx + 1, base + dy + 1, fl)
    fx = 352                                                          # la hoguera
    for i in range(-18, 19):
        h = int(24 - abs(i) * 1.1 + 4 * math.sin(i * .8 + fase * math.pi))
        if h > 0:
            c.rect(fx + i, base + 4 - h, fx + i + 1, base + 4, fo)
            c.rect(fx + i, base + 4 - h * 2 // 3, fx + i + 1, base + 4, fm if abs(i) < 13 else fo)
            if abs(i) < 7:
                c.rect(fx + i, base + 4 - h // 3, fx + i + 1, base + 4, fl)
    for x0, x1 in ((-22, -4), (4, 22), (-12, 12)):
        c.rect(fx + x0, base + 3, fx + x1, base + 7, mo)
        c.rect(fx + x0, base + 3, fx + x1, base + 4, mm)
    return c


# ------------------------------------------------------------ sprites
def dist(a, b):
    return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))


def figura(img, g, x, pie, espejo=False):
    """g = rejilla de colores (None = transparente); la parte en sprites de 8x8
    desde su recuadro, a cada uno le pone una paleta. Devuelve cuántos."""
    if espejo:
        g = [f[::-1] for f in g]
    xs = [i for f in g for i, v in enumerate(f) if v is not None]
    ys = [j for j, f in enumerate(g) if any(v is not None for v in f)]
    if not xs:
        return 0
    x0, y0, n = min(xs), min(ys), 0
    ancho_total = max(xs) - x0 + 1
    for by in range(y0, max(ys) + 1, 8):
        for bx in range(x0, x0 + ancho_total, 8):
            pix = [(i, j) for j in range(by, min(by + 8, len(g))) for i in range(bx, min(bx + 8, len(g[0])))
                   if g[j][i] is not None]
            if not pix:
                continue
            pal = min(SPR, key=lambda p: sum(min(dist(g[j][i], c) for c in p) for i, j in pix))
            for i, j in pix:
                punto(img, x + i, pie - (len(g) - 1) + j, min(pal, key=lambda c: dist(g[j][i], c)))
            n += 1
    return n


ANIMS = "gfx/yara/animaciones.txt+gfx/yara/piernas.txt+gfx/yara/trepar.txt"
CFGS = {}


def rebote(parte):
    """El torso con el busto 1 px más abajo (columnas 11-15, filas 2-4)."""
    g = [list(f) for f in parte]
    for y in range(5, 1, -1):
        g[y][11:16] = g[y - 1][11:16]
    return ["".join(f) for f in g]


def cfg_de(reb):
    """El arte de Yara (y de las amazonas), con el torso normal o rebotando."""
    if reb not in CFGS:
        cfg = animar.lee(ANIMS)
        if reb:
            for n in list(cfg["partes"]):
                if n.startswith("TORSO") and n != "TORSO_COLETA":
                    cfg["partes"][n] = rebote(cfg["partes"][n])
        CFGS[reb] = cfg
    return CFGS[reb]


def cuerpo_amazona(k, paso, brazo, reb, aire=False):
    """Amazona k; paso: cuadro de caminar o None (quieta); brazo: en alto."""
    CFG = cfg_de(reb)
    datos = am.AMAZONAS[k]
    if k in am.ROPA_FIN:                                              # telas claras (si no, el bloque entero se pinta con la
        datos = datos[:3] + (am.ROPA_FIN[k],) + datos[4:]             # paleta de la piel): ropa_fin de graficos/amazonas
    pareo = [a for t, a in datos[5] if t == "pareo"]
    if aire and pareo:                                                # (el pareo se dibuja aparte, con el borde subido)
        g = am.amazona(CFG, datos[:5] + (tuple(e for e in datos[5] if e[0] != "pareo"),))
    else:
        g = am.amazona(CFG, datos)
    piel, ropa = datos[1], datos[3]
    if paso is not None:                                              # piernas que andan
        tanga = [(y, x, c) for y in (16, 17) for x, c in enumerate(g[y]) if c in ropa]   # (la tanga, que las piernas tapaban a ratos)
        for y in range(18, am.H):
            g[y] = [None] * am.W
        am.pon(g, 4, 16 + (paso % 4 == 1), CFG["partes"]["G_CAMINAR_%d" % (paso % 8)],
               {"1": ropa[0], "2": piel[0], "3": piel[1]})
        tela = {"C": ropa[1], "c": ropa[0], "o": am.ORO}                  # (y el vestido, que las piernas al andar tapaban)
        for tipo, art in datos[5]:
            if tipo in ("falda", "pareo"):
                am.pon(g, 8, 16, am.filas(art), tela)
        if not any(t in ("falda", "pareo") for t, _ in datos[5]):
            for y, x, c in tanga:
                g[y][x] = c
    if aire and pareo:                                                # el pareo, más largo que las faldas, ondea:
        art = am.filas(pareo[0])                                      # al subir la cola se estira hacia abajo; al caer el borde se
        tela = {"C": ropa[1], "c": ropa[0], "o": am.ORO}              # encoge hacia arriba y la tela se abre por detrás (campana)
        if aire < 0:
            nuevo = art + [art[-2]]
        else:
            corte = 4 if aire >= 6 else 3
            nuevo = art[:len(art) - corte] + ["." * len(art[0])] * corte
        am.pon(g, 8, 16, nuevo, tela)
        if aire > 0:
            for y, cols in ((19, (7, 8)), (20, (6, 7, 8)), (21, (6, 7, 8)), (22, (7, 8))):
                for x in cols:
                    g[y][x] = ropa[0] if x == cols[0] else ropa[1]
    elif aire > 0 and any(t == "falda" for t, _ in datos[5]):             # al saltar se les levanta la falda por detrás:
        alto = aire >= 6                                              # más cuanto más arriba están
        filas = ((18, (9, 10), ropa[0]), (19, (9, 10, 11, 12, 13), piel[1]), (20, (9, 10, 11, 12, 13, 14), piel[0])) if alto else \
                ((19, (9, 10, 11), piel[1]), (20, (9, 10, 11, 12), piel[0]))
        for y, cols, col in filas:
            for x in cols:
                g[y][x] = col
        g[19][9] = piel[0]
        g[20][11] = piel[1]
    if brazo:                                                         # saluda
        vaiven = 1 if brazo == 2 else 0
        for i in range(9):
            x, y = 14 + i // 2 + (vaiven if i > 4 else 0), 11 - i
            g[y][x], g[y][x - 1] = piel[1], piel[0]
    return g


def yara_rejilla(anim, k, reb):
    cfg = cfg_de(reb)
    cuadros = next(fr for n, _, fr in cfg["anims"] if n == anim)
    cu = [c for c in cuadros[k % len(cuadros)] if not c[0].startswith("LANZA")]
    if anim == "TRENZA_CAMINAR":                                      # lleva la Lanza de pie (como quieta): el torso con el
        cu = [(("TORSO_LANZA",) + c[1:]) if c[0].startswith("TORSO") else c for c in cu]   # brazo recogido, no el que la lleva tendida
    f = animar.compone(cfg, cu)
    return [[t2.COLOR[c] if c != "." else None for c in fila] for fila in f]


# Guacamayos de perfil, mirando a la derecha, en una rejilla de 16 x 14: cabeza con la cara clara y el
# pico ganchudo, cuerpo redondo, cola larga que cae hacia atrás y el ala en tres poses (arriba, a media
# altura y abajo), con la pluma amarilla y la punta azul.
GUAC_COLORES = (   # R cuerpo, r vientre/sombra, T cola, b punta del ala y de la cola, Y ala, W cara, K pico y ojo
    {"R": 0xC42, "r": 0x821, "T": 0x821, "b": 0x68B, "Y": 0xE86, "W": 0xFE8, "K": 0x310},   # roja
    {"R": 0x2A9, "r": 0xFC3, "T": 0x2A9, "b": 0x2A9, "Y": 0xFC3, "W": 0xFE8, "K": 0x310},   # azul y amarilla
)


def guacamayo(img, x, y, ala, k, izq=False):
    """Un guacamayo (k = 0 roja, 1 azul y amarilla) con el ala en la pose ala (0-2); izq: vuela hacia la izquierda."""
    col = GUAC_COLORES[k]
    px = {}

    def pon(i, j, ch):
        px[int(i), int(j)] = ch
    for j in range(14):
        for i in range(16):
            if ((i - 8) / 4.2) ** 2 + ((j - 8) / 2.9) ** 2 <= 1:           # el cuerpo
                pon(i, j, "r" if j >= 9 else "R")
            if ((i - 12.5) / 2.6) ** 2 + ((j - 5.5) / 2.6) ** 2 <= 1:      # la cabeza
                pon(i, j, "R")
    for i, j in ((13, 5), (14, 5), (14, 6), (13, 6)):                      # la cara clara
        pon(i, j, "W")
    for i, j in ((14, 4), (15, 5), (15, 6), (14, 7)):                      # el pico, ganchudo, y el ojo
        pon(i, j, "K")
    pon(13, 4, "K")
    for n in range(8):                                                     # la cola, larga, hacia atrás y abajo
        for g in (0, 1):
            pon(5 - n * .55, 9 + n * .45 + g, "T" if n < 5 else "b")
    ox, oy = 8, 7                                                          # el ala: de la raíz a la punta
    dx, dy = ((-.55, -.95), (-.95, -.05), (-.55, .95))[ala]
    for n in range(9):
        cx, cy = ox + dx * n, oy + dy * n
        for g in range(-1, 2):
            pon(cx, cy + g if ala == 1 else cy + g * .3, "R" if n < 2 else "Y" if n < 6 else "b")
            pon(cx + (g if ala != 1 else 0), cy + (0 if ala == 1 else 0), "R" if n < 2 else "Y" if n < 6 else "b")
    for (i, j), ch in px.items():
        if 0 <= i < 16 and 0 <= j < 14:
            punto(img, x + (15 - i if izq else i), y + j, col[ch])


# ------------------------------------------------------------ la animación
BUCLE = 172                                                           # cuadro desde el que la escena se repite (tras un periodo entero, para que ya estén subidos todos los patrones)...
PERIODO = 60                                                          # ...cada 60 cuadros (múltiplo de 4 y de 6)
N = BUCLE + PERIODO                                                   # (al llegar al último vuelve a BUCLE)
DESTELLO = {0: 1.0, 1: .8, 2: .55, 3: .3, 4: .15, 92: .8, 93: .45, 94: .2}
# (índice de amazona, posición en la columna de llegada, sitio final en el mundo)
FILA = ((0, -34, 270), (1, -62, 238), (2, -92, 388), (3, -122, 206))


def estado(t):
    cam = 0 if t < 8 else min(192, (t - 8) * 3)
    llega = 72                                                        # cuadro en que llegan
    yx = 60 + min(t, llega) * 3.5                                     # 60 -> 312 en el mundo
    return cam, int(yx), llega


def escena(capas, t, cuenta=None):
    altos, medias, aldeas = capas
    cam, yx, llega = estado(t)
    sube, fin, f2 = min(3, t // 30), t >= 100, t // 3 % 2
    img = [[gfx.rgb(cielo(y))] * W for y in range(H)]
    w3.pon_capa(img, altos[sube, fin], 0, cam // 8)
    w3.pon_capa(img, medias[t % 4], 88, cam // 3)
    w3.pon_capa(img, aldeas[f2, t >= llega], 136, cam)
    n = 0
    if t < llega:                                                     # caminan en fila
        for k, dx, _ in reversed(FILA):
            n += figura(img, cuerpo_amazona(k, t + k * 3, 0, (t + k * 3) % 4 >= 2), yx + dx - cam, SUELO)
        n += figura(img, yara_rejilla("TRENZA_CAMINAR", t, t % 4 >= 2), yx - cam, SUELO)
        jefe.lanza(img, yx - cam + 17, SUELO - 22, 72)
        n += 4
    else:
        a = min(1.0, (t - llega) / 12)
        alza = t >= 88
        for k, dx, sitio in FILA:                                     # cada una a su sitio
            x = int((312 + dx) * (1 - a) + sitio * a)
            andando = a < 1 and abs(sitio - 312 - dx) > 4
            salto = 0
            brazo = 0
            if alza:
                salto = (0, 2, 4, 6, 8, 8, 6, 4, 2, 0)[(t + k * 2) % 10]          # (10 cuadros por salto: sube y baja de 2 en 2 px)
                brazo = 1 + (t // 2 + k) % 2
            elif not andando:
                brazo = 1 + (t // 3 + k) % 2 if (t + k * 4) % 14 < 8 else 0
            mira = x > 312
            if alza:
                reb = (t + k * 2) % 4 < 2
            elif andando:
                reb = (t + k * 3) % 4 >= 2
            else:
                reb = brazo == 2 if brazo else (t // 3 + k) % 2 == 1
            n += figura(img, cuerpo_amazona(k, t + k * 3 if andando else None, brazo, reb, salto if 5 <= (t + k * 2) % 10 <= 8 else -salto),   # (+ al caer, - al subir)
                        x - cam, SUELO - salto, mira)
        n += figura(img, yara_rejilla("TRENZA_QUIETA", t // 3, t // 3 % 2), 312 - cam, SUELO)
        if alza:                                                      # la Lanza, en alto
            h = min(12, (t - 88) * 3)
            jefe.lanza(img, 312 - cam + 16, SUELO - 22 - h, 90, brillo=t % 4 < 2)
            if 92 <= t < 112:
                jefe.chispas(img, 312 - cam + 16, SUELO - 58, t, n=7, r=16)
                n += 3
        else:
            jefe.lanza(img, 312 - cam + 17, SUELO - 22, 90)
        n += 4
    for k, t0 in enumerate((90, 120)):
        if t >= t0:                                                   # los guacamayos cruzan sin parar, de uno en uno
            u = (t - t0) % PERIODO                                    # (el primero de izquierda a derecha, el segundo al revés:
            if u < PERIODO // 2:                                      #  cada uno tarda 30 cuadros, y no coinciden: no caben más sprites)
                x = int(-16 + u * 11) if k == 0 else int(W - u * 11)
                y = int(100 - u * .6 + 3 * math.sin(u * .5)) + k * 22
                guacamayo(img, x, y, (0, 1, 2, 1)[u % 4], k, izq=bool(k))
                n += 4
    if cuenta is not None:
        cuenta.append(n)
    flash = DESTELLO.get(t, 0)
    if flash:
        for y in range(H):
            img[y] = [tuple(int(v + (255 - v) * flash) // 17 * 17 for v in p) for p in img[y]]
    return img


def capas_para(tiempos):
    altos = {k: alto(*k) for k in {(min(3, t // 30), t >= 100) for t in tiempos}}
    medias = {k: media(k) for k in {t % 4 for t in tiempos}}
    aldeas = {k: aldea(*k) for k in {(t // 3 % 2, t >= estado(t)[2]) for t in tiempos}}
    return altos, medias, aldeas


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    w3.PALS.clear()
    w3.PALS.update(PALS)
    capas = capas_para(range(N))
    total = set()
    print("franja  patrones  píxeles corregidos")
    for nombre, d in zip(("cielo", "selva", "aldea"), capas):
        cambiados = [c.ajusta() for c in d.values()]
        base = d[min(d)].patrones()
        todos = set().union(*(c.patrones() for c in d.values()))
        total |= todos
        print("%-7s %5d (+%d de animación y estados)  %d" % (nombre, len(base), len(todos) - len(base), max(cambiados)))
    print("total: %d patrones distintos" % len(total))
    cuenta = []
    cuadros = [escena(capas, t, cuenta) for t in range(N)]
    print("sprites en pantalla: máximo %d de 48 (cuadro %d)" % (max(cuenta), cuenta.index(max(cuenta))))
    for k, t in enumerate((30, 84, 118), 1):
        gfx.png(os.path.join(carpeta, "fin_%d.png" % k), cuadros[t], 3)
    base = sorted({p for t, f in enumerate(cuadros) if t not in DESTELLO for fila in f for p in fila})
    for extra in ((255, 255, 255),):
        base.append(extra)
    cache = {}
    def cerca(p):
        if p not in cache:
            cache[p] = min(base, key=lambda q: sum((a - b) ** 2 for a, b in zip(p, q)))
        return cache[p]
    for t in DESTELLO:
        cuadros[t] = [[cerca(p) for p in fila] for fila in cuadros[t]]
    print("colores en el GIF: %d" % len({p for f in cuadros for fila in f for p in fila}))
    t2.gif_lzw(os.path.join(carpeta, "fin.gif"),
               [animar.escala(f, 2) for f in cuadros] + [animar.escala(cuadros[-1], 2)] * 15, 100)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "output/propuesta_fin")
