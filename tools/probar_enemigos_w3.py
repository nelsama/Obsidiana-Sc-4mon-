"""Los enemigos del 3-2: Lanceros y Forjadores (make W3=2).

Uso: python tools/probar_enemigos_w3.py output/forja

Capturas en output/forja/ene_*.png.
"""
import sys
import time

import emu
import yara_dbg as Y

exec(open("tools/probar_forja.py", encoding="utf-8").read().split("carga(1)\n")[0])


def mira(nombre, col, fila=10, seg=6.0):
    """Quieta en (col, fila) seg segundos: cuántos golpes recibe; fotos."""
    carga(col, fila, enemigos=True)
    vida, golpes, fotos = Y.v("y_vida"), 0, 0
    fin = time.time() + seg
    while time.time() < fin:
        if fotos < 6 and time.time() > fin - seg + 0.6 * fotos:
            emu.pantalla(DIR + "/ene_%s_%d.png" % (nombre, fotos))
            fotos += 1
        v = Y.v("y_vida")
        golpes += max(0, vida - v)
        vida = v
        time.sleep(0.05)
    return golpes


n = mira("forjador", 16)
dice("el Forjador (columna 22) llega y golpea", n >= 1, n)
n = mira("lancero", 34, 5)
dice("el Lancero (columna 40, en la viga) alcanza", n >= 1, n)

# a lanzazos cae (a golpes de FIRE de cara a él)
carga(17, enemigos=True)
antes = None
fin = time.time() + 14
vivos = lambda: sum(1 for t in emu.ram(Y.DBG["a_tipo"], 8) if t == 1)
habia = 0
while time.time() < fin:
    habia = max(habia, vivos())
    emu.joy(["fire"], 0)
    time.sleep(0.08)
    emu.joy_release()
    time.sleep(0.12)
    if habia and not vivos():
        break
dice("Yara lo derriba a lanzazos", habia and vivos() < habia, (habia, vivos()))

# muere a sus manos y, al reaparecer, él se vuelve a dibujar entero
carga(16, enemigos=True)
vidas, fin = Y.v("y_vidas"), time.time() + 30
while time.time() < fin and Y.v("y_vidas") == vidas:
    time.sleep(0.2)
fin = time.time() + 10
while time.time() < fin and Y.v("y_mpack"):
    time.sleep(0.1)
time.sleep(2.5)
pulsa(["right"], lambda e: e["x"] >= 30 * 16, 5)     # el siguiente entra por el lado
time.sleep(0.8)
emu.pantalla(DIR + "/ene_revive.png")
dice("muere a manos del Forjador y reaparece", Y.v("y_vidas") == vidas - 1, (vidas, Y.v("y_vidas")))

# ningún sprite se queda pegado por encima del último usado (los 40-47 no los
# apaga actors.s)
carga(39, enemigos=True)
pegados, antes, fin = [], [], time.time() + 8
while time.time() < fin:
    emu.joy(["fire"], 0)
    time.sleep(0.05)
    emu.joy_release()
    time.sleep(0.25)
    tope = max(Y.v("sl"), 40)
    ahora = [(e["n"], e["x"], e["y"], e["tile"]) for e in emu.vram()["sprites"] if e["n"] >= 40]
    pegados += [e for e in ahora if e in antes and e[0] >= tope]
    antes = ahora
dice("ningún sprite pegado", not pegados, pegados[:3])

# dos a la vez, corriendo
carga(52, enemigos=True)
t0 = Y.v("tarde")
pulsa(["right"], lambda e: e["x"] >= 66 * 16, 5)
emu.pantalla(DIR + "/ene_dos.png")
dice("sin frames tarde", Y.v("tarde") == t0, Y.v("tarde") - t0)
# en la viga andan, y ninguno cambia de lado sin parar (se veía doble)
for col in (34, 76):
    carga(col, 5, enemigos=True)
    base = Y.DBG["a_tipo"]
    largo = Y.DBG["a_izq"] - base + 8
    antes, giros, xs, t0 = {}, 0, {}, time.time()
    while time.time() - t0 < 4:
        m = emu.ram(base, largo)
        for i in range(8):
            if m[i] and m[Y.DBG["a_y"] - base + i] == 64:
                izq = m[Y.DBG["a_izq"] - base + i]
                giros += antes.get(i, izq) != izq
                antes[i] = izq
                xs.setdefault(i, set()).add(m[Y.DBG["a_xl"] - base + i])
        time.sleep(0.02)
    dice("en la viga (col %d) andan sin parpadear" % col,
         giros < 4 and any(len(v) > 1 for v in xs.values()), (giros, [len(v) for v in xs.values()]))

print("bien" if bien else "HAY FALLOS")
