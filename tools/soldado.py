"""Rediseño del soldado del imperio (propuesta, 2026-11-30).

Uso: python tools/soldado.py carpeta                     (la propuesta: hojas y GIF)
     python tools/soldado.py build/soldado.txt build/soldado_frames.txt

El de ahora: un casco redondo, una coraza que se confunde con la falda y sólo
2 dibujos de cuerpo al andar y 1 de ataque. La propuesta conserva las
piernas (el esqueleto de tools/piernas.py, como las de Yara) y rehace
cabeza, cuerpo y armas, con más dibujos: andar (4), atacar (guardia, golpe,
recuperar) y herido. 16x32, una sola paleta (s1: cuero oscuro, bronce,
brillo); sin piel a la vista: el imperio va enmascarado.

  A  hoplita: casco de bronce con cresta oscura, máscara con ranura para los
     ojos, escudo redondo delante y espada corta;
  B  guerrero del sol: máscara de bronce con rayos (el sol del imperio), cota
     de escamas y espada curva, sin escudo.

Escribe en la carpeta una hoja PNG por variante (con el soldado de ahora
para comparar), un GIF por animación y cuenta los patrones distintos.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import galeria  # noqa: E402

PIERNAS = "build/piernas.txt"
PAL_S1 = 1


# ------------------------------------------------------------ lienzo
class Lienzo:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.g = [["."] * w for _ in range(h)]

    def px(self, x, y, v):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.g[y][x] = v

    def rect(self, x0, y0, x1, y1, v):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, v)

    def linea(self, x0, y0, x1, y1, v):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            self.px(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n, v)

    def circulo(self, cx, cy, r, relleno, borde):
        for y in range(self.h):
            for x in range(self.w):
                d = math.hypot(x - cx, y - cy)
                if d <= r:
                    self.g[y][x] = borde if d > r - 1 else relleno

    def filas(self):
        return ["".join(f) for f in self.g]


# ------------------------------------------------------------ A: hoplita
CASCO_A = [                                     # casco corintio de perfil, mirando a la derecha
    "...11111111.....",                         # cresta de crin, gruesa, de atrás a delante
    "..1222222221....",
    ".1211111111.....",
    "..1.1233321.....",                         # cúpula con brillo
    "....12333321....",
    "...1223332211...",
    "...12222111111..",                         # ranura de los ojos (T)
    "...1222221.21...",                         # carrillera y guarda de la nariz
    "...1122221.21...",
    "....1111111.1...",
]


def cabeza_a(atras=0):
    return [("." * atras + r)[:16] if atras >= 0 else r for r in CASCO_A] if not atras else            [(r[1:] + ".") for r in CASCO_A]


CORAZA_A = [                                    # coraza de bronce: pecho, brazo de atrás
    ".....1111.......",
    "....122221......",
    "...12333221.....",
    "...12332221.....",
    "..1122222221....",
    "..1212222221....",
    "...12222221.....",
    "...11111111.....",                         # cinturón
    "...12121212.....",                         # falda de tiras
    "...12121212.....",
    "...11111111.....",
    "................",
]


def espada_alta():
    """Guardia: la espada alzada por detrás del casco (capa propia, en y 0)."""
    c = Lienzo(16, 14)
    c.rect(5, 9, 6, 10, "1")                          # el puño, sobre el hombro
    c.linea(4, 8, 1, 1, "3")
    c.linea(5, 8, 2, 1, "2")
    c.linea(3, 9, 6, 7, "1")                          # la guarda
    return c.filas()


ESCUDO = "oblicuo"                                  # forma del escudo (ver escudo_en)


def escudo_en(c, cx, cy, atras=False):
    """El escudo, según ESCUDO: «grande» (redondo de 10 px con un sol),
    «alargado» (alto y ovalado, con nervio y umbo) o «ninguno»."""
    if ESCUDO == "oblicuo":                           # a tres cuartos: óvalo, la cara clara
        rx, ry = 3.1, 5.3                             # (contrasta con la coraza)
        for y in range(c.h):
            for x in range(c.w):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if d <= 1:                            # borde grueso a la izquierda
                    borde = d > (0.45 if x < cx else 0.78)
                    c.g[y][x] = "1" if borde else ("2" if atras else "3")
        if not atras:                                 # el sol, en escorzo
            c.linea(cx + 1, cy - 2, cx + 1, cy + 2, "2")
            c.linea(cx, cy, cx + 2, cy, "2")
            c.px(cx + 1, cy, "1")
    elif ESCUDO == "grande":
        c.circulo(cx, cy, 4.9, "2", "1")
        if not atras:
            for dx, dy in ((0, -2), (0, 2), (-2, 0), (2, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                c.px(cx + dx, cy + dy, "3")           # el sol: rayos
            c.px(cx, cy, "1")
    elif ESCUDO == "alargado":
        for y in range(c.h):
            for x in range(c.w):
                d = ((x - cx) / 2.6) ** 2 + ((y - cy) / 6.2) ** 2
                if d <= 1:
                    c.g[y][x] = "1" if d > 0.62 else "2"
        if not atras:
            c.linea(cx, cy - 4, cx, cy + 4, "3")      # nervio central
            c.px(cx, cy, "1")
            c.px(cx - 1, cy, "3")
            c.px(cx + 1, cy, "3")


def torso_a(escudo="delante", espada="baja"):
    c = Lienzo(16, 14)
    if escudo == "atras":                             # (el escudo, detrás del cuerpo)
        escudo_en(c, 4, 6, atras=True)
    for y, r in enumerate(CORAZA_A):
        for x, v in enumerate(r):
            if v != ".":
                c.px(x, y, v)
    c.px(8, 7, "3")                                   # hebilla

    def hoja(x0, y0, x1, y1):                         # espada: hoja de 2 px y guarda
        c.linea(x0, y0, x1, y1, "3")
        dx, dy = (1, 0) if abs(y1 - y0) > abs(x1 - x0) else (0, 1)
        c.linea(x0 + dx, y0 + dy, x1 + dx, y1 + dy, "2")
    if espada == "baja":                              # baja y atrás, en el puño
        c.rect(2, 5, 3, 6, "1")
        c.linea(1, 7, 4, 7, "1")                      # la guarda
        hoja(2, 8, 0, 13)
    elif espada == "alta":                            # (la hoja va en espada_alta)
        pass
    elif espada == "golpe":                           # estocada por encima del escudo
        c.rect(10, 3, 11, 4, "1")
        hoja(12, 3, 15, 3)
    elif espada == "recupera":
        c.rect(10, 5, 11, 6, "1")
        hoja(12, 6, 15, 8)
    if ESCUDO == "ninguno":                           # sin escudo: el brazo de delante
        if escudo in ("delante", "alto"):
            c.rect(9, 3, 10, 6, "1")
            c.rect(10, 6, 11, 7, "1")
            c.px(10, 4, "2")
    elif escudo == "delante":
        escudo_en(c, 11, 6)
    elif escudo == "alto":                            # herido: el escudo arriba
        escudo_en(c, 11, 4)
    return c.filas()


# Piernas propias (no las del esqueleto de Yara): muslo oscuro, greba de
# bronce con brillo en la espinilla y sandalia; la pierna lejana, más oscura.
# Articulaciones (cadera, rodilla, tobillo) en un lienzo de 16x14 (y 18-31).
POSES = {
    "adelante":  ((8, 0), (10, 6), (11, 12)),
    "atras":     ((7, 0), (5, 6), (3, 11)),
    "apoyo":     ((8, 0), (8, 6), (8, 12)),
    "levantada": ((7, 0), (10, 5), (8, 9)),
    "firme_d":   ((9, 0), (10, 6), (11, 12)),
    "firme_a":   ((7, 0), (6, 6), (5, 12)),
    "zancada_d": ((9, 0), (12, 5), (12, 12)),
    "zancada_a": ((7, 0), (4, 6), (1, 11)),
}


def pierna(c, pose, cerca):
    """Muslo de 3 px (cuero: bronce con contorno oscuro), greba de 3 px (la
    cercana con brillo en la espinilla; la lejana, más apagada) y sandalia."""
    (hx, hy), (kx, ky), (ax, ay) = POSES[pose]
    for dx, v in ((-1, "1"), (1, "1"), (0, "2")):     # muslo
        c.linea(hx + dx, hy, kx + dx, ky, v)
    for dx, v in ((-1, "1"), (1, "3" if cerca else "1"), (0, "2")):    # greba
        c.linea(kx + dx, ky, ax + dx, ay, v)
    c.linea(kx - 1, ky, kx + 1, ky, "1")              # la rodilla
    c.linea(ax - 1, ay + 1, ax + 2, ay + 1, "1")      # la sandalia, hacia delante
    c.px(ax + 2, ay, "1")


# --- piernas con el esqueleto de tools/piernas.py (como las de Yara) ------
# Mismos ángulos del ciclo de marcha; vestidas de soldado y más gruesas:
# muslo de cuero (bronce con contorno), greba de bronce (con brillo en la
# pierna cercana) y sandalia oscura.
import piernas as esq  # noqa: E402

POSES_ESQ = {                                   # (muslo, rodilla, pie) cercana y lejana
    "FIRME":    ((12, 8, 0), (-12, 10, 5)),
    "ESTOCADA": esq.POSES["ESTOCADA"],
    "HERIDA":   esq.POSES["HERIDA"],
}


def pinta_soldado(g, pts, cerca):
    cad, rod, tob, pun = pts
    segs = [(cad, rod, 2.5, 2.0, "muslo"), (rod, tob, 2.0, 1.5, "greba"), (tob, pun, 1.3, 1.0, "pie")]
    for y in range(esq.ALTO):
        for x in range(esq.ANCHO):
            px, py = x + 0.5, y + 0.5
            mejor = None
            for a, b, ra, rb, que in segs:
                d, t, lado = esq.dist_seg(px, py, a, b)
                r = ra + (rb - ra) * t
                if d <= r:
                    borde = d > r - 0.9
                    if que == "greba" and t > 0.82:
                        que = "pie"                   # la tira de la sandalia
                    mejor = (que, borde, lado)
            if mejor is None:
                continue
            que, borde, lado = mejor
            if que == "pie":
                c = "1"
            elif que == "muslo":
                c = "1" if borde else "2"
            else:                                     # greba
                if cerca:
                    c = ("2" if lado > 0 else "3") if borde else "3"
                else:
                    c = "1" if borde else "2"
            g[y][x] = c


def piernas_esq(p=None, pose=None):
    """Filas de la parte (16x18) y la fila más baja con algo (el suelo)."""
    g = [["."] * esq.ANCHO for _ in range(esq.ALTO)]
    if pose:
        cerca = esq.puntos(None, 0, POSES_ESQ[pose][0])
        lejos = esq.puntos(None, 0, POSES_ESQ[pose][1])
    else:
        lejos = esq.puntos("caminar", (p + 0.5) % 1.0)
        cerca = esq.puntos("caminar", p)
    pinta_soldado(g, lejos, False)
    pinta_soldado(g, cerca, True)
    filas = ["".join(f) for f in g]
    return filas, max(i for i, f in enumerate(filas) if f.strip("."))


N_PASO = 6                                          # fases del caminar (8: 66 patrones; 6: 53)
BOTE = (-2, -1)                                     # sube y baja del cuerpo (px): 2 alturas, como las piernas


def piernas(cerca, lejos):
    c = Lienzo(16, 14)
    pierna(c, lejos, False)
    pierna(c, cerca, True)
    return c.filas()


# ------------------------------------------------------------ B: guerrero del sol
def cabeza_b(atras=0):
    c = Lienzo(16, 10)
    c.rect(4 - atras, 2, 8 - atras, 8, "1")           # la nuca: tela oscura
    c.circulo(9.5 - atras, 5, 3.3, "2", "1")          # la máscara del sol
    c.px(10 - atras, 4, "1")                          # ojo
    c.linea(9 - atras, 7, 11 - atras, 7, "1")         # boca
    c.px(8 - atras, 3, "3")
    c.px(9 - atras, 3, "3")
    for k in range(8):                                # los rayos
        a = k * math.pi / 4
        c.px(9.5 - atras + 4.6 * math.cos(a), 5 + 4.6 * math.sin(a), "3")
    return c.filas()


def torso_b(espada="baja"):
    c = Lienzo(16, 12)
    for y in range(0, 7):                             # cota de escamas
        for x in range(5, 12):
            c.px(x, y, "2" if (x + y) % 2 else "1")
    c.linea(5, 0, 11, 0, "2")
    c.linea(5, 0, 5, 6, "1")
    c.rect(5, 7, 11, 7, "1")
    c.px(8, 7, "3")
    for x in range(5, 12):
        for y in range(8, 11):
            c.px(x, y, "1" if x % 3 == 0 else "2")
    if espada == "baja":                              # espada curva, delante y baja
        c.px(11, 5, "1")
        for k, (x, y) in enumerate(((12, 6), (13, 7), (14, 8), (14, 9), (13, 10))):
            c.px(x, y, "3")
    elif espada == "alta":                            # alzada detrás de la cabeza
        for x, y in ((7, 1), (6, 0), (5, -1), (5, -2), (6, -3)):
            c.px(x, y, "3")
        c.px(8, 2, "1")
    elif espada == "golpe":                           # tajo hacia delante
        c.px(11, 4, "1")
        for x, y in ((12, 4), (13, 4), (14, 5), (15, 6), (15, 7)):
            c.px(x, y, "3")
    elif espada == "recupera":
        c.px(11, 6, "1")
        for x, y in ((12, 8), (13, 9), (14, 10), (15, 10)):
            c.px(x, y, "3")
    return c.filas()


# ------------------------------------------------------------ frames
def frames(var):
    """(nombre, capas): cabeza, torso y piernas como en gfx/enemigos/frames.txt."""
    cab, tor = (cabeza_a, torso_a) if var == "A" else (cabeza_b, torso_b)
    partes = {}

    def parte(nombre, filas):
        partes[nombre] = filas
        return nombre
    ca = parte("CAB", cab())
    ca_atras = parte("CAB_ATRAS", cab(1))
    if var == "A":
        t_baja = parte("TOR", tor("delante", "baja"))
        t_alta = parte("TOR_ALTA", tor("delante", "alta"))
        t_golpe = parte("TOR_GOLPE", tor("atras", "golpe"))
        t_rec = parte("TOR_REC", tor("delante", "recupera"))
        t_her = parte("TOR_HER", tor("alto", "baja"))
    else:
        t_baja = parte("TOR", tor("baja"))
        t_alta = parte("TOR_ALTA", tor("alta"))
        t_golpe = parte("TOR_GOLPE", tor("golpe"))
        t_rec = parte("TOR_REC", tor("recupera"))
        t_her = parte("TOR_HER", tor("baja"))
    fr = []
    # andar: N_PASO fases del esqueleto; el pie más bajo toca el suelo (fila
    # 30) y el cuerpo sube y baja con él (3 px como mucho)
    for k in range(N_PASO):
        filas, baja = piernas_esq(k / N_PASO)
        d = max(-2, min(1, esq.SUELO - (18 + baja)))  # las piernas: el pie en el suelo
        dy = max(BOTE[0], min(BOTE[1], d))             # el cuerpo: 2 alturas
        pn = parte("PIER_%d" % k, filas)
        fr.append(("ANDA%d" % (k + 1), [(ca, 0, 1 + dy), (t_baja, 0, 9 + dy), (pn, -2, 18 + d)]))
    filas, baja = piernas_esq(pose="FIRME")
    firme = parte("PIER_FIRME", filas)
    dyf = esq.SUELO - (18 + baja)
    filas, baja = piernas_esq(pose="ESTOCADA")
    zancada = parte("PIER_ZANCADA", filas)
    dyz = esq.SUELO - (18 + baja)
    if var == "A":
        partes["ESPADA_ALTA"] = espada_alta()
        fr.append(("GUARDIA", [(ca, 0, 1 + dyf), (t_alta, 0, 9 + dyf), ("ESPADA_ALTA", 0, 1 + dyf), (firme, -2, 18 + dyf)]))
    else:
        fr.append(("GUARDIA", [(ca, 0, 1 + dyf), (t_alta, 0, 9 + dyf), (firme, -2, 18 + dyf)]))
    fr.append(("GOLPE", [(ca, 1, 2 + dyz), (t_golpe, 1, 10 + dyz), (zancada, -2, 18 + dyz)]))
    fr.append(("RECUPERA", [(ca, 0, 2 + dyz), (t_rec, 0, 10 + dyz), (zancada, -2, 18 + dyz)]))
    fr.append(("HERIDO", [(ca_atras, 0, 1 + dyf), (t_her, 0, 9 + dyf), (firme, -2, 18 + dyf)]))
    return partes, fr


# ------------------------------------------------------------ el arquero
# Del mismo ejército: el mismo casco y las piernas firmes del hoplita (los
# comparten: menos patrones); túnica de cuero oscura con la correa del
# carcaj, el carcaj a la espalda (las plumas asoman sobre el hombro) y un
# arco largo. No camina: está quieto en lo alto y dispara.
TUNICA = [
    ".....1111.......",
    "....121121......",
    "...1121112......",                         # la correa del carcaj, en diagonal
    "...1112111......",
    "..11111211......",
    "..1111112111....",
    "...11111121.....",
    "...12222222.....",                         # cinturón de bronce
    "...11211211.....",                         # faldón
    "...11211211.....",
    "...11111111.....",
    "................",
    "................",
    "................",
]


def torso_arquero(brazo):
    c = Lienzo(16, 14)
    c.rect(1, -1, 3, 7, "2")                          # el carcaj a la espalda
    c.linea(1, -1, 1, 7, "1")
    c.px(2, 2, "1")
    for y, r in enumerate(TUNICA):
        for x, v in enumerate(r):
            if v != ".":
                c.px(x, y, v)
    if brazo == "bajo":                               # el brazo con el arco, abajo
        c.rect(9, 3, 10, 7, "1")
        c.px(10, 8, "2")
    else:                                             # los dos brazos arriba: tensa
        c.linea(9, 2, 13, 2, "1")                     # el brazo del arco, estirado
        c.linea(9, 3, 13, 3, "2")
        c.rect(7, 2, 8, 3, "1")                       # la mano de la cuerda, atrás
    return c.filas()


def plumas():
    """Las plumas de las flechas del carcaj, sobre el hombro (capa en y 0)."""
    c = Lienzo(16, 10)
    for x, y in ((1, 6), (2, 5), (3, 6), (2, 7)):
        c.px(x, y, "3")
    return c.filas()


def arco(estado):
    """El arco en una capa de 16x32: «bajo» (vertical, a un lado, en
    reposo), «tenso» (delante, cuerda en V hasta la mano y flecha montada) o
    «suelto» (la cuerda recta, la flecha ya fuera)."""
    c = Lienzo(16, 32)
    if estado == "bajo":
        cx, y0, y1 = 12, 13, 27
    else:
        cx, y0, y1 = 13, 4, 18
    medio = (y0 + y1) // 2
    for y in range(y0, y1 + 1):                       # la madera, curva
        x = cx + round(1.6 * math.sin(math.pi * (y - y0) / (y1 - y0)))
        c.px(x, y, "2")
        c.px(x - 1, y, "1")
    c.px(cx, y0, "1")
    c.px(cx, y1, "1")
    if estado == "bajo":
        c.linea(cx - 1, y0, cx - 1, y1, "3")          # la cuerda
    elif estado == "tenso":
        c.linea(cx - 1, y0, 8, medio, "3")            # cuerda en V hasta la mano
        c.linea(cx - 1, y1, 8, medio, "3")
        c.linea(8, medio, 15, medio, "3")             # la flecha
        c.px(15, medio, "1")
    else:
        c.linea(cx - 1, y0, cx - 1, y1, "3")
    return c.filas()


def frames_arquero():
    partes = {"CAB": cabeza_a(), "PLUMAS": plumas()}
    filas, baja = piernas_esq(pose="FIRME")
    partes["PIER_FIRME"] = filas
    dyf = esq.SUELO - (18 + baja)
    partes["TUN_BAJO"] = torso_arquero("bajo")
    partes["TUN_ARRIBA"] = torso_arquero("arriba")
    for e in ("bajo", "tenso", "suelto"):
        partes["ARCO_" + e.upper()] = arco(e)
    base = [("PLUMAS", 0, 1 + dyf), ("CAB", 0, 1 + dyf)]
    pier = ("PIER_FIRME", -2, 18 + dyf)
    fr = [("ARQ_QUIETO", base + [("TUN_BAJO", 0, 9 + dyf), pier, ("ARCO_BAJO", 0, dyf)]),
          ("ARQ_APUNTA", base + [("TUN_ARRIBA", 0, 9 + dyf), pier, ("ARCO_TENSO", 0, dyf)]),
          ("ARQ_SUELTA", base + [("TUN_ARRIBA", 0, 9 + dyf), pier, ("ARCO_SUELTO", 0, dyf)])]
    return partes, fr


def compone(var):
    cfg = animar.lee(PIERNAS)
    cfg["w"], cfg["h"] = 16, 32
    partes, fr = frames_arquero() if var == "ARQ" else frames(var)
    cfg["partes"].update(partes)
    out = []
    for nombre, capas in fr:
        cs = [(c[0], c[1], c[2], False, 0, c[3] if len(c) > 3 else None) for c in capas]
        out.append((nombre, ["".join(f) for f in animar.compone(cfg, cs)]))
    return out


def patrones(fs):
    vistos = set()
    for _, f in fs:
        for ty in range(4):
            for tx in range(2):
                t = tuple(r[tx * 8:tx * 8 + 8] for r in f[ty * 8:ty * 8 + 8])
                if any(c != "." for r in t for c in r):
                    vistos.add(t)
    return len(vistos)


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    act = galeria.enemigos()
    actual = []                                     # (el de antes ya no está en el juego)
    fs = dict(compone("A"))
    img = {n: galeria.rejilla(f, [PAL_S1]) for n, f in fs.items()}
    anda = [img["ANDA%d" % (k + 1)] for k in range(N_PASO)]
    galeria.guarda(carpeta, "soldado_hoja", actual + anda + [img[n] for n in ("GUARDIA", "GOLPE", "RECUPERA", "HERIDO")], 0)
    galeria.guarda(carpeta, "soldado_anda", anda, 130)
    galeria.guarda(carpeta, "soldado_ataca", [anda[0], img["GUARDIA"], img["GUARDIA"], img["GOLPE"], img["GOLPE"],
                                              img["RECUPERA"], anda[0]], 120)
    galeria.guarda(carpeta, "soldado_herido", [anda[0], img["HERIDO"], img["HERIDO"], anda[0]], 160)
    print("soldado: %d patrones" % patrones(list(fs.items())))





# ------------------------------------------------------------ exporta
# Para tools/enemigos.py: las partes (build/soldado.txt, formato de
# tools/animar.py) y las líneas de frames (build/soldado_frames.txt, formato
# de gfx/enemigos/frames.txt). Nombres de los frames del juego:
NOMBRES = {"ANDA%d" % (k + 1): "SOLDADO%d" % (k + 1) for k in range(N_PASO)}
NOMBRES.update({"GUARDIA": "SOLDADO_GUARDIA", "GOLPE": "SOLDADO_GOLPE",
                "RECUPERA": "SOLDADO_RECUPERA", "HERIDO": "SOLDADO_HERIDO",
                "ARQ_QUIETO": "ARQUERO1", "ARQ_APUNTA": "ARQUERO2", "ARQ_SUELTA": "ARQUERO3"})


def exporta(ruta_partes, ruta_frames):
    lin_p = ["# Generado por tools/soldado.py: no editar a mano."]
    lin_f = ["# Generado por tools/soldado.py: no editar a mano."]
    piernas_ya = set(animar.lee(PIERNAS)["partes"])
    for pref, (partes, fr) in (("SOL_", frames("A")), ("ARQ_", frames_arquero())):
        for nombre, filas in partes.items():
            w = max(len(f) for f in filas)
            lin_p.append("parte %s%s %dx%d" % (pref, nombre, w, len(filas)))
            lin_p += [f.ljust(w, ".") for f in filas]
            lin_p.append("")
        for nombre, capas in fr:
            cs = []
            for c in capas:
                p = c[0] if c[0] in piernas_ya and c[0] not in partes else pref + c[0]
                cs.append("%s %d %d%s" % (p, c[1], c[2], (" m=" + c[3]) if len(c) > 3 else ""))
            lin_f.append("%s 16x32 1 = capas %s" % (NOMBRES[nombre], ", ".join(cs)))
    open(ruta_partes, "w", encoding="utf-8").write("\n".join(lin_p) + "\n")
    open(ruta_frames, "w", encoding="utf-8").write("\n".join(lin_f) + "\n")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1].endswith(".txt"):
        exporta(sys.argv[1], sys.argv[2])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/soldado")
