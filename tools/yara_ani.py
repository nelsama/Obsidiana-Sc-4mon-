"""Convierte los frames de Yara (gfx/yara/frames.txt) en la caché de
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
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402

X0 = 4                      # columna del cuerpo en el marco de 24 px
RES0 = 155                  # primer patrón de sprite de los frames residentes (155-255 libres)
# El pelo (2026-12-01, pelirroja): las capas de estos nombres son pelo (de
# CARA, salvo el ojo: columna 11 o más de la parte).
PELO = ("TRENZA", "MELENA", "SUELTO", "CARA")


def pelo_de(cfg, capas, g):
    """Sombrea el pelo (tinta 2 en sus bordes de abajo y de atrás; el de la
    coronilla, de CARA, no: con él la caché pasaba de 256 patrones) y
    devuelve, para las 8 baldosas del frame (16 px desde X0), un bit si en
    ella manda el pelo: esas van con la paleta del pelo (s5: rojo, caoba y
    piel con luz), y lo oscuro que no es pelo pasa a caoba (tinta 2)."""
    # r / 4 pintados a mano en las piezas: pelo rojo y su sombra (como en la muerte).
    # Valen como tinta 1 y 2 de una baldosa de pelo, y no se sombrean solos.
    expl = [[ch in "r4" for ch in fila] for fila in g]
    g = [["1" if ch == "r" else "2" if ch == "4" else ch for ch in fila] for fila in g]
    pelo = [[False] * len(g[0]) for _ in g]
    sombra = [[False] * len(g[0]) for _ in g]
    for capa in capas:
        gg = animar.compone(cfg, [capa])
        es = capa[0].startswith(PELO)
        for y in range(len(g)):
            for x in range(len(g[0])):
                if gg[y][x] != ".":
                    ojo = capa[0] == "CARA" and x - capa[1] >= 11
                    pelo[y][x] = es and gg[y][x] == "1" and not ojo
                    sombra[y][x] = pelo[y][x] and capa[0] != "CARA"
    for y in range(len(g)):
        for x in range(len(g[0])):
            if expl[y][x]:
                pelo[y][x] = g[y][x] == "1"
                sombra[y][x] = False
    H, W = len(g), len(g[0])

    def es_pelo(y, x):
        return 0 <= y < H and 0 <= x < W and pelo[y][x] and g[y][x] == "1"
    nuevo = [list(f) for f in g]
    for y in range(H):
        for x in range(W):
            if es_pelo(y, x) and sombra[y][x] and ((not es_pelo(y + 1, x) and y > 3) or
                                  (not es_pelo(y, x - 1) and (x + y) % 2 == 0)):
                nuevo[y][x] = "2"                  # sombra (caoba)
    mascara = 0
    for k in range(8):
        ty, tx = k >> 1, k & 1
        p = o = e = 0
        for y in range(ty * 8, ty * 8 + 8):
            for x in range(X0 + tx * 8, X0 + tx * 8 + 8):
                e += expl[y][x]
                if g[y][x] == "1":
                    if pelo[y][x]:
                        p += 1
                    else:
                        o += 1
        # (un empate con mucho pelo también cuenta: la azagaya vertical de la
        # herida con lanza empataba 8 a 8 y media cabeza salía marrón)
        if e or p > o or (p == o and p >= 4):
            mascara |= 1 << k
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(X0 + tx * 8, X0 + tx * 8 + 8):
                    if nuevo[y][x] == "1" and not pelo[y][x] and not expl[y][x]:
                        nuevo[y][x] = "2"          # (bikini, lanza: caoba)
    return nuevo, mascara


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
    # RESIDENTE: frames (y sus versiones con lanza) cuyos patrones viven siempre
    # en la VRAM de sprites (desde RES0), cargados con W1S.CHR: no gastan caché
    # de RAM ni se copian al cambiar de frame (anim_pon)
    resi = [r.split() for n, r in todos if n == "RESIDENTE"]
    resi = resi[0] if resi else []
    base = [(n, r) for n, r in todos if n not in ("LANZA", "RESIDENTE")]
    nombres = [n for n, _ in base]
    assert all(n in nombres for n in lanza), lanza
    assert all(n in nombres for n in resi), resi
    es_res = lambda n: n[:-2] in resi if n.endswith("_L") else n in resi
    rpats, rlista = {}, []
    trabajo = [(n, r, False) for n, r in base] + [(n + "_L", dict(base)[n], True) for n in lanza]
    # Los pies van en y+32: la fila 31 del sprite toca el suelo. Cada
    # animación (CAMINA, CORRE, QUIETA...) se dibuja dy px más abajo en
    # pantalla (el dy del frame), lo que haga falta para que su frame más bajo
    # llegue a la 31: antes acababan en la 30 y Yara flotaba 1 px. Se mueve el
    # sprite y no el dibujo: bajar el dibujo cambiaba las baldosas y la caché
    # pasaba de 256 patrones. El bote entre sus frames no cambia.
    def grupo(n):
        return re.sub(r"[0-9]*(_L)?$", "", n)
    bajo = {}
    for nombre, resto, con in trabajo:
        capas = [c for c in capas_de(cfg, resto) if not c[0].startswith("LANZA")]
        g = animar.compone(cfg, capas)
        fondo = max(y for y, f in enumerate(g) if any(ch != "." for ch in f))
        bajo[grupo(nombre)] = max(bajo.get(grupo(nombre), 0), fondo)
    for nombre, resto, con in trabajo:
        capas = [c for c in capas_de(cfg, resto) if not c[0].startswith("LANZA")]
        dy = 31 - bajo[grupo(nombre)]
        if con:
            capas = con_lanza(capas)
        g = animar.compone(cfg, capas)
        g = [fila.replace("a", "1").replace("b", "2").replace("c", "3") if isinstance(fila, str)
             else ["1" if ch == "a" else "2" if ch == "b" else "3" if ch == "c" else ch for ch in fila]
             for fila in g]
        g, mascara = pelo_de(cfg, capas, g)
        g = [fila[X0:X0 + 16] for fila in g]
        imgs.append(g)
        ids = []
        res = es_res(nombre)
        for ty in range(4):
            for tx in range(2):
                t = tuple("".join(g[ty * 8 + r][tx * 8:tx * 8 + 8]) for r in range(8))
                if res:
                    if t not in rpats:
                        rpats[t] = RES0 + len(rlista)
                        rlista.append(t)
                    ids.append(rpats[t])
                else:
                    if t not in pats:
                        pats[t] = len(lista)
                        lista.append(t)
                    ids.append(pats[t])
        # bit 8 de la máscara de pelo: frame residente (gfx.py lo lee)
        lineas.append("f %s %d 0000 %s %d" % (nombre, dy, " ".join(map(str, ids)), mascara + (256 if res else 0)))
    assert len(lista) <= 512, len(lista)    # índice de 9 bits (gfx.py)
    assert RES0 + len(rlista) <= 256, ("residentes", len(rlista))
    out = ["# Generado por tools/yara_ani.py desde %s: no editar a mano." % frames_txt,
           "# %d frames, %d patrones (%d bytes de caché)." % (len(lineas), len(lista), 16 * len(lista)), ""]
    for i, t in enumerate(lista):
        out.append("y Y_%d %d" % (i, i))
        out += list(t)
    for i, t in enumerate(rlista):          # residentes: patrones de sprite fijos
        out.append("s YR_%d %d" % (i, RES0 + i))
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
    print("%d frames, %d patrones (con lanza: %s); %d residentes" % (len(lineas), len(lista), " ".join(lanza), len(rlista)))
    if vista:
        cfg["w"] = 16
        filas = []
        for g in imgs:
            filas.append(animar.a_rgb(cfg, g))
        hoja = [sum((f[y] + [(60, 60, 60)] * 2 for f in filas), []) for y in range(32)]
        gfx.png(vista, hoja, 4)


if __name__ == "__main__":
    main(*sys.argv[1:5])
