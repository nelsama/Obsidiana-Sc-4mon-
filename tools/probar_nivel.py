"""Fase 3: nivel de metatiles, anillo del scroll y cámara.

Uso: python tools/probar_nivel.py output

Compara la VRAM con lo que debería haber según el nivel en la RAM (columnas
en NIVEL; tablas de metatiles de output/sd/PRUEBA.LVL) en
toda la ventana que el anillo garantiza (columnas k-4 .. k+24), con la cámara
al principio, en mitad del nivel, al final y de vuelta.
"""
import re
import sys
import time

import emu
import memoria  # noqa: E402  (direcciones de src/hardware.s)

DIR = sys.argv[1] if len(sys.argv) > 1 else "output/fantasma"   # make FANTASMA=1
DBG = {}
bien = True


def dice(n, c, d=""):
    global bien
    bien &= bool(c)
    print("OK   " if c else "FALLO", n, d)


def v(n, k=1):
    return int.from_bytes(emu.ram(DBG[n], k), "little")


def carga():
    for l in open(DIR + "/obsidian.dbg"):
        m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
        if l.startswith("sym") and m:
            DBG[m[1]] = int(m[2], 16)
    emu.joy_release()
    emu.post_run(DIR + "/obsidian.bin")
    emu.espera_programa()


# --- el nivel según el archivo ---
blob = open("output/sd/PRUEBA.LVL", "rb").read()
ANCHO, NMT, INI_C, INI_R = blob[2], blob[3], blob[4], blob[5]
tab = [blob[6 + k * NMT:6 + (k + 1) * NMT] for k in range(6)]
cols = blob[6 + 6 * NMT:]


def esperado(c, h):
    """(tiles, paletas) de la columna de tiles 2c+h, filas 3-28."""
    t, p = [], []
    for r in range(13):
        m = cols[c * 13 + r]
        pal = tab[4][m]
        if h == 0:
            t += [tab[0][m], tab[2][m]]
            p += [pal & 3, (pal >> 4) & 3]
        else:
            t += [tab[1][m], tab[3][m]]
            p += [(pal >> 2) & 3, (pal >> 6) & 3]
    return t, p


def revisa(nombre):
    global cols
    # el nivel real está en la RAM: los objetos recogidos y los altares
    # encendidos lo cambian respecto al archivo
    # con la cámara quieta: si se mueve entre las lecturas de la RAM y de la
    # VRAM, la columna del borde (k-4 o k+24) puede no coincidir
    antes, fin = -1, time.time() + 3
    while time.time() < fin:
        cam = v("cam_x", 2)
        if cam == antes:
            break
        antes = cam
        time.sleep(0.15)
    cols = emu.ram(memoria.NIVEL, ANCHO * 13)
    vr = emu.vram()
    cam = v("cam_x", 2)
    k = cam // 16
    malas = []
    for c in range(max(0, k - 4), min(ANCHO, k + 25)):
        for h in (0, 1):
            x = (2 * c + h) & 63
            t, p = esperado(c, h)
            vt = [vr["tilemap"][f][x] for f in range(3, 29)]
            vp = [vr["atributos"][f][x] & 3 for f in range(3, 29)]
            if vt != t or vp != p:
                malas.append(c)
    dice("VRAM = nivel en la ventana (%s, cam %d)" % (nombre, cam), not malas,
         sorted(set(malas))[:8])
    return cam


def corre(tecla, segundos):
    emu.joy([tecla], 0)
    time.sleep(segundos)
    emu.joy_release()
    time.sleep(0.3)


carga()
dice("nivel cargado", (v("niv_ancho"), v("niv_px", 2)) == (ANCHO, ANCHO * 16),
     (v("niv_ancho"), v("niv_px", 2)))
dice("Yara empieza en su columna", v("y_wx", 2) == INI_C * 16, v("y_wx", 2))
dice("de pie sobre la fila de inicio", v("y_wy") == INI_R * 16 - 16, v("y_wy"))
revisa("inicio")

dentro = []
emu.joy(["right"], 0)
for _ in range(25):
    time.sleep(0.1)
    dentro.append(v("y_wx", 2) - v("cam_x", 2))
emu.joy_release()
time.sleep(0.3)
cam = revisa("mitad")
dice("la cámara avanza", cam > 0, cam)
quieta = [x for x in dentro[10:]]
dice("Yara queda en la zona muerta", all(120 <= x <= 186 for x in quieta),
     (min(quieta), max(quieta)))
dice("scroll = cam_x mod 512", v("sc_x", 2) == cam % 512, (v("sc_x", 2), cam))

emu.joy(["right"], 0)                   # hasta el pórtico, sin entrar
fin = time.time() + 20
while time.time() < fin and v("y_wx", 2) < 90 * 16:
    time.sleep(0.05)
emu.joy_release()
time.sleep(0.3)
cam = revisa("final")
dice("la cámara para al final del nivel", cam == ANCHO * 16 - 320, cam)
dice("Yara llega ante el pórtico", 90 * 16 <= v("y_wx", 2) < 92 * 16 and v("n_fin") == 0,
     (v("y_wx", 2), v("n_fin")))

corre("left", 6)
revisa("volviendo")
corre("left", 12)
cam = revisa("vuelta al principio")
dice("la cámara vuelve a 0", cam == 0, cam)
dice("Yara no sale por la izquierda", v("y_wx", 2) == 0, v("y_wx", 2))

cpu, vbl = v("us_cpu_max", 2), v("us_vbl_max", 2)
dice("vídeo siempre dentro del VBLANK", v("tarde") == 0, v("tarde"))
dice("frame con columnas nuevas y enemigos bajo 50 %", cpu < 16683 // 2,
     "%d µs (%d %%), VBLANK %d µs" % (cpu, cpu * 100 // 16683, vbl))
sys.exit(not bien)
