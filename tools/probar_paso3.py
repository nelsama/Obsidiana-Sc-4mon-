"""Del mundo 2 al 3-1, al 3-2 y al 3-3 en el juego normal (make).

Uso: python tools/probar_paso3.py output

Con una partida guardada con el 2-5 superado, CONTINUAR entra al 3-1; al
cruzar su pórtico se guarda el progreso (11) y se entra al 3-2; al cruzar el
suyo, 12 y al 3-3; y al cruzar el de éste, 13 y de vuelta al título.
"""
import os
import shutil
import sys
import time

import almacen
import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
TMP = "build/paso3"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def fila(n):
    t = emu.vram()["tilemap"][n]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


def byte(n):
    return emu.ram(Y.DBG[n], 1)[0]


def partida(progreso):
    d = bytearray(32)
    d[0:6] = b"OB" + bytes([1, progreso, 3, 0])
    d[31] = sum(d[:31]) & 255
    emu.sd_escribe("OBSIDIAN.SAV", bytes(d))


# el 3-1 desde cerca del pórtico (el almacén de la prueba lleva el nivel cambiado)
shutil.rmtree(TMP, ignore_errors=True)
shutil.copytree("output/sd", TMP + "/sd")
lvl = TMP + "/sd/W3L1.LVL"
d = bytearray(open(lvl, "rb").read())
d[4:6] = 168, 9
open(lvl, "wb").write(d)
lvl = TMP + "/sd/W3L2.LVL"
d = bytearray(open(lvl, "rb").read())
d[4:6] = 168, 10
open(lvl, "wb").write(d)
lvl = TMP + "/sd/W3L3.LVL"
d = bytearray(open(lvl, "rb").read())
d[4:6] = 167, 7
open(lvl, "wb").write(d)
for a in ("obsidian.bin", "obsidian.dbg"):
    shutil.copy(DIR + "/" + a, TMP)
almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT", *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))

partida(10)                          # el 2-5 superado
Y.carga(TMP)
dice("con partida sale CONTINUAR", "CONTINUAR" in fila(17), fila(17).strip("."))
emu.joy(["down"], 150)
time.sleep(0.4)
emu.joy(["fire"], 150)
fin = time.time() + 40
while time.time() < fin and "VOLCAN 3-1" not in fila(1) + fila(2) + fila(3):
    time.sleep(0.2)
dice("CONTINUAR entra al 3-1", "VOLCAN 3-1" in fila(1) + fila(2) + fila(3), (fila(1).strip("."), fila(2).strip(".")))
time.sleep(1)
Y.hasta(lambda e: e["suelo"], 8)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 172 * 16 + 4, 8)
emu.joy_release()
fin = time.time() + 25
while time.time() < fin and byte("progreso") != 11:
    time.sleep(0.2)
dice("superado: progreso 11", byte("progreso") == 11, byte("progreso"))
fin = time.time() + 40
while time.time() < fin and "VOLCAN 3-2" not in fila(1) + fila(2) + fila(3):
    time.sleep(0.2)
dice("y entra al 3-2", "VOLCAN 3-2" in fila(1) + fila(2) + fila(3), (fila(1).strip("."), fila(2).strip(".")))
time.sleep(1)
Y.hasta(lambda e: e["suelo"], 8)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 172 * 16 + 4, 8)
emu.joy_release()
fin = time.time() + 25
while time.time() < fin and byte("progreso") != 12:
    time.sleep(0.2)
dice("superado: progreso 12", byte("progreso") == 12, byte("progreso"))
fin = time.time() + 40
while time.time() < fin and "VOLCAN 3-3" not in fila(1) + fila(2) + fila(3):
    time.sleep(0.2)
dice("y entra al 3-3", "VOLCAN 3-3" in fila(1) + fila(2) + fila(3), (fila(1).strip("."), fila(2).strip(".")))
time.sleep(1)
Y.hasta(lambda e: e["suelo"], 8)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 176 * 16 + 4, 10)
emu.joy_release()
fin = time.time() + 25
while time.time() < fin and byte("progreso") != 13:
    time.sleep(0.2)
dice("superado: progreso 13", byte("progreso") == 13, byte("progreso"))
time.sleep(2)
dice("y de vuelta en el título", "NUEVA PARTIDA" in fila(15) or "CONTINUAR" in fila(17), (fila(15).strip("."), fila(17).strip(".")))
sys.exit(0 if bien else 1)
