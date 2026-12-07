"""Fase 6a: los datos se cargan de la SD (carga.s); desde la fase PSRAM P2,
todos de una vez (OBSIDIAN.DAT -> PSRAM al arrancar) y después de la PSRAM.

Uso: python tools/probar_carga.py output

- Arranca en el título y mide cuánto tarda (ciclos del emulador: el almacén
  entero, ~60 KB, en trozos de 4 KB con la pantalla de carga); FIRE lleva al mapa y FIRE al 1-1, y mide esa carga hasta
  ver el HUD (ya sin la SD).
- Si falta OBSIDIAN.DAT, la pantalla de arranque se queda con «FALTA
  OBSIDIAN.DAT» y el pulsador B vuelve al monitor.
"""
import re
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
HZ = 3375000


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fila(f):
    t = emu.vram()["tilemap"][f]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


def pc():
    for l in emu.estado().splitlines():
        if "PC=" in l:
            return int(l.split("PC=")[1].split()[0], 16)


def espera_texto(fila_, texto, seg=10):
    fin = time.time() + seg
    while time.time() < fin:
        if texto in fila(fila_):
            return True
    return False


# --- arranque: título (YARA.ANI, MENU.CHR, TITULO.PAN)
Y.DBG.clear()
for l in open(DIR + "/obsidian.dbg"):
    m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
    if l.startswith("sym") and m:
        Y.DBG[m[1]] = int(m[2], 16)
emu.joy_release()
emu.post_run(DIR + "/obsidian.bin")
fin = time.time() + 15                  # sin la pausa de espera_programa:
while time.time() < fin and not (0x0800 <= pc() < 0x8000):
    time.sleep(0.01)                    # la carga empieza en cuanto arranca
c0 = emu.ciclos()
ok = espera_texto(15, "NUEVA PARTIDA")
ms = (emu.ciclos() - c0) * 1000 // HZ
dice("arranca en el título", ok, fila(15).strip("."))
# (el arranque se cuenta desde que se ve el programa en la RAM. Con la
# pantalla de carga, 2026-12-07: 15 trozos de ~0,25 s a 17 KB/s, más el
# fundido de entrada, el destello, el fundido a negro y el del título, ~1,5 s;
# en la placa, a 23 KB/s, ~1 s menos)
dice("en menos de 6 s (el almacén, ~60 KB a la PSRAM, y la pantalla de carga)",
     ms < 6000, "%d ms" % ms)
for _ in range(4):                      # la historia (3 páginas) y el mapa
    Y.vista(10)                         # (cada cambio de pantalla lleva su fundido)
    emu.joy(["fire"], 100)
    if espera_texto(1, "MUNDO 1", 2.5):
        break
dice("FIRE: la historia y el mapa", "MUNDO 1" in fila(1), fila(1).strip("."))
Y.vista(10)
# --- entrar en el 1-1 (W1.CHR y W1L1.LVL): la carga se cuenta desde que la
# pantalla acaba de apagarse (el fundido a negro dura ~0,5 s)
fin2 = time.time() + 15
emu.joy(["fire"], 100)
while Y.v("fd_act") != 15 and time.time() < fin2:
    time.sleep(0.005)
c0 = emu.ciclos()
ok = espera_texto(1, "VIDAS")
ms = (emu.ciclos() - c0) * 1000 // HZ
dice("FIRE: el nivel, con su HUD", ok, fila(1).strip("."))
dice("carga del nivel en menos de 1 s (objetivo del plan)", ms < 1000, "%d ms" % ms)
time.sleep(0.5)
W11 = len([l for l in open("niveles/w1l1.txt", encoding="utf-8")
           if l.strip() and not l.startswith(";")][0].rstrip())
dice("el 1-1 de la SD (%d columnas, con la aldea)" % W11, Y.v("niv_ancho") == W11, Y.v("niv_ancho"))
dice("Yara en su inicio", Y.estado()["x"] == Y.v("niv_ini_c") * 16, Y.estado()["x"])

# --- falta el almacén (OBSIDIAN.DAT: se pide al arrancar)
emu.http("/sdcard/delete?name=OBSIDIAN.DAT", timeout=10)
emu._subidos.pop("OBSIDIAN.DAT", None)  # que el próximo post_run lo vuelva a subir
emu.http("/run?name=%s&addr=0800" % emu.SD_NAME, timeout=20)
emu.espera_programa()
ok = espera_texto(18, "FALTA")
txt = fila(18)
dice("sin OBSIDIAN.DAT avisa", ok and "OBSIDIAN.DAT" in txt, txt.strip("."))
dice("en la pantalla de arranque", "CARGANDO" in fila(17))
emu.http("/btn?press=b&hold=300", timeout=5)
fin = time.time() + 5
while time.time() < fin and pc() < 0x8000:
    time.sleep(0.1)
dice("con B vuelve al monitor", pc() >= 0x8000, "PC=%04X" % pc())
sys.exit(not bien)
