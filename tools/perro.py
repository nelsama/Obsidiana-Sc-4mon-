"""Perros de guerra nuevos (propuestas del 2026-12-01): tres razas distintas de
24x16, con galope de 4 frames y salto.

Uso: python tools/perro.py carpeta     (PNG y GIF de las propuestas)

El cuerpo y las patas, con esqueleto (cápsulas: grupa, cintura y pecho; patas
de dos huesos delante y tres detrás, las lejanas en oscuro), con las
proporciones de cada raza. La cabeza, dibujada a mano (es lo que tiene que
leerse bien) y pegada al cuello; al saltar abre las fauces. Tintas: 1 oscuro
(contorno, patas lejanas), 2 pelo, 3 claro (ojo, dientes, bronce, luces).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import piernas as P  # noqa: E402

W, H = 24, 16

# Galope: patas (delante cercana, delante lejana) y (atrás cercana, atrás
# lejana) como (ángulo del hueso de arriba, flexión); y el bote del cuerpo.
GALOPE = [
    dict(dy=0, d=((42, 10), (30, 6)), t=((-38, 20), (-28, 12))),        # estirado
    dict(dy=-1, d=((10, 60), (-5, 40)), t=((-5, 50), (10, 40))),        # recogiendo
    dict(dy=-1, d=((-18, 35), (-28, 25)), t=((22, 55), (32, 45))),      # recogido
    dict(dy=0, d=((15, 70), (5, 50)), t=((5, 25), (-12, 15))),          # empujando
]
SALTO = dict(dy=-2, d=((60, 25), (48, 15)), t=((-55, 10), (-45, 5)), boca=True)

# Cabezas a mano, mirando a la derecha: (filas, fila del cuello). Se pegan con
# su columna 0 en la punta del cuello.
CABEZAS = {
    # cabeza cuadrada y enorme, orejas cortadas, hocico corto con máscara negra,
    # belfos y colmillos
    "moloso": ([
        "..1..1....",
        ".121121...",
        "12222221..",
        "12132222..",
        "122222211.",
        "1222211111",
        ".12113131.",
        "..11111...",
    ], 4),
    # cabeza estrecha, orejas plegadas atrás, hocico largo y fino
    "lebrel": ([
        ".11.......",
        "12211.....",
        "1222211...",
        "12132221..",
        ".122222221",
        "..1222111.",
        "...131.1..",
        "....1.....",
    ], 4),
    # yelmo de bronce con cresta, rendija oscura de los ojos y el hocico fuera
    "yelmo": ([
        ".333......",
        "13331.....",
        "133331....",
        "131133....",
        "1333331...",
        "1132222211",
        ".1211313..",
        "..111111..",
    ], 4),
}

RAZAS = {
    "A_moloso": dict(cabeza="moloso", paleta=(0x100, 0x521, 0xC85), grupa=3.0, cintura=2.3,
                     pecho=4.0, pata_d=(3.4, 3.2, 1.9, 1.3), pata_t=(3.2, 2.4, 2.4, 1.2),
                     rabo="corto", collar=True,
                     nombre="Moloso: mastín macizo, collar de pinchos"),
    "B_lebrel": dict(cabeza="lebrel", paleta=(0x111, 0x544, 0xBA9), grupa=2.3, cintura=1.5,
                     pecho=3.4, pata_d=(4.0, 3.8, 1.4, 1.0), pata_t=(3.8, 3.0, 1.9, 0.9),
                     rabo="largo", collar=False,
                     nombre="Lebrel de guerra: flaco, patas largas, hocico fino"),
    "C_yelmo": dict(cabeza="yelmo", paleta=(0x110, 0x332, 0xDA5), grupa=2.7, cintura=2.0,
                    pecho=3.7, pata_d=(3.6, 3.4, 1.7, 1.2), pata_t=(3.4, 2.6, 2.1, 1.1),
                    rabo="largo", collar=True, peto=True,
                    nombre="Perro del imperio: yelmo y peto de bronce"),
}


def lienzo():
    return [["."] * W for _ in range(H)]


def capsula(g, a, b, ra, rb, tinta):
    for y in range(H):
        for x in range(W):
            d, t, _ = P.dist_seg(x + 0.5, y + 0.5, a, b)
            if d <= ra + (rb - ra) * t:
                g[y][x] = tinta


def pata(g, raiz, a1, flex, med, tinta, trasera=False):
    l1, l2, r1, r2 = med
    t1 = math.radians(a1)
    codo = (raiz[0] + l1 * math.sin(t1), raiz[1] + l1 * math.cos(t1))
    t2 = math.radians(a1 + flex if trasera else a1 - flex)
    mano = (codo[0] + l2 * math.sin(t2), codo[1] + l2 * math.cos(t2))
    capsula(g, raiz, codo, r1, r2, tinta)
    capsula(g, codo, mano, r2, r2 * 0.8, tinta)
    if trasera:                                     # corvejón: el metatarso
        t3 = math.radians(a1 - flex * 0.6)
        pie = (mano[0] + 2.0 * math.sin(t3), mano[1] + 2.0 * math.cos(t3))
        capsula(g, mano, pie, r2 * 0.8, r2 * 0.75, tinta)
        mano = pie
    capsula(g, mano, (mano[0] + 1.2, mano[1]), 0.8, 0.8, tinta)


def perro(pose, raza):
    r = RAZAS[raza]
    g = lienzo()
    dy = pose["dy"]
    hombro, cadera = (14.6, 8.6 + dy), (6.4, 7.8 + dy)
    pata(g, (hombro[0] - 1, hombro[1]), *pose["d"][1], r["pata_d"], "1")
    pata(g, (cadera[0] - 1, cadera[1]), *pose["t"][1], r["pata_t"], "1", trasera=True)
    if r["rabo"] == "corto":
        capsula(g, (cadera[0] - 2.4, 5.8 + dy), (cadera[0] - 4.4, 7.4 + dy), 1.1, 0.8, "2")
    else:
        capsula(g, (cadera[0] - 2.4, 5.8 + dy), (cadera[0] - 5.0, 6.6 + dy), 0.9, 0.7, "2")
        capsula(g, (cadera[0] - 5.0, 6.6 + dy), (cadera[0] - 6.0, 9.8 + dy), 0.7, 0.5, "2")
    capsula(g, (cadera[0] - 1.4, 6.8 + dy), (10.0, 7.4 + dy), r["grupa"], r["cintura"], "2")
    capsula(g, (10.0, 7.4 + dy), (14.4, 7.4 + dy), r["cintura"], r["pecho"], "2")
    capsula(g, (14.2, 8.8 + dy), (15.4, 10.6 + dy), r["pecho"] - 0.8, 2.0, "2")
    capsula(g, (14.6, 6.4 + dy), (17.2, 5.4 + dy), r["pecho"] - 0.6, 2.6, "2")       # cuello
    pata(g, hombro, *pose["d"][0], r["pata_d"], "2")
    pata(g, cadera, *pose["t"][0], r["pata_t"], "2", trasera=True)
    # contorno
    orig = [f[:] for f in g]
    for y in range(H):
        for x in range(W):
            if orig[y][x] == "2":
                vec = [orig[yy][xx] if 0 <= yy < H and 0 <= xx < W else "."
                       for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))]
                if "." in vec:
                    g[y][x] = "1"
    # luz en el hombro y la grupa
    for x, y in ((12, 4.8), (13, 4.8), (5, 5.0)):
        yy = int(round(y + dy))
        if g[yy][x] == "2":
            g[yy][x] = "3"
    if r.get("peto"):                               # peto de bronce en el pecho
        for y in range(6, 12):
            for x in range(12, 16):
                yy = y + dy
                if 0 <= yy < H and g[yy][x] == "2":
                    g[yy][x] = "1" if x == 13 else "3"      # placa lisa y una correa
    # la cabeza a mano, pegada al cuello
    filas, fc = CABEZAS[r["cabeza"]]
    if pose.get("boca"):                            # fauces abiertas: la mandíbula baja
        filas = filas[:6] + ["." * 10] + filas[6:]
    x0, y0 = 15, int(round(5.0 + dy)) - fc
    for y, f in enumerate(filas):
        for x, c in enumerate(f):
            if c != "." and 0 <= y0 + y < H and 0 <= x0 + x < W:
                g[y0 + y][x0 + x] = c
    if r.get("collar"):                             # collar de pinchos
        for y in range(3, 9):
            yy = y + dy
            if 0 <= yy < H and g[yy][15] != ".":
                g[yy][15] = "1"
        for y in (2, 9):
            yy = y + dy
            if 0 <= yy < H:
                g[yy][15] = "3"
    # que apoye en el suelo
    baja = max(y for y in range(H) for x in range(W) if g[y][x] != ".")
    d = (H - 1) - baja
    if d > 0 and not pose.get("boca"):
        g = [["."] * W for _ in range(d)] + g[:H - d]
    return ["".join(f) for f in g]


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    fondo = gfx.rgb(0x011)
    hierba, suelo = gfx.rgb(0x163), gfx.rgb(0x211)
    cfg = animar.lee("gfx/yara/animaciones.txt")
    yara = animar.compone(cfg, [c for c in [x for x in cfg["anims"] if x[0] == "TRENZA_QUIETA"][0][2][0]
                                if c[0] != "LANZA_V"])
    yrgb = animar.a_rgb(cfg, yara)
    viejo = [l.strip() for l in open("gfx/enemigos/piezas.txt", encoding="utf-8")]
    i = viejo.index("parte PERRO_A 16x13")
    perro_viejo = viejo[i + 1:i + 14]
    pal_vieja = (0x111, 0x653, 0xA98)
    hoja = []
    for raza, r in RAZAS.items():
        pal = [gfx.rgb(c) for c in r["paleta"]]
        frames = [perro(p, raza) for p in GALOPE] + [perro(SALTO, raza)]
        hoja.append([[[fondo if c == "." else pal[int(c) - 1] for c in f] for f in fr] for fr in frames])
        imgs = []                                   # escena: corre hacia Yara y salta
        for k in range(16):
            img = [[fondo] * 96 for _ in range(40)]
            for x in range(96):
                img[36][x] = hierba
                for y in range(37, 40):
                    img[y][x] = suelo
            for y in range(32):
                for x in range(24):
                    if yara[y][x] != ".":
                        img[4 + y][4 + x] = yrgb[y][x]
            salta = k >= 12
            f = frames[4] if salta else frames[k % 4]
            px, py = 70 - 4 * k, 21 - (3 if salta else 0)
            for y in range(16):
                for x in range(24):
                    c = f[y][23 - x]                # hacia Yara: mirando a la izquierda
                    if c != "." and 0 <= px + x < 96:
                        img[py + y][px + x] = pal[int(c) - 1]
            imgs.append(animar.escala(img, 5))
        animar.gif(os.path.join(carpeta, "perro_%s.gif" % raza), imgs, 110)
    sep = [(40, 40, 40)] * 2
    filas = [[[fondo if c == "." else gfx.rgb(pal_vieja[int(c) - 1]) for c in r] + [fondo] * 8 + sep
              for r in perro_viejo] + [[fondo] * 24 + sep] * 3]
    for fr in hoja:
        filas.append([sum((f[y] + sep for f in fr), []) for y in range(16)])
    ancho = max(len(f[0]) for f in filas)
    img = []
    for f in filas:
        img += [r + [fondo] * (ancho - len(r)) for r in f]
        img.append([(40, 40, 40)] * ancho)
    gfx.png(os.path.join(carpeta, "perros.png"), img, 6)
    for raza, r in RAZAS.items():
        print(raza, "-", r["nombre"])


ELEGIDO = "C_yelmo"                 # aprobado el 2026-12-01
PALETA_FLAGS = 8                    # paleta de sprite 4 (s4 en gfx/paletas.txt): FLAGS $08


def exporta(partes, frames):
    """Las partes PERRO_Y1-5 (galope y salto) para tools/enemigos.py y sus
    frames PERRO1-5 (24x16, con los pies en la fila 31 del marco)."""
    out = ["# Generado por tools/perro.py: no editar a mano.", ""]
    fr = ["# Generado por tools/perro.py: no editar a mano."]
    for k, pose in enumerate(GALOPE + [SALTO]):
        out.append("parte PERRO_Y%d %dx%d" % (k + 1, W, H))
        out += perro(pose, ELEGIDO)
        out.append("")
        fr.append("PERRO%d 24x16 %d = capas PERRO_Y%d 0 16" % (k + 1, PALETA_FLAGS, k + 1))
    open(partes, "w", encoding="utf-8").write("\n".join(out) + "\n")
    open(frames, "w", encoding="utf-8").write("\n".join(fr) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--exporta":
        exporta(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/perro")
