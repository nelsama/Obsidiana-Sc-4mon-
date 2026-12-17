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


FRAMES_CUADRO = 6                             # frames de juego por cuadro de la propuesta
F_FIN = 900                                   # y los que dura la película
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
            d[k].ajusta()
        out.append(d)
    return out


def en_paleta(c, nombre, ty, tx):
    """El patrón de la celda con los colores de la paleta nombre (el más cercano a cada píxel)."""
    cols = pf.PALS[nombre]
    return tuple("".join("0" if c.g[y][x] is None else
                         str(cols.index(min(cols, key=lambda q: pf.dist(c.g[y][x], q))) + 1)
                         for x in range(tx * 8, tx * 8 + 8)) for y in range(ty * 8, ty * 8 + 8))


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
    # el guion: por frame, los patrones que cambian (se reparten con un tope por frame)
    unicos, offs = [], {}
    por_cuadro = [[] for _ in range(pf.N)]
    for celda_i, p, seq in dinamicas:
        i, bk = pat.slot[celda_i]
        for t in range(1, pf.N):
            if seq[t] != seq[t - 1]:
                if seq[t] not in offs:
                    offs[seq[t]] = 16 * len(unicos)
                    unicos.append(seq[t])
                por_cuadro[t].append((i, bk, offs[seq[t]]))
    cola, ani, max_cola = [], bytearray(), 0
    for f in range(F_FIN):
        t = f // FRAMES_CUADRO
        if f % FRAMES_CUADRO == 0 and t < pf.N:
            cola += por_cuadro[t]
        lote, cola = cola[:CAP], cola[CAP:]
        ani.append(len(lote))
        for i, bk, o in lote:
            ani += bytes([i, bk, o & 255, o >> 8])
        max_cola = max(max_cola, len(cola))
    print("fin: %d celdas que cambian, %d patrones nuevos, %d bytes de guion, cola máxima %d, sin vaciar: %d"
          % (len(dinamicas), len(unicos), len(ani), max_cola, len(cola)))
    open("output/sd/FIN.PAT", "wb").write(b"".join(bytes(gfx.planos(u)) for u in unicos) or b"\0")
    open("output/sd/FIN.ANI", "wb").write(bytes(ani))
    os.makedirs("output/sd", exist_ok=True)
    out = b""
    for tipo, b in ((0, 0), (2, 1)):
        out += b"".join(bytes([tipo, n] + gfx.planos(p)) for n, p in sorted(pat.banco[b].items()))
    out += bytes([255])
    for p, nombre in enumerate(ORDEN):
        for k in range(3):
            if p == 3 and k == 2:
                continue                                # la entrada 15 es el fondo
            v = pf.PALS[nombre][k]
            out += bytes([entrada(p, k), v & 255, v >> 8])
    open("output/sd/FIN.CHR", "wb").write(out + bytes([255]))
    open("output/sd/FIN.SKY", "wb").write(bytes(tiles) + bytes(attrs))
    inicio, cambios = cielo_cambios()
    with open(ruta_inc, "w") as f:
        f.write("; Generado por tools/fin.py\nN_CIELO = %d\nCIELO_0 = $%03X\n" % (len(cambios), inicio))
        for nombre, v in (("CIELO_LINEAS", [c[0] for c in cambios]),
                          ("CIELO_LO", [c[1] & 255 for c in cambios]),
                          ("CIELO_HI", [c[1] >> 8 for c in cambios])):
            f.write(".macro %s\n  .byte %s\n.endmacro\n" % (nombre, ",".join(map(str, v))))
    print("fin: %d patrones (banco 0: %d, banco 1: %d), %d cambios de cielo"
          % (pat.sig[0] + pat.sig[1] - 2, pat.sig[0] - 1, pat.sig[1] - 1, len(cambios)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/fin.inc")
