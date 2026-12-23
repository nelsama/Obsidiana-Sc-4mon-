"""La fase 2 del General (2026-12-22): se acerca a Yara, la carrera por la Lanza.

Uso: make SALTA2=1 INMORTAL=1   y   python tools/probar_general.py [output/salta2inmortal] [B|C]

B: Yara se queda quieta tras desviar la estocada: el General llega antes a la Lanza,
   la recoge y repite la estocada fuerte (g_f sigue en 2).
C: Yara corre a por la Lanza: sólo la coge si la toca (x < 29) y entra en la fase 3.
"""
import os
import re
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/salta2inmortal"
CUAL = sys.argv[2] if len(sys.argv) > 2 else "C"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def vars_sala():
    """Direcciones de las variables de src/sala_vars.inc (la cuenta de _v)."""
    consts = {}
    d, v = {}, 0
    for l in open("src/sala_vars.inc", encoding="utf-8"):
        l = l.split(";")[0].strip()
        m = re.match(r"(\w+)\s*=\s*(\$[0-9A-Fa-f]+|\d+)(\s*\*\s*\d+)?$", l)
        if m and m[1] != "_v":
            consts[m[1]] = int(m[2].replace("$", "0x"), 16 if m[2].startswith("$") else 10)
        m = re.match(r"_v \.set _v \+ (\w+)$", l)
        if m:
            v += consts[m[1]] if m[1] in consts else int(m[1])
            continue
        if l.startswith("_v .set VARS") or l.startswith("_v .set _v"):
            continue
        m = re.match(r"(\w+) = _v$", l)
        if m:
            d[m[1]] = v
        m = re.match(r"VARS_0 = (\$[0-9A-Fa-f]+)", l)
        if m:
            v = int(m[1].replace("$", "0x"), 16)
    return d


A = vars_sala()


def g(n, k=1):
    return int.from_bytes(emu.ram(A[n], k), "little")


def sala():
    sav = bytearray(32)
    sav[0:6] = b"OB" + bytes([1, 14, 5, 0])
    sav[31] = sum(sav[:31]) & 255
    emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
    Y.carga(DIR)
    emu.joy(["down"], 100)
    time.sleep(0.6)
    Y.vista(10)
    emu.joy(["fire"], 100)
    time.sleep(1.5)
    Y.vista(10)
    emu.joy(["fire"], 100)
    fin = time.time() + 20
    while time.time() < fin:
        t = emu.vram()["tilemap"]
        if "3-5" in "".join(chr(c) if 32 <= c < 127 else "." for c in t[1] + t[2]):
            break
        time.sleep(0.2)
    Y.vista(10)
    time.sleep(0.5)


sala()
x0 = Y.estado()["x"]
print("y de Yara en el suelo:", Y.estado()["y"], "(la altura mínima para herirlo es 114)")
print("símbolos:", {k: hex(v) for k, v in A.items() if k in ("g_e", "g_t", "g_f", "g_x", "g_ok")}, "Yara x =", x0)
dice("empieza en la fase 2", g("g_f") == 2, (g("g_f"), g("g_e")))

# 1) lejos de Yara no ataca: se acerca (estado 15) y luego espera y embiste
fin = time.time() + 40
while time.time() < fin and not (g("g_f") == 2 and g("g_e") in (4, 5, 15) and 240 <= g("g_x", 2) <= 300):
    time.sleep(0.01)                   # (a que esté en su sitio: lejos, a la derecha)
t0 = time.time()
while Y.estado()["x"] < 110 and time.time() - t0 < 10:
    emu.joy(["right"], 100)
emu.joy_release()
print("Yara parada en x =", Y.estado()["x"], "General:", g("g_x", 2), "estado", g("g_e"))
vistos, ult = [], None
fin = time.time() + 12
while time.time() < fin:
    e = g("g_e")
    if e != ult:
        vistos.append((e, g("g_x", 2), Y.estado()["x"], g("g_t")))
        ult = e
    if e == 6 and g("g_t") >= 56:
        break
    time.sleep(0.02)
print("estados (estado, x del General, x de Yara, t):", vistos)
dice("se acerca antes de atacar", any(v[0] == 15 for v in vistos), vistos[:3])

# 2) desvía la estocada (fire cara a él)
emu.joy(["right"], 60)
desv = False
fin = time.time() + 6
while time.time() < fin:
    if g("g_e") in (7, 8):
        desv = True
        break
    if g("g_e") == 6 and g("g_t") >= 52:
        emu.joy(["fire"], 40)
    time.sleep(0.02)
dice("desvía la estocada", desv, g("g_e"))
emu.joy_release()

if CUAL == "B":
    # Yara quieta: el General la gana
    seq, ult = [], None
    fin = time.time() + 14
    while time.time() < fin:
        e = (g("g_e"), g("g_f"))
        if e != ult:
            seq.append((e, g("g_x", 2)))
            ult = e
        if g("g_e") in (4, 5) and g("g_f") == 2 and any(s[0][0] == 8 for s in seq):
            break
        time.sleep(0.02)
    print(seq)
    dice("el General recoge la Lanza y repite (fase 2)", any(s[0][0] == 8 for s in seq) and seq[-1][0][1] == 2 and seq[-1][0][0] in (4, 5), seq[-3:])
else:
    # Yara corre a la Lanza
    emu.joy(["left"], 0)
    xs = None
    fin = time.time() + 15
    while time.time() < fin:
        e = Y.estado()
        if g("g_f") == 3:
            xs = e["x"]
            break
        if int(time.time() * 5) % 2 == 0:
            print("  Yara x", e["x"], "suelo", e["suelo"], "| General", g("g_x", 2), "estado", g("g_e"), "g_f", g("g_f"), flush=True)
        if e["suelo"] and e["x"] < 200 and e["x"] > 60 and (e["x"] // 8) % 9 == 0:
            pass
        time.sleep(0.02)
    emu.joy_release()
    dice("la coge y pasa a la fase 3", xs is not None, xs)
    dice("sólo si la toca (x < 36: ~29 más lo que se mueve entre dos lecturas)", xs is not None and xs < 36, xs)

sys.exit(not bien)

