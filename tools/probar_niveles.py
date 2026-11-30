"""Los niveles del mundo 1 (niveles/w1l*.txt): reglas de diseño, y que el
juego normal carga el 1-1.

Uso: python tools/probar_niveles.py output

Reglas (física de player.s: salto de ~49 px, ~64 px de alcance corriendo):
- pozos de 3 columnas como mucho, salvo con una liana útil encima (el agua
  es un pozo: los tablones de un puente y los troncos se pisan);
- las lianas de adorno no se alcanzan (acaban en la fila 4 o más arriba); las
  útiles bajan a la fila 6 y tienen un escalón (fila 9) 2 o 3 columnas antes;
- ninguna plataforma suelta a 3 filas del suelo (no se llega saltando);
- lo que corta el suelo es un pilar de 4 (se pasa con la lanza) o una puerta;
- 4 enemigos por pantalla (20 columnas) como mucho, por los 12 sprites por
  línea;
- cada puerta tiene su sello en el nivel, antes que ella;
- el pórtico al final (el nivel del jefe no tiene: se sale al vencerlo).
"""
import glob
import os
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
PUERTA_DE = {"7": "1", "8": "2", "9": "3"}


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def revisa(ruta):
    nom = os.path.basename(ruta)[:-4].upper()
    g = [l.rstrip("\n") for l in open(ruta, encoding="utf-8")
         if l.strip() and not l.startswith(";")]
    W = len(g[0])
    col = lambda c: "".join(f[c] for f in g)
    print("--", nom, W, "columnas")

    pozos, c = [], 0
    while c < W:
        if g[11][c] in ".~":
            a = c
            while c < W and g[11][c] in ".~":
                c += 1
            pozos.append((a, c - a))
        c += 1
    util = lambda c: g[6][c] == "l"
    dice(nom + ": pozos de 3 o con liana útil encima",
         all(n <= 3 or any(util(c) for c in range(a, a + n)) for a, n in pozos), pozos)
    dice(nom + ": las lianas de adorno no se alcanzan",
         all(g[5][c] != "l" or g[6][c] == "l" for c in range(W)))
    utiles = [c for c in range(W) if util(c)]
    dice(nom + ": cada liana útil con escalón delante",
         all(g[9][c - 2] == "R" or g[9][c - 3] == "R" for c in utiles), utiles)
    altas = [(c, r) for c in range(W) for r in range(13) if g[r][c] == "R"
             and r == 8 and g[9][c] != "R" and g[10][c] != "R"]
    dice(nom + ": ninguna plataforma suelta a 3 filas del suelo", not altas, altas)
    muros = [c for c in range(W) if g[10][c] == "R"]
    dice(nom + ": lo que corta el suelo son pilares de 4",
         all(col(c)[7:11] == "RRRR" for c in muros), muros)
    enem = [c for r in range(13) for c in range(W) if g[r][c] in "spa"]
    peor = max(sum(1 for c in enem if x <= c < x + 20) for x in range(W - 19))
    dice(nom + ": no más de 4 enemigos por pantalla", peor <= 4, (len(enem), peor))
    puertas = sorted({(c, g[r][c]) for r in range(13) for c in range(W) if g[r][c] in PUERTA_DE})
    sellos = {g[r][c]: c for r in range(13) for c in range(W) if g[r][c] in "123"}
    dice(nom + ": cada puerta con su sello antes",
         all(PUERTA_DE[p] in sellos and sellos[PUERTA_DE[p]] < c for c, p in puertas),
         (puertas, sellos))
    altura = all(col(c).count(p) == 3 and p * 3 in col(c) for c, p in puertas)
    dice(nom + ": puertas de 3 de alto", altura)
    e = [c for c in range(W) if g[10][c] == "E"]
    jefe = any("c" in f for f in g)
    dice(nom + ": el pórtico al final" + (" (o el jefe, sin pórtico)" if jefe else ""),
         (not e and jefe) or (e and e[-1] >= W - 5), e)
    return W, len(enem)


niveles = sorted(glob.glob("niveles/w1l*.txt"))
dice("hay 5 niveles en el mundo 1 (el 5.º, el campamento del jefe)", len(niveles) >= 5, niveles)
datos = [revisa(r) for r in niveles]

Y.carga(DIR)
Y.al_nivel()                            # título -> mapa -> 1-1
W, n = datos[0]
fin = time.time() + 5                   # (la RAM no se borra: esperar a que
while time.time() < fin and Y.v("niv_ancho") != W:   # acabe la carga)
    time.sleep(0.1)
time.sleep(0.3)
dice("el juego normal carga el 1-1", Y.v("niv_ancho") == W, Y.v("niv_ancho"))
dice("con todos sus enemigos", emu.ram(memoria.ACT_LISTA, 1)[0] == n, (emu.ram(memoria.ACT_LISTA, 1)[0], n))
sys.exit(not bien)
