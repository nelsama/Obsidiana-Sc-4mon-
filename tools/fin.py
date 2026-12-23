"""La animación final (tools/propuesta_fin.py) para el juego: FIN.CHR, FIN.SKY y fin.inc.

Uso: python tools/fin.py build/fin.inc

El fondo es un solo mapa de 64 x 30 tiles (512 x 240 px) con tres franjas, cada una
con su scroll por línea: el cielo (filas 0-10, líneas 0-87, cam/8), la selva y la
cascada (filas 11-16, 88-135, cam/3) y la aldea (filas 17-29, 136-239, cam).

  FIN.CHR   patrones (tipo 0 = banco 0, tipo 2 = banco 1 del fondo) y paletas
  FIN.SKY   1920 tiles y 1920 atributos (bit 3 = banco 1, bits 2:0 = paleta)
  fin.inc   el degradado del cielo: N_CIELO y las macros CIELO_LINEAS/_LO/_HI

La entrada 15 de la paleta es el color de fondo (lo que se ve por los píxeles
vacíos): el cielo, que cambia por IRQ cada pocas líneas. Por eso la 4.ª paleta
sólo tiene dos colores.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import propuesta_fin as pf  # noqa: E402
import propuesta_w3 as w3  # noqa: E402

ORDEN = list(pf.PALS)
FRANJAS = ((0, 11), (11, 6), (17, 13))        # fila inicial y filas de cada una


def celda(c, nombre, ty, tx):
    """El patrón (8 cadenas de 8 cifras) de la celda (ty, tx) de la capa c."""
    cols = pf.PALS[nombre]
    return tuple("".join("0" if c.g[y][x] is None else str(cols.index(c.g[y][x]) + 1)
                         for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))


def entrada(p, k):
    """La entrada de paleta del color k (0-2) de la paleta p."""
    return (p * 4 if p < 4 else 32 + (p - 4) * 4) + 1 + k


AREA_SPAT0 = 0xC8                             # (hardware.s)
FRAMES_CUADRO = 6                             # frames de juego por cuadro de la propuesta
F_TOT = pf.N * FRAMES_CUADRO                  # los frames de la película; al acabar vuelve al cuadro pf.BUCLE
CAP = 10                                      # patrones que se suben como mucho por frame


def claves(t):
    """El estado de cada franja en el cuadro t (como propuesta_fin.escena)."""
    return ((min(3, t // 30), t >= 100), t % 4, (t // 3 % 2, t >= pf.estado(t)[2]))


def capas():
    """{franja: {estado: capa}} para todos los estados de la película."""
    w3.PALS.clear()
    w3.PALS.update(pf.PALS)
    ks = [claves(t) for t in range(pf.N)]
    fns = (lambda k: pf.alto(*k), pf.media, lambda k: pf.aldea(*k))
    out = []
    for b, fn in enumerate(fns):
        d = {}
        for k in {c[b] for c in ks}:
            d[k] = fn(k)
            d[k].orig = [list(f) for f in d[k].g]            # (los colores de verdad, antes de ajustarlos a una paleta)
            d[k].ajusta()
        out.append(d)
    return out


def en_paleta(c, nombre, ty, tx):
    """El patrón de la celda con los colores de la paleta nombre (el más cercano a cada píxel)."""
    cols = pf.PALS[nombre]
    g = c.orig
    return tuple("".join("0" if g[y][x] is None else
                         str(cols.index(min(cols, key=lambda q: pf.dist(g[y][x], q))) + 1)
                         for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))


def error_paleta(c, nombre, ty, tx):
    """Cuánto cambian los colores de la celda al pasarla a la paleta nombre."""
    cols = pf.PALS[nombre]
    g = c.orig
    return sum(min(pf.dist(g[y][x], q) for q in cols) for y in range(ty * 8, ty * 8 + 8)
               for x in range(tx * 8, tx * 8 + 8) if g[y][x] is not None)


class Patrones:
    """Reparte los patrones distintos en los dos bancos de fondo (256 cada uno)."""

    def __init__(self):
        self.id = {("0" * 8,) * 8: (0, 0)}
        self.banco = [{0: ("0" * 8,) * 8}, {}]
        self.sig = [1, 1]

    def de(self, pat):
        if pat not in self.id:
            b = 0 if self.sig[0] < 256 else 1
            assert self.sig[1] < 256, "no caben los patrones del fondo"
            self.id[pat] = (b, self.sig[b])
            self.banco[b][self.sig[b]] = pat
            self.sig[b] += 1
        return self.id[pat]


def cielo_cambios():
    """(línea de la IRQ, color) donde cambia el degradado (cada 4 líneas, sin los saltos de 1)."""
    out, antes = [], pf.cielo(0)
    for y in range(4, 240, 4):
        v = pf.cielo(y)
        if sum(abs(((v >> k) & 15) - ((antes >> k) & 15)) for k in (8, 4, 0)) > 1:
            out.append((y - 1, v))
            antes = v
    out.append((239, pf.cielo(0)))                  # (y el último: el cielo del frame siguiente)
    return pf.cielo(0), out


# ------------------------------------------------------------ sprites
GRUPOS = 8                                    # 0-3 las amazonas, 4 Yara, 5 la Lanza, 6 el guacamayo, 7 libre
G_YARA, G_LANZA, G_GUAC = 4, 5, 6
SESGO = 64                                    # las anclas llevan +64 (el guacamayo entra por la izquierda)


def bloque_sprite(g, bx, by):
    """El trozo de 8x8 de la rejilla g (colores o None) en (bx, by): (patrón, paleta de sprite) o None."""
    pix = [(i, j) for j in range(by, by + 8) for i in range(bx, bx + 8)
           if 0 <= j < len(g) and 0 <= i < len(g[0]) and g[j][i] is not None]
    if not pix:
        return None
    pal = min(range(8), key=lambda n: sum(min(pf.dist(g[j][i], c) for c in pf.SPR[n]) for i, j in pix))
    cols = pf.SPR[pal]
    return (tuple("".join("0" if not (0 <= j < len(g) and 0 <= i < len(g[0])) or g[j][i] is None else
                          str(cols.index(min(cols, key=lambda q: pf.dist(g[j][i], q))) + 1)
                          for i in range(bx, bx + 8)) for j in range(by, by + 8)), pal)


def espejo(p):
    return tuple(f[::-1] for f in p)


class Sprites:
    """Recoge, cuadro a cuadro, los sprites de propuesta_fin.escena: (grupo, dx, y, patrón, paleta, voltea)."""

    def __init__(self):
        self.cuadro = []                        # (grupo, ancla, dx, y, patrón, paleta)
        self.anclas = {}                        # grupo -> ancla (mundo, o pantalla para el guacamayo)
        self.cam = 0
        self.orden = []
        self.k = 0

    def grupo_figura(self, t):
        llega = pf.estado(t)[2]
        ks = [k for k, _, _ in (reversed(pf.FILA) if t < llega else pf.FILA)]
        return ks[self.k] if self.k < 4 else G_YARA

    def figura(self, img, g, x, pie, espejar=False):
        t = self.t
        if espejar:
            g = [f[::-1] for f in g]
        xs = [i for f in g for i, v in enumerate(f) if v is not None]
        ys = [j for j, f in enumerate(g) if any(v is not None for v in f)]
        grupo = self.grupo_figura(t)
        self.k += 1
        if not xs:
            return 0
        x0, y0 = min(xs), min(ys)
        n = 0
        self.anclas[grupo] = x + self.cam
        for by in range(y0, max(ys) + 1, 8):
            for bx in range(x0, max(xs) + 1, 8):
                b = bloque_sprite(g, bx, by)
                if b:
                    self.cuadro.append((grupo, bx, pie - (len(g) - 1) + by, b[0], b[1]))
                    n += 1
        return n

    def suelto(self, grupo, f, x, mundo, *a, **k):
        """Lo que se dibuja con punto(): en un lienzo vacío, troceado desde su recuadro."""
        lienzo = [[None] * w3.W for _ in range(w3.H)]
        original = w3.gfx.rgb
        w3.gfx.rgb = lambda v: v
        try:
            f(lienzo, x, *a, **k)
        finally:
            w3.gfx.rgb = original
        xs = [i for fila in lienzo for i, v in enumerate(fila) if v is not None]
        ys = [j for j, fila in enumerate(lienzo) if any(v is not None for v in fila)]
        if not xs:
            return
        self.anclas[grupo] = x + (self.cam if mundo else 0)
        mejor = None                            # la rejilla (desplazada 0-7) que menos sprites gasta
        for oy in range(8):
            for ox in range(8):
                bl = [(bx, by, bloque_sprite(lienzo, bx, by))
                      for by in range(min(ys) - oy, max(ys) + 1, 8)
                      for bx in range(min(xs) - ox, max(xs) + 1, 8)]
                bl = [b for b in bl if b[2]]
                if mejor is None or len(bl) < len(mejor):
                    mejor = bl
        for bx, by, b in mejor:
            self.cuadro.append((grupo, bx - x, by, b[0], b[1]))


def sprites_de_la_pelicula():
    """Por cuadro: (anclas {grupo: ancla}, sprites [(grupo, dx, y, patrón, paleta)])."""
    r = Sprites()
    pf.figura = r.figura
    lanza, guac = pf.jefe.lanza, pf.guacamayo
    pf.jefe.lanza = lambda img, x, y, ang, brillo=False: (
        r.suelto(G_LANZA, lanza, x, True, y, ang, brillo=False))   # (sin el destello: no caben los sprites)
    pf.jefe.chispas = lambda *a, **k: None       # (los 48 sprites no dan para chispas)
    pf.guacamayo = lambda img, x, y, ala, k, izq=False: r.suelto(G_GUAC, lambda l, xx: guac(l, xx, y, ala, k, izq), x, False)
    vacio = {}

    class Vacia:
        h, w, g = 0, 1, []
    cap = (type("D", (dict,), {"__missing__": lambda s, k: Vacia()})(),) * 3
    out = []
    for t in range(pf.N):
        r.cuadro, r.anclas, r.k, r.t, r.cam = [], {}, 0, t, pf.estado(t)[0]
        pf.escena(cap, t)
        # (el orden de dibujo: lo último, delante; en la OAM, el primero)
        c = list(reversed(r.cuadro))
        if len(c) > 48:
            print('  cuadro %d: %d sprites %s' % (t, len(c), sorted(__import__('collections').Counter(e[0] for e in c).items())))
        while len(c) > 48:                       # (sobra: se quita el trozo de guacamayo con menos píxeles)
            k = min((i for i, e in enumerate(c) if e[0] in (G_GUAC, 7)),
                    key=lambda i: sum(ch != "0" for f in c[i][3] for ch in f))
            del c[k]
        out.append((dict(r.anclas), c))
    return out


def main(ruta_inc):
    cs = capas()
    ks = [claves(t) for t in range(pf.N)]
    pat = Patrones()
    tiles, attrs = [], []
    dinamicas = []                      # (índice de celda, pal, contenido por cuadro)
    for b, (fila0, filas) in enumerate(FRANJAS):
        estados = cs[b]
        c0 = estados[ks[0][b]]
        for ty in range(filas):
            for tx in range(64):
                pals = {k: c.pal.get((ty, tx)) for k, c in estados.items()}
                huellas = {k: (celda(c, pals[k], ty, tx) if pals[k] else None) for k, c in estados.items()}
                if len(set(huellas.values())) == 1:                 # igual en todos los estados
                    p = pals[ks[0][b]]
                    if p is None:
                        tiles.append(0)
                        attrs.append(0)
                        continue
                    bk, i = pat.de(huellas[ks[0][b]])
                    tiles.append(i)
                    attrs.append(bk << 3 | ORDEN.index(p))
                    continue
                usos = {}                                           # la paleta que más se usa
                for k, p in pals.items():
                    if p:
                        usos[p] = usos.get(p, 0) + 1
                p = max(usos, key=lambda n: (usos[n], -ORDEN.index(n)))
                if tx >= 56 and fila0 + ty >= 17:                   # las dos mujeres que saltan: su paleta (hierba, madera
                    p = "gente"                                     # oscura y piel/paja), que no tiñe la hierba al irse los pies
                cont = {k: en_paleta(c, p, ty, tx) for k, c in estados.items()}
                tiles.append(None)
                attrs.append(ORDEN.index(p))
                dinamicas.append(((fila0 + ty) * 64 + tx, p, [cont[k[b]] for k in ks]))
    assert len(tiles) == 64 * 30
    # los patrones de las celdas que cambian: cada una con su sitio, y sus cuadros 0 en FIN.CHR
    for celda_i, p, seq in dinamicas:
        bk = 0 if pat.sig[0] < 256 else 1
        assert pat.sig[1] < 256, "no caben los patrones del fondo"
        i = pat.sig[bk]
        pat.sig[bk] += 1
        pat.banco[bk][i] = seq[0]
        tiles[celda_i] = i
        attrs[celda_i] |= bk << 3
        pat.slot = getattr(pat, "slot", {})
        pat.slot[celda_i] = (i, bk)
    # los sprites: cada patrón (o su espejo) en una casilla del banco de sprites
    sp = sprites_de_la_pelicula()
    canon = lambda p: min(p, espejo(p), key=repr)
    casilla, uso, subidas, de_cuadro = {}, {}, [[] for _ in range(pf.N)], []
    libres = list(range(1, 256))
    prot_ant = set()
    for t, (_, c) in enumerate(sp):
        necesarios = {canon(e[3]) for e in c}
        enuso = {casilla[q] for q in necesarios if q in casilla} | prot_ant
        for q in sorted(necesarios, key=repr):
            if q not in casilla:
                if libres:
                    sl = libres.pop(0)
                else:
                    sl = min((c_ for c_ in uso if c_ not in enuso), key=lambda c_: uso[c_])
                    casilla = {k: v for k, v in casilla.items() if v != sl}
                casilla[q] = sl
                subidas[t].append((sl, q))
            enuso.add(casilla[q])
        for q in necesarios:
            uso[casilla[q]] = t
        prot_ant = {casilla[q] for q in necesarios}
        de_cuadro.append(dict(casilla))
    pat.sprite = {sl: q for sl, q in subidas[0]}       # (los del cuadro 0, ya en FIN.CHR)
    # el guion de los sprites: por cuadro, las anclas y cada sprite
    spr = bytearray()
    for t, (anclas, c) in enumerate(sp):
        sig = sp[t + 1][0] if t + 1 < pf.N else sp[pf.BUCLE][0]
        for g in range(GRUPOS):
            if g not in anclas:
                spr += bytes([0, 0, 0])
                continue
            a0 = anclas[g] + SESGO
            vel = round((sig[g] - anclas[g]) * 64 / FRAMES_CUADRO) if g in sig else 0
            if not -127 <= vel <= 127:                  # (un salto de pose: no se interpola)
                vel = 0
            assert 0 <= a0 < 1024, (t, g, a0)
            spr += bytes([a0 & 255, a0 >> 8, vel & 255])
        spr.append(len(c))
        for g, dx, y, p, pal in c:
            q = canon(p)
            flags = (pal & 3) | (8 if pal > 3 else 0) | (0x40 if p != q else 0)
            assert -128 <= dx < 128 and 0 <= y < 248, (t, g, dx, y)
            spr += bytes([g, dx & 255, y, de_cuadro[t][q], flags])
    # el guion: por frame, los patrones que cambian (se reparten con un tope por frame)
    unicos, offs = [], {}

    def desplaz(patron):
        if patron not in offs:
            offs[patron] = 16 * len(unicos)
            unicos.append(patron)
        return offs[patron]
    por_cuadro = [[] for _ in range(pf.N)]
    for celda_i, p, seq in dinamicas:
        i, bk = pat.slot[celda_i]
        for t in range(1, pf.N):
            if seq[t] != seq[t - 1]:
                por_cuadro[t].append((i, 0x80 + 0x10 * bk, desplaz(seq[t])))
    urgentes = {(pat.slot[c_][0], 0x80 + 0x10 * pat.slot[c_][1]) for c_, _, _ in dinamicas
                if c_ % 64 >= 56 and c_ // 64 >= 17}      # (columnas 56-63 de la franja de la aldea)
    cola, cola_s, ani, max_cola = [], [], bytearray(), 0
    # el bucle: del último cuadro se vuelve a pf.BUCLE sin subir nada más (comprobado aquí)
    assert all(not subidas[t] for t in range(pf.BUCLE, pf.N)), "el bucle sube patrones de sprite"
    for celda_i, p, seq in dinamicas:
        assert seq[pf.N - 1] == seq[pf.BUCLE - 1], "el fondo no es periódico"
    for f in range(F_TOT):
        t = f // FRAMES_CUADRO
        if f == pf.BUCLE * FRAMES_CUADRO:
            cola_bucle = (list(cola), list(cola_s))             # (la cola ha de ser la misma al volver)
        if f % FRAMES_CUADRO == 0:
            assert not cola_s, ("los sprites del cuadro %d no llegan a tiempo" % t)
            if t < pf.N:
                nuevos = por_cuadro[t]                 # (las mujeres de la derecha, que saltan, primero:
                cola = ([x for x in nuevos if (x[0], x[1]) in urgentes] + cola     # con la cola llena
                        + [x for x in nuevos if (x[0], x[1]) not in urgentes])     # se veían los pies a medias)
            if t + 1 < pf.N:                       # los patrones de sprite del cuadro siguiente
                cola_s += [(sl, AREA_SPAT0, desplaz(q)) for sl, q in subidas[t + 1]]
        n_s = min(CAP, len(cola_s))
        lote, cola_s = cola_s[:n_s], cola_s[n_s:]
        n_b = min(CAP - n_s, len(cola))
        lote, cola = lote + cola[:n_b], cola[n_b:]
        ani.append(len(lote))
        for i, base, o in lote:
            ani += bytes([i, base, o & 255, o >> 8])
        max_cola = max(max_cola, len(cola))
    assert (cola, cola_s) == cola_bucle, "la cola al volver al bucle no coincide (%d, %d)" % (len(cola), len(cola_s))
    print("fin: %d celdas que cambian, %d patrones nuevos, %d bytes de guion, cola máxima %d, sin vaciar: %d"
          % (len(dinamicas), len(unicos), len(ani), max_cola, len(cola)))
    open("output/sd/FIN.PAT", "wb").write(b"".join(bytes(gfx.planos(u)) for u in unicos) or b"\0")
    open("output/sd/FIN.ANI", "wb").write(bytes(ani))
    os.makedirs("output/sd", exist_ok=True)
    out = b""
    for tipo, b in ((0, 0), (2, 1)):
        out += b"".join(bytes([tipo, n] + gfx.planos(p)) for n, p in sorted(pat.banco[b].items()))
    out += b"".join(bytes([1, n] + gfx.planos(p)) for n, p in sorted(getattr(pat, "sprite", {}).items()))
    out += bytes([255])
    for p, nombre in enumerate(ORDEN):
        for k in range(3):
            if p == 3 and k == 2:
                continue                                # la entrada 15 es el fondo
            v = pf.PALS[nombre][k]
            out += bytes([entrada(p, k), v & 255, v >> 8])
    for n in range(8):                                  # las 8 paletas de sprite de la propuesta
        base = (n & 3) * 4 + 16 + (32 if n >= 4 else 0)
        for k in range(3):
            v = pf.SPR[n][k]
            out += bytes([base + 1 + k, v & 255, v >> 8])
    open("output/sd/FIN.CHR", "wb").write(out + bytes([255]))
    open("output/sd/FIN.SPR", "wb").write(bytes(spr))
    open("output/sd/FIN.SKY", "wb").write(bytes(tiles) + bytes(attrs))
    inicio, cambios = cielo_cambios()
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/fin.py\nN_CIELO = %d\nCIELO_0 = $%03X\n" % (len(cambios), inicio))
        f.write("N_CUADROS = %d\nBUCLE_CU = %d\nF_TOTAL = %d\nF_BUCLE = %d\n"
                % (pf.N, pf.BUCLE, F_TOT, pf.BUCLE * FRAMES_CUADRO))
        for nombre, v in (("CIELO_LINEAS", [c[0] for c in cambios]),
                          ("CIELO_LO", [c[1] & 255 for c in cambios]),
                          ("CIELO_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, v))))
    print("fin: %d patrones (banco 0: %d, banco 1: %d), %d cambios de cielo"
          % (pat.sig[0] + pat.sig[1] - 2, pat.sig[0] - 1, pat.sig[1] - 1, len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/fin.inc")
