"""Título y mapa del mundo (fase 7a, src/menu.s).

Uso: python tools/probar_menu.py output

- Juego normal: título con NUEVA PARTIDA y SALIR, cursor; mapa
  con el 1-1 abierto y el resto cerrado; no se pasa a un nivel cerrado; FIRE
  entra en el 1-1; SALIR reinicia (con autoarranque).
- Variante FANTASMA=1 REAL=1 (output/realfantasma): al superar el 1-1 vuelve
  al mapa con el 1-1 superado y el 1-2 abierto y elegido.
"""
import re
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
TM = {}
for l in open("build/menu.inc"):
    m = re.match(r"TM_NODO_(\w+) = (\d+)", l)
    if m:
        TM[m[1]] = int(m[2])
NODOS = [(22, 3), (15, 10), (21, 17), (15, 30), (7, 30)]   # (tools/menu.py; el 5.º, el campamento)
_a = open("build/menu_anim.inc").read()
_ini = [int(x) // 3 for x in re.search(r"tramo_ini: \.byte ([\d,]+)", _a)[1].split(",")]
_celdas = [tuple(map(int, m)) for m in
           re.findall(r"\.byte (\d+), (\d+), (\d+)", _a.split("tramo_celdas:")[1])]
TRAMO0 = _celdas[_ini[0]:_ini[1]]


def tramo(k):
    """¿Se ve cada celda del tramo k (su tile de camino o puente)?"""
    t = emu.vram()["tilemap"]
    return [t[f][c] == tile for f, c, tile in _celdas[_ini[k]:_ini[k + 1]]]


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fila(f, vr=None):
    t = (vr or emu.vram())["tilemap"][f]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


def espera(cond, seg=6):
    fin = time.time() + seg
    while time.time() < fin:
        if cond():
            return True
        time.sleep(0.05)
    return False


def anima_de(nombre):
    """¿El hueco 0 anima ese archivo del almacén (en la PSRAM)?"""
    d = open("output/sd/OBSIDIAN.DAT", "rb").read()
    for i in range(d[0]):
        e = d[1 + 17 * i:18 + 17 * i]
        if e[:12].rstrip(b"\0") == nombre.encode():
            ps = 0x10000 + int.from_bytes(e[12:15], "little")
            return Y.v("s_on") == 1 and Y.v("s_b0") + 256 * Y.v("s_b1") + 65536 * Y.v("s_b2") == ps
    return False


def nodos():
    t = emu.vram()["tilemap"]
    inv = {v: k for k, v in TM.items()}
    return [inv.get(t[f][c], t[f][c]) for f, c in NODOS]


def pulsa(t):
    emu.joy([t], 100)
    time.sleep(0.35)
    Y.vista(10)


def pc():
    for l in emu.estado().splitlines():
        if "PC=" in l:
            return int(l.split("PC=")[1].split()[0], 16)


# ------------------------------------------------------------- título
try:                                    # sin partida guardada
    emu.http("/sdcard/delete?name=OBSIDIAN.SAV", timeout=10)
except Exception:
    pass
Y.carga(DIR)
vr = emu.vram()
dice("título: NUEVA PARTIDA y SALIR",
     "NUEVA PARTIDA" in fila(15, vr) and "SALIR" in fila(19, vr))
dice("sin partida guardada no hay CONTINUAR", "CONTINUAR" not in fila(17, vr))
dice("cursor en NUEVA PARTIDA", fila(15, vr)[12] == ">", fila(15, vr)[10:16])
pulsa("down")
dice("ABAJO: el cursor baja", fila(19)[12] == ">" and fila(15)[12] == " ")
pulsa("up")
dice("ARRIBA: vuelve", fila(15)[12] == ">")
# ------------------------------------------------------------- historia
pulsa("fire")
dice("NUEVA PARTIDA: la historia, página 1", espera(lambda: "Llegaron por el r" in fila(16)),
     fila(16).strip("."))
dice("con las llamas animadas (H1.AN1, desde la PSRAM)", anima_de("H1.AN1"))
pulsa("fire")
dice("página 2", espera(lambda: "Se llevaron la Lanza" in fila(16)), fila(16).strip("."))
pulsa("fire")
dice("página 3, con Yara", espera(lambda: "una sobreviv" in fila(16)) and
     espera(lambda: any(s["n"] < 8 for s in emu.vram()["sprites"])), fila(16).strip("."))
# ------------------------------------------------------------- mapa
pulsa("fire")
dice("FIRE: el mapa", espera(lambda: "MUNDO 1" in fila(1)), fila(1).strip("."))
time.sleep(0.3)
dice("el 1-1 abierto, los demás cerrados", nodos() == ["ABIERTO", "CERRADO", "CERRADO", "CERRADO", "CERRADO"],
     nodos())
dice("su nombre abajo", "1-1  LA SELVA" in fila(27), fila(27).strip("."))
a = emu.http("/screen.png?scale=1", timeout=30)
time.sleep(0.4)
dice("el río fluye (tiles animados del agua, no los de la liana)",
     anima_de("MAPA.AN1") and
     a != emu.http("/screen.png?scale=1", timeout=30))
dice("sin niveles superados no hay camino", tramo(0) == [False] * len(TRAMO0))
spr = [s for s in emu.vram()["sprites"] if s["n"] < 8]
dice("Yara sobre el 1-1", spr and min(s["x"] for s in spr) == 3 * 8, [(s["x"], s["y"]) for s in spr][:2])
pulsa("right")
dice("no pasa a un nivel cerrado", "1-1  LA SELVA" in fila(27), fila(27).strip("."))
pulsa("fire")
dice("FIRE: entra en el 1-1", espera(lambda: "VIDAS" in fila(1)) and fila(2)[1:10] == "SELVA 1-1",
     fila(2).strip("."))
dice("y allí se mueven las lianas", anima_de("LIANA.ANM"))
# ------------------------------------------------------------- al monitor
Y.carga(DIR)
pulsa("down")
pulsa("fire")
dice("SALIR", espera(lambda: pc() >= 0x8000, 4), "PC=%04X" % pc())
dice("con autoarranque (BOOT.INI)", "$C004 flag usuario: 0" in emu.estado())

# ------------------------------------------------------------- progreso
Y.carga(DIR + "/realfantasma")
Y.al_nivel()
emu.joy(["right"], 0)
ok = espera(lambda: Y.v("n_fin") > 0, 40)
emu.joy_release()
dice("(fantasma) llega al pórtico del 1-1", ok)
ok = espera(lambda: "MUNDO 1" in fila(1), 10)
time.sleep(0.5)
dice("superado: vuelve al mapa", ok)
dice("el 1-1 superado y el 1-2 abierto", nodos() == ["HECHO", "ABIERTO", "CERRADO", "CERRADO", "CERRADO"], nodos())
dice("el camino del 1-1 al 1-2 se dibuja", espera(lambda: all(tramo(0)), 4), tramo(0))
time.sleep(1)                           # (y Yara salta al nuevo nodo cuando acaba)
dice("y elegido el 1-2", "1-2  LAS RUINAS" in fila(27), fila(27).strip("."))
pulsa("left")
dice("IZQUIERDA: vuelve al 1-1", "1-1  LA SELVA" in fila(27), fila(27).strip("."))
pulsa("right")
pulsa("right")
dice("y no pasa del 1-2", "1-2  LAS RUINAS" in fila(27), fila(27).strip("."))

# ------------------------------------------------------------- partida guardada
ls = emu.http("/sdcard/ls", timeout=10).decode("latin-1")
dice("al superar el 1-1 se guarda OBSIDIAN.SAV (32 bytes)",
     re.search(r"OBSIDIAN\.?SAV\s+32", ls) is not None,   # (el emulador lista OBSIDIANSAV)
     [l for l in ls.splitlines() if "SAV" in l])
vidas = Y.v("y_vidas")
Y.carga(DIR + "/realfantasma")
dice("con partida guardada sale CONTINUAR", "CONTINUAR" in fila(17), fila(17).strip("."))
pulsa("down")
dice("ABAJO: el cursor en CONTINUAR", fila(17)[12] == ">")
pulsa("fire")
ok = espera(lambda: "MUNDO 1" in fila(1), 3)     # (sin historia)
time.sleep(0.5)
dice("CONTINUAR: el mapa con el 1-1 superado", ok and nodos() == ["HECHO", "ABIERTO", "CERRADO", "CERRADO", "CERRADO"],
     nodos())
dice("con su camino ya dibujado y el 1-2 elegido", all(tramo(0)) and "1-2  LAS RUINAS" in fila(27))
dice("y las vidas guardadas", Y.v("y_vidas") == vidas, (Y.v("y_vidas"), vidas))

# Con dos tramos ya hechos el mapa se colgaba (tramo pisaba el contador del
# bucle de los tramos): superar el 1-2 y volver a entrar con CONTINUAR.
pulsa("fire")
espera(lambda: "VIDAS" in fila(1))
emu.joy(["right"], 0)
espera(lambda: Y.v("n_fin") > 0, 60)
emu.joy_release()
espera(lambda: "MUNDO 1" in fila(1), 10)
time.sleep(4)
dice("superado el 1-2: el 1-3 elegido", "1-3  LOS TRES SELLOS" in fila(27), fila(27).strip("."))
Y.carga(DIR + "/realfantasma")
pulsa("down")
pulsa("fire")
espera(lambda: "MUNDO 1" in fila(1), 3)
time.sleep(1)
spr = [s for s in emu.vram()["sprites"] if s["n"] < 8]
dice("CONTINUAR con dos tramos: el mapa entero, con Yara en el 1-3",
     all(tramo(0)) and all(tramo(1)) and "1-3  LOS TRES SELLOS" in fila(27) and
     spr and min(x["x"] for x in spr) == 16 * 8, (fila(27).strip("."), len(spr)))
pulsa("left")
dice("y responde a los mandos", "1-2  LAS RUINAS" in fila(27), fila(27).strip("."))
sys.exit(not bien)
