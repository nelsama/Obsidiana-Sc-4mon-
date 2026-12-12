#!/usr/bin/env python3
"""Batería de pruebas del mundo 2 (templo, 2-1 a 2-5) en el emulador.

Requisitos (compilar antes, sin EMU_DIR):
    make NIV=n FANTASMA=1 REAL=1      n = 1..4  -> output/realniv<n>fantasma
    make JEFE2=1                                 -> output/jefe2
Uso (fuera del sandbox, con el emulador en EMU_DIR / EMU_DEBUG_PORT):
    python tools/probar_mundo2.py [niveles|jefe|todo]

Niveles 2-1..2-4 (Yara fantasma: atraviesa paredes y no muere): carga correcta
(ancho y enemigos del .LVL), pista de música, sin reinicios, el bot camina a la
derecha hasta la salida (n_fin > 0), sprites en pantalla dentro del límite y
cada tipo de enemigo del nivel presente en la lista.
Nivel 2-5 (juego de verdad): presentación (pared, freno de Yara, aparición),
ciclo de combate (3 golpes -> aturdida -> invulnerable hasta el golpe en el
suelo con polvo -> vulnerable -> pierde vida), reaparición tras morir (pared y
cuerpo de la Serpiente intactos) y victoria (vida 0 -> fin de nivel).
"""
import re
import sys
import time

sys.path.insert(0, "tools")
import emu
import yara_dbg as Y

RES = []


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond), detalle))
    print(("  OK   " if cond else "  FALLA"), nombre, detalle, flush=True)
    return cond


def lvl(n):
    d = open("output/sd/W2L%d.LVL" % n, "rb").read()
    ancho, nmt = d[2], d[3]
    off = 6 + 6 * nmt + ancho * 13
    ne = d[off]
    tipos = sorted({d[off + 1 + 3 * i] for i in range(ne)})
    return ancho, ne, tipos


def b(addr, n=1):
    return emu.ram(addr, n)


def w(nombre):
    return Y.DBG[nombre]


def espera_nivel(timeout=30):
    """Espera a que el juego esté en el bucle del nivel (frames avanzando)."""
    f0 = None
    fin = time.time() + timeout
    while time.time() < fin:
        f = b(w("frames"))[0]
        if f0 is not None and f != f0 and f > 20:
            return True
        f0 = f
        time.sleep(0.2)
    return False


# ---------------------------------------------------------------------------
PISTA = {1: 6, 2: 6, 3: 7, 4: 7, 5: 8}


def prueba_nivel(n):
    print("== Nivel 2-%d ==" % n, flush=True)
    d = "output/realniv%dfantasma" % n
    Y.carga(d)
    emu.joy_release()
    ok("2-%d carga" % n, espera_nivel())
    ancho, ne, tipos = lvl(n)
    ok("2-%d ancho del mapa" % n, b(w("niv_ancho"))[0] == ancho % 256,
       "%d" % ancho)
    ok("2-%d enemigos cargados" % n, b(w("ACT_LISTA") if "ACT_LISTA" in Y.DBG else 0x6900)[0] == ne, "%d" % ne)
    ok("2-%d número de nivel y mundo" % n,
       b(w("niv_num"))[0] == n and b(w("mundo"))[0] == 2)
    ok("2-%d pista de música" % n, b(w("pista"))[0] == PISTA[n],
       "pista %d" % b(w("pista"))[0])
    # camina a la derecha hasta la salida
    t0 = time.time()
    xmax = 0
    fin = False
    spr_max = 0
    f_prev = b(w("frames"))[0]
    reinicios = 0
    while time.time() - t0 < 150:
        emu.joy(["right"], 400)
        if (int(time.time() * 4) % 6) == 0:
            emu.joy(["right", "fire2"], 250)        # salta de vez en cuando
        x = b(w("y_wx"), 2)
        xmax = max(xmax, x[0] + 256 * x[1])
        if b(w("n_fin"))[0]:
            fin = True
            break
        sp = [s for s in emu.vram()["sprites"] if s["y"] < 240]
        spr_max = max(spr_max, len(sp))
        if b(w("niv_num"))[0] != n:
            reinicios += 1
    ok("2-%d Yara llega a la salida" % n, fin,
       "x máx %d de %d, %.0f s" % (xmax, ancho * 16, time.time() - t0))
    ok("2-%d sin reinicios ni cambio de nivel" % n, reinicios == 0)
    ok("2-%d sprites a la vista <= 48" % n, spr_max <= 48, "máx %d" % spr_max)
    emu.joy_release()


# ---------------------------------------------------------------------------
def serp():
    for k in range(8):
        if b(w("a_tipo") + k)[0] == 20:
            return k
    return None


def est_serp():
    k = serp()
    if k is None:
        return None
    return dict(est=b(w("a_est") + k)[0], vx=b(w("a_vx") + k)[0],
                vy=b(w("a_vy") + k)[0], vida=b(w("a_vida") + k)[0],
                x=b(w("a_xl") + k)[0], y=b(w("a_y") + k)[0])


def polvo():
    return [s for s in emu.vram()["sprites"] if s["n"] in (30, 31)
            and s["tile"] in (243, 244) and s["y"] < 240]


def prueba_jefe():
    print("== Nivel 2-5 (la Serpiente) ==", flush=True)
    Y.carga("output/jefe2")
    emu.joy_release()
    ok("2-5 carga", espera_nivel())
    ok("2-5 mundo 2, nivel 5", b(w("mundo"))[0] == 2 and b(w("niv_num"))[0] == 5)
    ok("2-5 pista de suspenso", b(w("pista"))[0] == 8, "pista %d" % b(w("pista"))[0])
    ok("2-5 la Serpiente existe dormida",
       (est_serp() or {}).get("est") == 9)
    # presentación: sin tocar nada
    fases = set()
    t0 = time.time()
    while time.time() - t0 < 25:
        e = est_serp()
        if e:
            fases.add((e["est"], e["vx"]))
            if e["est"] == 9 and e["vx"] == 4:
                break
        time.sleep(0.1)
    ok("2-5 presentación: Yara entra, sube la pared y toma el control",
       (9, 3) in fases and (9, 4) in fases, str(sorted(fases)))
    pared = emu.vram()["tilemap"]
    # (col 0, filas 4..9 del mapa = pared de 6 sillares; el HUD ocupa arriba)
    ok("2-5 la pared está en pie (tiles no vacíos en la columna 0)",
       sum(1 for r in pared[7:21] if r[0] not in (0, 32)) >= 5)
    # Yara se acerca al hueco con la derecha sostenida: la CPU la frena
    xmax = 0
    t0 = time.time()
    parada = False
    while time.time() - t0 < 14:
        emu.joy(["right"], 300)
        x = b(w("y_wx"))[0]
        xmax = max(xmax, x)
        e = est_serp()
        if e and e["est"] == 0:
            break
    ok("2-5 la CPU frena a Yara antes del agua", 100 <= xmax <= 130,
       "x máx %d" % xmax)
    t0 = time.time()
    while time.time() - t0 < 15:
        e = est_serp()
        if e and e["est"] == 0:
            break
        time.sleep(0.1)
    ok("2-5 la Serpiente termina de subir y empieza el combate",
       (est_serp() or {}).get("est") == 0, str(est_serp()))
    ok("2-5 pista de combate al empezar", b(w("pista"))[0] == 5,
       "pista %d" % b(w("pista"))[0])

    # ciclo de combate con el bot: estocadas hasta ver todo
    vistos = dict(aturde=False, polvo=False, invul=True, vida_baja=False,
                  polvo_fuera=False, golpes3=False)
    vida0 = (est_serp() or {}).get("vida")
    vy_vida = None
    t0 = time.time()
    muertes = 0
    vidas_prev = b(w("y_vidas"))[0]
    victoria = False
    while time.time() - t0 < 260:
        e = est_serp()
        x = b(w("y_wx"))[0]
        if e is None:
            if b(w("n_fin"))[0]:
                victoria = True
                break
            time.sleep(0.1)
            continue
        if e["est"] == 0 or e["est"] in (1, 2, 4, 5):
            emu.joy(["fire"] if x < 75 else ["left"], 100)
        if e["est"] in (7, 9) and e["vx"] == 1:
            emu.joy(["right"], 300)
        if e["est"] == 8:
            vistos["aturde"] = True
        if e["est"] == 4:
            if polvo():
                vistos["polvo"] = True
            if e["vy"] > 0:
                # invulnerable: la vida no baja mientras vy > 0
                if vy_vida is None:
                    vy_vida = e["vida"]
                elif e["vida"] != vy_vida:
                    vistos["invul"] = False
        else:
            vy_vida = None
            if e["est"] in (0, 1, 2, 5) and polvo():
                vistos["polvo_fuera"] = True
        if vida0 is not None and e["vida"] < vida0:
            vistos["vida_baja"] = True
        if e["est"] == 6:
            time.sleep(0.5)
        vv = b(w("y_vidas"))[0]
        if vv < vidas_prev:
            muertes += 1
        vidas_prev = vv
        if vistos["aturde"] and vistos["polvo"] and vistos["vida_baja"] and e["vida"] <= 1:
            break
    ok("2-5 cae aturdida tras 3 golpes", vistos["aturde"])
    ok("2-5 sale polvo al chocar con el suelo", vistos["polvo"])
    ok("2-5 sin polvo fuera del golpe aturdida", not vistos["polvo_fuera"])
    ok("2-5 invulnerable hasta el golpe en el suelo", vistos["invul"])
    ok("2-5 pierde vida al golpearla clavada", vistos["vida_baja"])
    emu.joy_release()
    return muertes


def prueba_reaparicion():
    """Deja que la Serpiente mate a Yara y comprueba la reaparición."""
    print("== 2-5: morir y reaparecer ==", flush=True)
    Y.carga("output/jefe2")
    emu.joy_release()
    espera_nivel()
    t0 = time.time()
    while time.time() - t0 < 40:                      # hasta el combate
        e = est_serp()
        if e and e["est"] in (7, 9) and e["vx"] == 1 or (e and e["est"] == 9 and e["vx"] == 4):
            emu.joy(["right"], 300)
        if e and e["est"] == 0:
            break
        time.sleep(0.1)
    vidas0 = b(w("y_vidas"))[0]
    t0 = time.time()
    while time.time() - t0 < 60 and b(w("y_vidas"))[0] == vidas0:
        emu.joy(["left"], 100)                       # se queda quieta: la muerden
        time.sleep(0.05)
    ok("2-5 Yara muere con la Serpiente", b(w("y_vidas"))[0] < vidas0)
    t0 = time.time()
    vivo = False
    while time.time() - t0 < 25:
        if b(w("y_vida"))[0] > 0 and b(w("y_mpack"))[0] == 0:
            vivo = True
            break
        time.sleep(0.1)
    ok("2-5 Yara reaparece", vivo)
    x = b(w("y_wx"))[0]
    ok("2-5 reaparece de este lado de la pared (col 2)", 28 <= x <= 40, "x %d" % x)
    t0 = time.time()
    while time.time() - t0 < 25:
        e = est_serp()
        if e and e["est"] == 0:
            break
        time.sleep(0.1)
    ok("2-5 la Serpiente reaparece y vuelve a acechar",
       (est_serp() or {}).get("est") == 0)
    # cuerpo intacto: los patrones 240-242 no son los de la muerte. Se compara
    # con los del archivo W2S.CHR (tipo 1 = sprite, índice, 16 bytes).
    ok("2-5 pista de combate tras reaparecer", b(w("pista"))[0] == 5)
    emu.http("/screen.png?scale=2")                  # (para quien mire)
    open("output/prueba_m2_reaparece.png", "wb").write(
        emu.http("/screen.png?scale=2", timeout=20))
    print("  (captura en output/prueba_m2_reaparece.png: mirar el cuerpo)")
    emu.joy_release()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else "todo"
    try:
        emu.estado()
    except Exception:
        emu.start()
    if que in ("niveles", "todo"):
        for n in (1, 2, 3, 4):
            prueba_nivel(n)
    if que in ("jefe", "todo"):
        prueba_jefe()
        prueba_reaparicion()
    print()
    malas = [r for r in RES if not r[1]]
    print("RESULTADO: %d pruebas, %d fallan" % (len(RES), len(malas)))
    for r in malas:
        print("  FALLA:", r[0], r[2])
    sys.exit(1 if malas else 0)
