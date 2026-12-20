"""El almacén: todos los datos del juego en un solo archivo, OBSIDIAN.DAT, que
el juego copia entero a la PSRAM al arrancar (carga.s, fase PSRAM P2).

Uso: python tools/almacen.py output/sd [salida.DAT [W2.OVL [W2.OVT]]]
(W2.OVL y W2.OVT los escribe ld65 junto al .BIN y depende de cada compilación: por eso
 se añade aquí y las variantes de prueba escriben su propio .DAT.)

Junta los archivos de output/sd (salvo OBSIDIAN.BIN, OBSIDIAN.DAT y las
partidas .SAV). Formato:
    1 byte   cuántos archivos (n, máx. 255)
    n x 17   nombre (12 bytes, relleno con 0), desplazamiento desde el
             principio del .DAT (3 bytes) y tamaño (2 bytes)
    los datos, uno tras otro
CARGA.CHR (la pantalla de carga) va el primero: tiene que llegar entero en el
primer trozo de 4 KB que carga.s copia a la PSRAM.
carga.s busca el nombre en ese directorio (por el puerto de la PSRAM) y copia
el archivo a la RAM: la SD sólo se lee una vez.
"""
import os
import sys

FUERA = {"OBSIDIAN.BIN", "OBSIDIAN.DAT"}
ENTRADA = 17
PRIMERO = "CARGA.CHR"
TROZO = 4096


def main(carpeta, salida=None, *ovls):
    nombres = sorted(n for n in os.listdir(carpeta)
                     if n.upper() not in FUERA and not n.upper().endswith(".SAV")
                     and os.path.isfile(os.path.join(carpeta, n)))
    nombres.sort(key=lambda n: n.upper() != PRIMERO)      # (sort es estable)
    datos = [open(os.path.join(carpeta, n), "rb").read() for n in nombres]
    for n, ovl in zip(("W2.OVL", "W2.OVT", "W31.OVL", "W32.OVL", "W33.OVL", "W1J.OVL", "W34.OVL", "W35.OVL", "W36.OVL", "W2F.OVL", "W3G.OVL"), ovls):     # los módulos de los mundos 2 y 3 (de esta compilación)
        nombres.append(n)
        datos.append(open(ovl, "rb").read())
    assert len(nombres) <= 255, len(nombres)
    pos = 1 + ENTRADA * len(nombres)
    cab, cuerpo = bytearray([len(nombres)]), bytearray()
    for n, d in zip(nombres, datos):
        b = n.upper().encode("ascii")
        assert len(b) <= 11, n                  # (con su 0 final caben 12)
        assert len(d) < 65536, n
        cab += b.ljust(12, b"\0")
        cab += (pos + len(cuerpo)).to_bytes(3, "little") + len(d).to_bytes(2, "little")
        cuerpo += d
    todo = bytes(cab + cuerpo)
    if nombres and nombres[0].upper() == PRIMERO:
        assert len(cab) + len(datos[0]) <= TROZO, "CARGA.CHR no llega en el primer trozo"
    ruta = salida or os.path.join(carpeta, "OBSIDIAN.DAT")
    viejo = open(ruta, "rb").read() if os.path.exists(ruta) else None
    if viejo != todo:                           # (no tocarlo si no cambia)
        open(ruta, "wb").write(todo)
    print("OBSIDIAN.DAT: %d archivos, %d bytes" % (len(nombres), len(todo)))


if __name__ == "__main__":
    main(*sys.argv[1:])
