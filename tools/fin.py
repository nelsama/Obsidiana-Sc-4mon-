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


def capas():
    w3.PALS.clear()
    w3.PALS.update(pf.PALS)
    cs = (pf.alto(0, False), pf.media(0), pf.aldea(0, False))
    for c in cs:
        c.ajusta()
    return cs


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
    pat = Patrones()
    tiles, attrs = [], []
    for (fila0, filas), c in zip(FRANJAS, cs):
        for ty in range(filas):
            for tx in range(64):
                p = c.pal.get((ty, tx))
                if p is None:
                    tiles.append(0)
                    attrs.append(0)
                    continue
                b, i = pat.de(celda(c, p, ty, tx))
                tiles.append(i)
                attrs.append(b << 3 | ORDEN.index(p))
    assert len(tiles) == 64 * 30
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
