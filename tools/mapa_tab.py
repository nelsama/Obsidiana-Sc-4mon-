"""La tabla de un mapa de mundo (2 y 3) para src/menu.s: MAPn.TAB, en el almacén.

Se copia a NIVEL ($5A90; el mapa del nivel, que durante el mapa del mundo no se usa) y menu.s
la lee con direcciones fijas (MB_* en src/hardware.s). Disposición (desplazamientos):
    0  tramo_ini     5 bytes (3 * celda de inicio de cada tramo; el último, el total), 8 reservados
    8  nodos_fila    5
    13 nodos_col     5
    18 nombres_lo    5
    23 nombres_hi    5
    28 tiles de los nodos: superado, abierto y cerrado
    32 celdas del camino: fila, columna, tile (como mucho 85)
       y tras ellas, los nombres (texto terminado en 0)
"""
NIVEL = 0x5A90
MAX_CELDAS = 85


def escribe(ruta, tramos, nodos, nombres, tm):
    """tramos: listas de (fila, col, índice de tile); nodos: (fila, col) x 5; nombres: 5 textos;
    tm: (superado, abierto, cerrado)."""
    assert len(nodos) == 5 and len(nombres) == 5 and len(tramos) == 4
    celdas = [c for t in tramos for c in t]
    assert len(celdas) <= MAX_CELDAS, len(celdas)
    ini, n = [], 0
    for t in tramos:
        ini.append(3 * n)
        n += len(t)
    ini.append(3 * n)
    b = bytearray(32 + 3 * n)
    for k, v in enumerate(ini):
        b[k] = v
    for k, (f, c) in enumerate(nodos):
        b[8 + k], b[13 + k] = f, c
    b[28:31] = bytes(tm)
    for k, (f, c, t) in enumerate(celdas):
        b[32 + 3 * k:35 + 3 * k] = bytes((f, c, t))
    for k, nom in enumerate(nombres):
        d = NIVEL + len(b)
        b[18 + k], b[23 + k] = d & 255, d >> 8
        b += nom.encode("ascii") + b"\0"
    assert len(b) <= 512, len(b)
    open(ruta, "wb").write(bytes(b))
    return len(b)
