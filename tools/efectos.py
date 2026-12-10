"""Efectos de golpe (propuesta): sprites de 16x16 en los patrones nuevos de
la placa (64-127, desde que el banco de sprites pasó a 128).

Uso: python tools/efectos.py carpeta                       (la propuesta)
     python tools/efectos.py build/efectos.txt build/efectos.inc

  - GOLPE: cuando la estocada o la lanza hieren a un enemigo; un destello que
    estalla en estrella y se apaga en chispas (3 frames).
  - BLOQUEO: cuando el Cazador para el golpe con el machete; un chispazo de
    metal y chispas que saltan hacia atrás y caen (3 frames).
El golpe en la paleta s0 (rojiza: golpe en carne), el bloqueo en la s1 (la
del bronce: metal). Cada frame son 4
patrones; la vista cuenta los distintos. Escribe en la carpeta una hoja PNG,
un GIF de cada efecto solo y dos escenas: Yara hiriendo a un soldado y el
Cazador parando la estocada.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import cazador  # noqa: E402
import galeria  # noqa: E402
import gfx  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")
S1 = 1
PAL_EF = {"golpe": 0, "bloqueo": S1}


def lienzo():
    return [["."] * 16 for _ in range(16)]


def golpe(f):
    g = lienzo()
    c = 7.5
    if f == 0:                                  # el destello: un núcleo claro
        for y in range(16):
            for x in range(16):
                d = abs(x - c) + abs(y - c)
                if d < 2.6:
                    g[y][x] = "3"
                elif d < 4.1 and (x == 7 or x == 8 or y == 7 or y == 8):
                    g[y][x] = "2"
    elif f == 1:                                # la estrella: 8 rayos
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            largo = 7.5 if k % 2 == 0 else 5
            for r in range(2, int(largo * 2)):
                rr = r / 2
                x, y = round(c + rr * math.cos(a)), round(c + rr * math.sin(a))
                if 0 <= x < 16 and 0 <= y < 16:
                    g[y][x] = "3" if rr < 3.5 else ("2" if rr < 5.5 else "1")
        for y in range(6, 10):
            for x in range(6, 10):
                if (x, y) not in ((6, 6), (9, 6), (6, 9), (9, 9)):
                    g[y][x] = "3"
    else:                                       # se apaga: chispas sueltas
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            rr = 6.5 if k % 2 == 0 else 5
            x, y = round(c + rr * math.cos(a)), round(c + rr * math.sin(a))
            g[y][x] = "2"
            x2, y2 = round(c + (rr - 1.3) * math.cos(a)), round(c + (rr - 1.3) * math.sin(a))
            g[y2][x2] = "1"
    return ["".join(r) for r in g]


def bloqueo(f):
    """Mirando a la derecha: el golpe llega desde la izquierda (Yara) y las
    chispas saltan hacia ella, arriba, y caen."""
    g = lienzo()
    if f == 0:                                  # el chispazo: una cruz aguda
        for k in range(-5, 6):
            v = "3" if abs(k) < 3 else "2"
            g[8][8 + k] = v
            if abs(k) < 4:
                g[8 + k][8] = v
        for k in (-2, 2):
            g[8 + k][8 + k] = "2"
            g[8 - k][8 + k] = "2"
    elif f == 1:                                # chispas que saltan hacia atrás
        for ang, lar in ((200, 7), (220, 6), (245, 7), (265, 5), (185, 5), (300, 4)):
            a = math.radians(ang)
            for r in range(2, lar + 1):
                x, y = round(9 + r * math.cos(a)), round(9 + r * math.sin(a))
                if 0 <= x < 16 and 0 <= y < 16:
                    g[y][x] = "3" if r == lar else "2"
        g[9][9], g[9][10], g[8][9] = "3", "2", "3"
    else:                                       # y caen, apagándose
        for x, y, v in ((1, 6, "2"), (3, 3, "2"), (6, 1, "1"), (2, 10, "1"),
                        (5, 7, "2"), (8, 4, "1"), (11, 5, "1"), (4, 12, "1")):
            g[y][x] = v
            if y + 1 < 16:
                g[y + 1][x] = "1"
    return ["".join(r) for r in g]


EFECTOS = {"golpe": golpe, "bloqueo": bloqueo}


def patrones():
    vistos = set()
    for fn in EFECTOS.values():
        for f in range(3):
            g = fn(f)
            for ty in (0, 1):
                for tx in (0, 1):
                    t = tuple(r[tx * 8:tx * 8 + 8] for r in g[ty * 8:ty * 8 + 8])
                    if any(c != "." for r in t for c in r):
                        vistos.add(t)
    return len(vistos)


def rgb(filas, pal):
    return galeria.rejilla(filas, [pal])


def encima(base, cosa, x0, y0):
    """Pega una imagen RGB (sin el fondo) sobre otra."""
    out = [r[:] for r in base]
    for y, f in enumerate(cosa):
        for x, c in enumerate(f):
            if c != galeria.FONDO and 0 <= y0 + y < len(out) and 0 <= x0 + x < len(out[0]):
                out[y0 + y][x0 + x] = c
    return out


def espejo(img):
    return [r[::-1] for r in img]


def escena(fy, fe, quien, efecto):
    """Yara a la izquierda dando la estocada; el enemigo a la derecha."""
    W, H = 64, 40
    vacio = [[galeria.FONDO] * W for _ in range(H)]
    if quien == "soldado":
        enem = espejo(fe["SOLDADO1"])
        ex = 30
    else:
        f, p = dict((n, (f, p)) for n, f, p in cazador.variante("A"))["QUIETO"]
        enem = espejo(galeria.rejilla(f, p))
        ex = 28
    cuadros = []
    golpe_x = 25 if quien == "soldado" else 22
    quieta, estoc = fy["QUIETA1_L"], fy["GOLPE2"]
    punta = galeria.lanza()                      # (en el juego, un sprite aparte)
    for k in range(7):
        img = encima(vacio, enem, ex, 6)
        img = encima(img, quieta if k == 0 else estoc, 8, 6)
        if k:
            img = encima(img, punta, 18, 19)
        if 1 <= k <= 3:
            img = encima(img, rgb(EFECTOS[efecto](k - 1), PAL_EF[efecto]), golpe_x, 12)
        cuadros.append(img)
    return cuadros


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    fy, fe = galeria.yara(), galeria.enemigos()
    # hoja: los 3 frames de cada efecto
    for nombre, fn in EFECTOS.items():
        imgs = [rgb(fn(f), PAL_EF[nombre]) for f in range(3)]
        galeria.guarda(carpeta, nombre, imgs, 80)
    galeria.guarda(carpeta, "escena_golpe", escena(fy, fe, "soldado", "golpe"), 90)
    galeria.guarda(carpeta, "escena_bloqueo", escena(fy, fe, "cazador", "bloqueo"), 90)
    print("efectos: %d patrones de sprite (de 64 libres)" % patrones())




# ------------------------------------------------------------------ exporta
# Patrones de sprite desde el 64 (los nuevos de la placa), en W1.CHR con los
# de los enemigos (build/efectos.txt, que lee tools/gfx.py). Sus frames van
# tras los de los enemigos y el Cazador en en_frames (build/efectos.inc):
# 2x2, la paleta, y los 4 patrones ($FF = vacío).
BASE_PAT = 64


def bytes_de(ruta):
    import re
    n = 0
    texto = open(ruta, encoding="utf-8").read()
    trozo = texto.split(".macro CAZ_FRAMES")[1].split(".endmacro")[0]   # (sólo esa tabla)
    for l in trozo.splitlines():
        m = re.match(r"\s*\.byte ([\d,]+)", l)
        if m:
            n += len(m[1].split(","))
    return n


def exporta(ruta_txt, ruta_inc):
    pats, lin_txt, frames = {}, ["# Generado por tools/efectos.py: no editar a mano."], []
    for nombre, fn in EFECTOS.items():
        for f in range(3):
            g = fn(f)
            ts = []
            for ty in (0, 1):
                for tx in (0, 1):
                    t = tuple(r[tx * 8:tx * 8 + 8].replace(".", "0") for r in g[ty * 8:ty * 8 + 8])
                    if all(c == "0" for r in t for c in r):
                        ts.append(255)
                        continue
                    if t not in pats:
                        pats[t] = BASE_PAT + len(pats)
                        assert pats[t] < 128
                        lin_txt.append("s FX_%d %d" % (pats[t] - BASE_PAT, pats[t]))
                        lin_txt += list(t)
                    ts.append(pats[t])
            frames.append(("%s%d" % (nombre.upper(), f + 1), [2, 2, PAL_EF[nombre]] + ts))
    base = bytes_de("build/cazador.inc")         # (tras el Cazador, en en_frames2)
    out = ["; Generado por tools/efectos.py: no editar a mano.",
           "; Efectos de golpe: %d patrones de sprite (%d-%d)." % (len(pats), BASE_PAT, BASE_PAT + len(pats) - 1)]
    pos = base
    for n, b in frames:
        out.append("EF_%s = %d" % (n, pos))
        pos += len(b)
    assert pos <= 256, ("en_frames pasa de 256 bytes", pos)
    out.append(".macro EFECTOS_FRAMES")
    out += ["  .byte %s  ; %s" % (",".join(map(str, b)), n) for n, b in frames]
    out.append(".endmacro")
    open(ruta_txt, "w", encoding="utf-8").write("\n".join(lin_txt) + "\n")
    open(ruta_inc, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return len(pats), pos


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1].endswith(".txt"):
        print("efectos: %d patrones; en_frames hasta %d bytes" % exporta(*sys.argv[1:3]))
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/efectos")
