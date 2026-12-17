"""Los sprites del General (3-5) en el juego, a partir del arte aprobado
(tools/general_rig.py: esqueleto con la cabeza de perfil).

Uso: python tools/general.py build/general.inc

Escribe:
    output/sd/W3L5E.DAT  un trozo de 1024 bytes por pose: hasta 32 patrones de sprite
                         (16 B, planos entrelazados), y desde el byte 640 la colocación:
                         n_patrones, n_sprites y, por sprite, dx, dy, flags, patrón
                         (dx desde el centro de los pies, dy desde la línea del suelo;
                         con signo). El General mira a la IZQUIERDA (hacia Yara).
    output/sd/W3L5S.CHR  las paletas de sprite del General (s1 acero, s2 oro, s4
                         rojo y s7 madera y tez)
    build/general.inc    G_<pose> = índice de cada pose

Las poses se suben de una en una a uno de dos búferes de patrones (sala.s) y se
dibujan con sprites de 8x8 colocados por franjas (el mínimo de sprites sobre las
8 alturas posibles). Cada sprite elige la paleta que menos le cambia los colores.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import general_rig as gr  # noqa: E402

POSES = ("guardia", "respira", "carga", "estocada", "barrido_1", "barrido_2", "barrido_3",
         "patada_1", "patada_2", "patada_3", "patada_4", "patada_5", "desarmado", "aturdido",
         "corre_1", "corre_2", "corre_3", "corre_4")
# La patada voladora lateral (2026-12-18), en cinco poses: impulso, subida, pierna horizontal en el
# punto más alto, bajada y caída.
gr.POSES["patada_1"] = gr.pose(torso=6, cabeza=0, mA=30, eA=-10, mB=-20, eB=-40, uA=40, fA=100, uB=-30, fB=-60, aire=6)
gr.POSES["patada_2"] = gr.pose(torso=-30, cabeza=22, mA=75, eA=20, mB=30, eB=-30, uA=70, fA=90, uB=-50, fB=-70, aire=18)
gr.POSES["patada_3"] = gr.pose(torso=-68, cabeza=62, mA=90, eA=90, mB=48, eB=-14, uA=80, fA=85, uB=-72, fB=-95, aire=34)
gr.POSES["patada_4"] = gr.pose(torso=-42, cabeza=40, mA=78, eA=60, mB=30, eB=-26, uA=60, fA=80, uB=-50, fB=-80, aire=24)
gr.POSES["patada_5"] = gr.pose(torso=-8, cabeza=6, mA=40, eA=-10, mB=-10, eB=-35, uA=30, fA=70, uB=-30, fB=-40, aire=6)
# La carrera del General desarmado, en cuatro poses: contacto, pasada, contacto (al otro lado), pasada.
gr.POSES["corre_1"] = gr.pose(torso=18, cabeza=-8, mA=52, eA=8, mB=-42, eB=-62, uA=-55, fA=-15, uB=55, fB=115)
gr.POSES["corre_2"] = gr.pose(torso=16, cabeza=-8, mA=4, eA=0, mB=22, eB=-105, uA=-10, fA=55, uB=15, fB=70, aire=4)
gr.POSES["corre_3"] = gr.pose(torso=18, cabeza=-8, mA=-42, eA=-62, mB=52, eB=8, uA=55, fA=115, uB=-55, fB=-15)
gr.POSES["corre_4"] = gr.pose(torso=16, cabeza=-8, mA=22, eA=-105, mB=4, eB=0, uA=15, fA=70, uB=-10, fB=55, aire=4)
SLOTS = (1, 2, 4, 6, 7)                # paletas de sprite del General (la 3 es la lanza de Yara)
FLAGS = {p: (p & 3) | (8 if p > 3 else 0) for p in SLOTS}
PALS = {}                               # se calcula: las 5 mejores paletas de 3 colores (busca())
RESTARTS = 4
MAX_SPR, MAX_PAT, TROZO, COL = 30, 30, 1024, 640


def dist(a, b):
    return sum((((a >> s) & 15) - ((b >> s) & 15)) ** 2 for s in (8, 4, 0))


def celdas(g, oy):
    out = []
    for y0 in range(oy - 8, gr.H, 8):
        ys = range(max(0, y0), min(gr.H, y0 + 8))
        fin = -1
        for x in range(gr.W):
            if x > fin and any(g[y][x] is not None for y in ys):
                out.append((x, y0))
                fin = x + 7
    return out


def pixeles(g, x0, y0):
    return [g[y][x] for y in range(y0, y0 + 8) for x in range(x0, x0 + 8)
            if 0 <= y < gr.H and x < gr.W and g[y][x] is not None]


def coste(pix, pal):
    return sum(min(dist(c, q) for q in pal) for c in pix)


def busca(trozos):
    """Las 5 paletas de 3 colores que menos cambian los sprites (ascenso de colina)."""
    import random
    from collections import Counter
    cols = sorted({c for pix in trozos for c in pix})
    D = [[dist(a, b) for b in cols] for a in cols]
    cuentas = [list(Counter(cols.index(c) for c in pix).items()) for pix in trozos]
    memo = {}

    def vec(tri):                                                   # coste de cada sprite con esta paleta
        if tri not in memo:
            m = [min(D[c][q] for q in tri) for c in range(len(cols))]
            memo[tri] = [sum(n * m[c] for c, n in cs) for cs in cuentas]
        return memo[tri]

    def total(pals):
        vs = [vec(t) for t in pals]
        return sum(min(v[k] for v in vs) for k in range(len(cuentas)))
    rnd = random.Random(5)
    mejor, mejor_c = None, 1 << 60
    for _ in range(RESTARTS):
        pals = [tuple(sorted(rnd.sample(range(len(cols)), 3))) for _ in SLOTS]
        c = total(pals)
        mejora = True
        while mejora:
            mejora = False
            for i in range(len(pals)):
                for k in range(3):
                    for q in range(len(cols)):
                        t = list(pals[i])
                        t[k] = q
                        cand = pals[:i] + [tuple(sorted(t))] + pals[i + 1:]
                        cc = total(cand)
                        if cc < c:
                            pals, c, mejora = cand, cc, True
        if c < mejor_c:
            mejor, mejor_c = pals, c
    return [tuple(sorted((cols[i] for i in p), key=lambda q: sum((q >> s) & 15 for s in (8, 4, 0)))) for p in mejor], mejor_c


def sprite(g, x0, y0):
    """(patrón de 8 cadenas, paleta) del trozo 8x8 que empieza en (x0, y0)."""
    pix = pixeles(g, x0, y0)
    mejor = min(PALS, key=lambda p: coste(pix, PALS[p]))
    pat = []
    for y in range(y0, y0 + 8):
        f = ""
        for x in range(x0, x0 + 8):
            c = g[y][x] if 0 <= y < gr.H and x < gr.W else None
            f += "0" if c is None else str(PALS[mejor].index(min(PALS[mejor], key=lambda q: dist(c, q))) + 1)
        pat.append(f)
    return tuple(pat), mejor


def figura(nombre):
    im, _ = gr.pose_img(gr.POSES[nombre])
    g = [f[::-1] for f in im.g]                         # mira a la izquierda
    return g, min((celdas(g, oy) for oy in range(8)), key=len)


def pose(nombre, g, lista):
    cx = gr.W - 1 - gr.CX
    pats, spr = [], []
    for x0, y0 in lista:
        pat, p = sprite(g, x0, y0)
        if pat not in pats:
            pats.append(pat)
        spr.append((x0 - cx, y0 - gr.SUELO, FLAGS[p], pats.index(pat)))
    assert len(spr) <= MAX_SPR and len(pats) <= MAX_PAT, (nombre, len(spr), len(pats))
    t = bytearray(TROZO)
    t[:16 * len(pats)] = b"".join(bytes(gfx.planos(p)) for p in pats)
    col = bytes([len(pats), len(spr)]) + b"".join(bytes([dx & 255, dy & 255, f, i]) for dx, dy, f, i in spr)
    t[COL:COL + len(col)] = col
    return t, len(pats), len(spr)


def main(ruta_inc):
    os.makedirs("output/sd", exist_ok=True)
    out = bytearray()
    resumen = []
    figs = {n: figura(n) for n in POSES}
    trozos = [pixeles(g, x, y) for g, lista in figs.values() for x, y in lista]
    pals, err = busca(trozos)
    PALS.update(dict(zip(SLOTS, pals)))
    print("paletas:", {p: [hex(c) for c in v] for p, v in PALS.items()}, "error", err)
    for n in POSES:
        t, np_, ns = pose(n, *figs[n])
        out += t
        resumen.append("%s %d/%d" % (n, ns, np_))
    open("output/sd/W3L5E.DAT", "wb").write(out)
    pal = {}
    for p, cols in PALS.items():
        e0 = 16 + p * 4 if p < 4 else 48 + (p - 4) * 4
        for k in range(3):
            pal[e0 + 1 + k] = cols[k]
    chr_ = bytes([255]) + b"".join(bytes([e, v & 255, v >> 8]) for e, v in sorted(pal.items())) + bytes([255])
    open("output/sd/W3L5S.CHR", "wb").write(chr_)
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/general.py\nN_POSES = %d\n" % len(POSES))
        for k, n in enumerate(POSES):
            f.write("G_%s = %d\n" % (n.upper(), k))
    print("general:", ", ".join(resumen))


if __name__ == "__main__":
    main(sys.argv[1])
