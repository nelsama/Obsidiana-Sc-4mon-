"""Propuestas de animación: compone frames con piezas y genera una hoja PNG
y un GIF animado por animación (no se usa en el build).

Uso: python tools/animar.py ENTRADA[+ENTRADA...] carpeta_salida [ANIM,ANIM...]
(varias entradas se leen como una sola; la lista final elige qué animaciones
salen, en ese orden)

Formato:
    paleta fondo=RGB  c1 c2 c3 | c1 c2 c3 | ...    paletas por franja de 8 px
    arma c1 c2 c3                                  colores de la lanza (a b c)
    bandas 0112                                    paleta de cada franja
    marco 16x32
    parte NOMBRE ANCHOxALTO   + ALTO filas (. 1 2 3, a b c para la lanza, r = pelo rojo, 4 = su sombra)
    anim NOMBRE ms
      f PARTE x y [inv] [bN] [m=ABC], ...          un frame; inv cambia 2 <-> 3,
                                                   bN mueve el busto, m= cambia las
                                                   tintas 1 2 3 por A B C (. = nada)
Las partes se pintan en orden (lo último tapa) y se recortan al marco.
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402


def lee(ruta):
    cfg = {"partes": {}, "anims": []}
    lineas = [l.split("#")[0].rstrip()
              for r in ruta.split("+") for l in open(r, encoding="utf-8")]
    lineas = [l.strip() for l in lineas if l.strip()]
    i = 0
    while i < len(lineas):
        p = lineas[i].split()
        if p[0] == "paleta":
            cfg["fondo"] = int(p[1].split("=")[1], 16)
            cfg["franjas"] = [[int(c, 16) for c in g.split()] for g in " ".join(p[2:]).split("|")]
        elif p[0] == "arma":
            cfg["arma"] = [int(c, 16) for c in p[1:4]]
        elif p[0] == "bandas":
            cfg["bandas"] = [int(c) for c in p[1]]
        elif p[0] == "marco":
            cfg["w"], cfg["h"] = map(int, p[1].split("x"))
        elif p[0] == "parte":
            w, h = map(int, p[2].split("x"))
            filas = lineas[i + 1:i + 1 + h]
            for f in filas:
                assert len(f) == w and set(f) <= set(".123abcr4"), (p[1], f, len(f))
            cfg["partes"][p[1]] = filas
            i += h
        elif p[0] == "anim":
            cfg["anims"].append((p[1], int(p[2]), []))
        elif p[0] == "f":
            capas = []
            for trozo in " ".join(p[1:]).split(","):
                t = trozo.split()
                busto, mapa = 0, None
                for extra in t[3:]:
                    if extra.startswith("b"):
                        busto = int(extra[1:])
                    elif extra.startswith("m="):
                        mapa = extra[2:]
                capas.append((t[0], int(t[1]), int(t[2]), "inv" in t[3:], busto, mapa))
            cfg["anims"][-1][2].append(capas)
        else:
            raise SystemExit("línea rara: " + lineas[i])
        i += 1
    return cfg


# Zona del busto en las partes de torso (perfil mirando a la derecha):
# filas 1-5 de la parte, columnas 10-15.
BUSTO_FILAS, BUSTO_X = (1, 5), 10


def mueve_busto(filas, d):
    """Desplaza la zona del busto d px (+ abajo, - arriba); el hueco se
    rellena repitiendo la fila del borde."""
    if not d:
        return filas
    g = [list(f) for f in filas]
    r0, r1 = BUSTO_FILAS
    orig = [f[:] for f in g]
    for r in range(r0, r1 + 1):
        fuente = min(r1, max(r0, r - d))
        for x in range(BUSTO_X, len(g[r])):
            g[r][x] = orig[fuente][x]
    return ["".join(f) for f in g]


def compone(cfg, capas):
    w, h = cfg["w"], cfg["h"]
    g = [["."] * w for _ in range(h)]
    for capa in capas:
        nombre, x0, y0, inv = capa[:4]
        busto = capa[4] if len(capa) > 4 else 0
        mapa = capa[5] if len(capa) > 5 else None
        for y, fila in enumerate(mueve_busto(cfg["partes"][nombre], busto)):
            for x, c in enumerate(fila):
                if c == "." or not (0 <= x0 + x < w and 0 <= y0 + y < h):
                    continue
                if inv and c in "23":
                    c = "3" if c == "2" else "2"
                if mapa and c in "123":
                    c = mapa[int(c) - 1]
                    if c == ".":
                        continue
                g[y0 + y][x0 + x] = c
    return g


def a_rgb(cfg, g):
    out = []
    for y, fila in enumerate(g):
        r = []
        for c in fila:
            if c == ".":
                r.append(gfx.rgb(cfg["fondo"]))
            elif c in "abc":
                r.append(gfx.rgb(cfg["arma"]["abc".index(c)]))
            elif c in "r4":                    # pelo rojo y su sombra (como en el juego)
                r.append(gfx.rgb(0xC42 if c == "r" else 0x821))
            else:
                r.append(gfx.rgb(cfg["franjas"][cfg["bandas"][y // 8]][int(c) - 1]))
        out.append(r)
    return out


def escala(img, k):
    return [[px for px in fila for _ in range(k)] for fila in img for _ in range(k)]


def gif(ruta, frames, ms):
    """GIF89a animado sin compresión real (códigos de 9 bits con CLEAR)."""
    colores = sorted({px for f in frames for fila in f for px in fila})
    assert len(colores) <= 256
    idx = {c: k for k, c in enumerate(colores)}
    h, w = len(frames[0]), len(frames[0][0])
    tabla = b"".join(bytes(c) for c in colores) + b"\0" * 3 * (256 - len(colores))
    out = [b"GIF89a", struct.pack("<HHBBB", w, h, 0xF7, 0, 0), tabla,
           b"!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"]
    for f in frames:
        # Control gráfico: 21 F9 04, campo empaquetado, retardo (centésimas,
        # 16 bits), índice transparente, fin.
        out.append(struct.pack("<BBBBHBB", 0x21, 0xF9, 4, 0, ms // 10, 0, 0))
        out.append(b"," + struct.pack("<HHHHB", 0, 0, w, h, 0))
        bits, nbits, datos = 0, 0, bytearray()
        def pon(code):
            nonlocal bits, nbits
            bits |= code << nbits
            nbits += 9
            while nbits >= 8:
                datos.append(bits & 255)
                bits >>= 8
                nbits -= 8
        n = 0
        for fila in f:
            for px in fila:
                if n % 254 == 0:
                    pon(256)              # CLEAR: la tabla no crece
                pon(idx[px])
                n += 1
        pon(257)                          # fin
        if nbits:
            datos.append(bits & 255)
        out.append(b"\x08")
        for i in range(0, len(datos), 255):
            trozo = datos[i:i + 255]
            out.append(bytes([len(trozo)]) + bytes(trozo))
        out.append(b"\0")
    out.append(b";")
    with open(ruta, "wb") as fh:
        fh.write(b"".join(out))


def main(origen, carpeta, solo=None):
    cfg = lee(origen)
    if solo:
        por_nombre = {a[0]: a for a in cfg["anims"]}
        cfg["anims"] = [por_nombre[n] for n in solo.split(",")]
    os.makedirs(carpeta, exist_ok=True)
    w, h = cfg["w"], cfg["h"]
    gris = (60, 60, 60)
    filas_hoja = []
    for nombre, ms, frames in cfg["anims"]:
        imgs = [a_rgb(cfg, compone(cfg, f)) for f in frames]
        gif(os.path.join(carpeta, "anim_%s.gif" % nombre.lower()),
            [escala(i, 6) for i in imgs], ms)
        # fila de la hoja: frames x5 y la animación a tamaño real (x2)
        fila = [[gris] * 4 for _ in range(h * 5)]
        for i in imgs:
            g = escala(i, 5)
            fila = [a + b + [gris] * 4 for a, b in zip(fila, g)]
        filas_hoja.append(fila)
    ancho = max(len(f[0]) for f in filas_hoja)
    hoja = []
    for f in filas_hoja:
        hoja += [[gris] * ancho] * 6
        hoja += [r + [gris] * (ancho - len(r)) for r in f]
    hoja += [[gris] * ancho] * 6
    gfx.png(os.path.join(carpeta, "animaciones.png"), hoja, 1)


if __name__ == "__main__":
    main(*sys.argv[1:4])
