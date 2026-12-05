"""Convierte dibujos ASCII en patrones de 2 planos para el core de vídeo.

Uso: python tools/gfx.py TILES[+TILES...] gfx/paletas.txt salida.inc [vista.png]

tiles.txt, bloques:
    b NOMBRE indice [AxH] [p=...]   patrones de fondo
    s NOMBRE indice [AxH] [p=...]   patrones de sprite (fijos en la VRAM)
    y NOMBRE indice [AxH] [p=...]   patrones de la caché de animación de Yara
seguido de 8*H filas de 8*A caracteres (. = 0, 1, 2, 3). Sin AxH es 1x1.
Un bloque de AxH tiles ocupa los índices indice .. indice+A*H-1, por filas.
p= da la paleta de cada fila de tiles (p=012); sólo se usa en la vista previa.

Frames de Yara (2 columnas x 4 filas = 8 patrones de la caché 'y', con su
paleta por fila):
    f NOMBRE dy p0p1p2p3 t0 t1 t2 t3 t4 t5 t6 t7
dy es el desplazamiento vertical del frame (con signo).

paletas.txt: 'fN c1 c2 c3', 'sN c1 c2 c3' y 'fondo c' (RGB444 en hex).

Salida (.inc): NOMBRE = indice, F_NOMBRE = nº de frame, y las macros
GFX_TABLA (registros de 18 bytes: tipo, índice, plano 0, plano 1; fin $FF),
PAL_TABLA (entrada, bajo, alto; fin $FF), FRAME_TABLA (11 bytes por frame:
8 patrones, dy, paletas de las filas 0-1 y 2-3 en nibbles) e YARA_TABLA
(16 bytes por patrón de la caché: plano 0 y plano 1; N_YPAT patrones, hasta 512).
"""
import struct
import sys
import os
import zlib


def planos(filas):
    return [sum(((int(c) >> p) & 1) << (7 - k) for k, c in enumerate(f))
            for p in (0, 1) for f in filas]


def lee_tiles(ruta):
    lineas = [l.split("#")[0].strip()
              for r in ruta.split("+") for l in open(r, encoding="utf-8")]
    lineas = [l for l in lineas if l]
    bloques, frames, i = [], [], 0
    while i < len(lineas):
        cab = lineas[i].split()
        if cab[0] == "f":
            frames.append((cab[1], int(cab[2]), [int(c) for c in cab[3]],
                           [cab[4 + k] for k in range(8)],
                           int(cab[12]) if len(cab) > 12 else 0))   # baldosas de pelo
            i += 1
            continue
        tipo, nombre, idx = cab[0], cab[1], int(cab[2])
        a, h, pals = 1, 1, None
        for extra in cab[3:]:
            if extra.startswith("p="):
                pals = [int(c) for c in extra[2:]]
            else:
                a, h = map(int, extra.split("x"))
        filas = [f.replace(".", "0") for f in lineas[i + 1:i + 1 + 8 * h]]
        assert tipo in ("b", "s", "y"), lineas[i]
        assert len(filas) == 8 * h, nombre
        for f in filas:
            assert len(f) == 8 * a and set(f) <= set("0123"), (nombre, f)
        bloques.append((tipo, nombre, idx, a, h, filas, pals or [0] * h))
        i += 1 + 8 * h
    return bloques, frames


def paletas_sprite(ruta="gfx/paletas.txt"):
    """Las 4 paletas de sprite (entradas 16-31) en el formato de W1.CHR
    (entrada, bajo, alto), para las pantallas que no cargan W1.CHR (título,
    mapa, historia): si no, Yara toma las que dejara el programa anterior."""
    return bytes(b for k, v in sorted(lee_paletas(ruta).items()) if k >= 16
                 for b in (k, v & 255, v >> 8))


def lee_paletas(ruta):
    pal = {}
    for l in open(ruta, encoding="utf-8"):
        p = l.split("#")[0].split()
        if not p:
            continue
        if p[0] == "fondo":
            pal[15] = int(p[1], 16)
            continue
        n = int(p[0][1])                # 0-3: entradas 0-31; 4-7 (core 8+8): 32-63
        base = (n & 3) * 4 + (16 if p[0][0] == "s" else 0) + (32 if n >= 4 else 0)
        for k, c in enumerate(p[1:]):
            pal[base + 1 + k] = int(c, 16)
    return pal


def rgb(c):
    return ((c >> 8) & 15) * 17, ((c >> 4) & 15) * 17, (c & 15) * 17


def png(ruta, img, escala=4):
    alto, ancho = len(img), len(img[0])
    crudo = b""
    for fila in img:
        linea = b"".join(bytes(px) * escala for px in fila)
        crudo += (b"\0" + linea) * escala
    def trozo(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(ruta, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(trozo(b"IHDR", struct.pack(">IIBBBBB", ancho * escala, alto * escala, 8, 2, 0, 0, 0)))
        f.write(trozo(b"IDAT", zlib.compress(crudo, 9)))
        f.write(trozo(b"IEND", b""))


def vista(ruta, bloques, frames, pal, mostrar="bsf", escala=4):
    """Vista previa: b = bloques de fondo, s = de sprite, f = frames."""
    fondo = rgb(pal.get(15, 0))
    def color(es_spr, p, c):
        if c == 0:
            return fondo
        return rgb(pal.get((16 if es_spr else 0) + p * 4 + c, 0))
    pat = {}
    for tipo, nombre, idx, a, h, filas, pals in bloques:
        for ty in range(h):
            for tx in range(a):
                pat[(tipo, idx + ty * a + tx)] = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
    piezas = []                       # (ancho, alto, función px)
    for tipo, nombre, idx, a, h, filas, pals in bloques:
        es = tipo in "sy"
        if tipo not in mostrar and not (tipo == "y" and "s" in mostrar):
            continue
        piezas.append((8 * a, 8 * h, lambda x, y, f=filas, p=pals, e=es:
                       color(e, p[y // 8], int(f[y][x]))))
    for nombre, dy, pals, ts, _m in (frames if "f" in mostrar else []):
        def px(x, y, ts=ts, pals=pals, k="s" if _m >> 8 else "y"):
            fila = pat[(k, int(ts[(y // 8) * 2 + x // 8]))]
            return color(True, pals[y // 8], int(fila[y % 8][x % 8]))
        piezas.append((16, 32, px))
    ancho, img, x0, y0, alto_f = 320, [], 0, 0, 0
    sitio = []
    for w, h, f in piezas:
        if x0 + w > ancho:
            x0, y0, alto_f = 0, y0 + alto_f + 4, 0
        sitio.append((x0, y0, w, h, f))
        x0 += w + 4
        alto_f = max(alto_f, h)
    img = [[(40, 40, 40)] * ancho for _ in range(y0 + alto_f)]
    for x0, y0, w, h, f in sitio:
        for y in range(h):
            for x in range(w):
                img[y0 + y][x0 + x] = f(x, y)
    png(ruta, img, escala)


def main(argv):
    bloques, frames = lee_tiles(argv[1])
    pal = lee_paletas(argv[2])
    out, tabla, usados, cache = [], [], set(), {}
    for tipo, nombre, idx, a, h, filas, pals in bloques:
        out.append("%s = %d" % (nombre, idx))
        limite = {"b": 256, "s": 256, "y": 512}[tipo]   # y: caché de Yara, índice de 9 bits
        for ty in range(h):
            for tx in range(a):
                n = idx + ty * a + tx
                assert n < limite, (nombre, n)
                assert (tipo, n) not in usados, ("repetido", nombre, n)
                usados.add((tipo, n))
                trozo = [f[tx * 8:tx * 8 + 8] for f in filas[ty * 8:ty * 8 + 8]]
                if tipo == "y":
                    cache[n] = planos(trozo)
                else:
                    if ty == tx == 0:        # dónde empieza el bloque en GFX_TABLA
                        out.append("GFXO_%s = %d" % (nombre, 18 * len(tabla)))
                    tabla.append((0 if tipo == "b" else 1, n, planos(trozo)))
    assert sorted(cache) == list(range(len(cache))), "caché con huecos"
    for k, (nombre, dy, pals, ts, _m) in enumerate(frames):
        out.append("F_%s = %d" % (nombre, k))
        for t in ts:
            assert ("s" if _m >> 8 else "y", int(t)) in usados, (nombre, t)
    out.append("N_FRAMES = %d" % len(frames))
    out.append("N_YPAT = %d" % len(cache))
    with open(argv[3], "w") as f:
        f.write("\n".join(out) + "\n.macro GFX_TABLA\n")
        for t, n, d in tabla:
            f.write("  .byte %d,%d,%s\n" % (t, n, ",".join(map(str, d))))
        f.write("  .byte $FF\n.endmacro\n.macro PAL_TABLA\n")
        for e in sorted(pal):
            f.write("  .byte %d,$%02X,$%02X\n" % (e, pal[e] & 255, pal[e] >> 8))
        f.write("  .byte $FF\n.endmacro\n.macro FRAME_TABLA\n")
        for nombre, dy, pals, ts, _m in frames:
            f.write("  .byte %s,%d,$%X%X,$%X%X  ; %s\n" % (
                ",".join(str(int(t) & 255) for t in ts), dy & 255, pals[1], pals[0], pals[3], pals[2], nombre))
        f.write(".endmacro\n.macro YARA_TABLA\n")
        for n in range(len(cache)):
            f.write("  .byte %s\n" % ",".join(map(str, cache[n])))
        f.write(".endmacro\n")
    # Archivos de la SD (fase 6): YARA.ANI = caché de patrones + tabla de
    # frames; W1.CHR = tabla de patrones (tipo, índice, 16 bytes; $FF) y de
    # paletas (entrada, bajo, alto; $FF). Mismo formato que leía vid_init.
    os.makedirs("output/sd", exist_ok=True)
    ani = b"".join(bytes(cache[n]) for n in range(len(cache)))
    for nombre, dy, pals, ts, _m in frames:
        ani += bytes([int(t) & 255 for t in ts] + [dy & 255, pals[1] << 4 | pals[0],
                                           pals[3] << 4 | pals[2]])
    # tras la tabla de frames, un byte por frame: las baldosas de pelo (bit k
    # = sprite k de Yara, con la paleta del pelo; 2026-12-01)
    ani += bytes(m & 255 for *_r, m in frames)
    # y otro por frame: el 9.º bit de los 8 índices (bit k = el patrón del
    # sprite k es el 256 o más; 2026-12-05, para no toparse con 256)
    # (los residentes llevan $FF: sus 8 índices son patrones de sprite de la VRAM)
    alto = [0xFF if m >> 8 else sum((int(t) >> 8) << k for k, t in enumerate(ts))
            for _n, _d, _p, ts, m in frames]
    assert all(a != 0xFF for a, f in zip(alto, frames) if not f[4] >> 8), "frame de caché con todo >= 256"
    ani += bytes(alto)
    # Desde el 2026-11-30 los patrones de sprite van aparte, en W1S.CHR (el
    # mismo formato, sin paletas): juntos no cabían en los 4 KB de CARGA.
    chr_ = b"".join(bytes([t, n] + d) for t, n, d in tabla if t == 0) + bytes([255])
    spr = b"".join(bytes([t, n] + d) for t, n, d in tabla if t != 0) + bytes([255, 255])
    open("output/sd/W1S.CHR", "wb").write(spr)
    chr_ += b"".join(bytes([e, pal[e] & 255, pal[e] >> 8]) for e in sorted(pal))
    chr_ += bytes([255])
    open("output/sd/YARA.ANI", "wb").write(ani)
    open("output/sd/W1.CHR", "wb").write(chr_)
    with open(argv[3], "a") as f:
        f.write("YARA_ANI_TAM = %d\nW1_CHR_TAM = %d\nW1S_CHR_TAM = %d\n" % (len(ani), len(chr_), len(spr)))
    if len(argv) > 4:                # vista.png [qué] [escala]
        vista(argv[4], bloques, frames, pal, *(argv[5:6] or ["bsf"]),
              *([int(argv[6])] if len(argv) > 6 else []))


if __name__ == "__main__":
    main(sys.argv)
