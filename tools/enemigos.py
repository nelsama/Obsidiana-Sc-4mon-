"""Frames de los enemigos -> patrones de sprite fijos en la VRAM y tabla de
frames para actors.s.

Uso: python tools/enemigos.py ENTRADAS frames.txt salida.txt [vista.png]
     ENTRADAS = piezas (gfx/enemigos/piezas.txt + build/piernas.txt) unidas con '+'

Salida (formato de tools/gfx.py): bloques 's E_n indice' desde BASE (los
patrones 0-17 son de Yara y la lanza) y, como texto ensamblador entre las
líneas '; asm', las constantes EF_<NOMBRE> (desplazamiento en la tabla) y la
macro EN_FRAMES: por frame, ancho y alto en tiles, paleta y los patrones
fila a fila ($FF = tile vacío: no se gasta sprite).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402

BASE = 18
VACIO = ("." * 8,) * 8
# Zonas de patrones (desde que la placa tiene 128). En el campamento del jefe
# (W1L5.CHR) el Cazador pisa 18-47, el 63 y desde el 87: ahí no hay soldados
# ni arqueros, pero sí perros (los llama él), su virote y el humo, que van en
# 48-62. Los demás (soldado y arquero), en lo que queda (64-86 son de los
# efectos de golpe; 126-127, de las estrellas del Cazador).
ZONA_JEFE = list(range(48, 63))
ZONA_RESTO = list(range(18, 48)) + [63] + list(range(87, 126))
DEL_JEFE = ("FLECHA", "HUMO")
# El perro del yelmo (2026-12-01, tools/perro.py): 24x16, desde el 131 (la
# placa tiene 256 patrones; 128-130 son la lanza en diagonal).
ZONA_PERRO = list(range(131, 200))


def lee_frames(rutas):
    out = []
    for l in (l for r in rutas.split("+") for l in open(r, encoding="utf-8")):
        l = l.split("#")[0].strip()
        if not l:
            continue
        cab, resto = [t.strip() for t in l.split("=", 1)]
        nombre, tam, pal = cab.split()
        w, h = map(int, tam.split("x"))
        capas = []
        for trozo in resto[len("capas "):].split(","):
            t = trozo.split()
            mapa = next((x[2:] for x in t[3:] if x.startswith("m=")), None)
            capas.append((t[0], int(t[1]), int(t[2]), "inv" in t[3:], 0, mapa))
        out.append((nombre, w, h, int(pal), capas))
    return out


def main(entradas, frames_txt, salida, vista=None):
    cfg = animar.lee(entradas)
    pats, lista, tabla, consts, imgs = {}, [], [], [], []
    off = 0
    vistos = {}                                 # frames iguales: una sola copia
    for nombre, w, h, pal, capas in lee_frames(frames_txt):
        g = animar.compone(cfg, capas)
        g = [f[:w] for f in g[32 - h:]]
        imgs.append((g, pal))
        ids = []
        for ty in range(h // 8):
            for tx in range(w // 8):
                t = tuple("".join(g[ty * 8 + r][tx * 8:tx * 8 + 8]) for r in range(8))
                if t == VACIO:
                    ids.append(255)
                    continue
                if t not in pats:
                    zona = (ZONA_PERRO if nombre.startswith("PERRO") else
                            ZONA_JEFE if nombre.startswith(DEL_JEFE) else ZONA_RESTO)
                    assert zona, "no caben los patrones de %s" % nombre
                    pats[t] = zona.pop(0)
                    lista.append(t)
                ids.append(pats[t])
        b = (w // 8, h // 8, pal) + tuple(ids)
        if b in vistos:                         # igual que otro: lo comparte
            consts.append("EF_%s = %d" % (nombre, vistos[b]))
            continue
        vistos[b] = off
        consts.append("EF_%s = %d" % (nombre, off))
        tabla.append("  .byte %d,%d,%d,%s  ; %s" % (w // 8, h // 8, pal, ",".join(map(str, ids)), nombre))
        off += 3 + len(ids)
    assert off <= 256, ("en_frames de más de 256 bytes", off)
    out = ["# Generado por tools/enemigos.py: no editar a mano.",
           "# %d patrones de sprite (zonas: ver ZONA_JEFE y ZONA_RESTO)." % len(lista), ""]
    for i, t in enumerate(lista):
        out.append("s E_%d %d" % (i, pats[t]))
        out += list(t)
    with open(salida, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    asm = os.path.splitext(salida)[0] + ".inc"
    with open(asm, "w", encoding="utf-8") as f:
        f.write("; Generado por tools/enemigos.py: no editar a mano.\n")
        f.write("\n".join(consts) + "\n.macro EN_FRAMES\n" + "\n".join(tabla) + "\n.endmacro\n")
    print("%d frames, %d patrones (%d-%d), tabla de %d bytes"
          % (len(tabla), len(lista), BASE, BASE + len(lista) - 1, off))
    if vista:
        paletas = {1: [0x211, 0x863, 0xDB6], 2: [0x111, 0x653, 0xA98], 3: [0x101, 0x963, 0x86B],
                   8: [0x110, 0x332, 0xDA5]}   # 8: la paleta de sprite 4 (el perro)
        hoja = [[(60, 60, 60)] * 2 for _ in range(32)]
        for g, pal in imgs:
            h, w = len(g), len(g[0])
            for y in range(32):
                fila = g[y - (32 - h)] if y >= 32 - h else "." * w
                hoja[y] += [(153, 153, 153) if c == "." else gfx.rgb(paletas[pal][int(c) - 1])
                            for c in fila] + [(60, 60, 60)] * 2
        gfx.png(vista, hoja, 4)


if __name__ == "__main__":
    main(*sys.argv[1:5])
