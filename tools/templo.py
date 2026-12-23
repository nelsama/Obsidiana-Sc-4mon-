"""Mundo 2, Templo hundido: tiles, paletas y franjas de parallax (2026-12-07).

Uso: python tools/templo.py vista CARPETA     hoja de tiles y pantalla de muestra
                                               (PNG y GIF con el parallax y el agua)
     python tools/templo.py datos SALIDA.json  tiles y metatiles para nivel.py
     python tools/templo.py chr JSON INC       output/sd/W2.CHR, W2S.CHR, W2.SKY
                                               y W2.SOL, y las constantes (INC)

Pantalla del templo (tercera versión, a partir de la propuesta aprobada del
2026-12-06: atardecer detrás del juego):
    filas  1- 2  HUD (fijo), opaco: el tile 0 es oscuro y la fuente del
                 mundo 2 tiene el fondo pintado (el color de fondo es el
                 resplandor del atardecer, no el negro)
    filas  3-14  cielo (X = cam/4): degradado, nubes, el sol con su halo,
                 pirámides, columnas rotas y un arco, que se deshacen en la
                 bruma de abajo. Banco 1 de tiles (256-511) y paletas 4-7:
                 se escribe una vez con su atributo, no pasa por los metatiles.
                 Se repite cada 512 px (el tilemap entero): un solo sol.
    filas 15-28  juego: 7 filas de metatile (las 6-12 del nivel; las 0-5 son
                 aire y el anillo no las escribe). El aire es el color de
                 fondo: el resplandor del atardecer.
    filas 27-29  agua: la superficie va con la cámara; debajo (líneas
                 224-239) cada línea tiembla de lado (X = cam + onda). La
                 fila 29 se llena una vez de agua honda.

Paletas de fondo:
    f0 piedra   123 467 8AB   sillares y columnas
    f1 musgo    142 3A5 8D8   musgo y jade
    f2 texto    123 A43 EDB   HUD, corazones, texto (el 1 es el fondo del HUD)
    f3 agua     36A FDB (+ fondo DA7: el reflejo)
    f4-f7       las del cielo (ver PAL)
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import menu  # noqa: E402
import propuesta_finales as pf  # noqa: E402  (yara())

FONDO = 0x358                    # el mar (entrada 15): todo lo de debajo del horizonte
GLOW = 0xFC9                     # el resplandor del horizonte (un color de paleta)
PAL = {0: [0x223, 0x765, 0xBA8], 1: [0x142, 0x3A5, 0x8D8],
       2: [0x123, 0xA43, 0xEDB], 3: [0x247, 0x9BD, FONDO],
       4: [0x213, 0x435, 0xC75],            # cielo alto, nubes y humo
       5: [0x213, 0xC75, 0xFA7],            # cielo medio, cráter
       6: [0x213, 0xFA7, GLOW],             # cielo bajo, antorchas
       7: [0x213, GLOW, 0xFFE]}             # el resplandor, el sol y su reflejo

F_LEJOS, N_LEJOS = 3, 12         # filas del tilemap
F_JUEGO = 15
P_LEJOS = 512


# --- Dibujo en índices de color (0-3) --------------------------------------
def rejilla(w, h, v=0):
    return [[v] * w for _ in range(h)]


def tramado(x, y, n):
    """Tramado ordenado 4x4: n de 16 píxeles encendidos."""
    b = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    return b[(y & 3) * 4 + (x & 3)] < n


def cielo(mascara=None):
    """El fondo lejano, 512 x 96 en RGB444, todo a contraluz (213):
      - cielo en degradado tramado: violeta, naranja, el resplandor;
      - la montaña de la Serpiente (derecha), con la entrada del templo en su
        falda y la fila de antorchas de las cautivas que sube hacia ella;
      - el volcán lejano (izquierda), con el cráter encendido y su humo;
      - el sol NO está aquí: es un sprite (2, al doble) que va a cam/16, más
        lento que la montaña, y se esconde detrás de las celdas PRIO;
      - dos pirámides pequeñas en la orilla, de la ciudad ahogada;
      - abajo (y 88-95) el agua del valle, del color de fondo, con la raya de
        luz del horizonte y el reflejo de lo que sale del agua.
    Por filas de 8 px sólo hay 2 colores de cielo: cada tile cabe en una de
    las paletas 4-7 (cielo_tiles lo comprueba)."""
    w, h = P_LEJOS, N_LEJOS * 8
    g = [[GLOW] * w for _ in range(h)]
    tramos = ((0, 8, 0x213, 0x213), (8, 24, 0x213, 0x435), (24, 40, 0x435, 0xC75),
              (40, 56, 0xC75, 0xFA7), (56, 64, 0xFA7, GLOW))
    for y0, y1, a, b in tramos:
        for y in range(y0, y1):
            n = (y - y0) * 16 // (y1 - y0) + 1
            for x in range(w):
                g[y][x] = b if tramado(x, y, n) else a
    def pon(x, y, c):
        if 0 <= y < h:
            g[y][x % w] = c
            if mascara is not None and y >= 72:     # tapa al sol
                mascara.add((x % w, y))
    def luz(y):                                 # el color del filo con luz
        return 0x435 if y < 24 else 0xC75 if y < 40 else 0xFA7 if y < 56 else GLOW
    for cx, cy, ancho in ((40, 5, 40), (300, 3, 28), (440, 9, 34)):   # nubes
        for y in range(cy, cy + 4):
            m = ancho // 2 - (cy + 3 - y) * 3
            for x in range(cx - m, cx + m):
                pon(x, y, 0xC75 if y == cy + 3 and y >= 8 else 0x435)
    horiz = h - 8                               # el horizonte: y 88
    # el volcán (lejos, a la izquierda): cono con el cráter encendido
    vx, vy = 150, 40
    for y in range(vy, horiz):
        m = 7 + int((y - vy) * 1.6)
        for x in range(vx - m, vx + m + 1):
            pon(x, y, 0x213)
        pon(vx - m, y, luz(y))                  # el lado del sol, con luz
    for x in range(vx - 6, vx + 7):
        pon(x, vy, 0xFA7 if abs(x - vx) < 4 else 0xC75)
    for y in range(vy + 1, vy + 9):             # una lengua de lava
        pon(vx + 2 + (y - vy) // 3, y, 0xC75)
    for k in range(14):                         # el humo, que se inclina
        y = vy - 3 - k * 2
        x = vx + int(k * 1.5 + 2 * math.sin(k))
        for d in range(-2 - k // 4, 3 + k // 4):
            if tramado(x + d, y, 12 - k // 2):
                pon(x + d, y, 0x435)
                pon(x + d, y - 1, 0x435)
    # la montaña de la Serpiente (derecha): dos cumbres y una falda larga
    def cresta(x):
        alto = horiz
        for px, py, pend in ((412, 20, 0.62), (488, 36, 0.7), (350, 60, 0.5)):
            d = min(abs(x - px), abs(x - px + w), abs(x - px - w))
            alto = min(alto, py + d * pend)
        if alto >= horiz - 3:
            return horiz                        # sin montaña: el agua llega
        return int(alto + 2 * math.sin(x * 0.7) + math.sin(x * 1.9))
    for x in range(w):
        top = cresta(x)
        if top >= horiz:
            continue
        for y in range(max(0, top), horiz):
            pon(x, y, 0x213)
        if cresta(x - 1) > top or cresta(x - 2) > top + 1:   # filo con luz
            pon(x, top, luz(top))
            pon(x, top + 1, luz(top))
    # pirámides pequeñas de la ciudad ahogada, en la orilla
    # (la de la izquierda, gradas de 4 px; la de la derecha, donde se pone el
    # sol, gradas de 8 px alineadas a las celdas: el sol se corta en su borde)
    for cx, esc, alto in ((208, 4, 4), (296, 2, 8)):
        top = horiz - esc * alto
        for k in range(esc):
            m = alto + alto * k
            for y in range(top + alto * k, top + alto * k + alto):
                for x in range(cx - m, cx + m):
                    pon(x, y, luz(y) if y == top + alto * k and x < cx else 0x213)
    # filas 9-10 (y 72-87, donde se pone el sol-sprite): cada celda de 8x8 es
    # toda cielo o toda sombra; las de sombra llevan PRIO y tapan al sol por
    # celdas enteras, así el borde del corte es el de la montaña
    # (sólo desde x 272: la falda de la montaña, que queda en terrazas; el sol
    # nunca llega al volcán ni a la pirámide de la izquierda)
    for ty in (9, 10):
        for tx in range(272 // 8, w // 8):
            celda = [(ty * 8 + y, tx * 8 + x) for y in range(8) for x in range(8)]
            if any(g[y][x] == 0x213 for y, x in celda):
                for y, x in celda:
                    g[y][x] = 0x213
                    if mascara is not None:
                        mascara.add((x, y))
    # la entrada del templo en la falda, con dos fuegos, y las antorchas de
    # la columna de cautivas que suben por un camino en zigzag
    tx, ty = 372, 62
    for y in range(ty, ty + 8):
        for x in range(tx - 6, tx + 6):
            pon(x, y, 0x213)
    for x in range(tx - 7, tx + 7):             # dintel
        pon(x, ty - 1, luz(ty))
    pon(tx - 8, ty + 2, GLOW)
    pon(tx + 7, ty + 2, GLOW)
    camino = [(322, 86), (340, 80), (326, 75), (348, 70), (364, 66)]
    for (x0, y0), (x1, y1) in zip(camino, camino[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(0, n, 4):
            pon(x0 + (x1 - x0) * i // n, y0 + (y1 - y0) * i // n, GLOW)
    # el agua del valle: el color de fondo, el horizonte con luz y el reflejo
    # de lo oscuro que sale del agua
    oscuro = [g[horiz - 1][x] == 0x213 for x in range(w)]
    for y in range(horiz, h):
        k = y - horiz
        for x in range(w):
            g[y][x] = FONDO
            if k == 0 and not oscuro[x]:
                g[y][x] = GLOW
            xr = (x + (1 if (k // 2) % 2 else -1)) % w
            if k % 2 == 1 and k < 7 and oscuro[xr]:
                g[y][x] = 0x213
    return g


def cielo_tiles():
    """Corta el cielo en tiles (banco 1): (patrón, paleta) por celda."""
    g = cielo()
    filas = []
    for ty in range(N_LEJOS):
        fila = []
        for tx in range(P_LEJOS // 8):
            cols = {g[ty * 8 + y][tx * 8 + x] for y in range(8) for x in range(8)} - {FONDO}
            for p in (4, 5, 6, 7):
                if cols <= set(PAL[p]):
                    break
            else:
                raise ValueError("tile del cielo sin paleta: fila %d col %d %s"
                                 % (ty, tx, [hex(c) for c in cols]))
            idx = {c: k + 1 for k, c in enumerate(PAL[p])}
            idx[FONDO] = 0
            pat = tuple("".join(str(idx[g[ty * 8 + y][tx * 8 + x]]) for x in range(8))
                        for y in range(8))
            fila.append((pat, p))
        filas.append(fila)
    return filas


def bloque(top=False, grieta=False, semilla=1):
    """Un sillar de 16x16 en f0: bisel con luz arriba y a la izquierda."""
    g = rejilla(16, 16, 2)
    rnd = random.Random(semilla)
    for i in range(16):
        g[15][i] = g[i][15] = 1                 # sombra abajo y a la derecha
        g[0][i] = 3 if top else 2
        g[i][0] = 3 if i < 14 else 2
    g[0][0] = 3
    for _ in range(5):                          # poros
        g[rnd.randrange(3, 13)][rnd.randrange(3, 13)] = 1
    if top:
        for i in range(1, 15):
            g[1][i] = 3 if i % 5 else 2
    if grieta:
        x = 9
        for y in range(2, 14):
            g[y][x] = 1
            if y % 3 == 0:
                x += rnd.choice((-1, 1))
                g[y][x] = 1
            if y > 4:
                g[y][x + 1] = 3 if g[y][x + 1] == 2 else g[y][x + 1]
    return g


def musgo():
    """Musgo que crece sobre un sillar: la mitad de abajo de un metatile de
    aire (f1), sobre el resplandor."""
    g = rejilla(16, 8, 0)
    alto = [2, 2, 3, 2, 1, 2, 3, 4, 3, 2, 1, 2, 3, 2, 2, 1]
    for x in range(16):
        for y in range(8 - alto[x], 8):
            g[y][x] = 3 if y == 8 - alto[x] else 2 if y < 7 else 1
    return g


def columna():
    """Columna de 16 px: capitel (16x16), fuste (16x16) y basa (16x16), f0."""
    cap = rejilla(16, 16, 0)
    for y in range(16):
        for x in range(16):
            if y < 4:
                cap[y][x] = 3 if y == 0 else 2
            elif y < 7:
                cap[y][x] = 2 if 1 <= x <= 14 else 0
                if y == 6:
                    cap[y][x] = 1 if 1 <= x <= 14 else 0
            elif 2 <= x <= 13:
                cap[y][x] = 3 if x in (3, 4) else 1 if x >= 11 else 2
    fus = rejilla(16, 16, 0)
    for y in range(16):
        for x in range(2, 14):
            fus[y][x] = 3 if x in (3, 4) else 1 if x >= 11 or x == 7 else 2
    bas = [f[:] for f in fus]
    for y in range(10, 16):
        for x in range(16):
            bas[y][x] = 3 if y == 10 else 1 if y == 15 or x == 15 else 2
    return cap, fus, bas


def losa():
    """Losa fina (sólo se pisa por arriba): 16x8, f0."""
    g = rejilla(16, 8, 0)
    for x in range(16):
        g[0][x] = 3
        g[1][x] = 2
        g[2][x] = 2 if x % 7 else 1
        g[3][x] = 1
    g[4][2] = g[4][13] = 1
    return g


def tocon():
    """Una columna rota de la ciudad ahogada que asoma del agua detrás del juego (decorado: no
    se pisa), en la piedra de f0 (1 sombra, 2 cuerpo, 3 luz). Fuste acanalado y, arriba, el
    quiebre: una fractura irregular con la cara de rotura clara. El banco de tiles del mundo 2
    está lleno: son 6 tiles distintos (la mitad de arriba rota, la de abajo con la junta entre
    tambores y la desportilladura, y el fuste liso, que se repite)."""
    top = rejilla(16, 16)
    fus = rejilla(16, 16)
    # acanaladuras: 1 contorno / ranura, 3 luz a su izquierda, 2 cuerpo
    cols = {2: 1, 3: 3, 4: 2, 5: 2, 6: 2, 7: 3, 8: 2, 9: 2, 10: 2, 11: 3, 12: 2, 13: 1}
    for y in range(16):
        for x, v in cols.items():
            fus[y][x] = v
            top[y][x] = v
    for x in range(2, 14):                          # la junta entre dos tambores: labio y sombra
        top[8][x] = 3 if cols[x] != 1 else 1
        top[9][x] = 1
    for (x, y) in ((4, 12), (5, 12), (4, 13), (11, 14)):   # una desportilladura y una grieta
        top[y][x] = 1
    # roto en diagonal, más alto a la izquierda (todo en la mitad de arriba del metatile)
    alto = {2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 4, 8: 5, 9: 5, 10: 6, 11: 6, 12: 7, 13: 7}
    for x, a in alto.items():
        for y in range(0, a):
            top[y][x] = 0
        top[a][x] = 3                               # la cara de la fractura, clara
        if a + 1 < 8 and top[a + 1][x] == 2:
            top[a + 1][x] = 1                       # y su sombra
    return top, fus


# El agua cercana: crestas de ola (un arco: 2 la cresta con luz, 1 los
# costados en sombra) que avanzan todas hacia la izquierda, hacia la orilla.
# Cada tile tiene sus filas de crestas (y, desfase); la de la superficie, una
# sola y lenta (más lejos), las de abajo dos y al doble de velocidad. El arco
# se repite cada 8 px, así que correrlo dentro del tile no deja costuras.
# En el motor: reescribir los patrones de agua en el VBLANK cada 4 frames.
AGUA = {"sup": ([(5, 2)], 1),
        "a": ([(1, 0), (5, 4)], 2),
        "b": ([(1, 5), (5, 1)], 2),
        "c": ([(2, 3), (6, 7)], 2)}


def cresta(g, y, c, luz=2, sombra=1):
    """Una ola: una raya de 3 px con luz en (y, c..c+2) y un punto de sombra debajo
    (circular en 8). Antes era un arco con las sombras en diagonal, y al repetirse
    en filas y en columnas formaba una trama de panal."""
    if 0 <= y < 8:
        for d in range(3):
            g[y][(c + d) % 8] = luz
    if 0 <= y + 1 < 8:
        g[y + 1][(c + 1) % 8] = sombra


def agua(nombre, k):
    filas, vel = AGUA[nombre]
    g = rejilla(8, 8)
    for y, d in filas:
        cresta(g, y, d - (k * vel) // 2)
    return (tuple("".join(str(v) for v in f) for f in g), 3)


def hundido(t, k, i):
    """Un tile de sillar bajo el agua: la piedra en los azules de f3 (1 el
    cuerpo, las juntas del color del mar) y las olas pasando por encima."""
    pat, _ = t
    g = [[{"0": 0, "1": 1, "2": 1, "3": 0}[v] for v in f] for f in pat]
    for y, d in AGUA["ab"[i % 2]][0]:
        cresta(g, y, d - k, 2, 0)
    return (tuple("".join(str(v) for v in f) for f in g), 3)


def orilla(k):
    """Las olas que rompen contra la piedra: el metatile de agua pegado al
    muro (el muro a la izquierda; a la derecha, los mismos tiles con FLIP_X).
    4 pasos: la espuma de la línea del agua late, unas burbujas bajan por la
    piedra y dos arcos salen del muro hacia el agua y se apagan. f3, 4 tiles
    (16 en total con los 4 pasos, o 4 reescritos en el VBLANK)."""
    g = rejilla(16, 16)
    k %= 4
    for y in range(16):
        for x in range(16):
            d = math.hypot(x + 1, (y - 1) * 2.2)
            for r in (3 + 4 * k, 3 + 4 * ((k + 2) % 4)):  # dos arcos
                if abs(d - r) < 0.75 and y < 12:
                    g[y][x] = 2 if r < 9 else 1
            if y < 3 and x < 5 - y and tramado(x + 2 * k, y, 14 - 2 * x):   # espuma
                g[y][x] = 2
            if 3 <= y and x < 2 and (y + 4 * k) % 6 == 0:                  # burbujas
                g[y][x] = 2 if y < 9 else 1
    return [(tuple("".join(str(g[ty * 8 + y][tx * 8 + x]) for x in range(8))
                   for y in range(8)), 3) for ty in (0, 1) for tx in (0, 1)]


def espejo(t):
    pat, pal = t
    return (tuple(f[::-1] for f in pat), pal)


def a_tiles(g, pal):
    """Corta una rejilla en tiles de 8x8: lista de filas de (patrón, paleta).
    pal: una paleta o una lista con la de cada fila de tiles."""
    h, w = len(g), len(g[0])
    out = []
    for ty in range(h // 8):
        p = pal[ty] if isinstance(pal, list) else pal
        fila = []
        for tx in range(w // 8):
            fila.append((tuple("".join(str(g[ty * 8 + y][tx * 8 + x]) for x in range(8))
                               for y in range(8)), p))
        out.append(fila)
    return out


# Colmillos de piedra (tools/trampas2.py, aprobados el 2026-12-06): dos metatiles
# de suelo con tres ranuras (COLM_I, COLM_D) y, encima, los colmillos de
# serpiente, curvos, que asoman 4 o 16 px (ALTOn_I, ALTOn_D: la celda de
# arriba, que es aire). Piedra f0: 1 contorno, 2 cuerpo, 3 luz.
COLM_ALTOS = (4, 16)
COLM_X = (3, 13, 23)             # centro de cada colmillo en los 32 px del par
FIG_H = 16


def figura_colmillo():
    """Un colmillo (8 x 16: punta arriba, curvado a la izquierda) con luz de
    arriba a la izquierda: contorno, cuerpo y luz como en tools/trampas2.py."""
    def dentro(x, y):
        if not (0 <= x < 8 and 0 <= y < FIG_H):
            return False
        u = y / FIG_H
        return abs(x - (2.5 + (1 - u) ** 2 * -1.2)) <= 3 * u + .5
    f = rejilla(8, FIG_H, 0)
    for y in range(FIG_H):
        for x in range(8):
            if not dentro(x, y):
                continue
            if not (dentro(x - 1, y) and dentro(x + 1, y) and dentro(x, y - 1) and dentro(x, y + 1)):
                f[y][x] = 1
            elif not (dentro(x - 1, y - 1) and dentro(x - 2, y) and dentro(x, y - 2)) or not dentro(x - 1, y - 2):
                f[y][x] = 3
            else:
                f[y][x] = 2
    return f


def colmillos_par(alto):
    """Los 32 x 16 px de la celda de arriba del par con los colmillos asomando
    'alto' px."""
    g = rejilla(32, 16, 0)
    fig = figura_colmillo()
    for cx in COLM_X:
        for py in range(alto):
            for px in range(8):
                if fig[py][px]:
                    g[16 - alto + py][cx - 1 + px] = fig[py][px]
    return g


def suelo_colmillos(semilla=1):
    """Los 32 x 16 px del suelo del par: un sillar con borde y tres ranuras."""
    a, b = bloque(top=True, semilla=semilla), bloque(top=True, semilla=semilla + 1)
    g = [a[y] + b[y] for y in range(16)]
    for cx in COLM_X:
        for y in range(3):
            for x in range(cx - 1, cx + 6):
                g[y][x] = 1
    return g


# Losa de presión y boca de dardos (tools/trampas2.py): la losa (LOSA, LOSA_P:
# pisada, el glifo en el oro) va a ras del suelo; la boca es una cabeza de
# serpiente de 2x2 metatiles que sale de la pared y mira a la izquierda
# (BOCAn_0..3 = arriba-izq, arriba-der, abajo-izq, abajo-der; n = 0 reposo,
# 1 aviso con el ojo encendido; la mandíbula abierta no cupo en los tiles).
def poligono(pts):
    def dentro(px, py):
        px, py = px + .5, py + .5
        r = False
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 > py) != (y1 > py) and px < x0 + (py - y0) * (x1 - x0) / (y1 - y0):
                r = not r
        return r
    return dentro


def solido_g(g, w, h, dentro, textura=None):
    """Rellena la forma con luz arriba a la izquierda: 1 contorno, 2 cuerpo, 3 luz."""
    def d(x, y):
        return 0 <= x < w and 0 <= y < h and dentro(x, y)
    for y in range(h):
        for x in range(w):
            if not d(x, y):
                continue
            if not (d(x - 1, y) and d(x + 1, y) and d(x, y - 1) and d(x, y + 1)):
                g[y][x] = 1
            elif not (d(x - 1, y - 1) and d(x - 2, y) and d(x, y - 2)) or not d(x - 1, y - 2):
                g[y][x] = 3
            else:
                g[y][x] = 1 if (textura and textura(x, y)) else 2


def boca_grid(estado):
    abre = 2 if estado == 2 else 0
    g = rejilla(32, 32, 0)
    for k, sem in ((0, 31), (16, 32)):             # el cuello: sillares de la pared
        b = bloque(semilla=sem)
        for y in range(16):
            for x in range(22, 32):
                g[k + y][x] = b[y][x - 16]
    sup = poligono([(1, 17), (2, 13), (6, 9), (11, 6), (18, 4), (25, 4), (28, 6), (28, 19), (6, 19)])
    inf = poligono([(5, 21 + abre), (10, 21 + abre), (28, 21), (28, 28), (18, 28), (10, 26 + abre)])
    solido_g(g, 32, 32, sup, lambda px, py: py > 7 and (px + 2 * py) % 6 == 0 and (px - py) % 4 == 0)
    solido_g(g, 32, 32, inf, lambda px, py: px > 14 and (px + py) % 5 == 0)
    for y in range(19, 21 + abre):                 # la boca
        for x in range(3, 27):
            g[y][x] = 1
    for cx in (6, 10):                             # colmillos
        g[19][cx] = g[20][cx] = 3
        g[21][cx] = 2
    g[21 + abre][8] = g[20 + abre][8] = 3
    g[13][4] = g[13][5] = 1                        # narina
    for k in range(10):                            # labio
        g[18][8 + k * 2] = 2
    for c in range(-1, 9):                         # ceja
        g[7 + (c > 6)][15 + c] = 3
        g[8 + (c > 6)][15 + c] = 1
    for r, (a, b) in enumerate(((2, 6), (1, 7), (1, 7), (2, 6))):     # el ojo
        for x in range(16 + a, 16 + b):
            g[10 + r][x] = 3 if estado else 2
    for y in range(10, 14):                        # pupila
        for x in range(19, 21):
            g[y][x] = 1
    if estado:
        g[10][18] = g[11][17] = 3
    return g


def est_grid(w=16, h=16, ancho=7.8):
    """La estalactita (tools/trampas2.py): w x h px, ancha arriba (pegada a la
    cornisa) y acabada en punta. Piedra: 1 contorno, 2 cuerpo, 3 luz."""
    c = (w - 1) / 2
    g = [[0] * w for _ in range(h)]
    for y in range(h):
        mitad = ancho * (1 - y / (h + .5)) ** .85
        for x in range(w):
            d = abs(x - c)
            if d > mitad:
                continue
            v = 1 if (d > mitad - 1.1 and y > 1) else 2
            if v == 2 and x == int(c - mitad * .45) and y > 2:
                v = 3
            elif v == 2 and (x * 3 + y * 5) % 11 == 0 and y > 1:
                v = 1
            g[y][x] = v
    return g


def hunde_grid():
    """Los 32 x 16 px de la losa que se hunde: dos sillares con borde y, tallada
    en la mitad de abajo, una serpiente enroscada (la de tools/trampas2.py)."""
    a = bloque(top=True, semilla=1)
    g = [a[y] + a[y] for y in range(16)]
    cx, cy = 16, 11.5
    for i in range(46):
        ang = i / 46 * 3.6 * math.pi
        r = 1 + ang * .45
        x, y = int(cx + r * math.cos(ang) * 1.6), int(cy + r * math.sin(ang) * .5)
        if 0 <= x < 32 and 8 <= y < 15:
            g[y][x] = 1
    g[11][15] = 3
    return g


def losa_grid(pisada):
    d = 2 if pisada else 0
    g = rejilla(16, 16, 0)
    b = bloque(top=True, semilla=1)
    for y in range(8, 16):
        g[y] = b[y][:]
    for y in range(6):
        for x in range(16):
            g[y][x] = 1
    for y in range(d, 8):
        for x in range(1, 15):
            g[y][x] = 2
    for x in range(1, 15):
        g[d][x] = 3
        g[7][x] = 1
    for y in range(d, 8):
        g[y][1] = 3
        g[y][14] = 1
    for gx, gy in ((3, 4), (4, 3), (5, 3), (6, 4), (7, 5), (8, 5), (9, 4), (10, 3), (11, 3), (12, 4)):
        g[gy + d][gx] = 3 if pisada else 1
    g[4 + d][2] = g[3 + d][2] = 3 if pisada else 1
    return g


def mitades(g32, pal=0):
    """Los dos metatiles (izquierdo y derecho) de una rejilla de 32 x 16."""
    return (corta16([f[:16] for f in g32], pal), corta16([f[16:] for f in g32], pal))


def corta16(g, pal):
    t = a_tiles(g, pal)
    return [t[0][0], t[0][1], t[1][0], t[1][1]]


def juego():
    """Metatiles del juego: nombre -> 4 tiles (patrón, paleta) y propiedades."""
    s0 = corta16(bloque(top=True, semilla=1), 0)
    s1 = corta16(bloque(semilla=2), 0)
    s2 = corta16(bloque(grieta=True, semilla=3), 0)
    m = a_tiles(musgo(), 1)[0]
    cap, fus, bas = columna()
    lo = a_tiles(losa(), 0)[0]
    vacio = (tuple("0" * 8 for _ in range(8)), 0)
    sup = agua("sup", 0)
    hon = [agua(k, 0) for k in "abc"]
    t0, t1 = tocon()
    colm = {}
    for k, n in enumerate(mitades(hunde_grid())):    # la losa que se hunde, y agrietada (f2)
        colm["HUNDE_" + "ID"[k]] = n
        colm["HUNDEA_" + "ID"[k]] = [(t[0], 2) for t in n]
    # desmoronándose, con los mismos tiles (el banco está casi lleno): primero un trozo de
    # arriba cae a la fila de abajo, luego sólo quedan restos abajo (sin suelo: ya no son sólidas)
    vac = (tuple("0" * 8 for _ in range(8)), 0)
    (ai, bi, ci, di), (ad, bd, cd, dd) = mitades(hunde_grid())
    for nom, ti, td in (("HUNDEC1", [vac, bi, ai, di], [ad, vac, cd, bd]),
                        ("HUNDEC2", [vac, vac, vac, di], [vac, vac, cd, vac])):
        colm[nom + "_I"] = [(t[0], 2) for t in ti]
        colm[nom + "_D"] = [(t[0], 2) for t in td]
    for e in range(2):                               # la boca de dardos
        g = boca_grid(e)
        for k, (x0, y0) in enumerate(((0, 0), (16, 0), (0, 16), (16, 16))):
            ts = corta16([f[x0:x0 + 16] for f in g[y0:y0 + 16]], 0)
            if e and k == 1:                         # el ojo (tile 2 del metatile) en el oro
                ts[2] = (ts[2][0], 2)
            colm["BOCA%d_%d" % (e, k)] = ts
    e = corta16(est_grid(), 0)                       # la estalactita: colgada, temblando (f1)
    colm["EST"] = e                                  # y el muñón que deja (su mitad de arriba)
    colm["EST_T"] = [(t[0], 1) for t in e]
    colm["EST_M"] = [e[0], e[1], vacio, vacio]
    for n, pis in (("PLACA", 0), ("PLACA_P", 1)):    # la losa de presión
        ts = corta16(losa_grid(pis), 0)
        if pis:
            ts[0], ts[1] = (ts[0][0], 2), (ts[1][0], 2)
        colm[n] = ts
    for n, g in [("COLM", suelo_colmillos())] + [("ALTO%d" % a, colmillos_par(a)) for a in COLM_ALTOS]:
        colm[n + "_I"], colm[n + "_D"] = mitades(g)
    return {
        "TOCON": (corta16(t0, 0), "-"),
        "TOCON_FUSTE": (corta16(t1, 0), "-"),
        "SILLAR_TOPE": (s0, "S"),
        "SILLAR": (s1, "S"),
        "SILLAR_GRIETA": (s2, "S"),
        "MUSGO": ([vacio, vacio, m[0], m[1]], "-"),
        "CAPITEL": (corta16(cap, 0), "S"),
        "FUSTE": (corta16(fus, 0), "S"),
        "BASA": (corta16(bas, 0), "S"),
        "LOSA": ([lo[0], lo[1], vacio, vacio], "A"),
        "AGUA": ([sup, sup, hon[0], hon[1]], "M"),
        "AGUA2": ([sup, sup, hon[2], hon[0]], "M"),
        **{n: (ts, "S" if n.startswith(("COLM", "PLACA", "HUNDE")) and not n.startswith("HUNDEC") else "-") for n, ts in colm.items()},
    }


def catalogo():
    """Todos los tiles distintos (por patrón) de las franjas y el juego."""
    franjas = {"cielo": cielo_tiles()}
    mts = juego()
    pats = []
    def pon(t):
        if t[0] not in pats and set("".join(t[0])) != {"0"}:
            pats.append(t[0])
    for fr in franjas.values():
        for fila in fr:
            for t in fila:
                pon(t)
    n_fr = len(pats)
    for ts, _ in mts.values():
        for t in ts:
            pon(t)
    return franjas, mts, pats, n_fr


# --- Vista previa -----------------------------------------------------------
def color(pal, c):
    if c == 0:
        return gfx.rgb(FONDO)
    return gfx.rgb(PAL[pal][c - 1])


def pinta_tile(img, x0, y0, t, dx=0):
    pat, pal = t
    for y in range(8):
        for x in range(8):
            xx = x0 + x
            if 0 <= xx < len(img[0]):
                img[y0 + y][xx] = color(pal, int(pat[y][x]))


NIVEL = [          # filas 6-12 del nivel de muestra (32 columnas)
    "........................C.......",
    "......M.......LL........F.......",
    ".....TTTT..r............F...MMMM",
    "....SSSGS..|....TTT..r..F...TTTT",
    "TTTTSSGSS..|...SSSS..|..B...SSGS",
    "SGSSSSSSS~~~~~~SGSS~~~~~~~~~SSSS",
    "SSSSSSSSS~~~~~~SSSS~~~~~~~~~SSSS",
]
SUP = min(r for r, f in enumerate(NIVEL) if "~" in f)   # fila de la superficie
CLAVE = {"T": "SILLAR_TOPE", "S": "SILLAR", "G": "SILLAR_GRIETA", "M": "MUSGO",
         "C": "CAPITEL", "F": "FUSTE", "B": "BASA", "L": "LOSA", "~": "AGUA",
         "r": "TOCON", "|": "TOCON_FUSTE"}


SOL_PAL = [0xFFE, 0xFFC, 0xFEB]              # paleta de sprite 6 (halo sobre GLOW)
SOL_X = 178                                 # x del sol en pantalla con cam = 0
N_NUBES = 2                                 # filas de la franja de nubes (3-4)


def sol():
    """Medio sol que se hunde (16x8, se dibuja al doble: 32x16, 2 sprites).
    1 el disco, 2 el anillo, 3 el halo tramado; 0 transparente."""
    g = rejilla(16, 8)
    for y in range(8):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 8)
            if d <= 5:
                g[y][x] = 1
            elif d <= 6.3:
                g[y][x] = 2
            elif d <= 8.4 and tramado(x, y, 6):
                g[y][x] = 3
    return g


def onda(y, fase):
    return round(2 * math.sin(2 * math.pi * ((y + fase // 2) % 32) / 32))


def pantalla(cam, fase, yara_x=70):
    franjas, mts, _, _ = catalogo()
    W, H = 320, 240
    img = [[gfx.rgb(FONDO)] * W for _ in range(H)]
    capa = [[gfx.rgb(FONDO)] * 512 for _ in range(8 * 16)]
    for r, fila in enumerate(NIVEL):
        for c, ch in enumerate(fila):
            if ch == ".":
                continue
            n = CLAVE[ch]
            if n == "AGUA" and c % 2:
                n = "AGUA2"
            ts = mts[n][0]
            k = fase // 2
            if ch == "~":
                fondo = r == len(NIVEL) - 1              # la fila de abajo: honda
                nom = ("a", "b", "a", "b") if fondo else                       (("sup", "sup", "c", "a") if c % 2 else ("sup", "sup", "a", "b"))
                ts = [agua(nm, k) for nm in nom]
                if NIVEL[r - 1][c] != "~":               # la superficie
                    if c > 0 and fila[c - 1] not in ".~":
                        ts = orilla(k)
                    elif c + 1 < len(fila) and fila[c + 1] not in ".~":
                        o = [espejo(t) for t in orilla(k)]
                        ts = [o[1], o[0], o[3], o[2]]
            elif ch in "SGT" and r >= SUP:               # piedra bajo el agua
                ts = [hundido(t, k, j) for j, t in enumerate(ts)]
            for k, t in enumerate(ts):
                pinta_tile(capa, c * 16 + (k & 1) * 8, r * 16 + (k >> 1) * 8, t)
    for c in range(64):                         # fila 29: agua honda
        pinta_tile(capa, c * 8, 7 * 16, agua("ab"[c & 1], fase // 2))
    g = franjas["cielo"]
    crudo = cielo()
    celda_ruina = {(ty, tx): any(crudo[ty * 8 + y][tx * 8 + x] == 0x213
                                 for y in range(8) for x in range(8))
                   for ty in range(N_LEJOS) for tx in range(P_LEJOS // 8)}
    prio = {}                                   # celdas que tapan al sol
    for y in range(N_LEJOS * 8):
        # nubes: su propia velocidad y una deriva; el resto, a 1/4
        dx = cam // 6 + fase // 3 if y < N_NUBES * 8 else cam // 4
        for sx in range(W):
            x = (sx + dx) % P_LEJOS
            pat, p = g[y // 8][x // 8]
            v = int(pat[y % 8][x % 8])
            img[F_LEJOS * 8 + y][sx] = color(p, v)
            prio[(F_LEJOS * 8 + y, sx)] = y >= 72 and celda_ruina[(y // 8, x // 8)]
    # el sol: 2 sprites al doble (32x16), paleta s6, a cam/16; el borde de
    # abajo en el horizonte (y 88 de la franja)
    s0, sg = SOL_X - cam // 16, sol()
    for y in range(16):
        for x in range(32):
            v = sg[y // 2][x // 2]
            ly, lx = F_LEJOS * 8 + 88 - 16 + y, s0 + x
            if v and 0 <= lx < W and not prio[(ly, lx)]:
                img[ly][lx] = gfx.rgb(SOL_PAL[v - 1])
    for y in range(8 * 16 + 8):
        ly = F_JUEGO * 8 + y
        if ly >= H:
            break
        d = onda(ly, fase) if ly >= 224 else 0
        for sx in range(W):
            img[ly][sx] = capa[y][(sx + cam + d) % 512]
    hud(img)
    pf.yara(img, yara_x, F_JUEGO * 8 + 3 * 16 - 32 + 1, "QUIETA1_L")
    return img


def hud(img):
    for y in range(24):                         # HUD opaco
        for x in range(320):
            img[y][x] = gfx.rgb(0x123)
    def txt(s, col, fila, c=0xEDB):
        for k, ch in enumerate(s):
            for r, f in enumerate(menu.letra(ch)):
                for x, v in enumerate(f):
                    if v != ".":
                        img[fila * 8 + r][(col + k) * 8 + x] = gfx.rgb(c)
    txt("VIDAS 3", 14, 1)
    txt("00", 8, 1)
    txt("TEMPLO 2-1", 1, 2)
    for k in range(4):                              # corazones (bloques rojos)
        for y in range(2, 7):
            for x in range(1, 7):
                img[8 + y][(1 + k) * 8 + x] = gfx.rgb(0xA43 if k < 3 else 0x301)


def hoja(franjas, mts, pats, n_fr, ruta):
    """Todos los tiles del mundo 2 (cada uno con su paleta), sobre fondo claro."""
    pal_de = {}
    for fr in franjas.values():
        for fila in fr:
            for t in fila:
                pal_de.setdefault(t[0], t[1])
    for ts, _ in mts.values():
        for t in ts:
            pal_de.setdefault(t[0], t[1])
    cols = 16
    filas = (len(pats) + cols - 1) // cols
    img = [[gfx.rgb(0xBCC)] * (cols * 10 + 2) for _ in range(filas * 10 + 2)]
    for i, p in enumerate(pats):
        x0, y0 = 2 + (i % cols) * 10, 2 + (i // cols) * 10
        pinta_tile(img, x0, y0, (p, pal_de[p]))
    gfx.png(ruta, img, 4)


def vista(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    franjas, mts, pats, n_fr = catalogo()
    print("tiles: cielo %d (banco 1), juego %d (banco 0)" % (n_fr, len(pats) - n_fr))
    hoja(franjas, mts, pats, n_fr, os.path.join(carpeta, "tiles_templo.png"))
    gfx.png(os.path.join(carpeta, "pantalla_2-1.png"), pantalla(400, 0), 3)
    cuadros = [pantalla(320 + k * 8, k * 2) for k in range(48)]
    animar.gif(os.path.join(carpeta, "pantalla_2-1.gif"),
               cuadros, 60)



# --- El mapa de un nivel del mundo 2 (niveles/w2lN.txt) ---------------------
def lee_mapa(ruta):
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == 13, len(filas)
    ancho = max(len(f) for f in filas)
    return [list(f.ljust(ancho, ".")) for f in filas]


SUELO_AGUA = 11                                  # la superficie (fila del nivel)
T_ANIM, N_TANIM = 192, 16                        # los tiles animados del agua
HUD_TILES = [150, 151, 152, 153, 250, 251, 252, 253]   # (gfx/fondo/tiles.txt)
T_SOL = 245                                      # patrones de sprite del sol (4: doble búfer)
N_SOL = 196                                      # recortes del sol, cada 2 px
OSCURO = 0x123                                   # fondo del HUD


def metatiles2(k, mts):
    """Los metatiles del mundo 2 (nombre -> 4 tiles), los del agua y la piedra
    hundida en el paso k de su animación."""
    o = orilla(k)
    od = [espejo(t) for t in o]
    hueco = (tuple("1" * 8 for _ in range(8)), 0)    # el hueco de la puerta
    d = {n: v[0] for n, v in mts.items() if not n.startswith("AGUA")}
    d.update({
        "AGUA": [agua(n, k) for n in ("sup", "sup", "a", "b")],
        "AGUA2": [agua(n, k) for n in ("sup", "sup", "c", "a")],
        "HONDA": [agua(n, k) for n in ("a", "b", "a", "b")],
        "ORILLA_I": o,
        "ORILLA_D": [od[1], od[0], od[3], od[2]],
        "HUNDIDO": [hundido(t, k, j) for j, t in enumerate(mts["SILLAR"][0])],
        "HUNDIDO_G": [hundido(t, k, j) for j, t in enumerate(mts["SILLAR_GRIETA"][0])],
        "PUERTA_DINTEL": mts["SILLAR_TOPE"][0],
        "PUERTA_JAMBA": mts["FUSTE"][0],
        "PUERTA_HUECO": [hueco] * 4,
    })
    for n in ANIMADOS:
        d[n] = [opaco(t) for t in d[n]]
    return d


def opaco(t):
    """El color 0 de un tile de f3 pasa al 3, que es el mismo color del mar:
    se ve igual, pero tapa a los sprites con PRIO (Yara al hundirse)."""
    pat, pal = t
    assert pal == 3
    return (tuple(f.replace("0", "3") for f in pat), pal)


# propiedades de cada metatile del mundo 2 (como en gfx/fondo/metatiles.txt)
PROPS2 = {"SILLAR_TOPE": "S", "SILLAR": "S", "SILLAR_GRIETA": "S",
          "HUNDIDO": "S", "HUNDIDO_G": "S", "MUSGO": "-", "CAPITEL": "S",
          "FUSTE": "S", "BASA": "S", "LOSA": "A", "TOCON": "-",
          "TOCON_FUSTE": "-", "AGUA": "M", "AGUA2": "M", "HONDA": "M",
          "ORILLA_I": "M", "ORILLA_D": "M",
          # los colmillos, en este orden (consecutivos: el código suma el estado)
          "COLM_I": "S", "COLM_D": "S", "ALTO4_I": "-", "ALTO4_D": "-",
          "ALTO16_I": "-", "ALTO16_D": "-",
          # la boca de dardos (3 estados x 4) y la losa de presión (arriba, pisada)
          # (arriba-der, k = 1, lleva el soporte de la cabeza: se pisa por arriba como el capitel)
          **{"BOCA%d_%d" % (e, k): "A" if k == 1 else "-" for e in range(2) for k in range(4)},
          "PLACA": "S", "PLACA_P": "S",
          # la estalactita (EST, EST_T, EST_M consecutivos: el código los suma)
          "EST": "-", "EST_T": "-", "EST_M": "-",
          # la losa que se hunde: entera y agrietada (como la entera, en el rojo de f2)
          "HUNDE_I": "S", "HUNDE_D": "S", "HUNDEA_I": "S", "HUNDEA_D": "S",
          # desmoronándose en dos pasos (ya sin suelo)
          "HUNDEC1_I": "-", "HUNDEC1_D": "-", "HUNDEC2_I": "-", "HUNDEC2_D": "-"}
ANIMADOS = ("AGUA", "AGUA2", "HONDA", "ORILLA_I", "ORILLA_D", "HUNDIDO", "HUNDIDO_G")


def nombre_celda(g, r, c):
    """El metatile de la celda (r, c) del mapa con la leyenda del mundo 2, o
    None si es aire. La puerta (E, 3x3) da PUERTA_rc, como el pórtico."""
    ch = g[r][c]
    arriba = g[r - 1][c] if r else "."
    if ch == "S":
        grieta = (c * 7 + r * 3) % 5 == 0
        if r >= SUELO_AGUA:
            return "HUNDIDO_G" if grieta else "HUNDIDO"
        return "SILLAR_TOPE" if arriba not in "SCWZ" else \
            "SILLAR_GRIETA" if grieta else "SILLAR"
    if ch == "C":
        return "CAPITEL" if arriba != "C" else \
            "BASA" if g[r + 1][c] != "C" else "FUSTE"
    if ch == "H":                   # la losa que se hunde: un par HH
        k = 0
        while c - k - 1 >= 0 and g[r][c - k - 1] == "H":
            k += 1
        return "HUNDE_D" if k % 2 else "HUNDE_I"
    if ch == "Z":                   # la losa de presión
        return "PLACA"
    if ch == "K":                   # la estalactita (cuelga de la celda de arriba)
        return "EST"
    if ch == "B":                   # la boca de dardos: un bloque de 2x2 B
        r0, c0 = r, c
        while r0 > 0 and g[r0 - 1][c] == "B":
            r0 -= 1
        while c0 > 0 and g[r][c0 - 1] == "B":
            c0 -= 1
        return "BOCA0_%d" % (2 * (r - r0) + (c - c0))
    if ch == "W":                   # un par de colmillos: WW (izquierda, derecha)
        k = 0
        while c - k - 1 >= 0 and g[r][c - k - 1] == "W":
            k += 1
        return "COLM_D" if k % 2 else "COLM_I"
    if ch == "r":
        return "TOCON" if arriba != "r" else "TOCON_FUSTE"
    if ch in "ML":
        return {"M": "MUSGO", "L": "LOSA"}[ch]
    if ch == "~":
        if arriba != "~":
            if c > 0 and g[r][c - 1] not in ".~":
                return "ORILLA_I"
            if c + 1 < len(g[r]) and g[r][c + 1] not in ".~":
                return "ORILLA_D"
            return "AGUA2" if c % 2 else "AGUA"
        return "HONDA"
    if ch == "E":
        r0, c0 = r, c
        while r0 > 0 and g[r0 - 1][c] == "E":
            r0 -= 1
        while c0 > 0 and g[r][c0 - 1] == "E":
            c0 -= 1
        return "PUERTA_%d%d" % (r - r0, c - c0)
    return None


def puerta(nombre):
    """PUERTA_rc -> el metatile de la puerta provisional (dintel, jambas y el
    hueco oscuro, que es la salida en las dos filas de abajo)."""
    r, c = int(nombre[-2]), int(nombre[-1])
    if r == 0:
        return "PUERTA_DINTEL"
    return "PUERTA_HUECO" if c == 1 else "PUERTA_JAMBA"


def celda(g, r, c, k, mts):
    """Los 4 tiles de la celda (r, c) del mapa, o None si es aire."""
    n = nombre_celda(g, r, c)
    if n is None:
        return None
    if n.startswith("PUERTA_"):
        n = puerta(n)
    return metatiles2(k, mts)[n]


def datos(salida):
    """build/templo.json para tools/nivel.py (y W2.CHR, paso 4): los tiles
    del juego del mundo 2 con su índice en el banco 0 (en los huecos que deja
    el decorado de la selva: los del HUD, los objetos, los sellos y las
    puertas se quedan en su sitio), los metatiles y, de los animados, los
    tiles de cada paso (16 pasos)."""
    import json
    _, mts, _, _ = catalogo()
    libres = iter(list(range(128, 150)) + [154, 155, 156, 157, 160, 161, 162, 163]   # (158-159: la mata)
                   + list(range(178, T_ANIM))
                  + list(range(T_ANIM + N_TANIM, 234))
                  + [234, 235, 236, 237])     # (de los sellos: el templo no tiene)
    de_anim = iter(range(T_ANIM, T_ANIM + N_TANIM))
    indice, tiles = {}, {}
    def tile(t, clave, animado=False):
        if not animado and all(f == "0" * 8 for f in t[0]):
            return 0                                # transparente: el tile 0
        if clave not in indice:
            indice[clave] = next(de_anim if animado else libres)
            tiles[indice[clave]] = list(t[0])
        return indice[clave]
    m0 = metatiles2(0, mts)
    fases_de = [metatiles2(k, mts) for k in range(16)]
    meta, anim = {}, {}
    for n, p in PROPS2.items():
        ts = m0[n]
        if n in ANIMADOS:                           # un tile por secuencia de pasos
            idx = []
            for q, t in enumerate(ts):
                fases = tuple(fases_de[k][n][q][0] for k in range(16))
                idx.append(tile(t, fases, True))
                anim[str(idx[-1])] = [list(f) for f in fases]
        else:
            idx = [tile(t, t[0]) for t in ts]
        meta[n] = [idx, "".join(str(t[1]) for t in ts), p]
    for n in ("PUERTA_DINTEL", "PUERTA_JAMBA", "PUERTA_HUECO"):
        ts = m0[n]
        meta[n] = [[tile(t, t[0]) for t in ts], "".join(str(t[1]) for t in ts),
                   "E" if n == "PUERTA_HUECO" else "-"]
    json.dump({"tiles": tiles, "metatiles": meta, "anim": anim,
               "paletas": {str(p): PAL[p] for p in range(4)}},
              open(salida, "w"), indent=0)
    print("%s: %d tiles del juego (%d animados), %d metatiles"
          % (salida, len(tiles), len(anim), len(meta)))


def chr_mundo(ruta_json, ruta_inc):
    """Los archivos del mundo 2 para el juego:
    W2.CHR   los patrones del mundo 1 con los del templo en los huecos del
             decorado, el HUD y la fuente con el fondo pintado (color 1), el
             cielo en el banco 1 y las paletas.
    W2.SKY   el cielo: 12 filas x 64 columnas de tile y otras tantas de
             atributo (banco 1 y paletas 4-7).
    W2.SOL   N_SOL recortes del medio sol contra la montaña (2 patrones de 16
             B cada uno): el recorte k es para el sol en la columna del cielo
             SOL_X + 2k."""
    import json
    d = json.load(open(ruta_json))
    base = open("output/sd/W1.CHR", "rb").read()
    pats, pal, i = {}, {}, 0
    while base[i] != 255:
        pats[base[i + 1]] = list(base[i + 2:i + 18])
        i += 18
    i += 1
    while base[i] != 255:
        pal[base[i]] = base[i + 1] | base[i + 2] << 8
        i += 3
    for n, filas in d["tiles"].items():
        pats[int(n)] = gfx.planos(filas)
    for n in HUD_TILES:                          # transparente -> color 1
        p0, p1 = pats[n][:8], pats[n][8:]
        pats[n] = [a | (~(a | b) & 255) for a, b in zip(p0, p1)] + p1
    for k in range(32, 96):                      # la fuente: trazo 3, fondo 1
        pats[k] = gfx.planos(["".join("3" if c == "3" else "1" for c in f)
                              for f in menu.letra(chr(k))])
    cielo_t, mapa_t, mapa_a = [], bytearray(), bytearray()
    for fila in cielo_tiles():
        for pat, p in fila:
            if pat not in cielo_t:
                cielo_t.append(pat)
            mapa_t.append(cielo_t.index(pat))
            mapa_a.append(0x08 | p)
    assert len(cielo_t) <= 256, len(cielo_t)
    for p in range(4):                           # f0-f3 del templo
        for k, c in enumerate(PAL[p]):
            pal[p * 4 + 1 + k] = c
    for p in (0, 1, 2):                          # (color 1: el fondo del HUD)
        pal[p * 4 + 1] = OSCURO
    pal[15] = FONDO
    for p in range(4, 8):
        for k, c in enumerate(PAL[p]):
            pal[32 + (p - 4) * 4 + 1 + k] = c
    for k, c in enumerate(SOL_PAL):              # s6
        pal[57 + k] = c
    import carcelero                             # la escolta: s1, s2, s4 y s7
    for base, m in ((21, "b"), (25, "l"), (49, "r"), (61, "i")):
        for k, c in enumerate(carcelero.PALS[m]):
            pal[base + k] = c
    out = b"".join(bytes([0, n] + pats[n]) for n in sorted(pats))
    out += b"".join(bytes([2, n] + gfx.planos(t)) for n, t in enumerate(cielo_t))
    out += bytes([255])
    out += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal)) + bytes([255])
    open("output/sd/W2.CHR", "wb").write(out)
    open("output/sd/W2.SKY", "wb").write(bytes(mapa_t + mapa_a))
    masc = set()
    cielo(masc)
    disco, recortes = sol(), bytearray()
    for k in range(N_SOL):
        x0 = SOL_X + 2 * k
        g = [[disco[y][x] if not ((x0 + 2 * x) % P_LEJOS, 73 + 2 * y) in masc else 0
              for x in range(16)] for y in range(8)]
        for mitad in (0, 8):
            recortes += bytes(gfx.planos(["".join(str(v) for v in f[mitad:mitad + 8]) for f in g]))
    open("output/sd/W2.SOL", "wb").write(bytes(recortes))
    m = d["metatiles"]["HONDA"][0]
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/templo.py chr\n"
                "T_HONDA0 = %d\nT_HONDA1 = %d\nSOL_X = %d\nT_SOL = %d\nN_SOL = %d\n"
                % (m[0], m[1], SOL_X, T_SOL, N_SOL))
    print("W2.CHR: %d B (%d tiles de cielo), W2.SOL: %d B" % (len(out), len(cielo_t), len(recortes)))


def mapa(ruta, salida):
    """El nivel entero (filas 6-12, las que se ven) en tiras de 50 columnas,
    con el número de columna cada 10. Jade, fruta y salida marcados."""
    _, mts, _, _ = catalogo()
    g = lee_mapa(ruta)
    ancho = len(g[0])
    TIRA = 50
    n = (ancho + TIRA - 1) // TIRA
    alto = 7 * 16 + 12
    img = [[gfx.rgb(0xBCC)] * (TIRA * 16) for _ in range(n * alto)]
    for t in range(n):
        y0 = t * alto + 10
        for c in range(t * TIRA, min(ancho, (t + 1) * TIRA)):
            x0 = (c - t * TIRA) * 16
            for y in range(7 * 16):
                for x in range(16):
                    img[y0 + y][x0 + x] = gfx.rgb(FONDO)
            for r in range(6, 13):
                ts = celda(g, r, c, 0, mts)
                ch = g[r][c]
                yy = y0 + (r - 6) * 16
                if ts:
                    for q, tl in enumerate(ts):
                        pinta_tile(img, x0 + (q & 1) * 8, yy + (q >> 1) * 8, tl)
                col = {"j": 0x3D6, "f": 0xE42, "P": 0xFD4}.get(ch)
                if col:                                  # marcas: jade, fruta, inicio
                    for y in range(4, 12):
                        for x in range(4, 12):
                            if abs(x - 7.5) + abs(y - 7.5) < 5:
                                img[yy + y][x0 + x] = gfx.rgb(col)
            if c % 10 == 0:                              # regla
                for y in range(y0 - 8, y0 - 1):
                    img[y][x0] = gfx.rgb(0x333)
                for k2, d in enumerate(str(c)):
                    for rr, fl in enumerate(menu.letra(d)):
                        for x, v in enumerate(fl):
                            if v != "." and rr < 8:
                                yy2 = y0 - 9 + rr
                                if 0 <= yy2 and x0 + 2 + k2 * 8 + x < TIRA * 16:
                                    img[yy2][x0 + 2 + k2 * 8 + x] = gfx.rgb(0x333)
    gfx.png(salida, img, 2)

if __name__ == "__main__":
    if sys.argv[1] == "vista":
        vista(sys.argv[2])
    elif sys.argv[1] == "chr":
        chr_mundo(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "datos":           # python tools/templo.py datos build/templo.json
        datos(sys.argv[2])
    elif sys.argv[1] == "mapa":            # python tools/templo.py mapa niveles/w2l1.txt X.png
        mapa(sys.argv[2], sys.argv[3])
