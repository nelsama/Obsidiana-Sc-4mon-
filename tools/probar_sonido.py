"""Sonido: música de la selva y efectos (contadores fx_n de sound.s y
registros del SID en /state.txt).

Uso: python tools/probar_sonido.py output
"""
import re
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
FX = {}
for l in open("src/hardware.s", encoding="utf-8"):
    m = re.match(r"FX_(\w+)\s*= (\d+)", l)
    if m:
        FX[m[1]] = int(m[2])


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def fx(n):
    return emu.ram(Y.DBG["fx_n"] + FX[n], 1)[0]


def sid():
    """Frecuencia y control de las 3 voces."""
    r = []
    for l in emu.estado().splitlines():
        m = re.search(r"voz (\d): freq=\s*(\d+).*ctrl=(\w\w)", l)
        if m:
            r.append((int(m[2]), int(m[3], 16)))
    return r


def espera(cond, seg, paso=0.05):
    fin = time.time() + seg
    while time.time() < fin:
        r = cond()
        if r:
            return r
        time.sleep(paso)
    return None


def pulsa(teclas, seg=0.15):
    emu.joy(teclas, 0)
    time.sleep(seg)
    emu.joy_release()
    time.sleep(0.25)


# ------------------------------------------------ música (sin enemigos)
Y.carga(DIR + "/sinenemigos")
dice("suena la pista de la selva", Y.v("pista") == 0, Y.v("pista"))
notas, pasos = set(), set()
for _ in range(25):
    s = sid()
    notas.add(s[2][0])
    pasos.add(Y.v("m_paso"))
    time.sleep(0.07)
dice("la melodía cambia de nota", len(notas) >= 4, sorted(notas))
dice("la pista avanza", len(pasos) >= 8, len(pasos))

# ------------------------------------------------ efectos de Yara
pulsa(["up"])
dice("salto", fx("SALTO") == 1, fx("SALTO"))
time.sleep(0.8)
pulsa(["fire"])
dice("estocada", fx("ESTOCADA") == 1, fx("ESTOCADA"))
time.sleep(0.4)
pulsa(["down", "fire"])
dice("lanzar", fx("LANZAR") == 1, fx("LANZAR"))
time.sleep(0.4)
pulsa(["down", "fire"])                 # recuperarla
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 13 * 16, 6)
emu.joy_release()
time.sleep(0.3)
dice("un sonido por jade", fx("JADE") == 3, fx("JADE"))
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 28 * 16 - 4, 8)
emu.joy_release()
time.sleep(0.3)
dice("altar", fx("ALTAR") == 1, fx("ALTAR"))
emu.joy(["right"], 0)
espera(lambda: Y.estado()["y"] > 170, 6)
emu.joy_release()
time.sleep(0.2)
dice("caer al pozo", fx("MUERE") == 1, fx("MUERE"))
dice("el altar no vuelve a sonar", fx("ALTAR") == 1, fx("ALTAR"))

# ------------------------------------------------ enemigos
Y.carga(DIR + "/prueba")
e = espera(lambda: Y.v("y_vida") < 4, 15, 0.1)
dice("el soldado ataca con sonido", fx("ESPADA") >= 1, fx("ESPADA"))
dice("herida", e is not None and fx("HERIDA") >= 1, fx("HERIDA"))
# pelear: estocadas hacia el soldado hasta vencerlo
for _ in range(12):
    pulsa(["fire"], 0.08)
dice("golpes al enemigo", fx("EN_HERIDO") + fx("EN_MUERE") >= 1,
     (fx("EN_HERIDO"), fx("EN_MUERE")))
us = Y.v("us_cpu_max", 2)
dice("CPU con sonido", us < 8000, "%d µs" % us)
sys.exit(not bien)
