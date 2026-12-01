"""Sonido: música de la selva y efectos (contadores fx_n de sound.s y
registros del SID en /state.txt).

Uso: python tools/probar_sonido.py output
"""
import re
import sys
import time

import emu
import musica
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
PISTA = {}
for l in open("src/hardware.s", encoding="utf-8"):
    m = re.match(r"PISTA_(\w+)\s*= (\d+)", l)
    if m:
        PISTA[m[1]] = int(m[2])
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
n = Y.v("niv_num")
pista = PISTA["ALDEA" if n == 1 else "CAZADOR" if n == 5 else "VIAJE"]
dice("suena la canción del nivel", Y.v("pista") == pista, (n, Y.v("pista")))
# lo que el modelo del motor (tools/sid_motor.py) escribe en cada voz
mod, _ = musica.motor()
mod.pon_pista(pista)
modelo = [set(), set(), set()]
f = [0, 0, 0]
for _ in range(6000):
    for r, v in mod.frame():
        if r < 21 and r % 7 < 2:
            k = r // 7
            f[k] = (f[k] & 0xFF00) | v if r % 7 == 0 else (f[k] & 0xFF) | (v << 8)
            modelo[k].add(f[k])
vistas, fuera, ords = [set(), set(), set()], [], set()
for _ in range(40):
    s = sid()
    for k in range(3):
        if s[k][1] & 0xF0:
            vistas[k].add(s[k][0])
            if not any(abs(s[k][0] - m) <= 2 for m in modelo[k]):
                fuera.append((k, s[k][0]))
    ords.add(tuple(emu.ram(Y.DBG["v_ord_l"], 3)))
    time.sleep(0.06)
dice("las tres voces suenan", all(len(v) >= 2 for v in vistas), [len(v) for v in vistas])
dice("las notas son las del modelo del motor", not fuera, fuera[:5])
dice("la canción avanza", len(ords) >= 3, len(ords))
# a su ritmo: cada voz pasa un compás (16 pasos de m_fp frames) a la vez
fp = Y.v("m_fp")
o0, c0 = emu.ram(Y.DBG["v_ord_l"], 3), emu.ciclos()
time.sleep(4)
o1, c1 = emu.ram(Y.DBG["v_ord_l"], 3), emu.ciclos()
esperados = (c1 - c0) / (3375000 / 60) / (16 * fp)
compases = [((o1[k] - o0[k]) & 0xFF) // 2 for k in range(3)]
dice("las tres voces van al ritmo de la canción",
     all(abs(c - esperados) <= 1.1 for c in compases), (compases, round(esperados, 1)))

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
