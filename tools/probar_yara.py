"""Fase 4: Yara. Física, colisión, salto, liana, golpe, lanza, rodar y doble
búfer de animación. Uso: python tools/probar_yara.py output
"""
import sys
import time

import emu
import yara_dbg as Y

F = {}                                         # constantes F_* del build
for l in open("build/gfx.inc"):                # (común a todas las variantes)
    if l.startswith("F_"):
        n, v = l.split("=")
        F[n.strip()] = int(v)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/sinenemigos"   # make SIN_ENEMIGOS=1
bien = True
E_NORMAL, E_TREPA, E_GOLPE, E_LANZA, E_RUEDA = range(5)


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def foto(n):
    """Captura x2. El servidor del emulador a veces corta la conexión: reintenta."""
    for _ in range(3):
        try:
            data = emu.http("/screen.png?scale=2", timeout=20)
            open("%s/capturas/%s.png" % (DIR, n), "wb").write(data)
            return
        except OSError:
            time.sleep(0.3)


def sprites():
    """Los 32 sprites por número (el emulador sólo lista los visibles)."""
    d = {s["n"]: s for s in emu.vram()["sprites"]}
    return [d.get(n, {"n": n, "x": 0, "y": 248, "tile": -1, "flags": 0}) for n in range(32)]


def salto(hold):
    y0 = Y.estado()["y"]
    emu.joy(["up"], hold)
    ys, t0 = [], time.time()
    while time.time() - t0 < 1.4:
        ys.append(Y.estado()["y"])
    return y0 - min(ys)


Y.carga(DIR)
e = Y.estado()
dice("empieza de pie en el suelo", e["suelo"] == 1 and e["y"] == 144, e)

# --- salto ---
alto, corto = salto(800), salto(60)
dice("salto largo de unos 50 px", 44 <= alto <= 54, alto)
dice("salto corto (soltar ARRIBA) más bajo", 8 <= corto < alto - 15, corto)
e = Y.hasta(lambda e: e["suelo"], 2)
dice("vuelve al suelo", e and e["y"] == 144, e)

# --- doble búfer ---
t0 = {s["tile"] for s in sprites()[:8]}
emu.joy(["right"], 400)
time.sleep(0.2)
t1 = {s["tile"] for s in sprites()[:8]}
time.sleep(0.4)
dice("los sprites usan uno de los dos búferes (0-7 / 8-15)",
     t0 in (set(range(8)), set(range(8, 16))) and t1 in (set(range(8)), set(range(8, 16))),
     (sorted(t0), sorted(t1)))

# --- golpe ---
Y.hasta(lambda e: e["suelo"] and abs(e["vx"]) < 0.1, 2)
emu.joy(["fire"], 60)
spr = None
fin = time.time() + 1
while time.time() < fin and spr is None:
    e = Y.estado()
    if e["frame"] == F["F_GOLPE2"]:
        spr = sprites()
spr = spr or sprites()
dice("FIRE: estocada", e is not None and e["est"] == E_GOLPE and e["frame"] == F["F_GOLPE2"], e and e["frame"])
dice("la lanza asoma en la estocada", spr[8]["y"] < 240 and spr[9]["y"] < 240,
     (spr[8]["x"], spr[8]["y"]))
dice("y vuelve a normal", Y.hasta(lambda e: e["est"] == E_NORMAL, 1) is not None)

# --- rodar ---
emu.http("/btn?press=a&hold=60")
e = Y.hasta(lambda e: e["est"] == E_RUEDA, 1)
dice("pulsador A: rueda", e is not None and abs(e["vx"]) == 3, e and e["vx"])
foto("f4_rueda")
dice("y se levanta", Y.hasta(lambda e: e["est"] == E_NORMAL, 2) is not None)

# --- liana (col 17, filas 2-6) ---
Y.ir_a(17 * 16 - 4)          # pecho (x + 8) dentro de la columna 17
emu.joy(["up"], 0)
e = Y.hasta(lambda e: e["est"] == E_TREPA, 2)
dice("saltando con ARRIBA se agarra a la liana", e is not None, e)
if e:
    dice("centrada en la liana", e["x"] == 17 * 16 - 4, e["x"])
    y0 = e["y"]
    time.sleep(0.5)
    e = Y.estado()
    dice("ARRIBA trepa", e["y"] < y0 and e["est"] == E_TREPA, (y0, e["y"]))
    foto("f4_liana")
    emu.joy_release()
    emu.joy(["right"], 80)
    e = Y.hasta(lambda e: e["est"] == E_NORMAL, 1)
    dice("derecha: se suelta saltando", e is not None and e["vx"] > 0, e)
emu.joy_release()
Y.hasta(lambda e: e["suelo"], 3)

# --- pozo (cols 34-36): cae y reaparece al principio ---
emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["y"] > 160, 8)
dice("cae en el pozo", e is not None, e)
e = Y.hasta(lambda e: e["x"] == 80 and e["y"] == 144, 4)
emu.joy_release()
dice("reaparece al principio", e is not None, Y.estado())

# --- saltar el pozo (cols 34-36) ---
Y.ir_a(30 * 16)
emu.joy(["right"], 0)
Y.hasta(lambda e: e["x"] >= 34 * 16 - 20, 6)
emu.joy(["right", "up"], 0)
e = Y.hasta(lambda e: e["x"] > 37 * 16 and e["suelo"], 3)
dice("salta el pozo corriendo", e is not None and e["y"] == 144, e)

# --- pilar de ruinas (col 44, filas 7-10): más alto que el salto ---
emu.joy_release()
emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["x"] >= 44 * 16 - 14 and abs(e["vx"]) < 0.01, 8)
emu.joy_release()
dice("el pilar la frena", e is not None and e["x"] == 44 * 16 - 13, e and e["x"])
alto = salto(800)
dice("y saltando no lo pasa", Y.estado()["x"] == 44 * 16 - 13, alto)
Y.hasta(lambda e: e["suelo"], 2)

# --- lanza: se clava en el pilar, se sube a ella y pasa por arriba ---
emu.joy(["down", "fire"], 80)
e = Y.hasta(lambda e: e["lanza"] == 2, 2)
dice("ABAJO + FIRE: la lanza se clava", e is not None and e["lx"] == 44 * 16 - 12,
     e and (e["lanza"], e["lx"], e["ly"]))
# (la lanza clavada dura 8 s: las capturas, que tardan ~1 s, van al final)
if e:
    top = e["ly"] + 3
    emu.joy_release()               # que ABAJO + FIRE no siga pulsado: un
    fin = time.time() + 2           # segundo FIRE con ABAJO la recuperaría
    while Y.v("joy") and time.time() < fin:
        emu.joy_release()
        time.sleep(0.05)
    time.sleep(0.2)
    emu.joy(["up"], 300)
    s_ = Y.hasta(lambda s: s["suelo"] and s["y"] == top - 32, 2)
    dice("se sube al asta clavada", s_ is not None, Y.estado())
    time.sleep(0.2)
    emu.joy(["up", "right"], 0)
    # arriba del pilar está unos 10 frames: el muestreo puede no verlo, pero
    # al otro lado sólo se llega por encima
    s_ = Y.hasta(lambda s: (s["suelo"] and s["y"] == 7 * 16 - 32) or s["x"] >= 45 * 16, 2)
    emu.joy_release()
    dice("y desde ella pasa por encima del pilar", s_ is not None, Y.estado())
    time.sleep(0.3)
    emu.joy(["down", "fire"], 80)
    dice("ABAJO + FIRE la recupera", Y.hasta(lambda e: e["lanza"] == 0, 1) is not None)
    foto("f4_pilar")             # Yara arriba del pilar
emu.joy_release()
time.sleep(0.3)

cpu = Y.v("us_cpu_max", 2)
dice("peor frame jugando bajo el 50 % (sin contar el salto de cámara al reaparecer)", cpu < 16683 // 2,
     "%d µs (%d %%)" % (cpu, cpu * 100 // 16683))

dice("vídeo siempre dentro del VBLANK", Y.v("tarde") == 0, Y.v("tarde"))
sys.exit(not bien)
