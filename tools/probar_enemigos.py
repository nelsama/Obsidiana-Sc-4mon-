"""Fase 5: enemigos, combate, corazones y vidas.

Uso: python tools/probar_enemigos.py output
(usa también output/fantasma para llegar al arquero y al perro sin el pozo)
"""
import sys
import time

import emu
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
bien = True
T_SOLDADO, T_PERRO, T_ARQUERO, T_FLECHA, T_HUMO = 1, 2, 3, 4, 5
A_HERIDO, A_APUNTA = 3, 5


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def foto(n):
    for _ in range(3):
        try:
            open("%s/capturas/%s.png" % (DIR, n), "wb").write(
                emu.http("/screen.png?scale=2", timeout=20))
            return
        except OSError:
            time.sleep(0.3)


def actores():
    r = {k: emu.ram(Y.DBG[k], 8) for k in ("a_tipo", "a_est", "a_xl", "a_xh", "a_y", "a_vida", "a_ori")}
    return [dict(i=i, tipo=r["a_tipo"][i], est=r["a_est"][i], x=r["a_xl"][i] + 256 * r["a_xh"][i],
                 y=r["a_y"][i], vida=r["a_vida"][i], ori=r["a_ori"][i])
            for i in range(8) if r["a_tipo"][i]]


def flags():
    return list(emu.ram(Y.DBG["l_flag"], 6))


def espera(cond, seg, paso=0.05):
    fin = time.time() + seg
    while time.time() < fin:
        r = cond()
        if r:
            return r
        time.sleep(paso)
    return None


# ------------------------------------------------------------ juego normal
Y.carga(DIR + "/prueba")
lista = emu.ram(memoria.ACT_LISTA, 1 + 3 * 6)
dice("el nivel trae 6 enemigos", lista[0] == 6, list(lista))
a = actores()
dice("al empezar sólo está el primer soldado", [x["tipo"] for x in a] == [T_SOLDADO], a)
dice("corazones y vidas", (Y.v("y_vida"), Y.v("y_vidas")) == (4, 3))
hud = emu.vram()["tilemap"][1]
dice("el HUD muestra 4 corazones llenos", hud[1:5] == [150] * 4, hud[1:5])

# el soldado viene y la golpea
e = espera(lambda: Y.v("y_vida") < 4, 12)
dice("el soldado se acerca y la hiere", e is not None, actores())
dice("queda invulnerable un rato", Y.v("y_inv") > 0, Y.v("y_inv"))
time.sleep(0.3)
dice("el HUD pierde un corazón", emu.vram()["tilemap"][1][1:5] == [150, 150, 150, 151],
     emu.vram()["tilemap"][1][1:5])
foto("f5_herida")

# estocadas hasta matarlo
heridos, fin = set(), time.time() + 10
while time.time() < fin:
    a = [x for x in actores() if x["ori"] == 0 or x["tipo"] == T_HUMO]
    if not a or a[0]["tipo"] == T_HUMO:
        break
    s = a[0]
    heridos.add(s["vida"])
    lado = "right" if s["x"] > Y.v("y_wx", 2) else "left"
    emu.joy([lado], 40)
    time.sleep(0.08)
    emu.joy(["fire"], 60)
    time.sleep(0.25)
dice("la estocada lo hiere (le baja la vida de 2 a 1)", 1 in heridos, heridos)
h = espera(lambda: [x for x in actores() if x["tipo"] == T_HUMO], 2, 0.02)
dice("al segundo golpe muere en humo", h is not None or flags()[0] == 2, actores())
espera(lambda: not [x for x in actores() if x["tipo"] == T_HUMO], 3)
dice("y queda muerto en la lista", flags()[0] == 2, flags())

# (si el muestreo no llegó a ver la vida en 1, al menos tuvo que morir)
# muerto en la lista: sigue muerto si sólo pierde una vida; revive si se
# acaba la partida
emu.joy_release()
vidas0 = Y.v("y_vidas")
emu.joy(["right"], 0)
e = espera(lambda: Y.v("y_vidas") != vidas0, 30, 0.2)
emu.joy_release()
v1 = Y.v("y_vidas")
if v1 < vidas0:
    dice("tras perder una vida, el muerto sigue muerto", flags()[0] == 2, (vidas0, v1, flags()))
else:                                   # (revive al recargar el nivel de la SD)
    espera(lambda: flags()[0] in (0, 1), 4, 0.1)
    dice("tras el fin de partida, el muerto revive", flags()[0] in (0, 1), (vidas0, v1, flags()))

# partida limpia: sin corazones o en un pozo pierde una vida y reaparece
cpu = Y.v("us_cpu_max", 2)
Y.carga(DIR + "/prueba")
emu.joy(["right"], 0)
e = espera(lambda: Y.v("y_vidas") < 3, 30, 0.2)
emu.joy_release()
dice("pierde una vida", e is not None, (Y.v("y_vidas"), Y.v("y_vida")))
def en_reaparicion():
    x = Y.v("y_resp_c") * 16
    return abs(Y.estado()["x"] - x) <= 32 and Y.v("y_vida") == 4
e = espera(en_reaparicion, 4)
dice("reaparece en el inicio o en el último altar, con 4 corazones", e is not None,
     (Y.v("y_resp_c"), Y.estado()))
time.sleep(0.3)
dice("el HUD muestra las vidas", emu.vram()["texto"][1][20] == str(Y.v("y_vidas")), emu.vram()["texto"][1])
cpu = max(cpu, Y.v("us_cpu_max", 2))
dice("peor frame bajo el 50 %", cpu < 16683 // 2, "%d µs (%d %%)" % (cpu, cpu * 100 // 16683))
dice("vídeo siempre dentro del VBLANK", Y.v("tarde") == 0, Y.v("tarde"))

# ------------------------------------------------------------ arquero y perro
Y.carga(DIR + "/fantasma")
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 58 * 16 - 150, 15, 0.1)
emu.joy_release()
v0 = 4
vistos = set()
def mira():
    for x in actores():
        if x["tipo"] == T_ARQUERO and x["est"] == A_APUNTA:
            vistos.add("apunta")
        if x["tipo"] == T_FLECHA:
            vistos.add("flecha")
    return "flecha" in vistos
def mira2():
    mira()
    return "flecha" in vistos or Y.v("y_vida") < v0
espera(mira2, 6, 0.02)
dice("el arquero apunta", "apunta" in vistos, vistos)
dice("la flecha la hiere", espera(lambda: Y.v("y_vida") < v0, 4) is not None, (vistos, Y.v("y_vida")))
foto("f5_flecha")
emu.joy(["right"], 0)
espera(lambda: Y.estado()["x"] >= 63 * 16 - 150, 10, 0.1)
emu.joy_release()
saltos = set()
def perro_salta():
    for x in actores():
        if x["tipo"] == T_PERRO:
            saltos.add(x["est"])
            # si una flecha la empujó lejos (> 96 px), el perro no la ve:
            # acercarla un poco
            if x["x"] - Y.estado()["x"] > 80:
                emu.joy(["right"], 0)
                time.sleep(0.05)
                emu.joy_release()
    return 4 in saltos
p = espera(perro_salta, 10, 0.02)
dice("el perro corre y salta hacia ella", p is not None, (actores(), Y.estado()))
foto("f5_perro")
sys.exit(not bien)
