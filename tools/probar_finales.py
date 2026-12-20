"""El final de los jefes (2026-12-19), con la Yara inmortal (make INMORTAL=1).

Uso: python tools/probar_finales.py [output/inmortal] [1|2|3]

El 3 (el General) necesita make INMORTAL=1 SALTA3=1 (output/salta3inmortal).

Entra al 1-5, vence al Cazador (atacando cuando se deja herir), guarda
capturas de su caída en build/fin1_*.png, deja que caiga la tablilla, la
recoge y comprueba las vidas y el jade ganados.
"""
import os
import sys
import time

import emu
import yara_dbg as Y

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/inmortal"
CUAL = sys.argv[2] if len(sys.argv) > 2 else "1"
T_JEFE, VULNERABLE = 6, (8, 9, 10)
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d, flush=True)


def fila(f):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in emu.vram()["tilemap"][f])


def jefe():
    n = ("a_tipo", "a_est", "a_xl", "a_vida")
    d0 = min(Y.DBG[k] for k in n)
    m = emu.ram(d0, max(Y.DBG[k] for k in n) + 8 - d0)
    for i in range(8):
        t, e, x, v = (m[Y.DBG[k] - d0 + i] for k in n)
        if t == T_JEFE:
            return e, x, v


def serpiente():
    sav = bytearray(32)
    sav[0:6] = b"OB" + bytes([1, 9, 5, 0])
    sav[31] = sum(sav[:31]) & 255
    emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
    Y.carga(DIR)
    emu.joy(["down"], 100)                  # CONTINUAR
    time.sleep(0.6)
    Y.vista(10)
    emu.joy(["fire"], 100)
    time.sleep(1.5)
    Y.vista(10)
    emu.joy(["fire"], 100)                  # (el mapa: el 2-5, elegido)
    fin = time.time() + 15
    while time.time() < fin and "2-5" not in fila(2):
        time.sleep(0.2)
    Y.vista(10)
    dice("en el santuario", "2-5" in fila(2), fila(2).strip("."))

    def serp():
        n = ("a_tipo", "a_est", "a_xl", "a_vida")
        d0 = min(Y.DBG[k] for k in n)
        m = emu.ram(d0, max(Y.DBG[k] for k in n) + 8 - d0)
        for i in range(8):
            t, e, x, v = (m[Y.DBG[k] - d0 + i] for k in n)
            if t == 20:
                return e, x, v

    fin = time.time() + 300
    while time.time() < fin:
        j = serp()
        if j and j[0] == 6:
            break
        e = Y.estado()
        if j is None or j[0] >= 7:          # (presentación o apareciendo: avanzar)
            emu.joy(["right"], 100) if e["x"] < 100 else None
        else:
            d = (j[1] + 16) - (e["x"] + 8)
            if j[0] in (4, 8) and abs(d) > 30:
                emu.joy(["right" if d > 0 else "left"], 100)
            elif (d > 0) == bool(e["izq"]):
                emu.joy(["right" if d > 0 else "left"], 20)
            else:
                emu.joy(["fire"], 40)
        time.sleep(0.05)
    emu.joy_release()
    j = serp()
    dice("vencida", j and j[0] == 6, j)
    vidas, jade = Y.v("y_vidas"), Y.v("o_jade")
    n = 0
    fin = time.time() + 40
    def botin():                            # copa, corona, collar y gema
        return [sp for sp in emu.vram()["sprites"] if 126 <= sp["tile"] < 140 and sp["y"] < 240]

    tesoro = []
    while time.time() < fin and not tesoro:
        emu.pantalla(os.path.join("build", "fin2_%02d.png" % n))
        n += 1
        tesoro = botin()
    for k in range(8):                      # el vuelo y el reposo en el suelo
        emu.pantalla(os.path.join("build", "fin2_t%d.png" % k))
        tesoro = botin() or tesoro
    dice("sale el tesoro", tesoro, (n, len(tesoro)))
    time.sleep(0.6)
    emu.pantalla(os.path.join("build", "fin2_u.png"))
    fin = time.time() + 30
    while time.time() < fin and not Y.v("n_fin"):
        t = botin()
        if t:
            d = min(sp["x"] for sp in t) - Y.v("y_wx", 2)
            emu.joy(["right" if d > 0 else "left"], 100 if abs(d) > 40 else 40)
        time.sleep(0.05)
    emu.joy_release()
    dice("se acaba el nivel", Y.v("n_fin") > 0, Y.v("n_fin"))
    dice("una vida más", Y.v("y_vidas") == min(9, vidas + 1), (vidas, Y.v("y_vidas")))
    dice("el jade del collar y la gema", Y.v("o_jade") != jade, (jade, Y.v("o_jade")))
    time.sleep(1.0)
    emu.pantalla(os.path.join("build", "fin2_frase.png"))
    print("frase:", fila(9).replace(".", " ").strip(), "|", fila(11).replace(".", " ").strip())


def general():
    sav = bytearray(32)
    sav[0:6] = b"OB" + bytes([1, 14, 5, 0])
    sav[31] = sum(sav[:31]) & 255
    emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
    Y.carga(DIR)
    emu.joy(["down"], 100)                  # CONTINUAR
    time.sleep(0.6)
    Y.vista(10)
    emu.joy(["fire"], 100)
    time.sleep(1.5)
    Y.vista(10)
    emu.joy(["fire"], 100)                  # (el mapa: el 3-5, elegido)
    fin = time.time() + 20
    while time.time() < fin and "3-5" not in fila(1) + fila(2):
        time.sleep(0.2)
    Y.vista(10)
    dice("en la sala", "3-5" in fila(1) + fila(2))
    fin = time.time() + 120
    while time.time() < fin and not Y.v("g_fin"):
        gx = int.from_bytes(emu.ram(0x5F20 + 29, 2), "little")
        e = Y.estado()
        d = gx - (e["x"] + 8)
        if abs(d) > 40:
            emu.joy(["right" if d > 0 else "left"], 100)
        elif (d > 0) == bool(e["izq"]):
            emu.joy(["right" if d > 0 else "left"], 20)
        else:
            emu.joy(["fire"], 40)
        time.sleep(0.15)
    emu.joy_release()
    dice("vencido", Y.v("g_fin"))
    emu.pantalla(os.path.join("build", "fin3_antes.png"))
    time.sleep(0.5)
    arriba = [s for s in emu.vram()["sprites"] if s["y"] < 30]
    dice("nada asoma arriba", not arriba, arriba[:4])
    print("paletas de Yara:", sorted({(s.get("n"), s.get("flags", s.get("attr"))) for s in emu.vram()["sprites"] if s["n"] < 13 and s["y"] < 240}))
    n = 0
    fin = time.time() + 60
    while time.time() < fin and not Y.v("n_fin") and n < 150:
        emu.pantalla(os.path.join("build", "fin3_%03d.png" % n))
        n += 1
        time.sleep(0.05)
    dice("Yara recoge la Lanza y acaba el nivel", Y.v("n_fin") > 0, (n, Y.v("n_fin"), Y.v("l_est")))
    time.sleep(1.5)
    emu.pantalla(os.path.join("build", "fin3_frase.png"))
    texto = " | ".join(fila(f).replace(".", " ").strip() for f in (9, 10, 11))
    dice("la frase", "IMPERIO" in texto, texto)
    time.sleep(8)
    emu.pantalla(os.path.join("build", "fin3_pagina.png"))
    for k in range(4):                      # las cuatro páginas, y la animación final
        emu.joy(["fire"], 100)
        time.sleep(4)
    time.sleep(6)
    emu.pantalla(os.path.join("build", "fin3_animacion.png"))


def forja():                                # (el 3-1 sigue entrando: carga_w3)
    sav = bytearray(32)
    sav[0:6] = b"OB" + bytes([1, 10, 5, 0])
    sav[31] = sum(sav[:31]) & 255
    emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
    Y.carga(DIR)
    for tecla, espera in (("down", 0.6), ("fire", 1.5), ("fire", 8)):
        emu.joy([tecla], 100)
        time.sleep(espera)
        Y.vista(10)
    emu.joy(["right"], 600)
    time.sleep(1)
    emu.pantalla(os.path.join("build", "fin3_w31.png"))
    dice("el 3-1 entra", "3-1" in fila(1) + fila(2), fila(1).strip(".") + fila(2).strip("."))


if CUAL == "3":
    general()
    forja()
    sys.exit(not bien)

if CUAL == "2":
    serpiente()
    sys.exit(not bien)

sav = bytearray(32)
sav[0:6] = b"OB" + bytes([1, 4, 5, 0])
sav[31] = sum(sav[:31]) & 255
emu.sd_escribe("OBSIDIAN.SAV", bytes(sav))
Y.carga(DIR)
for t in ("down", "fire"):
    emu.joy([t], 100)
    time.sleep(0.6)
    Y.vista(10)
emu.joy(["fire"], 100)
fin = time.time() + 10
while time.time() < fin and "VIDAS" not in fila(1):
    time.sleep(0.1)
Y.vista(10)
dice("en el campamento, con el Cazador", jefe() is not None, jefe())

fin = time.time() + 240
while time.time() < fin and not Y.v("t_on"):
    j = jefe()
    if j is None:
        time.sleep(0.05)
        continue
    est, bx, vida = j
    e = Y.estado()
    d = (bx + 12) - (e["x"] + 8)
    if abs(d) > 24:
        emu.joy(["right" if d > 0 else "left"], 150 if abs(d) > 60 else 60)
    elif (d > 0) == bool(e["izq"]):
        emu.joy(["right" if d > 0 else "left"], 20)
    elif est in VULNERABLE:
        emu.joy(["fire"], 40)
    time.sleep(0.05)
emu.joy_release()
dice("vencido", Y.v("t_on") == 1, (Y.v("t_on"), Y.v("y_vidas")))

vidas, jade = Y.v("y_vidas"), Y.v("o_jade")
n = 0
def tablilla():
    return [sp for sp in emu.vram()["sprites"] if 16 <= sp["n"] < 20 and sp["y"] < 240]


# (capturas hasta que sale la tablilla)
fin = time.time() + 20
while time.time() < fin and not tablilla():
    emu.pantalla(os.path.join("build", "fin1_%02d.png" % n))
    n += 1
g = [sp for sp in emu.vram()["sprites"] if sp["tile"] in (106, 107) and sp["y"] < 240]
dice("salen las gemas", g or Y.v("o_jade") != jade, (n, len(g)))


time.sleep(1)                           # (que caiga y se quede en el suelo)
t = tablilla()
emu.pantalla(os.path.join("build", "fin1_suelo.png"))
dice("la tablilla a la vista en el suelo", len(t) == 4 or Y.v("n_fin"), [(sp["x"], sp["y"]) for sp in t])
fin = time.time() + 30
while time.time() < fin and not Y.v("n_fin"):
    t = tablilla()
    if t:
        d = min(sp["x"] for sp in t) - Y.v("y_wx", 2)
        if abs(d) > 4:
            emu.joy(["right" if d > 0 else "left"], 100 if abs(d) > 40 else 40)
        else:                           # (llegó encima antes de que se dejara coger)
            emu.joy(["right"], 40)
    time.sleep(0.05)
emu.joy_release()
dice("al recogerla se acaba el nivel", Y.v("n_fin") > 0, Y.v("n_fin"))
dice("una vida más", Y.v("y_vidas") == min(9, vidas + 1), (vidas, Y.v("y_vidas")))
dice("el jade de las gemas", Y.v("o_jade") != jade, (jade, Y.v("o_jade")))
emu.pantalla(os.path.join("build", "fin1_frase.png"))
print("frase:", fila(9).replace(".", " ").strip(), "|", fila(11).replace(".", " ").strip())
sys.exit(not bien)
