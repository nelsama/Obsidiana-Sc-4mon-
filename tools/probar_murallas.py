"""El 3-3: puentes, lava, cuentas y el pórtico (make W3=3).

Uso: python tools/probar_murallas.py output/murallas

Capturas en output/murallas/mur_*.png.
"""
import json
import re
import shutil
import sys
import time

sys.path.insert(0, "tools")
import almacen  # noqa: E402
import emu  # noqa: E402
import yara_dbg as Y  # noqa: E402

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/murallas"
TMP = "build/murallas_pr"
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("%-5s %s %s" % ("OK" if c else "FALLO", n, d))


def carga(col, fila=8, cuentas=None, quita=(1, 3, "m")):
    """El nivel, empezando en (col, fila). cuentas: copiarlas a esas columnas.
    quita: tipos de enemigo que se sacan de la lista (1 soldado, 3 Arquero, "m" murciélago)."""
    shutil.rmtree(TMP, ignore_errors=True)
    shutil.copytree("output/sd", TMP + "/sd")
    lvl = TMP + "/sd/W3L3.LVL"
    d = bytearray(open(lvl, "rb").read())
    d[4:6] = col, fila
    if cuentas:
        mapa = 6 + 6 * (d[3] or 256)
        for k, (c, f) in enumerate(((30, 6), (92, 6), (119, 6))):
            d[mapa + 13 * cuentas[k] + 8] = d[mapa + 13 * c + f]
    mapa = 6 + 6 * (d[3] or 256) + 13 * d[2]               # (tras el mapa, la lista)
    lista = [tuple(d[mapa + 1 + 3 * k:mapa + 4 + 3 * k]) for k in range(d[mapa])]
    lista = [e for e in lista
             if not ((e[0] in quita and not e[2] & 0x80) or ("m" in quita and e[0] == 3 and e[2] & 0x80))]
    d[mapa:] = bytes([len(lista)]) + bytes(v for e in lista for v in e)
    open(lvl, "wb").write(d)
    for a in ("obsidian.bin", "obsidian.dbg"):
        shutil.copy(DIR + "/" + a, TMP)
    almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT",
                 *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
    Y.carga(TMP)
    time.sleep(0.5)


def anda(tecla, cond, seg=6):
    emu.joy([tecla], 0)
    fin = time.time() + seg
    while time.time() < fin and not cond(Y.estado()):
        time.sleep(0.05)
    emu.joy_release()
    time.sleep(0.4)


carga(1)
emu.pantalla(DIR + "/mur_inicio.png")
e = Y.estado()
dice("de pie en la primera torre", e["suelo"] and e["y"] == 112, (e["x"], e["y"]))

anda("right", lambda e: e["x"] >= 22 * 16, 9)
e = Y.estado()
dice("cruza el primer puente andando", e["y"] == 128 and Y.v("y_vidas") == 3, (e["x"], e["y"]))
emu.joy(["right", "fire2"], 0)
time.sleep(0.6)
emu.joy_release()
anda("right", lambda e: e["x"] >= 26 * 16, 3)
e = Y.estado()
dice("y salta a la torre siguiente", e["x"] >= 24 * 16 and e["y"] == 112, (e["x"], e["y"]))

# el puente cede bajo ella, rebota al caer de un salto y queda plano al irse
def tabla(n):
    m = re.search(r"\.macro %s\s+\.byte ([\d,]+)" % n, open("build/murallas.inc").read())
    return [int(v) for v in m[1].split(",")]


def hundidos():
    """Cuántos tablones hundidos hay en la pantalla."""
    t = tabla("TAB_ARR")
    plano = set(t[:2]) | {0}
    bajos = set(t[2:]) - plano
    return sum(c in bajos for f in emu.vram()["tilemap"][15:29] for c in f)


carga(10, 8)
comba = hundidos()
dice("sin ella, el puente tiene su comba (tablones más bajos hacia el centro)", comba > 6, comba)
anda("right", lambda e: e["x"] >= 18 * 16, 6)
time.sleep(0.5)
emu.pantalla(DIR + "/mur_cede.png")
dy = emu.ram(Y.DBG["y_hunde"], 1)[0]
dice("bajo ella cede (hasta 6 px con la comba) y Yara baja con él", dy == 6, (dy, hundidos(), comba))


def sin_soga():
    """Columnas del puente hundido sin soga en ninguna de sus dos filas."""
    mapa = emu.vram()["tilemap"]
    tiles = set(tabla("SOGA_ARR") + tabla("SOGA_ABA")) - {0}
    c = (Y.estado()["x"] + 8) // 8
    return [k for k in range(-5, 6)
            if not {mapa[20][(c + k) % 64], mapa[21][(c + k) % 64]} & tiles]


dice("la soga lo sigue, sin cortes (también donde había jades)", not sin_soga(), sin_soga())
vistos = set()
for _ in range(3):                                   # (la lectura va a saltos: varios saltos)
    emu.joy(["fire2"], 0)
    fin = time.time() + 1.4
    while time.time() < fin:
        vistos.add(emu.ram(Y.DBG["y_hunde"], 1)[0])
        if time.time() > fin - 1.15:
            emu.joy_release()
        time.sleep(0.01)
dice("salta y al caer vuelve a hundirse (en el centro, con la comba, ya está en el tope)", 0 in vistos and 6 in vistos, sorted(vistos))
anda("left", lambda e: e["x"] <= 14 * 16, 5)
emu.joy(["left", "fire2"], 0)                        # (la torre, un escalón arriba)
time.sleep(0.5)
anda("left", lambda e: e["x"] <= 10 * 16, 5)
time.sleep(0.5)
print("      vuelve a", (Y.estado()["x"], Y.estado()["y"]))
dice("al irse vuelve a su comba", hundidos() == comba and emu.ram(Y.DBG["y_hunde"], 1)[0] == 0, (hundidos(), comba))

# la cornisa de las columnas 29-31 se alcanza de un salto desde la torre, y la
# cuenta que hay encima
carga(27)
emu.joy(["right", "fire2"], 0)
time.sleep(0.5)
emu.joy_release()
anda("right", lambda e: Y.v("o_sellos"), 3)
dice("y coge la cuenta de la cornisa", Y.v("o_sellos") & 1, (Y.v("o_sellos"), Y.estado()["y"]))

# el fuego: quieta en el puente de la columna 33, la quema y se hunde; al perder
# la vida, el puente vuelve
def pies():
    return (Y.estado()["x"] + 8) // 16


def llamas():
    """Cuántos tiles de llama hay en la fila de encima del puente."""
    return sum(c == LLAMA for f in emu.vram()["tilemap"][15:29] for c in f)


LLAMA = json.load(open("build/murallas.json"))["metatiles"]["FUEGO"][0][0]
carga(30, 8)
base = llamas()
anda("right", lambda e: e["x"] >= 33 * 16, 3)        # al principio del puente
for k in range(3):
    time.sleep(0.25)
    emu.pantalla(DIR + "/mur_fuego%d.png" % k)
    if llamas() > base:
        break
dice("prende detrás de ella", llamas() > base, (base, llamas(), pies()))
fin = time.time() + 25
vidas = Y.v("y_vidas")
herida = False
while time.time() < fin and Y.v("y_vidas") == vidas:
    herida |= Y.v("y_vida") < 4
    time.sleep(0.05)
dice("si se queda quieta, la quema y pierde una vida", herida and Y.v("y_vidas") == vidas - 1,
     (herida, Y.v("y_vidas")))
time.sleep(5)
emu.pantalla(DIR + "/mur_repuesto.png")
dice("y el puente vuelve, sin llamas", llamas() == base, (base, llamas()))

# corriendo, el puente largo se cruza sin quemarse
carga(76, 5)
time.sleep(1)
emu.joy(["right"], 0)
fin = time.time() + 14
minimo, salto = 4, False
while time.time() < fin and Y.estado()["x"] < 99 * 16:
    minimo = min(minimo, Y.v("y_vida"))
    x = Y.estado()["x"]
    if 95 * 16 < x and not salto:                   # el escalón de la torre
        emu.joy(["right", "fire2"], 0)
        time.sleep(0.6)
        emu.joy(["right"], 0)
        salto = True
    time.sleep(0.03)
emu.joy_release()
emu.pantalla(DIR + "/mur_largo.png")
dice("corriendo cruza el puente largo entero", pies() >= 97 and Y.v("y_vidas") == 3 and minimo == 4,
     (pies(), minimo, Y.v("y_vidas")))
vivo = Y.v("y_vidas")
time.sleep(1)

# las ráfagas de flechas: quieta la alcanzan; agachándose a la alta y saltando
# las otras dos, no
def astas():
    """(distancia a Yara, altura sobre sus pies) de cada flecha en vuelo."""
    e = Y.estado()
    sprites = emu.vram()["sprites"]
    yara = (e["x"] - Y.v("cam_x", 2)) & 0x1FF              # (parpadea: no sirve la OAM)
    fuera = []
    for s in sprites:
        if s["n"] >= 11 and s["tile"] == 48 and s["y"] < 240 and s["flags"] & 0x40:
            x = s["x"] + 256 * bool(s["flags"] & 4)
            fuera.append((x - yara, e["y"] + 52 - s["y"]))
    return fuera


def esquiva(segundos, mira_alturas):
    vida, fin, ocupada = Y.v("y_vida"), time.time() + segundos, 0
    golpes, agachada = 0, False
    while time.time() < fin:
        cerca = sorted(a for a in astas() if -25 < a[0] < 105)
        if cerca and cerca[0][1] >= 24:
            if not agachada:
                emu.joy(["down"], 0)
                agachada = True
                mira_alturas.add("alta")
        else:
            if agachada:
                emu.joy_release()
                agachada = False
            if cerca and 0 < cerca[0][0] and time.time() > ocupada:
                emu.joy(["fire2"], 0)
                time.sleep(0.25)
                emu.joy_release()
                ocupada = time.time() + 0.35
                mira_alturas.add("baja" if cerca[0][1] < 12 else "media")
        v = Y.v("y_vida")
        golpes += v < vida
        vida = v
    emu.joy_release()
    return golpes


carga(66, 8, quita=(1, "m"))
time.sleep(0.6)
emu.pantalla(DIR + "/mur_antes.png")
vida, alturas, fin, hecha = Y.v("y_vida"), set(), time.time() + 5, False
while time.time() < fin and Y.v("y_vida") == vida:
    va = astas()
    alturas.update(h for _d, h in va)
    if va and min(d for d, _h in va) < 90 and not hecha:
        emu.pantalla(DIR + "/mur_flecha.png")
        hecha = True
    time.sleep(0.02)
dice("quieta en la zona, una flecha la alcanza", Y.v("y_vida") < vida, (Y.v("y_vida"), sorted(alturas)))
vistas, golpes = set(), 9
for _ in range(3):                                  # (el mejor de tres intentos)
    carga(66, 8, quita=(1, "m"))
    golpes = min(golpes, esquiva(9, vistas))
    if golpes == 0:
        break
# (el muñeco lee el emulador a saltos de ~0,15 s = 27 px de flecha: se le dan tres intentos;
# quieta, en cambio, la alcanzan todas)
dice("agachándose a la alta y saltando las otras, no la tocan",
     golpes == 0 and len(vistas) == 3 and Y.v("y_vidas") == 3, (golpes, sorted(vistas), Y.v("y_vidas")))
# el Arquero de la columna 50 (en la torre de la derecha): las flechas salen de
# él, y si lo hiere deja de disparar
def arqueros():
    return [t for t in emu.ram(Y.DBG["a_tipo"], 8) if t == 3]


carga(40, 8, quita=(1, "m"))
vistos, fin = set(), time.time() + 8
while time.time() < fin and not (arqueros() and astas()):
    time.sleep(0.1)
dice("el Arquero de la columna 50 dispara", arqueros() and astas(), (arqueros(), astas()))
emu.pantalla(DIR + "/mur_arquero.png")
emu.joy(["right"], 0)
fin = time.time() + 25
while time.time() < fin and Y.estado()["x"] < 49 * 16 - 8:
    if Y.estado()["suelo"] and Y.v("y_vida") == 0:
        break
    time.sleep(0.05)
emu.joy_release()
carga(47, 8, quita=(1, "m"))                 # (cerca: allí no la frena el puente)
emu.joy(["right"], 0)
fin = time.time() + 6
while time.time() < fin and Y.estado()["x"] < 49 * 16 - 8:
    time.sleep(0.05)
emu.joy_release()
for _ in range(6):
    emu.joy(["fire"], 300)
    time.sleep(0.6)
    if not arqueros():
        break
dice("herido, muere", not arqueros(), (arqueros(), Y.estado()["x"]))
time.sleep(1.5)
dice("y ya no quedan flechas", not astas(), astas())
time.sleep(3)
dice("ni salen otras", not astas(), astas())

carga(20, 9)
time.sleep(3)
# el Escudero de la columna 58: el escudo rechaza las estocadas de frente y lo
# hiere la que se da saltando
def escuderos():
    t = emu.ram(Y.DBG["a_tipo"], 8)
    v = emu.ram(Y.DBG["a_vida"], 8)
    return [v[i] for i in range(8) if t[i] == 1]


carga(54, 8, quita=(3, "m"))
v0 = escuderos()
fin = time.time() + 9
while time.time() < fin and Y.v("y_vida") > 1:
    emu.joy(["fire"], 120)
    time.sleep(0.25)
dice("el escudo rechaza las estocadas de frente", v0 and escuderos() == v0, (v0, escuderos()))
emu.pantalla(DIR + "/mur_escudero.png")
carga(54, 8, quita=(3, "m"))
fin = time.time() + 14
while time.time() < fin and escuderos() == v0:
    emu.joy(["fire2"], 100)
    time.sleep(0.22)
    emu.joy(["fire"], 150)
    time.sleep(0.5)
dice("saltando, la estocada pasa por encima y lo hiere", escuderos() != v0, (v0, escuderos()))

# el murciélago de la columna 40: se suelta con Yara cerca, vuela hacia ella, la
# muerde y una estocada lo mata
def murcis():
    t = emu.ram(Y.DBG["a_tipo"], 8)
    v = emu.ram(Y.DBG["a_vx"], 8)
    return [v[i] for i in range(8) if t[i] == 3]


carga(46, 8, quita=(1, 3))
v0, fin = Y.v("y_vida"), time.time() + 12
visto = False
while time.time() < fin and Y.v("y_vida") == v0:
    visto |= bool(murcis())
    time.sleep(0.1)
dice("el murciélago se suelta y la muerde", visto and Y.v("y_vida") < v0, (visto, v0, Y.v("y_vida")))
emu.pantalla(DIR + "/mur_murcielago.png")
carga(46, 8, quita=(1, 3))
visto, fin = False, time.time() + 25
while time.time() < fin and not (visto and not murcis()):
    visto |= any(v > 0 for v in murcis())
    emu.joy(["fire"], 120)
    time.sleep(0.25)
dice("una estocada lo mata", visto and not murcis() and Y.v("y_vidas") == 3, (visto, murcis(), Y.v("y_vidas")))

dice("fuera de las zonas no hay flechas", not astas(), astas())

# la lava mata (todavía no hay huecos: se quita un trozo de puente en la copia)
carga(56, 7)
lvl = TMP + "/sd/W3L3.LVL"
d = bytearray(open(lvl, "rb").read())
mapa = 6 + 6 * (d[3] or 256)
for c in range(58, 62):
    d[mapa + 13 * c + 9] = 0
open(lvl, "wb").write(d)
almacen.main(TMP + "/sd", TMP + "/OBSIDIAN.DAT",
             *(DIR + "/obsidian.bin.ovl" + k for k in ("", "3", "4", "5", "6", "7", "8")))
Y.carga(TMP)
time.sleep(1)
vidas = Y.v("y_vidas")
emu.joy(["right"], 0)
fin = time.time() + 6
while time.time() < fin and Y.v("y_vidas") == vidas:
    time.sleep(0.1)
emu.joy_release()
dice("caer a la lava quita una vida", Y.v("y_vidas") == vidas - 1, (Y.v("y_vidas"), Y.estado()["x"]))

# las tres cuentas dan una vida (puestas junto a la salida de la primera torre)
carga(1, cuentas=(3, 4, 5))
vidas = Y.v("y_vidas")
anda("right", lambda e: e["x"] >= 7 * 16, 4)
dice("las tres cuentas dan una vida", Y.v("o_sellos") == 7 and Y.v("y_vidas") == vidas + 1,
     (Y.v("o_sellos"), vidas, Y.v("y_vidas")))

# el recorrido, en capturas
for c in (12, 36, 70, 101, 118, 133, 146, 170):
    carga(c, 6)
    time.sleep(1.2)
    emu.pantalla(DIR + "/mur_c%03d.png" % c)

# el pórtico acaba el nivel (se sale de él hacia el título o el siguiente)
carga(167, 7)


def hud():
    return "".join(chr(c) if 32 <= c < 127 else "." for f in emu.vram()["tilemap"][:3] for c in f)


emu.joy(["right"], 0)
fin = time.time() + 8
while time.time() < fin and "VOLCAN 3-3" in hud():
    time.sleep(0.1)
emu.joy_release()
dice("el pórtico acaba el nivel", "VOLCAN 3-3" not in hud(), hud()[:40])
print("bien" if bien else "HAY FALLOS")
