"""Propuesta: la recuperación de la Lanza en el combate con el General (mundo 3),
pensada para el juego (2026-12-12). No se usa en el build.

Uso: python tools/propuesta_jefe3.py carpeta

La secuencia (el General carga su estocada más fuerte, Yara salta por encima y
desvía la Lanza con la azagaya, la Lanza vuela hasta un trozo de suelo al otro
lado del puente, el puente se derrumba tras Yara, que corre y salta hasta ella;
el General no puede cruzar) con las cifras de sprites que dejaría en la placa.

Presupuesto de sprites (OAM sombra de 32): Yara 11, el General 14, la Lanza 3 y
2 de efectos (chispa/polvo) = 30. El suelo que se derrumba es fondo (metatiles:
`cambia` de objetos.s), no gasta sprites.
  General 14 = máscara y corona 6 sprites de 8x8 (detalle de verdad: es lo que
               se mira), hombreras y torso 2 sprites SCALE2X (16x16: bloques
               de 2x2 píxeles), capa 2 SCALE2X, piernas 2 SCALE2X, brazo 2 de 8x8.
  Lanza 3    = 3 sprites de 8x8 (32x8 en horizontal; en diagonal y vertical, otros
               patrones: se gira con 3 dibujos y el volteo).
Escribe:
  jefe3_hoja.png   el General en 5 poses, a tamaño de juego y ampliado, con la
                   rejilla de sprites
  jefe3_lanza.gif  la secuencia entera
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import propuesta_jefe2 as pj  # noqa: E402
import propuesta_mundo2 as pm  # noqa: E402

W, H = 320, 240
SUELO = 176                                    # Y de la cara de arriba del suelo
BRONCE = (0x310, 0x962, 0xDB6)                 # oscuro, medio, luz
HIERRO = (0x112, 0x446, 0x99A)
CARMESI = (0x300, 0x822, 0xC43)
BRASA = 0xF73
OBS = (0x001, 0x123, 0x6AC)                    # la obsidiana: negra, con reflejo frío
PX = pm.pon_libre


# --- El General --------------------------------------------------------------
def mascara(img, x, y, ojos=0xF73, boca=False):
    """Máscara y corona de rayos: 24x16 a tamaño de juego (6 sprites de 8x8)."""
    for k, h in enumerate((6, 9, 12, 9, 6)):                  # la corona: cinco rayos
        cx = x + 2 + k * 5
        for yy in range(h):
            for xx in range(2 if yy > 3 else 1 + (yy < 2)):
                PX(img, cx + xx, y + 5 - yy + (1 if k % 2 else 0) + (12 - h) // 2 - 3 + 3, BRONCE[2 if yy > 2 else 1])
    for yy in range(5, 16):                                   # el rostro de bronce
        ancho = 12 - max(0, yy - 12) * 2
        for xx in range(ancho):
            c = BRONCE[1]
            if xx == 0 or yy == 5:
                c = BRONCE[2]
            if xx == ancho - 1 or yy == 15:
                c = BRONCE[0]
            PX(img, x + 6 + xx, y + yy, c)
    for xx in (0, 7):                                         # ojos: brasas
        for dy in (0, 1):
            PX(img, x + 8 + xx, y + 8 + dy, ojos)
            PX(img, x + 9 + xx, y + 8 + dy, ojos)
    for yy in range(10, 14):                                  # la nariz
        PX(img, x + 11, y + yy, BRONCE[0])
        PX(img, x + 12, y + yy, BRONCE[0])
    if boca:                                                  # colmillos de hierro
        for xx in range(8, 17, 2):
            PX(img, x + xx, y + 14, 0xEDB)
            PX(img, x + xx, y + 15, 0xEDB)
    for yy in range(5, 9):                                    # el velo carmesí a los lados
        PX(img, x + 5, y + yy, CARMESI[1])
        PX(img, x + 18, y + yy, CARMESI[1])


def bloque(img, x, y, c):
    """Un 'píxel' SCALE2X: 2x2."""
    for dy in (0, 1):
        for dx in (0, 1):
            PX(img, x + dx, y + dy, c)


def cuerpo(img, x, y, paso=0, brazos=0):
    """Hombreras, torso, capa y piernas en bloques de 2x2 (SCALE2X): rejilla de
    16 x 16 bloques = 32x32 px. paso: 0 quieto, 1-2 corriendo. brazos: 0 normal,
    1 abiertos (desarmado)."""
    def b(cx, cy, c):
        bloque(img, x + cx * 2, y + cy * 2, c)
    for cy in range(2, 13):                                   # capa (detrás, a la derecha)
        for cx in range(9, 16 - (cy - 2) // 4):
            b(cx, cy, CARMESI[0 if cx == 15 - (cy - 2) // 4 else 1])
    for cx in range(0, 16):                                   # hombreras con púas
        if cx in (0, 1, 14, 15):
            b(cx, 0 if cx in (0, 15) else 1, HIERRO[2])
            b(cx, 2, HIERRO[1])
        elif cx in (2, 3, 12, 13):
            b(cx, 1, HIERRO[1])
            b(cx, 2, HIERRO[0])
    for cy in range(2, 8):                                    # torso carmesí con peto
        for cx in range(4, 12):
            c = CARMESI[1]
            if 6 <= cx <= 9 and cy < 7:
                c = BRONCE[1]
            if cx in (6, 9) and cy < 7:
                c = BRONCE[2] if cx == 6 else BRONCE[0]
            b(cx, cy, c)
    for cx in range(4, 12):                                   # cinto
        b(cx, 8, BRONCE[2] if cx % 3 == 0 else BRONCE[1])
    for cy in range(9, 11):                                   # faldón
        for cx in range(4, 12):
            b(cx, cy, CARMESI[0 if cx in (4, 11) else 1])
    piernas = {0: ((5, 5), (9, 9)), 1: ((4, 6), (10, 8)), 2: ((6, 4), (8, 10))}[paso]
    for (a0, a1) in piernas:                                  # dos piernas
        for cy in range(11, 16):
            xx = a0 + (cy - 11) * (a1 - a0) // 4
            b(xx, cy, HIERRO[1])
            b(xx + 1, cy, HIERRO[0] if cy < 15 else HIERRO[2])
    if brazos:                                                # brazos abiertos
        for k in range(4):
            b(1 - k // 2, 3 + k, BRONCE[1])
            b(14 + k // 2, 3 + k, BRONCE[1])


def lanza_linea(img, x0, y0, x1, y1, brillo=False):
    """La Lanza de Obsidiana: asta negra con reflejo y hoja ancha en la punta."""
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    dx, dy = (x1 - x0) / n, (y1 - y0) / n
    for k in range(n + 1):
        x, y = x0 + dx * k, y0 + dy * k
        grueso = 3 if k > n - 9 else 2
        for g in range(grueso):
            PX(img, int(round(x - dy * (g - .5))), int(round(y + dx * (g - .5))), OBS[0 if g else 1])
        PX(img, int(round(x)), int(round(y - 1)), OBS[2] if k % 4 == 0 else OBS[1])
    if brillo:                                                # resplandor de lava en la hoja
        for k in range(n - 9, n + 1):
            PX(img, int(x0 + dx * k), int(y0 + dy * k - 2), BRASA)


def general(img, x, y, pose, t=0):
    """(x, y) = esquina de arriba a la izquierda del General (32x48), mirando a la
    izquierda. Poses: guardia, carga, estocada, desarmado, corre."""
    paso = (t // 2 % 2 + 1) if pose == "corre" else 0
    cuerpo(img, x, y + 16, paso, 1 if pose == "desarmado" else 0)
    mascara(img, x + 4, y, boca=pose in ("estocada", "desarmado"),
            ojos=0xFD7 if pose in ("carga", "estocada") else BRASA)
    mano = {"guardia": (x + 2, y + 28), "carga": (x + 12, y + 30),
            "estocada": (x - 8, y + 32)}.get(pose)
    if mano:                                                  # brazo de 2 sprites de 8x8
        for k in range(8):
            PX(img, mano[0] + 4 + k, y + 24 + (mano[1] - y - 24) * k // 8, BRONCE[1])
            PX(img, mano[0] + 4 + k, y + 25 + (mano[1] - y - 24) * k // 8, BRONCE[0])


def lanza_mano(img, x, y, pose):
    mano = {"guardia": (x + 2, y + 30, -24, -10), "carga": (x + 12, y + 31, -4, 14),
            "estocada": (x - 8, y + 33, -36, -1)}[pose]
    hx, hy, tx, ty = mano
    lanza_linea(img, hx + 14 if pose == "carga" else hx + 10, hy + (-6 if pose == "carga" else 2),
                hx + tx, hy + ty, brillo=pose != "guardia")


# --- Escena -------------------------------------------------------------------
BLOQUES = list(range(0, 20))        # columnas de 16 px del suelo
ESTABLE = range(0, 10)              # 0-159: la plataforma
PUENTE = range(10, 14)              # 160-223: se derrumba
ISLA = range(14, 18)                # 224-287: el trozo de suelo donde cae la Lanza


def cielo(img, t):
    for y in range(24, H):
        k = max(0, min(1, (y - 24) / 170))
        c = 0x201 if k < .15 else 0x412 if k < .35 else 0x823 if k < .55 else 0xB42 if k < .75 else 0xE74
        for x in range(W):
            if ((x + y) & 1) and k > .1 and k < .98:
                continue
            PX(img, x, y, c)
        for x in range(W):                                    # tramado entre bandas
            if (x + y) & 1:
                PX(img, x, y, (0x201, 0x412, 0x823, 0xB42, 0xE74)[min(4, int(k * 5.4))])
    for x in range(0, W):                                     # el volcán a lo lejos
        alto = max(0, 62 - abs(x - 70) * 0.55)
        for y in range(int(150 - alto), 176):
            PX(img, x, y, 0x200)
    for k in range(4):                                        # brasas que suben
        PX(img, 58 + k * 6 + int(3 * math.sin(t * .4 + k)), 96 - ((t * 2 + k * 13) % 40), 0xFC5)
    for x in range(0, W, 24):                                 # la muralla de fondo, almenada
        pm.rect(img, x, 130, x + 18, 176, 0x310)
        pm.rect(img, x, 124, x + 6, 130, 0x310)
        pm.rect(img, x + 12, 124, x + 18, 130, 0x310)
        pm.rect(img, x + 3, 140, x + 7, 150, 0x742)
    for y in range(206, H):                                   # la lava
        for x in range(W):
            o = math.sin(x * .12 + t * .35 + y * .4)
            PX(img, x, y, 0xFD6 if o > .85 else (0xF83 if o > .0 else 0xD41))


def bloque_suelo(img, x, y, sacude=0):
    x += (1 if sacude and sacude % 2 else 0) * (1 if sacude % 4 < 2 else -1)
    pm.rect(img, x, y, x + 16, y + 16, 0x421)
    pm.rect(img, x, y, x + 16, y + 2, 0x964)
    pm.rect(img, x, y + 14, x + 16, y + 16, 0x210)
    pm.rect(img, x + 15, y, x + 16, y + 16, 0x210)
    for (rx, ry) in ((3, 5), (11, 5), (3, 10), (11, 10)):
        PX(img, x + rx, y + ry, 0xDB6)


def estado_bloque(c, t):
    """0 firme, 1 temblando, 2 cayendo (+ ticks)."""
    if c not in PUENTE:
        return 0, 0
    cae = 46 + (c - 10) * 3
    if t < cae - 3:
        return 0, 0
    if t < cae:
        return 1, cae - t
    return 2, t - cae


def suelo(img, t):
    for c in BLOQUES:
        x = c * 16
        if c in (18, 19):
            continue
        if c in (10, 11, 12, 13) or c in ISLA:
            pass
        e, k = estado_bloque(c, t)
        if e == 0:
            for fila in range(2):
                bloque_suelo(img, x, SUELO + fila * 16)
        elif e == 1:
            bloque_suelo(img, x, SUELO, k)
            bloque_suelo(img, x, SUELO + 16, k)
        else:
            dy = int(1.3 * k * k)
            if SUELO + dy < 230:
                bloque_suelo(img, x, SUELO + dy)
                bloque_suelo(img, x, SUELO + 16 + dy)
            if k < 5:
                for p in range(6):                            # polvo del desprendimiento
                    PX(img, x + 2 + p * 2, SUELO - 2 - k - p % 2, 0xBBB)


def yara(t):
    """Devuelve (x, y de los pies arriba, frame, espejo, nota)."""
    if t < 10:
        return 40, "QUIETA%d_L" % (t // 2 % 8 + 1), 0
    if t < 18:
        return 40 + min(20, (t - 10) * 3), "CAMINA%d_L" % (t % 8 + 1), 0
    if t < 22:                                                # salta sobre la estocada
        k = (t - 18) / 3
        return 60 + int(10 * k), "SJ%d_L" % (1 + min(5, int(k * 6))), int(math.sin(k * math.pi) * 30)
    if t < 28:
        return 70 + (t - 22) * 2, "SJ%d_L" % min(7, 3 + (t - 22)), max(0, 18 - (t - 22) * 5)
    if t < 30:
        return 82, "QUIETA1_L", 0
    if t < 52:                                                # corre por el puente
        return 82 + (t - 30) * 7, "CORRE%d_L" % (t % 8 + 1), 0
    if t < 58:                                                # salta al trozo de suelo
        k = (t - 52) / 5
        return 236 + int(6 * k), "SJ%d_L" % (1 + min(5, int(k * 6))), int(math.sin(k * math.pi) * 22)
    return 236 + 12, "QUIETA%d_L" % (t // 3 % 8 + 1), 0


def pos_general(t):
    if t < 24:
        return 150, "guardia" if t < 10 else "carga" if t < 18 else "estocada", 0
    if t < 30:
        return 150 + (t - 24), "desarmado", 0
    if t < 44:
        return 156 - (t - 30) * 0, "corre", 0
    return 156, "desarmado", 0


def vuelo_lanza(t):
    """Posición (centro) y ángulo de la Lanza en vuelo (t de 22 a 36)."""
    k = (t - 22) / 14
    x = 118 + 150 * k
    y = 156 - 90 * math.sin(k * math.pi) + 14 * k
    return int(x), int(y), k * 6.5


def escena(t):
    img = pm.lienzo(W, H, 0x201)
    cielo(img, t)
    suelo(img, t)
    gx, pose, _ = pos_general(t)
    gy = SUELO - 48
    if t < 22 or True:
        general(img, gx, gy, pose, t)
    if pose in ("guardia", "carga", "estocada") and t < 22:
        lanza_mano(img, gx, gy, pose)
    # Yara
    yx, frame, alto = yara(t)
    pj.yara_dibuja(img, yx, SUELO - 32 - alto, frame)
    # la estocada fuerte: aviso y golpe
    if 12 <= t < 18 and t % 2 == 0:
        for k in range(6):
            PX(img, gx - 2 + k, gy + 30 - k * 2, 0xFD7)       # destello del aviso en la punta
    if 22 <= t < 24:                                          # el choque: chispas
        for k in range(10):
            a = k * math.pi / 5 + t
            PX(img, int(104 + 8 * math.cos(a) * (t - 21)), int(SUELO - 40 + 8 * math.sin(a) * (t - 21)), 0xFFF)
    # la Lanza en el aire y en el suelo
    if 22 <= t < 36:
        x, y, a = vuelo_lanza(t)
        lanza_linea(img, int(x - 20 * math.cos(a)), int(y - 20 * math.sin(a)),
                    int(x + 20 * math.cos(a)), int(y + 20 * math.sin(a)), brillo=True)
    elif 36 <= t < 56:
        lanza_linea(img, 262, SUELO - 4, 286, SUELO - 6, brillo=True)
        if t % 6 < 3:                                         # destello para que se vea dónde está
            for k in range(3):
                PX(img, 274, SUELO - 10 - k * 2, 0xFFF)
    elif t >= 56:                                             # Yara la alza: luz de obsidiana
        yx, frame, alto = yara(t)
        base = yx + 12
        lanza_linea(img, base, SUELO - 32 - alto - 30, base + 1, SUELO - 32 - alto + 12, brillo=True)
        if t < 62:
            for k in range(16):
                a = k * math.pi / 8
                PX(img, int(base + 18 * math.cos(a) * (t - 55) / 3), int(SUELO - 40 + 18 * math.sin(a) * (t - 55) / 3), 0xFFF)
    # barra de vida del jefe
    pm.hud(img, nivel="VOLCAN 3-5")
    for k in range(8):
        pm.rect(img, 22 * 8 + k * 8 + 1, 17, 22 * 8 + k * 8 + 7, 22, 0xC32)
    # rótulo de la fase
    if t < 10:
        txt = "1 EL GENERAL CARGA"
    elif t < 18:
        txt = "2 SU ESTOCADA MAS FUERTE"
    elif t < 24:
        txt = "3 YARA SALTA Y LA DESVIA"
    elif t < 36:
        txt = "4 LA LANZA SALE VOLANDO"
    elif t < 52:
        txt = "5 EL PUENTE CAE: CORRE"
    elif t < 58:
        txt = "6 SALTA AL TROZO DE SUELO"
    else:
        txt = "7 LA OBSIDIANA ES SUYA"
    pj.etiqueta(img, 4, 28, txt, 0xFFF)
    pj.etiqueta(img, 4, 222, "SPRITES 30/32: YARA 11 GENERAL 14 LANZA 3 +2", 0xFFF)
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    gfx.png(os.path.join(carpeta, "jefe3_hoja.png"), _hoja(), 3)
    animar.gif(os.path.join(carpeta, "jefe3_lanza.gif"),
               [animar.escala(escena(t), 2) for t in range(72)], 100)
    print("listo")


def _hoja():
    """Poses del General a tamaño de juego, y a x3 las dos más importantes."""
    img = pm.lienzo(W, 196, 0xBCC)
    poses = ("guardia", "carga", "estocada", "desarmado", "corre")
    for i, p in enumerate(poses):
        base = pm.lienzo(60, 56, 0xBCC)
        general(base, 16, 4, p, 2)
        if p in ("guardia", "carga", "estocada"):
            lanza_mano(base, 16, 4, p)
        pj.etiqueta(img, 4 + i * 62, 4, p.upper()[:8], 0x000)
        for y in range(56):
            for x in range(60):
                img[14 + y][4 + i * 62 + x] = base[y][x]
    for i, p in enumerate(("guardia", "estocada")):
        base = pm.lienzo(60, 56, 0xBCC)
        general(base, 16, 4, p, 0)
        lanza_mano(base, 16, 4, p)
        for y in range(56):
            for x in range(60):
                for dy in range(2):
                    for dx in range(2):
                        img[74 + y * 2 + dy][4 + i * 124 + x * 2 + dx] = base[y][x]
    pj.etiqueta(img, 4, 66, "X2: LA MASCARA CON DETALLE, EL CUERPO EN BLOQUES", 0x000)
    return img


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo3")
