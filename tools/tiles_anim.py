"""Tiles animados: escribe la estructura que anima src/video.s (vid_anim).

    nombre: .byte tile, n, fases, frames      ; n = bytes por plano (8 por tile)
            .word fase0, fase1, ...            ; datos de cada fase
    fase:   n bytes del plano 0 y n del plano 1

Los tiles animados son seguidos (tile, tile + 1, ...) y no cruzan una página
de 256 bytes de la VRAM de patrones. Las fases repetidas comparten datos.
"""


def planos(filas):
    """Filas de '0123' (o '.') -> plano 0 y plano 1."""
    return [sum(((int(c.replace(".", "0")) >> p) & 1) << (7 - k) for k, c in enumerate(f))
            for p in (0, 1) for f in filas]


def estructura(nombre, tile, fases, frames):
    """fases: lista de fases; cada una, las filas de sus tiles seguidas
    (8 filas por tile). Devuelve las líneas de ensamblador."""
    n = len(fases[0])
    assert all(len(f) == n for f in fases)
    assert len(fases) & (len(fases) - 1) == 0, "fases: potencia de 2"
    assert (tile * 8) % 256 + n <= 256, "cruza una página de la VRAM"
    datos, refs = [], []
    for f in fases:
        d = tuple(planos(f))
        if d not in datos:
            datos.append(d)
        refs.append("%s_%d" % (nombre, datos.index(d)))
    out = ["%s:" % nombre, "    .byte %d, %d, %d, %d" % (tile, n, len(fases), frames),
           "    .word " + ", ".join(refs)]
    for k, d in enumerate(datos):
        out.append("%s_%d:" % (nombre, k))
        for i in range(0, len(d), 16):
            out.append("    .byte " + ",".join("$%02X" % x for x in d[i:i + 16]))
    return out


def binario(tile, fases, frames, base):
    """La misma estructura en binario, para cargarla de la SD en la dirección
    base (las palabras de las fases son direcciones absolutas)."""
    n = len(fases[0])
    assert len(fases) & (len(fases) - 1) == 0
    assert (tile * 8) % 256 + n <= 256
    datos, refs = [], []
    for f in fases:
        d = bytes(planos(f))
        if d not in datos:
            datos.append(d)
        refs.append(datos.index(d))
    cab = 4 + 2 * len(fases)
    dirs = []
    pos = base + cab
    for d in datos:
        dirs.append(pos)
        pos += len(d)
    out = bytes([tile, n, len(fases), frames])
    for r in refs:
        out += bytes([dirs[r] & 255, dirs[r] >> 8])
    return out + b"".join(datos)
