"""Fin del nivel: el pórtico de salida (salida.s).

Uso: python tools/probar_salida.py output
Usa la variante FANTASMA (output/fantasma): sin gravedad ni paredes, Yara
recorre el nivel por la fila de inicio y llega al hueco del pórtico.
"""
import os
import re
import sys
import time

import emu
import musica
import yara_dbg as Y
import memoria  # noqa: E402  (direcciones de src/hardware.s)

FRASES = {1: "LAS PISADAS SE ADENTRAN EN LA SELVA", 2: "PASARON POR AQUI HACE POCO",
          3: "TRAS LA PUERTA, EL RUMOR DEL RIO", 4: "HUMO RIO ARRIBA: EL CAMPAMENTO",
          5: "LA OBSIDIANA VUELVE A SUS MANOS"}

DIR = sys.argv[1] if len(sys.argv) > 1 else "output"
NIVEL = memoria.NIVEL
PISTA = {}
for _l in open("src/hardware.s", encoding="utf-8"):
    _m = re.match(r"PISTA_(\w+)\s*= (\d+)", _l)
    if _m:
        PISTA[_m[1]] = int(_m[2])
bien = True
MT = {}
for l in open("build/nivel.inc"):
    m = re.match(r"MT_(\w+) = (\d+)", l)
    if m:
        MT[m[1]] = int(m[2])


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


def texto(fila):
    t = emu.vram()["tilemap"][fila]
    return "".join(chr(c) if 32 <= c < 127 else "." for c in t)


# Los tiles propios de un nivel (W1Ln.CHR) pisan letras de la fuente: las de la
# frase de su nivel tienen que sobrevivir.
for n, f in FRASES.items():
    ruta = "output/sd/W1L%d.CHR" % n
    if not os.path.exists(ruta):
        continue
    d, i, pisadas = open(ruta, "rb").read(), 0, set()
    while d[i] != 0xFF:
        if d[i] == 0:
            pisadas.add(chr(d[i + 1]))
        i += 18
    mal = sorted(set(f) & pisadas)
    dice("la frase del 1-%d no usa letras pisadas por su nivel" % n, not mal, mal)

Y.carga(DIR + "/fantasma")
pc = [c for c in range(96) if emu.ram(NIVEL + c * 13 + 9, 1)[0] == MT["PORTAL_11"]]
dice("el pórtico está al final del nivel", pc == [93], pc)

emu.joy(["right"], 0)
e = Y.hasta(lambda e: e["x"] >= 90 * 16, 30, 0.05)
dice("llega al final del nivel", e is not None, Y.estado()["x"])
emu.joy_release()
time.sleep(0.3)
foto("salida_portico")
vidas, jade = Y.v("y_vidas"), Y.v("o_jade")
dice("aún no termina antes del hueco", Y.v("n_fin") == 0, Y.v("n_fin"))
emu.joy(["right"], 0)
ok = Y.hasta(lambda e: Y.v("n_fin") > 0, 6, 0.02)
emu.joy_release()
dice("al entrar en el hueco empieza el fin del nivel", ok is not None, Y.v("n_fin"))
x0 = Y.estado()["x"]                    # (enseguida: la secuencia dura ~4 s)
emu.joy(["left"], 0)
time.sleep(0.4)
emu.joy_release()
dice("los mandos no la mueven", Y.estado()["x"] == x0, (x0, Y.estado()["x"]))
dice("suena la fanfarria", Y.v("pista") == PISTA["VICTORIA"], Y.v("pista"))
# sus notas (con los acordes en arpegio) son las del modelo del motor
mod, _ = musica.motor()
mod.pon_pista(PISTA["VICTORIA"])
modelo, f = [set(), set(), set()], [0, 0, 0]
for _ in range(600):
    for r, v in mod.frame():
        if r < 21 and r % 7 < 2:
            k = r // 7
            f[k] = (f[k] & 0xFF00) | v if r % 7 == 0 else (f[k] & 0xFF) | (v << 8)
            modelo[k].add(f[k])
fuera, vistas = [], set()
for _ in range(15):
    for l in emu.estado().splitlines():
        m = re.search(r"voz (\d): freq=\s*(\d+).*ctrl=(\w\w)", l)
        if m and int(m[3], 16) & 0xF0 and int(m[1]) >= 1:
            k, fr = int(m[1]) - 1, int(m[2])
            vistas.add((k, fr))
            if not any(abs(fr - x) <= 2 for x in modelo[k]):
                fuera.append((k, fr))
    time.sleep(0.05)
dice("la fanfarria toca las notas del modelo", vistas and not fuera, (len(vistas), fuera[:5]))
dice("Yara ya no se ve", Y.v("y_oculta") == 1 and all(
    s["y"] >= 240 for s in emu.vram()["sprites"] if s["n"] < 8), Y.v("y_oculta"))
t = "".join(texto(9))
frase = FRASES[Y.v("niv_num")]
dice("sale la frase de su nivel", frase in t + t, t.strip("."))   # (el mapa es circular, de 64 columnas)
foto("salida_mensaje")                  # (la captura puede tardar segundos)
# (al principio, o algo antes si el soldado del nivel de prueba ya la empujó:
# la captura de arriba puede tardar segundos)
ok = Y.hasta(lambda e: Y.v("n_fin") == 0, 8, 0.05)
# (recargar el nivel de la SD tarda ~0,65 s: se espera a que Yara vuelva al inicio)
Y.hasta(lambda e: e["x"] <= Y.v("niv_ini_c") * 16 and e["cam"] == 0, 3, 0.05)
time.sleep(0.2)
e = Y.estado()
dice("vuelve a empezar el nivel", ok is not None and e["x"] <= Y.v("niv_ini_c") * 16 and e["cam"] == 0 and Y.v("y_oculta") == 0, e)
n = Y.v("niv_num")
dice("con la música del nivel", Y.v("pista") == PISTA["ALDEA" if n == 1 else "CAZADOR" if n == 5 else "VIAJE"],
     (n, Y.v("pista")))
dice("conserva vidas y jade", (Y.v("y_vidas"), Y.v("o_jade")) == (vidas, jade),
     (Y.v("y_vidas"), Y.v("o_jade")))
dice("el mensaje ya no está", frase not in "".join(texto(9)))
sys.exit(not bien)
