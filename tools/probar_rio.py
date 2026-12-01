"""El río del 1-4 (tools/rio.py, objetos.s): agua, puente y troncos.

Uso: python tools/probar_rio.py output

Con la variante SIN_ENEMIGOS=1 REAL=1 (el juego de verdad, sin enemigos y
con el medidor de tiempos), una partida guardada con el 1-3 superado y
CONTINUAR -> mapa -> 1-4:
- el 1-4 se carga con su W1L4.CHR (tiles del río y la paleta f3 azul), es de
  versión 4 (con río) y su agua y sus troncos se animan;
- la barandilla del primer puente está en la VRAM, sobre los tablones;
- de pie en el puente Yara va detrás del fondo (SPR_PRIO en sus sprites);
  en la orilla, delante;
- al caer al agua por el hueco se hunde por detrás del agua y pierde una
  vida;
- al pisar un tronco éste se hunde (metatiles hundidos 1-4 px: baja a 4 y
  sube a 2) y Yara se dibuja más abajo; al dejarlo vuelve a flotar;
- el volcado del VBLANK sigue holgado.
"""
import json
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
V = DIR + "/realsinenemigos"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fila(f):
    t = emu.vram()["tilemap"][f]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


def espera(cond, seg=6):
    fin = time.time() + seg
    while time.time() < fin:
        if cond():
            return True
        time.sleep(0.05)
    return False


def pulsa(t):
    emu.joy([t], 100)
    time.sleep(0.5)


def mt_en(c, r):
    """Metatile de la columna c, fila r (RAM del nivel)."""
    return emu.ram(Y.DBG["NIVEL"] + c * 13 + r, 1)[0] if "NIVEL" in Y.DBG else None


INC = {}
for l in open("build/nivel.inc"):
    p = l.split()
    if len(p) == 3 and p[1] == "=" and p[0].startswith("MT_"):
        INC[p[0]] = int(p[2])
RIO = json.load(open("build/rio.json"))
RIO_T = {m[0]: m[1] for m in RIO["metatiles"]}

# --- partida guardada con el 1-3 superado: el 1-4 abierto
sav = bytearray(32)
sav[0:6] = b"OB" + bytes([1, 3, 5, 0])
sav[31] = sum(sav[:31]) & 255
emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
Y.carga(V)
pulsa("down")
pulsa("fire")
espera(lambda: "MUNDO 1" in fila(1), 4)
time.sleep(1)
dice("el mapa con el 1-4 elegido", "1-4" in fila(27), fila(27).strip("."))
pulsa("fire")
dice("entra en el 1-4", espera(lambda: "VIDAS" in fila(1), 8), fila(1).strip("."))
time.sleep(0.5)
W = len([l for l in open("niveles/w1l4.txt", encoding="utf-8")
         if l.strip() and not l.startswith(";")][0].rstrip())
dice("de %d columnas" % W, Y.v("niv_ancho") == W, Y.v("niv_ancho"))
dice("con río (versión 4)", Y.v("o_rio") == 1, Y.v("o_rio"))
dice("agua, troncos y lianas animados (3 huecos)", all(emu.ram(Y.DBG["s_on"], 3)),
     list(emu.ram(Y.DBG["s_on"], 3)))
TM = emu.vram()["tilemap"]
dice("la barandilla del primer puente en la VRAM (col 24, filas 9-10)",
     all(TM[3 + 2 * r + k][48] == t for r, k, t in ((9, 1, RIO_T["BAR9_R1"][2]), (10, 0, RIO_T["BAR10_R1"][0]))),
     [TM[3 + 2 * r + k][48] for r in (9, 10) for k in (0, 1)])


def salta(ms=450):
    emu.joy(["right", "fire2"], 0)
    time.sleep(ms / 1000)
    emu.joy(["right"], 0)
    Y.hasta(lambda e: e["suelo"], 3)
    emu.joy_release()
    time.sleep(0.3)
    return Y.estado()


def corre_salta(x_borde, ms=450):
    emu.joy(["right"], 0)
    Y.hasta(lambda e: e["x"] >= x_borde, 15, 0.005)
    return salta(ms)


def prio_yara():
    return {s["flags"] & 0x20 for s in emu.vram()["sprites"] if s["n"] < 8}


# --- en la orilla, delante; de pie en el puente, detrás de la barandilla
Y.ir_a(18 * 16)
dice("en la orilla Yara va delante del fondo", Y.v("y_prio") == 0 and prio_yara() == {0}, prio_yara())
Y.ir_a(26 * 16)
time.sleep(0.2)
dice("de pie en el puente, detrás (SPR_PRIO en sus 8 sprites)",
     Y.v("y_prio") == 0x20 and prio_yara() == {0x20}, prio_yara())

# --- el hueco: cae al agua, se hunde por detrás y pierde una vida
v0 = Y.v("y_vidas")
emu.joy(["right"], 0)
detras, fin = False, time.time() + 6
while time.time() < fin and Y.v("y_vidas") == v0:
    e = Y.estado()
    if e["y"] > 144 and Y.v("y_prio") == 0x20:     # (los pies en el agua: y >= 145)
        detras = True
emu.joy_release()
dice("al caer al agua se hunde por detrás", detras)
dice("y pierde una vida", Y.v("y_vidas") == v0 - 1, (v0, Y.v("y_vidas")))
time.sleep(1.5)

# --- salta el hueco, cruza la isla (sube a las ruinas) y salta a un tronco
Y.ir_a(484)
e = salta(500)
dice("salta el hueco del puente", e["x"] >= 34 * 16 and e["y"] == 144, e)
Y.ir_a(900)                              # (se para contra las ruinas)
salta(500)
Y.ir_a(930)
e = corre_salta(985)
time.sleep(0.2)
dice("sobre el primer tronco (col 66)", Y.v("t_col") == 66, (Y.v("t_col"), e["x"]))
dice("hundido: el metatile de 2 px y Yara 2 px más abajo",
     emu.ram(memoria.NIVEL + 66 * 13 + 11, 1)[0] == INC["MT_TRONCO2_I"] and Y.v("y_hunde") == 2,
     (emu.ram(memoria.NIVEL + 66 * 13 + 11, 2), Y.v("y_hunde")))
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 1078, 5, 0.005)
emu.joy(["right", "fire2"], 0)
seq, fin = [], time.time() + 2.5
while time.time() < fin:
    h = Y.v("y_hunde")
    if not seq or seq[-1] != h:
        seq.append(h)
    if time.time() > fin - 2.05:
        emu.joy_release()
k = len(seq) - 1 - seq[::-1].index(0)  # desde que deja el tronco (la fase de 3 px dura
#                                         8 frames: la lectura no siempre la ve)
s4 = seq[k:]
dice("al saltar al siguiente: se hunde hasta 4 y sube a 2", 4 in s4 and s4[-1] == 2, seq)
dice("en el tronco de la col 71", Y.v("t_col") == 71, Y.v("t_col"))
dice("el de antes vuelve a flotar",
     list(emu.ram(memoria.NIVEL + 66 * 13 + 11, 14)[::13]) == [INC["MT_TRONCO_I"], INC["MT_TRONCO_D"]],
     list(emu.ram(memoria.NIVEL + 66 * 13 + 11, 14)[::13]))
dice("vídeo siempre dentro del VBLANK", Y.v("tarde") == 0, Y.v("tarde"))
vbl = Y.v("us_vbl_max", 2)
dice("volcado del VBLANK bajo el objetivo (1.274 µs)", vbl <= 1274, "%d µs" % vbl)
sys.exit(not bien)
