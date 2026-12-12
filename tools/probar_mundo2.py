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
OAM = 0xD900                # OAM sombra: 5 bytes por sprite (X, Y, tile, flags, colisión)
_k = [None]


def serp():
    """Casilla de la Serpiente (se recuerda: leer sólo su estado es rápido)."""
    if _k[0] is not None and b(w("a_tipo") + _k[0])[0] == 20:
        return _k[0]
    _k[0] = None
    for k in range(8):
        if b(w("a_tipo") + k)[0] == 20:
            _k[0] = k
            return k
    return None


def est_serp():
    k = serp()
    if k is None:
        return None
    vy = b(w("a_vy") + k)[0]
    d = dict(est=b(w("a_est") + k)[0], vx=b(w("a_vx") + k)[0], vy=vy,
             vida=b(w("a_vida") + k)[0])
    d["vy2"] = b(w("a_vy") + k)[0]          # (si sube, hubo un golpe entre las lecturas)
    return d


def polvo():
    """¿Están encendidos los sprites 30 y 31 con los patrones del polvo (243, 244)?
    (La OAM no se lee como RAM: se pide al emulador la lista de sprites.)"""
    sp = {q["n"]: q for q in emu.vram()["sprites"]}
    return all(n in sp and sp[n]["tile"] in (243, 244) for n in (30, 31))


def espera_est(valores, timeout, mueve=None):
    """Espera a que la Serpiente esté en uno de esos estados; devuelve el visto
    (o None si se acaba el tiempo). `mueve` = botones que se pulsan mientras."""
    fin = time.time() + timeout
    while time.time() < fin:
        e = est_serp()
        if e and e["est"] in valores:
            return e
        if mueve:
            emu.joy(mueve, 300)
        else:
            time.sleep(0.05)
    return None


def prueba_jefe():
    print("== Nivel 2-5 (la Serpiente) ==", flush=True)
    Y.carga("output/jefe2")
    emu.joy_release()
    ok("2-5 carga", espera_nivel())
    ok("2-5 mundo 2, nivel 5", b(w("mundo"))[0] == 2 and b(w("niv_num"))[0] == 5)
    ok("2-5 pista de suspenso", b(w("pista"))[0] == 8, "pista %d" % b(w("pista"))[0])
    e = est_serp()
    ok("2-5 la Serpiente existe dormida", e and e["est"] == 9, str(e))
    # presentación: sin tocar nada
    fases = set()
    t0 = time.time()
    while time.time() - t0 < 25:
        e = est_serp()
        if e:
            fases.add((e["est"], e["vx"]))
            if e["est"] == 9 and e["vx"] == 4:
                break
        time.sleep(0.05)
    ok("2-5 presentación: Yara entra, sube la pared y toma el control",
       (9, 3) in fases and (9, 4) in fases, str(sorted(fases)))
    pared = emu.vram()["tilemap"]
    ok("2-5 la pared está en pie (tiles no vacíos en la columna 0)",
       sum(1 for r in pared[7:21] if r[0] not in (0, 32)) >= 5)
    # Yara se acerca al hueco con la derecha sostenida: la CPU la frena
    t0 = time.time()
    while time.time() - t0 < 25 and not b(w("cine_on"))[0]:
        emu.joy(["right"], 200)
    frena = b(w("cine_on"))[0] == 1
    time.sleep(0.6)
    xmax = b(w("y_wx"))[0]
    ok("2-5 la CPU toma el mando y frena a Yara antes del agua",
       frena and 100 <= xmax <= 130, "x %d" % xmax)
    e = espera_est((0, 1, 2, 5), 25)
    ok("2-5 la Serpiente termina de subir y empieza el combate", e is not None, str(e))
    ok("2-5 pista de combate al empezar", b(w("pista"))[0] == 5,
       "pista %d" % b(w("pista"))[0])

    # ciclo de combate: Yara a la izquierda dando estocadas
    v = dict(aturde=False, polvo=False, polvo_fuera=False, invul=True,
             vida_baja=False, victoria=False, fuera=0)
    vida0 = (est_serp() or {"vida": 6})["vida"]
    vy_vida = None
    muestra = 0
    t0 = time.time()
    while time.time() - t0 < 280:
        e = est_serp()
        x = b(w("y_wx"))[0]
        if e is None:
            if b(w("n_fin"))[0]:
                v["victoria"] = True
                break
            time.sleep(0.05)
            continue
        if e["est"] in (0, 1, 2, 4, 5):
            emu.joy(["fire"] if x < 75 else ["left"], 100)
        elif e["est"] == 7 and e["vx"] == 1:
            emu.joy(["right"], 300)
        if e["est"] == 8:
            v["aturde"] = True
        if e["est"] == 4:
            v["aturde"] = True
            if polvo():
                v["polvo"] = True
            if e["vy"] > 0 and e["vy2"] <= e["vy"]:   # protegida: la vida no baja
                if vy_vida is None:
                    vy_vida = e["vida"]
                elif e["vida"] != vy_vida:
                    v["invul"] = False
        else:
            vy_vida = None
            muestra += 1
            if e["est"] in (0, 1, 2, 5) and muestra % 6 == 0 and polvo():
                v["fuera"] += 1
        if e["vida"] < vida0:
            v["vida_baja"] = True
        if v["aturde"] and v["polvo"] and v["vida_baja"] and e["vida"] <= 4:
            break
    ok("2-5 cae aturdida tras 3 golpes", v["aturde"])
    ok("2-5 sale polvo al chocar con el suelo", v["polvo"])
    ok("2-5 sin polvo fuera del golpe aturdida", v["fuera"] == 0, "%d lecturas" % v["fuera"])
    ok("2-5 invulnerable hasta el golpe en el suelo", v["invul"])
    ok("2-5 pierde vida al golpearla clavada", v["vida_baja"])
    emu.joy_release()


def prueba_victoria():
    """El bot le quita las 6 vidas a la Serpiente: muere y acaba el nivel. Es
    probabilístico (Yara puede perder las vidas antes: el juego reinicia): sólo
    con `python tools/probar_mundo2.py victoria`, fuera de `todo`. Con Yara
    fantasma (FANTASMA=1) no sirve: no llega a golpear a la cabeza."""
    print("== 2-5: victoria ==", flush=True)
    Y.carga("output/jefe2")
    emu.joy_release()
    espera_nivel()
    espera_est((0, 1, 2, 5), 40, mueve=["right"])
    t0 = time.time()
    vencida = False
    vmin = 6
    while time.time() - t0 < 600:
        e = est_serp()
        x = b(w("y_wx"))[0]
        if e:
            vmin = min(vmin, e["vida"])
        if e is None:
            if b(w("n_fin"))[0]:
                vencida = True
                break
            time.sleep(0.05)
            continue
        if b(w("y_vidas"))[0] == 0 or b(w("y_vidas"))[0] > 4:
            pass
        if e["est"] in (0, 1, 2, 4, 5):
            emu.joy(["fire"] if x < 75 else ["left"], 100)
        elif e["est"] == 7 and e["vx"] == 1:
            emu.joy(["right"], 300)
        elif e["est"] == 9 and e["vx"] == 4:
            emu.joy(["right"], 300)
    ok("2-5 la Serpiente muere y acaba el nivel (el bot gana al azar: hasta 10 min)",
       vencida, "%.0f s, vida mínima vista %d" % (time.time() - t0, vmin))
    emu.joy_release()


def prueba_reaparicion():
    """Deja que la Serpiente mate a Yara y comprueba la reaparición."""
    print("== 2-5: morir y reaparecer ==", flush=True)
    Y.carga("output/jefe2")
    emu.joy_release()
    espera_nivel()
    espera_est((0, 1, 2, 5), 40, mueve=["right"])
    vidas0 = b(w("y_vidas"))[0]
    t0 = time.time()
    while time.time() - t0 < 90 and b(w("y_vidas"))[0] == vidas0:
        emu.joy(["left"], 100)                       # se queda quieta: la muerden
    ok("2-5 Yara muere con la Serpiente", b(w("y_vidas"))[0] < vidas0)
    t0 = time.time()
    vivo = False
    while time.time() - t0 < 25:
        if b(w("y_vida"))[0] > 0 and b(w("y_mpack"))[0] == 0:
            vivo = True
            break
        time.sleep(0.05)
    ok("2-5 Yara reaparece", vivo)
    x = b(w("y_wx"))[0]
    ok("2-5 reaparece de este lado de la pared (col 2)", 28 <= x <= 40, "x %d" % x)
    e = espera_est((0, 1, 2, 5), 30)
    ok("2-5 la Serpiente reaparece y vuelve a acechar", e is not None, str(e))
    ok("2-5 pista de combate tras reaparecer", b(w("pista"))[0] == 5,
       "pista %d" % b(w("pista"))[0])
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
    if que == "victoria":
        prueba_victoria()
    if que in ("jefe", "todo"):
        prueba_jefe()
        prueba_reaparicion()
    print()
    malas = [r for r in RES if not r[1]]
    print("RESULTADO: %d pruebas, %d fallan" % (len(RES), len(malas)))
    for r in malas:
        print("  FALLA:", r[0], r[2])
    sys.exit(1 if malas else 0)
