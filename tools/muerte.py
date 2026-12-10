"""Paquete de la muerte de Yara (MUERTE.ANI), a partir de las secuencias A y C de
tools/morir.py (esqueleto completo).

Uso: python tools/muerte.py MUERTE.ANI muerte.inc [vista.png]

Desde la fase PSRAM P3 (2026-12-07) los patrones se quedan en la PSRAM (en el
almacén) y sólo las tablas se copian a la RAM, en MANI, al arrancar. El juego
dibuja cada frame con hasta 13 sprites sueltos (los 0-12: los de Yara, su lanza y los
dos primeros de los enemigos), no con la rejilla fija de 2x4. Formato:
    patrones  NP x 16 B (los mismos 2 planos que YARA.ANI): en la PSRAM
    -- desde aquí, en MANI (direcciones absolutas) --
    M_TAB     NF palabras: dirección del registro de cada frame
    registros n, y n x (dx, dy, desplazamiento del patrón en la PSRAM desde el
              primero (p x 16, 2 B), FLAGS)   (dx, dy con
              signo, desde la esquina de la caja de 16x32 de Yara; mirando a la
              izquierda dx pasa a 8 - dx)
    M_SEQ0/1  secuencias A y C: pares (fin, frame) con fin en frames desde el
              comienzo del paquete; acaba con fin = $FF
El primer dibujo de la muerte (el impacto) es el de HERIDA de siempre.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gfx  # noqa: E402
import memoria  # noqa: E402
import morir as M  # noqa: E402

MAX_SPR = 13                    # sprites 0-12 (los enemigos empiezan en el 13 mientras dura la muerte)
PAL_CUERPO, PAL_PELO, PAL_LANZA = 0, 9, 3   # campo de paleta de FLAGS (SPR_PAL_PELO = $09)
X0 = 18                         # x del lienzo que es la esquina izquierda de la caja de 16 px
# (nombre del frame, fin en frames) de cada secuencia: 90 frames tras el impacto
SEC = {
    "A": [(1, 9), (2, 19), (3, 31), (4, 41), (5, 49), (6, 61), (7, 90)],     # índices de M.SEC_A
    "C": [(1, 10), (2, 21), (3, 34), (4, 49), (5, 90)],                     # índices de M.SEC_C
}
FUENTE = {"A": M.SEC_A, "C": M.SEC_C}


def tiles(g, cuerpo):
    """Baldosas no vacías de la rejilla g, con la cuadrícula de 8 px desplazada
    (gx, gy) que dé menos: [(x, y, filas)] con x, y del lienzo."""
    pix = [(x, y) for y, f in enumerate(g) for x, c in enumerate(f) if c != "."]
    if not pix:
        return []
    x0, y0 = min(x for x, _ in pix), min(y for _, y in pix)
    mejor = None
    for gx in range(8):
        for gy in range(8):
            ox = x0 - ((x0 - gx) % 8)
            oy = y0 - ((y0 - gy) % 8)
            ocup = {((x - ox) // 8, (y - oy) // 8) for x, y in pix}
            if mejor is None or len(ocup) < len(mejor[0]):
                mejor = (ocup, ox, oy)
    ocup, ox, oy = mejor
    out = []
    for tx, ty in sorted(ocup, key=lambda t: (t[1], t[0])):
        filas = [[g[y][x] if 0 <= y < len(g) and 0 <= x < len(g[0]) else "."
                  for x in range(ox + tx * 8, ox + tx * 8 + 8)]
                 for y in range(oy + ty * 8, oy + ty * 8 + 8)]
        out.append((ox + tx * 8, oy + ty * 8, filas))
    return out


def cuantiza_cuerpo(filas):
    """-> (paleta, 8 cadenas de índices 0-3). Mismo criterio que yara_ani.pelo_de:
    manda el pelo en la baldosa si hay más píxeles de pelo (r, 4) que otros oscuros (1)."""
    p = sum(c in "r4" for f in filas for c in f)
    o = sum(c == "1" for f in filas for c in f)
    pelo = p > o or (p == o and p >= 4)
    if pelo:      # s5: rojo, caoba, piel con luz; el bikini y las botas pasan a caoba
        m = {".": "0", "r": "1", "4": "2", "1": "2", "2": "2", "3": "3"}
    else:         # s0: pelo suelto -> oscuro (1) y su sombra, piel en sombra (2)
        m = {".": "0", "r": "1", "4": "2", "1": "1", "2": "2", "3": "3"}
    return (PAL_PELO if pelo else PAL_CUERPO), ["".join(m[c] for c in f) for f in filas]


def cuantiza_lanza(filas):
    m = {".": "0", "a": "1", "b": "2", "c": "3"}
    return PAL_LANZA, ["".join(m[c] for c in f) for f in filas]


PAL = {PAL_CUERPO: ("011", "310", "A53", "E86"), PAL_PELO: ("011", "C42", "821", "E86"),
       PAL_LANZA: ("011", "101", "963", "86B")}


def vista_frame(spr, lista):
    """Lo que se verá en el juego: las baldosas ya cuantizadas con sus paletas."""
    g = [[gfx.rgb(0x011)] * M.W for _ in range(M.H)]
    for dx, dy, p, pal in reversed(spr):               # el sprite de menor número va delante
        for y, f in enumerate(lista[p]):
            for x, c in enumerate(f):
                if c != "0" and 0 <= dy + y < M.H and 0 <= dx + X0 + x < M.W:
                    g[dy + y][dx + X0 + x] = gfx.rgb(int(PAL[pal][int(c)], 16))
    return g


RETOQUES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "gfx", "yara", "muerte.txt")


def retoques():
    """{pieza: filas} de gfx/yara/muerte.txt (cuadros retocados a mano; ver exportar_muerte.py)."""
    if not os.path.isfile(RETOQUES):
        return {}
    L = [l.rstrip("\r\n") for l in open(RETOQUES, encoding="utf-8")]
    out, i = {}, 0
    while i < len(L):
        p = L[i].split("#")[0].split()
        if len(p) == 3 and p[0] == "parte":
            w, h = map(int, p[2].split("x"))
            filas = [list(f) for f in L[i + 1:i + 1 + h]]
            assert len(filas) == h and all(len(f) == w for f in filas), p[1]
            out[p[1]] = filas
            i += h
        i += 1
    return out


def main(salida, inc, vista=None):
    pats, lista = {}, []
    ret = retoques()

    def patron(filas):
        t = tuple(filas)
        if t not in pats:
            pats[t] = len(lista)
            lista.append(t)
        return pats[t]

    frames, seqs, imgs = [], {}, []
    for var in "AC":
        seq, idx = [], {}
        for k, fin in SEC[var]:
            _n, _ms, pose = FUENTE[var][k]
            cuerpo, lanza = M.capas(pose)
            cuerpo = ret.get("M%s%d" % (var, k), cuerpo)             # (retocados a mano)
            lanza = ret.get("M%s%d_L" % (var, k), lanza)
            spr = []
            for x, y, f in tiles(cuerpo, True):
                pal, q = cuantiza_cuerpo(f)
                spr.append((x - X0, y, patron(q), pal))
            for x, y, f in tiles(lanza, False):
                pal, q = cuantiza_lanza(f)
                spr.append((x - X0, y, patron(q), pal))
            assert len(spr) <= MAX_SPR, (var, k, len(spr))
            assert all(-128 <= dx <= 127 and -128 <= dy <= 127 for dx, dy, _p, _f in spr)
            frames.append(spr)
            seq.append((fin, len(frames) - 1))
            imgs.append(vista_frame(spr, lista))
        seqs[var] = seq
    NP, NF = len(lista), len(frames)
    assert NP <= 256, NP
    C = memoria.MANI
    pats = bytearray()
    for t in lista:
        pats += bytes(gfx.planos(t))
    out = bytearray()                       # las tablas (en MANI)
    m_tab = 0
    base = m_tab + 2 * NF
    reg, pos = bytearray(), base
    tabla = bytearray()
    for spr in frames:
        tabla += bytes([(C + pos) & 255, (C + pos) >> 8])
        r = bytes([len(spr)]) + b"".join(
            bytes([dx & 255, dy & 255, (p * 16) & 255, (p * 16) >> 8, f]) for dx, dy, p, f in spr)
        reg += r
        pos += len(r)
    out += tabla + reg
    m_seq = {}
    for var in "AC":
        m_seq[var] = len(out)
        for fin, fr in seqs[var]:
            out += bytes([fin, fr])
        out += bytes([255, 0])
    assert len(out) <= memoria.MANI_MAX, ("las tablas de MUERTE.ANI no caben en MANI", len(out))
    open(salida, "wb").write(bytes(pats + out))
    with open(inc, "w") as f:
        f.write("; Generado por tools/muerte.py (patrones en la PSRAM; tablas en MANI)\n"
                "MUERTE_ANI_TAM = %d\nMUERTE_NP = %d\nM_TAB = %d\nM_SEQ0 = %d\nM_SEQ1 = %d\n"
                % (len(pats + out), NP, C + m_tab, C + m_seq["A"], C + m_seq["C"]))
    print("MUERTE.ANI: %d B (%d de tablas), %d patrones, %d frames, hasta %d sprites"
          % (len(pats + out), len(out), NP, NF, max(len(s) for s in frames)))
    if vista:
        gfx.png(vista, M.hoja(imgs), 3)


if __name__ == "__main__":
    main(*sys.argv[1:4])
