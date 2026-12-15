"""Utilidades de prueba para Yara: símbolos, RAM y entrada (uso en probar_*.py)."""
import re
import time

import emu

DBG = {}


def carga(dire="output"):
    DBG.clear()
    for l in open(dire + "/obsidian.dbg"):
        m = re.search(r'name="(\w+)".*val=0x([0-9A-F]+).*type=lab', l)
        if l.startswith("sym") and m:
            DBG[m[1]] = int(m[2], 16)
    emu.joy_release()
    emu.post_run(dire + "/obsidian.bin")
    emu.espera_programa()
    # El juego copia el almacén a la PSRAM al arrancar, con la pantalla de
    # carga (~5 s): esperar a que termine (el HUD de un nivel, o el título en
    # el juego normal) y a que acabe su fundido. Lo que dejó en la VRAM la
    # ejecución anterior no cuenta: primero, a que vid_init lo borre.
    def listo():
        t = emu.vram()["tilemap"]
        txt = "".join(chr(c) if 32 <= c < 127 else "." for c in t[1] + t[15])
        return "VIDAS" in txt or "NUEVA PARTIDA" in txt
    fin = time.time() + 6
    while time.time() < fin and listo():
        time.sleep(0.05)
    fin = time.time() + 90                  # (el emulador tarda unos 30 s desde 2026-12-15)
    while time.time() < fin and not listo():
        time.sleep(0.05)
    vista(4)
    time.sleep(0.3)


def vista(seg=8):
    """Espera a que no haya fundido en marcha y la pantalla esté a la vista
    (fundidos del 2026-12-05: entre pantallas, ~0,5 s a cada lado)."""
    fin = time.time() + seg
    n = 0
    while time.time() < fin:
        n = n + 1 if (v("fd_act") == 0 and v("fd_obj") == 0) else 0
        if n >= 3:
            return True
        time.sleep(0.03)
    return False


def al_nivel():
    """Juego normal: del título (FIRE: nueva partida), por la historia (FIRE
    en cada página) y el mapa (FIRE: el nivel elegido), hasta ver el HUD."""
    for _ in range(9):
        t = emu.vram()["tilemap"][1]
        if "VIDAS" in "".join(chr(c) if 32 <= c < 127 else "." for c in t):
            break
        emu.joy(["fire"], 100)
        time.sleep(0.4)
        vista(10)
    time.sleep(0.3)


def v(n, k=1, signo=False):
    return int.from_bytes(emu.ram(DBG[n], k), "little", signed=signo)


def estado():
    """Variables de Yara y la lanza, en una sola lectura de la página cero."""
    zp = emu.ram(0, 256)
    def z(n, k=1, signo=False):
        return int.from_bytes(zp[DBG[n]:DBG[n] + k], "little", signed=signo)
    return dict(x=z("y_wx", 2), y=z("y_wy"), vx=z("y_vx", 2, True) / 256,
                vy=z("y_vy", 2, True) / 256, suelo=z("y_suelo"), est=z("y_est"),
                lanza=z("l_est"), lx=z("l_x", 2), ly=z("l_y"), izq=z("y_izq"),
                frame=z("y_frame"), cam=z("cam_x", 2))


def hasta(cond, seg, paso=0.02):
    fin = time.time() + seg
    while time.time() < fin:
        e = estado()
        if cond(e):
            return e
        time.sleep(paso)
    return None


def ir_a(x, margen=3, seg=20):
    """Camina hasta y_wx ~ x (sin saltar) y para."""
    fin = time.time() + seg
    while time.time() < fin:
        e = estado()
        if abs(e["x"] - x) <= margen and abs(e["vx"]) < 0.3:
            emu.joy_release()
            return e
        emu.joy_release()
        if abs(e["x"] - x) > margen:
            lado = "right" if e["x"] < x else "left"
            emu.joy([lado], 0)
            time.sleep(0.03 if abs(e["x"] - x) < 20 else 0.15)
            emu.joy_release()
        time.sleep(0.25)
    emu.joy_release()
    return estado()
