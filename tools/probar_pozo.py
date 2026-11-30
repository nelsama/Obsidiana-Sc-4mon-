"""Un enemigo sin suelo cae (actors.s, sin_suelo y cae).

Uso: python tools/probar_pozo.py output

Antes el perro que saltaba hacia Yara por encima de un pozo «aterrizaba» a
la altura de la que salió y se quedaba flotando (lo vio el usuario en el
1-3). Con la variante FANTASMA=1 REAL=1 y una partida guardada: el 1-3, Yara
al otro lado del pozo de las columnas 34-36 y el perro (col 26) salta hacia
ella; debe caer al pozo (estado A_CAE) y desaparecer.
"""
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
T_PERRO, A_CAE = 2, 6


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fila(f):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in emu.vram()["tilemap"][f])


sav = bytearray(32)
sav[0:6] = b"OB" + bytes([1, 3, 5, 0])
sav[31] = sum(sav[:31]) & 255
emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
Y.carga(DIR + "/realfantasma")
for t in ("down", "fire"):
    emu.joy([t], 100)
    time.sleep(0.6)
time.sleep(1.2)
emu.joy(["left"], 100)
time.sleep(0.8)
dice("el mapa con el 1-3 elegido", "1-3" in fila(27), fila(27).strip("."))
emu.joy(["fire"], 100)
fin = time.time() + 8
while time.time() < fin and "VIDAS" not in fila(1):
    time.sleep(0.1)
time.sleep(0.5)
Y.ir_a(38 * 16 + 4, seg=30)


def perros():
    t, e, y = (list(emu.ram(Y.DBG[n], 8)) for n in ("a_tipo", "a_est", "a_y"))
    return [(e[k], y[k]) for k in range(8) if t[k] == T_PERRO]


# el perro de la col 26 en la lista del nivel (ordenada por columna, como
# la escribe tools/nivel.py)
g = [l.rstrip() for l in open("niveles/w1l3.txt", encoding="utf-8")
     if l.strip() and not l.startswith(";")]
lista = sorted(((c, r) for r in range(13) for c in range(len(g[0])) if g[r][c] in "spa"),
               key=lambda e: e[0])
k = lista.index((26, 10))
assert g[10][26] == "p"
fin = time.time() + 10
while time.time() < fin and emu.ram(Y.DBG["l_flag"] + k, 1)[0] != 2:
    time.sleep(0.05)
dice("el perro salta hacia Yara y cae al pozo (Yara, fantasma, no ataca: muerto = caído)",
     emu.ram(Y.DBG["l_flag"] + k, 1)[0] == 2, emu.ram(Y.DBG["l_flag"] + k, 1)[0])
dice("y no queda ningún perro flotando", not perros(), perros())
sys.exit(not bien)
