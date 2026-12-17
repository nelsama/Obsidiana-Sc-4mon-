"""Tiles animados: escribe los archivos que anima src/video.s (vid_anim).

    .byte tile, n, fases, frames      ; n = filas (8 por tile)
    .word fase0, fase1, ...            ; desplazamiento de cada fase desde el
                                       ; principio del archivo
    fase: n filas x (plano 0, plano 1)

Desde la fase PSRAM P4 se leen de la PSRAM (van en OBSIDIAN.DAT): LIANA.ANM,
MAPA.AN1, Hn.AN1 y WmLn.AN1/.AN2. Los dos planos van intercalados porque la
VRAM de patrones guarda la fila al escribir el plano 1.

Los tiles animados son seguidos (tile, tile + 1, ...) y no cruzan una página
de 256 bytes de la VRAM de patrones. Las fases repetidas comparten datos.
"""


def planos(filas):
    """Filas de '0123' (o '.') -> (plano 0, plano 1) de cada fila, seguidos."""
    return [sum(((int(c.replace(".", "0")) >> p) & 1) << (7 - k) for k, c in enumerate(f))
            for f in filas for p in (0, 1)]


def binario(tile, fases, frames, banco=0):
    """fases: lista de fases (potencia de 2); cada una, las filas de sus tiles
    seguidas (8 por tile)."""
    n = len(fases[0])
    assert all(len(f) == n for f in fases)
    assert len(fases) & (len(fases) - 1) == 0, "fases: potencia de 2"
    assert (tile * 8) % 256 + n <= 256, "cruza una página de la VRAM"
    datos, refs = [], []
    for f in fases:
        d = bytes(planos(f))
        if d not in datos:
            datos.append(d)
        refs.append(datos.index(d))
    pos = 4 + 2 * len(fases)
    dirs = []
    for d in datos:
        dirs.append(pos)
        pos += len(d)
    assert frames < 128
    out = bytes([tile, n, len(fases), frames | (0x80 if banco else 0)])     # (bit 7: tiles del banco 1)
    for r in refs:
        out += bytes([dirs[r] & 255, dirs[r] >> 8])
    return out + b"".join(datos)
