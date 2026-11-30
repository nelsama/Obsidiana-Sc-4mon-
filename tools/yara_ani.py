"""Convierte los frames de Yara (gfx/yara_frames.txt) en la caché de
animación del juego: patrones de 8x8 sin repetir y una línea 'f' por frame,
en el formato de tools/gfx.py.

Uso: python tools/yara_ani.py ENTRADAS frames.txt salida.txt [vista.png]
     ENTRADAS = archivos de piezas y animaciones unidos con '+'

La línea «LANZA = F1 F2 ...» de frames.txt da los frames que tienen versión
con la azagaya en la mano (NOMBRE_L, tras todos los demás): el brazo de
delante la sujeta (TORSO_LANZA en vez del torso) y la lanza (LANZA_V) va
vertical en x = 17, 8 px por encima del torso, con los colores de Yara (a b c
-> 1 2 3). Además escribe salida_lanza.inc con la macro LANZA_FRAMES: por
cada frame, el número de su versión con lanza (o el suyo).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402

X0 = 4                      # columna del cuerpo en el marco de 24 px


def lee_frames(ruta):
    out = []
    for l in open(ruta, encoding="utf-8"):
        l = l.split("#")[0].strip()
        if not l:
            continue
        nombre, resto = [t.strip() for t in l.split("=", 1)]
        out.append((nombre, resto))
    return out


def capas_de(cfg, resto):
    if resto.startswith("capas "):
        capas = []
        for trozo in resto[6:].split(","):
            t = trozo.split()
            busto = 0
            for extra in t[3:]:
                if extra.startswith("b"):
                    busto = int(extra[1:])
            capas.append((t[0], int(t[1]), int(t[2]), "inv" in t[3:], busto))
        return capas
    anim, k = resto.split()
    return {a[0]: a for a in cfg["anims"]}[anim][2][int(k)]


def con_lanza(capas):
    out, ty = [], None
    for c in capas:
        if c[0].startswith("TORSO"):
            ty = c[2]
            c = ("TORSO_LANZA",) + tuple(c[1:])
        out.append(c)
    return [("LANZA_V", 17, ty - 8, False, 0)] + out


def main(entradas, frames_txt, salida, vista=None):
    cfg = animar.lee(entradas)
    pats, lista, lineas, imgs = {}, [], [], []
    todos = lee_frames(frames_txt)
    lanza = [r.split() for n, r in todos if n == "LANZA"]
    lanza = lanza[0] if lanza else []
    base = [(n, r) for n, r in todos if n != "LANZA"]
    nombres = [n for n, _ in base]
    assert all(n in nombres for n in lanza), lanza
    trabajo = [(n, r, False) for n, r in base] + [(n + "_L", dict(base)[n], True) for n in lanza]
    for nombre, resto, con in trabajo:
        capas = [c for c in capas_de(cfg, resto) if not c[0].startswith("LANZA")]
        if con:
            capas = con_lanza(capas)
        g = animar.compone(cfg, capas)
        g = [fila.replace("a", "1").replace("b", "2").replace("c", "3") if isinstance(fila, str)
             else ["1" if ch == "a" else "2" if ch == "b" else "3" if ch == "c" else ch for ch in fila]
             for fila in g]
        g = [fila[X0:X0 + 16] for fila in g]
        imgs.append(g)
        ids = []
        for ty in range(4):
            for tx in range(2):
                t = tuple("".join(g[ty * 8 + r][tx * 8:tx * 8 + 8]) for r in range(8))
                if t not in pats:
                    pats[t] = len(lista)
                    lista.append(t)
                ids.append(pats[t])
        lineas.append("f %s 0 0000 %s" % (nombre, " ".join(map(str, ids))))
    assert len(lista) <= 256, len(lista)
    out = ["# Generado por tools/yara_ani.py desde %s: no editar a mano." % frames_txt,
           "# %d frames, %d patrones (%d bytes de caché)." % (len(lineas), len(lista), 16 * len(lista)), ""]
    for i, t in enumerate(lista):
        out.append("y Y_%d %d" % (i, i))
        out += list(t)
    out.append("")
    out += lineas
    with open(salida, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    tabla = [len(base) + lanza.index(n) if n in lanza else k for k, n in enumerate(nombres)]
    with open(os.path.splitext(salida)[0] + "_lanza.inc", "w") as f:
        f.write("; Generado por tools/yara_ani.py: frame -> su versión con la lanza.\n"
                "N_FRAMES_BASE = %d\n.macro LANZA_FRAMES\n  .byte %s\n.endmacro\n"
                % (len(base), ",".join(map(str, tabla))))
    print("%d frames, %d patrones (con lanza: %s)" % (len(lineas), len(lista), " ".join(lanza)))
    if vista:
        cfg["w"] = 16
        filas = []
        for g in imgs:
            filas.append(animar.a_rgb(cfg, g))
        hoja = [sum((f[y] + [(60, 60, 60)] * 2 for f in filas), []) for y in range(32)]
        gfx.png(vista, hoja, 4)


if __name__ == "__main__":
    main(*sys.argv[1:5])
