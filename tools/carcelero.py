"""Propuesta: el carcelero del mundo 2 (2026-12-06). No se usa en el build.

Uso: python tools/carcelero.py [carpeta]

Del mismo ejército que el soldado del mundo 1 (tools/soldado.py): 16x32, la
misma paleta s1 (cuero oscuro, bronce, brillo), máscara de bronce y las
mismas piernas por esqueleto (tools/piernas.py: el ciclo de marcha de Yara),
así que comparte con el soldado los patrones de las piernas.

Lo que lo distingue: capucha de cuero con la máscara de rejilla, más ancho y
pesado (jubón tachonado, barriga), el aro de llaves en la cadera y el
látigo. El brazo es un esqueleto (hombro, codo, mano) y el látigo, una
cadena de 14 tramos de 3 px: cada tramo sigue al anterior con retraso, así
que el chasquido se ve como una onda que viaja hasta la punta.

Animaciones: ANDA (6), PREPARA (2), CHASQUIDO (3), RECOGE (2), HERIDO (1).
El látigo llega a 40 px por delante: fuera del cuerpo va en sprites aparte.
Escribe carcelero_hoja.png, un GIF por animación y carcelero_zoom.png (con
el soldado del mundo 1 al lado), y cuenta los patrones.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import gfx  # noqa: E402
import piernas as esq  # noqa: E402
import soldado  # noqa: E402

MUSLO, ESPINILLA, PIE_L = 9.2, 8.6, 3.2

# Paletas: el oscuro es común (así una celda puede cambiar de paleta sin que
# se note el contorno) y cada celda de 8x8 (cada sprite) elige la suya según
# el material que más tiene. Las cuatro las compartiría toda la escolta.
PALS = {
    "b": (0x101, 0x963, 0xEC7),                 # bronce: la máscara
    "l": (0x101, 0x632, 0xA64),                 # cuero rojizo: capucha, jubón, brazos, látigo
    "i": (0x101, 0x567, 0xACD),                 # hierro: grebas, brazal, llaves, tachones
    "r": (0x101, 0x612, 0xB34),                 # paño carmesí del imperio: calzas y faldón
    "s1": (0x211, 0x863, 0xDB6),                # (la del soldado del mundo 1, para comparar)
}
PAL = PALS["b"]


class Cuadro(list):
    """Filas de '1'-'3'/'.' y, en .m, el material de cada píxel."""
FONDO = 0xBCC                                   # fondo claro en las vistas: se ve el contorno oscuro
W, H = 56, 40                                   # cuerpo 16x40 (x 0-15); el látigo, hasta 55
SUELO = H - 1                                   # fila de las suelas


def cap(x, y, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - ax - t * dx, y - ay - t * dy) <= ra + (rb - ra) * t


def punto(o, ang, l):
    a = math.radians(ang)
    return (o[0] + l * math.sin(a), o[1] + l * math.cos(a))   # 0 = abajo, 90 = delante


class Lienzo:
    def __init__(self):
        self.g = [["."] * W for _ in range(H)]
        self.m = [["l"] * W for _ in range(H)]
        self.mat = "l"

    def px(self, x, y, v):
        x, y = int(x), int(y)
        if 0 <= x < W and 0 <= y < H:
            self.g[y][x] = v
            self.m[y][x] = self.mat

    def parte(self, f, relleno="2", luz=True, contorno=True):
        """Rellena la forma f(x, y); contorno oscuro y filo de luz arriba a la
        izquierda (la luz del juego viene de ahí, como en el soldado)."""
        m = [[f(x + .5, y + .5) for x in range(W)] for y in range(H)]
        for y in range(H):
            for x in range(W):
                if not m[y][x]:
                    continue
                fuera = lambda xx, yy: not (0 <= xx < W and 0 <= yy < H and m[yy][xx])
                if contorno and (fuera(x + 1, y) or fuera(x - 1, y) or fuera(x, y + 1) or fuera(x, y - 1)):
                    v = "1"
                elif luz and relleno == "2" and (fuera(x - 2, y) or fuera(x, y - 2)):
                    v = "3"
                else:
                    v = relleno
                self.g[y][x] = v
                self.m[y][x] = self.mat
        return m


# ------------------------------------------------------------ poses
# brazo: (ángulo del brazo, ángulo del antebrazo); látigo: ángulo del primer
# tramo, curvatura por tramo y onda (amplitud, frecuencia, fase).
POSES = {
    "anda":      dict(brazo=(15, 40), lat=("rollo",), lean=0, cab=0),
    "prepara1":  dict(brazo=(160, 200), lat=(200, 6, 10, .9, 0), lean=-6, cab=-4),
    "prepara2":  dict(brazo=(185, 230), lat=(250, 9, 14, .8, 1), lean=-10, cab=-6),
    "chasq1":    dict(brazo=(95, 110), lat=(150, -14, 30, .7, 2), lean=8, cab=6),
    "chasq2":    dict(brazo=(80, 90), lat=(92, -1.5, 10, .9, 3), lean=10, cab=8),
    "chasq3":    dict(brazo=(80, 88), lat=(90, 0, 0, 0, 0), lean=10, cab=8, chispa=True),
    "recoge1":   dict(brazo=(60, 70), lat=(75, 3.5, 8, 1.0, 4), lean=4, cab=2),
    "recoge2":   dict(brazo=(35, 45), lat=(40, 6, 5, 1.1, 5), lean=0, cab=0),
    "herido":    dict(brazo=(160, 150), lat=("rollo",), lean=-14, cab=-14),
}


def piernas(L, paso=None, pose_p=None, muslo_r=(2.9, 2.3), tela="r", greba="i", esp=ESPINILLA):
    """Pinta las piernas en L y devuelve la y de la cadera."""
    # --- piernas propias por esqueleto (los ángulos del ciclo de marcha de
    # Yara, tools/piernas.py), más largas y gruesas que las del soldado
    if paso is not None:
        cerca, lejos = esq.angulos("caminar", paso), esq.angulos("caminar", (paso + .5) % 1)
    else:
        cerca, lejos = pose_p or ((12, 8, 0), (-12, 10, 5))
    def pts(angs, cx):
        m, r, pi = angs
        cad = (cx, 0.0)
        rod = punto(cad, m, MUSLO)
        tob = punto(rod, m - r, esp)
        pun = punto(tob, 90 - pi, PIE_L)
        return cad, rod, tob, pun
    pc, pl = pts(cerca, 8.6), pts(lejos, 7.0)
    baja = max(max(q[1] for q in pc), max(q[1] for q in pl)) + 1.6
    cy = SUELO - baja                            # la cadera, para que el pie toque el suelo
    if paso is not None:
        cy = round(cy)
    def mueve(ps):
        return [(x, y + cy) for x, y in ps]
    pc, pl = mueve(pc), mueve(pl)
    for ps, cerca_ in ((pl, False), (pc, True)):
        cad, rod, tob, pun = ps
        L.mat = tela
        L.parte(lambda x, y: cap(x, y, cad, rod, *muslo_r), "2", luz=cerca_)                 # muslo: calzas
        L.parte(lambda x, y: cap(x, y, rod, tob, 2.3, 1.9), "2", luz=cerca_)                  # espinilla
        L.mat = "l"
        L.parte(lambda x, y: cap(x, y, (tob[0] - .4, tob[1] - 1.5), tob, 2.0, 1.9)
                or cap(x, y, (tob[0] - .6, tob[1] + .4), pun, 1.5, 1.2), "1", luz=False)          # bota
        rx, ry = rod
        L.px(rx - 1, ry, "1")                    # la rodilla
        L.px(rx, ry, "1")
        L.px(rx + 1, ry, "1")
    for y in range(32, H):                       # la última fila de sprites: grebas de hierro
        for x in range(W):
            if L.g[y][x] != ".":
                L.m[y][x] = greba
    return cy


def frame(pose, paso=None, golpe_llaves=0):
    p = POSES[pose]
    L = Lienzo()
    cy = piernas(L, paso)
    oy = cy - 18.0                               # el cuerpo va con la cadera
    rl = math.radians(p["lean"])
    pelv = (8.0, 18.0 + oy)
    oy = int(oy)
    hombro = (pelv[0] + 8 * math.sin(rl), pelv[1] - 8 * math.cos(rl))
    rc = math.radians(p["lean"] + p["cab"])
    cab = (hombro[0] + 1.6 + 4.2 * math.sin(rc), hombro[1] - 4.6 * math.cos(rc))
    # --- brazo de atrás (cuelga), detrás del cuerpo
    cod_a = punto((hombro[0] - 2, hombro[1] + 1), -8 - p["lean"] * .5, 4.2)
    L.mat = "l"
    L.parte(lambda x, y: cap(x, y, (hombro[0] - 2, hombro[1] + 1), cod_a, 1.5, 1.3)
            or cap(x, y, cod_a, punto(cod_a, 10, 3.8), 1.3, 1.2), "1", luz=False)
    # --- el cuerpo: jubón ancho con barriga, cinturón y faldón de tiras
    L.parte(lambda x, y: cap(x, y, pelv, hombro, 4.2, 5.0) or
            math.hypot((x - pelv[0] - 2.2 - 2 * math.sin(rl)) / 3.8, (y - pelv[1] + 3.2) / 3.4) < 1
            or cap(x, y, (pelv[0] - .5, pelv[1]), (pelv[0] - .5, pelv[1] + 1.5), 3.4, 3.6))
    for y in range(int(pelv[1]) + 1, int(pelv[1]) + 4):     # el faldón es de paño
        for x in range(16):
            if 0 <= y < H and L.g[y][x] != ".":
                L.m[y][x] = "r"
    for x in range(16):                          # cinturón y faldón
        for y in (int(pelv[1]) - 1, int(pelv[1])):
            if 0 <= y < H and L.g[y][x] in "23":
                L.g[y][x] = "1"
        for y in range(int(pelv[1]) + 1, int(pelv[1]) + 3):
            if 0 <= y < H and L.g[y][x] in "23" and x % 3 == 0:
                L.g[y][x] = "1"
    for k, (dx, dy) in enumerate(((-1, -6), (1, -6), (-2, -3), (0, -3), (2, -3))):   # tachones
        x, y = int(pelv[0] + dx + (8 + dy) * math.sin(rl) * .4), int(pelv[1] + dy)
        if 0 <= y < H and L.g[y][x] == "2":
            L.g[y][x] = "3"
            L.m[y][x] = "i"
    # --- el brazo del látigo (esqueleto). Alzado hacia atrás pasa por detrás
    # de la cabeza (si no, taparía la máscara)
    def brazo():
        hb = (hombro[0] + 1.5, hombro[1] + 1)
        codo = punto(hb, p["brazo"][0], 4.4)
        mano = punto(codo, p["brazo"][1], 4.0)
        L.mat = "l"
        L.parte(lambda x, y: cap(x, y, hb, codo, 1.7, 1.5) or cap(x, y, codo, mano, 1.5, 1.4))
        L.mat = "i"
        L.parte(lambda x, y: cap(x, y, codo, punto(codo, p["brazo"][1], 2.4), 1.7), "2", luz=False)  # brazal
        L.mat = "l"
        L.parte(lambda x, y: math.hypot(x - mano[0], y - mano[1]) < 1.6, "1", luz=False)  # el puño
        return mano
    alzado = p["brazo"][0] > 120
    if alzado:
        mano = brazo()
    # --- capucha de cuero (oscura, con la punta caída atrás) y máscara de rejilla
    L.parte(lambda x, y: math.hypot(x - cab[0] + .4, y - cab[1] + .2) < 3.9
            or cap(x, y, (cab[0] - 1.5, cab[1] + 2), (cab[0] - 1.2, cab[1] + 4.6), 2.2, 2.6), "1", luz=False)
    for k in range(-5, 6):                       # correas cruzadas sobre el pecho
        for x0, y0, sx in ((hombro[0] - 2, hombro[1] + 1, 1), (hombro[0] + 3, hombro[1] + 1, -1)):
            x, y = int(x0 + sx * (k + 5) * .55), int(y0 + (k + 5) * .7)
            if 0 <= y < H and 0 <= x < W and L.g[y][x] in "23" and y < pelv[1] - 1:
                L.g[y][x] = "1"
    for y in range(H):                           # el filo de la esclavina, con luz
        for x in range(1, W):
            if L.g[y][x] == "1" and L.g[y][x - 1] == "." and abs(y - hombro[1] - 1) < 3:
                L.g[y][x] = "2"
    mx, my = cab[0] + 1.4, cab[1] + .5
    for y in range(H):
        for x in range(W):
            d2 = ((x + .5 - mx) / 2.7) ** 2 + ((y + .5 - my) / 3.6) ** 2
            if d2 <= 1:
                v = "3" if (x + .5 - mx) + (y + .5 - my) < -1.5 else "2"
                if abs(y + .5 - (my - .6)) < .6 and x + .5 > mx - 1.5:
                    v = "1"                       # la ranura de los ojos
                if y + .5 > my + .8 and (x % 2 == 0):
                    v = "1"                       # la rejilla de la boca
                L.g[y][x] = v
                L.m[y][x] = "b"
    L.px(cab[0] - .5, cab[1] - 3, "2")           # costura de la capucha
    L.px(cab[0] - 1.5, cab[1] - 2, "2")
    # --- el aro de llaves en la cadera (se balancea al andar)
    kx, ky = pelv[0] - 4.5 + golpe_llaves * .6, pelv[1] + .5
    ARO = [".33.",
           "3..3",
           ".33.",
           "3.2.",
           "3.2.",
           "..3."]
    L.mat = "i"
    for y, r in enumerate(ARO):
        for x, ch in enumerate(r):
            if ch != ".":
                L.px(kx - 1 + x + (golpe_llaves if y > 2 else 0) * .7, ky - 1 + y, ch)
    if not alzado:
        mano = brazo()
    lat = p["lat"]
    if lat[0] == "rollo":                        # enrollado en la mano: tres vueltas
        ROLLO = [".222.",
                 "2.1.2",
                 "21.12",
                 "2.1.2",
                 ".232.",
                 "..2..",
                 "...3."]
        for y, r in enumerate(ROLLO):
            for x, ch in enumerate(r):
                if ch != ".":
                    L.px(mano[0] - 2 + x, mano[1] + 1 + y, ch)
    else:
        a0, curva, amp, frec, fase = lat
        pt = mano
        pts = [pt]
        for i in range(14):
            ang = a0 + curva * i + amp * math.sin(i * frec - fase * 1.3) * (i / 14)
            pt = punto(pt, ang, 3.0)
            pts.append(pt)
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            n = 4
            for k in range(n + 1):
                x = a[0] + (b[0] - a[0]) * k / n
                y = a[1] + (b[1] - a[1]) * k / n
                L.px(x, y, "2" if i < 11 else "3")
                if i < 4:                        # el mango, más grueso
                    L.px(x, y + 1, "1")
        if p.get("chispa"):                      # el chasquido en la punta
            tx, ty = pts[-1]
            for dx, dy in ((2, 0), (-1, -2), (-1, 2), (3, -2), (3, 2), (1, -3), (1, 3)):
                L.px(tx + dx, ty + dy, "3")
    c = Cuadro("".join(r) for r in L.g)
    c.m = L.m
    return c


def animaciones():
    an = {}
    an["ANDA"] = [frame("anda", k / 6, (-1, 0, 1, 1, 0, -1)[k]) for k in range(6)]
    an["PREPARA"] = [frame("prepara1"), frame("prepara2")]
    an["CHASQUIDO"] = [frame("chasq1"), frame("chasq2"), frame("chasq3")]
    an["RECOGE"] = [frame("recoge1"), frame("recoge2")]
    an["HERIDO"] = [frame("herido")]
    return an


def patrones(frames):
    vistos = set()
    for f in frames:
        for ty in range(H // 8):
            for tx in range(W // 8):
                t = tuple(r[tx * 8:tx * 8 + 8] for r in f[ty * 8:ty * 8 + 8])
                if any(c != "." for r in t for c in r):
                    vistos.add(t)
    return vistos


def paletas_celda(f):
    """La paleta de cada celda de 8x8: la del material con más píxeles de
    color (los oscuros, comunes, no cuentan)."""
    m = getattr(f, "m", None)
    out = {}
    for ty in range(H // 8):
        for tx in range(W // 8):
            n = {}
            for y in range(ty * 8, ty * 8 + 8):
                for x in range(tx * 8, tx * 8 + 8):
                    if f[y][x] in "23":
                        k = m[y][x] if m else "s1"
                        n[k] = n.get(k, 0) + {"b": 3, "i": .25}.get(k, 1) if y < 32 else n.get(k, 0) + 1
            if m and sum(1 for y in range(ty * 8, ty * 8 + 8) for x in range(tx * 8, tx * 8 + 8)
                         if f[y][x] in "23" and m[y][x] == "b") >= 1:
                n["b"] = 1e9                     # una celda con máscara es de bronce
            out[ty, tx] = max(n, key=n.get) if n else "l"
    return out


def a_rgb(f):
    pc = paletas_celda(f)
    return [[gfx.rgb(FONDO) if c == "." else gfx.rgb(PALS[pc[y // 8, x // 8]][int(c) - 1])
             for x, c in enumerate(r)] for y, r in enumerate(f)]


def tira(frames, sep=4, ancho=None):
    ancho = ancho or W
    h = H + 2 * sep
    img = [[gfx.rgb(FONDO)] * ((ancho + sep) * len(frames) + sep) for _ in range(h)]
    for k, f in enumerate(frames):
        im = a_rgb(f)
        for y in range(H):
            for x in range(ancho):
                img[sep + y][sep + k * (ancho + sep) + x] = im[y][x]
    return img


def main(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    an = animaciones()
    filas = []
    for nombre, fr in an.items():
        filas.append(tira(fr))
    w = max(len(f[0]) for f in filas)
    hoja = []
    for f in filas:
        for r in f:
            hoja.append(r + [gfx.rgb(FONDO)] * (w - len(r)))
    gfx.png(os.path.join(carpeta, "carcelero_hoja.png"), hoja, 4)
    for nombre, fr in an.items():
        if len(fr) > 1:
            animar.gif(os.path.join(carpeta, "carcelero_%s.gif" % nombre.lower()),
                       [animar.escala(a_rgb(f), 6) for f in fr], 130 if nombre == "ANDA" else 110)
    ataque = an["ANDA"][:1] + an["PREPARA"] + [an["PREPARA"][1]] + an["CHASQUIDO"] + [an["CHASQUIDO"][2]] + an["RECOGE"] + an["ANDA"][:1]
    animar.gif(os.path.join(carpeta, "carcelero_ataque.gif"), [animar.escala(a_rgb(f), 6) for f in ataque], 110)
    # zoom con el soldado del mundo 1 al lado (16x32, misma paleta)
    sol = dict(soldado.compone("A"))
    sold = ["." * W] * (H - 32) + [s.ljust(W, ".") for s in sol["ANDA1"]]
    gfx.png(os.path.join(carpeta, "carcelero_zoom.png"),
            tira([sold] + an["ANDA"][:2] + [an["PREPARA"][1], an["CHASQUIDO"][2], an["HERIDO"][0]], ancho=W), 8)
    cuerpo = set()
    for fr in an.values():
        for f in fr:
            cuerpo |= patrones([[r[:16] for r in f]])
    total = set()
    for fr in an.values():
        total |= patrones(fr)
    print("carcelero: %d cuadros, %d patrones (cuerpo %d, látigo %d)"
          % (sum(len(v) for v in an.values()), len(total), len(cuerpo), len(total) - len(cuerpo)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/propuestas/mundo2/carcelero")
