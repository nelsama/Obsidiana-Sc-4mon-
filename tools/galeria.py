"""Galería de los personajes: hojas PNG y animaciones GIF en una carpeta.

Uso: python tools/galeria.py graficos/personajes      (o: make galeria)

Sale de los datos que de verdad usa el juego (no de las propuestas viejas):
  - Yara: build/yara.txt (patrones y frames de YARA.ANI), sin lanza y con
    la lanza en la mano (frames _L);
  - enemigos: build/enemigos.txt y build/enemigos.inc (soldado, arquero,
    perro, flecha y humo);
  - la lanza arrojadiza: gfx/tiles.txt (S_LANZA);
  - El Cazador (jefe del mundo 1, propuesta): tools/cazador.py.
Con las paletas de gfx/paletas.txt, sobre el color de fondo del juego, a
escala 4. Cada animación: una hoja PNG con sus frames en fila y un GIF.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animar  # noqa: E402
import cazador  # noqa: E402
import gfx  # noqa: E402

PAL = gfx.lee_paletas("gfx/paletas.txt")
FONDO = gfx.rgb(0x011)
ESC = 4
SEP = 4                                     # separación entre frames (px)


def color(pal, c):
    # pal: el campo de paleta de los FLAGS (bits 1:0 y bit 3)
    n = (pal & 3) | ((pal & 8) >> 1)
    return gfx.rgb(PAL[16 + (n & 3) * 4 + (32 if n >= 4 else 0) + int(c)])


def rejilla(filas, pals):
    """Filas de '0123'/'.' y la paleta de cada franja de 8 -> imagen RGB."""
    return [[FONDO if c in ".0" else color(pals[min(y // 8, len(pals) - 1)], c) for c in f]
            for y, f in enumerate(filas)]


def ajusta(imgs, margen=2):
    """Mismo tamaño para todas (para el GIF), con margen alrededor."""
    W = max(len(i[0]) for i in imgs) + 2 * margen
    H = max(len(i) for i in imgs) + 2 * margen
    out = []
    for i in imgs:
        g = [[FONDO] * W for _ in range(H)]
        y0, x0 = H - margen - len(i), margen        # (los pies abajo)
        for y, f in enumerate(i):
            g[y0 + y][x0:x0 + len(f)] = f
        out.append(g)
    return out


def hoja(imgs):
    H = len(imgs[0])
    filas = []
    for y in range(H):
        f = []
        for k, i in enumerate(imgs):
            f += i[y] + ([FONDO] * SEP if k + 1 < len(imgs) else [])
        filas.append(f)
    return filas


def guarda(carpeta, nombre, imgs, ms):
    imgs = ajusta(imgs)
    gfx.png(os.path.join(carpeta, nombre + ".png"), hoja(imgs), ESC)
    if len(imgs) > 1:
        animar.gif(os.path.join(carpeta, nombre + ".gif"), [animar.escala(i, ESC) for i in imgs], ms)


# --------------------------------------------------------------- Yara
def yara():
    s = open("build/yara.txt", encoding="utf-8").read().splitlines()
    pats, rpats, frames, i = {}, {}, {}, 0
    while i < len(s):
        p = s[i].split()
        if s[i].startswith("y Y_"):
            pats[int(p[2])] = s[i + 1:i + 9]
            i += 9
            continue
        if s[i].startswith("s YR_"):             # patrones residentes en la VRAM
            rpats[int(p[2])] = s[i + 1:i + 9]
            i += 9
            continue
        if s[i].startswith("f "):
            nombre, pals, ts = p[1], [int(c) for c in p[3]], [int(t) for t in p[4:12]]
            fuente = rpats if len(p) > 12 and int(p[12]) >> 8 else pats
            filas = ["".join(fuente[ts[ty * 2 + tx]][r] for tx in range(2))
                     for ty in range(4) for r in range(8)]
            frames[nombre] = rejilla(filas, pals)
        i += 1
    return frames


YARA = [("quieta", "QUIETA", 250), ("camina", "CAMINA", 110), ("corre", "CORRE", 80),
        ("salta_y_cae", "SJ", 120), ("golpe", "GOLPE", 150), ("rueda", "RODAR", 120),
        ("trepa", "TREPA", 120), ("herida", "HERIDA", 300), ("muere", "MUERE", 400)]


def de_grupo(frames, clave, lanza):
    suf = "_L" if lanza else ""
    if isinstance(clave, tuple):
        nombres = [c + suf for c in clave]
    else:
        nombres = sorted((n for n in frames if re.fullmatch(clave + r"\d*" + suf, n)),
                         key=lambda n: int(re.sub(r"\D", "", n) or 0))
    return [frames[n] for n in nombres if n in frames]


# --------------------------------------------------------------- enemigos
def enemigos():
    s = open("build/enemigos.txt", encoding="utf-8").read().splitlines()
    pats, i = {}, 0
    while i < len(s):
        if s[i].startswith("s E_"):
            pats[int(s[i].split()[2])] = s[i + 1:i + 9]
            i += 9
        else:
            i += 1
    por_ofs, ofs, nombres = {}, 0, {}
    for l in open("build/enemigos.inc", encoding="utf-8"):
        m = re.match(r"EF_(\w+) = (\d+)", l)
        if m:
            nombres[m[1]] = int(m[2])           # (los frames iguales comparten)
        m = re.match(r"\s*\.byte ([\d,]+)", l)
        if not m:
            continue
        v = [int(x) for x in m[1].split(",")]
        a, h, pal, ts = v[0], v[1], v[2], v[3:]
        filas = ["".join(pats[ts[ty * a + tx]][r] for tx in range(a))
                 for ty in range(h) for r in range(8)]
        por_ofs[ofs] = rejilla(filas, [pal])
        ofs += len(v)
    return {n: por_ofs[o] for n, o in nombres.items()}


ENEMIGOS = [("soldado_anda", ("SOLDADO1", "SOLDADO2", "SOLDADO3", "SOLDADO4", "SOLDADO5", "SOLDADO6"), 130),
            ("soldado_ataca", ("SOLDADO1", "SOLDADO_GUARDIA", "SOLDADO_GOLPE", "SOLDADO_RECUPERA"), 160),
            ("soldado_herido", ("SOLDADO1", "SOLDADO_HERIDO"), 300),
            ("arquero_dispara", ("ARQUERO1", "ARQUERO2", "ARQUERO3"), 300),
            ("perro_corre", ("PERRO1", "PERRO2", "PERRO3", "PERRO4"), 100), ("perro_salta", ("PERRO5",), 0),
            ("flecha", ("FLECHA",), 0), ("humo", ("HUMO",), 0)]


def lanza():
    b, _ = gfx.lee_tiles("gfx/tiles.txt")
    for tipo, nombre, idx, a, h, filas, pals in b:
        if nombre == "S_LANZA":
            return rejilla([f.replace(".", "0") for f in filas], [pals[0] if pals else 3])
    raise SystemExit("falta S_LANZA")


def main(carpeta):
    hechos = []
    fy = yara()
    for lanza_ in (False, True):
        sub = os.path.join(carpeta, "yara_con_lanza" if lanza_ else "yara")
        os.makedirs(sub, exist_ok=True)
        for nombre, clave, ms in YARA:
            imgs = de_grupo(fy, clave, lanza_)
            if imgs:
                guarda(sub, nombre, imgs, ms)
                hechos.append((os.path.relpath(sub, carpeta), nombre, len(imgs)))
    fe = enemigos()
    sub = os.path.join(carpeta, "enemigos")
    os.makedirs(sub, exist_ok=True)
    for nombre, claves, ms in ENEMIGOS:
        guarda(sub, nombre, [fe[c] for c in claves], ms)
        hechos.append(("enemigos", nombre, len(claves)))
    guarda(sub, "lanza", [lanza()], 0)
    hechos.append(("enemigos", "lanza", 1))
    sub = os.path.join(carpeta, "cazador_propuesta")
    os.makedirs(sub, exist_ok=True)
    poses = {n: rejilla(f, p) for n, f, p in cazador.variante("A")}
    guarda(sub, "poses", list(poses.values()), 0)
    guarda(sub, "camina", [poses["QUIETO"], poses["CAMINA"]], 200)
    guarda(sub, "dispara", [poses["QUIETO"], poses["APUNTA"], poses["APUNTA"]], 350)
    guarda(sub, "embiste", [poses["QUIETO"], poses["EMBISTE"]], 200)
    guarda(sub, "silba_y_mareado", [poses["SILBA"], poses["QUIETO"], poses["MAREADO"]], 400)
    hechos += [("cazador_propuesta", n, 0) for n in ("poses", "camina", "dispara", "embiste", "silba_y_mareado")]
    # índice
    lin = ["# Personajes de Obsidiana", "",
           "Generado por `tools/galeria.py` (`make galeria`) desde los datos que usa",
           "el juego: no editar a mano. Cada animación tiene su hoja `.png` (frames",
           "en fila) y, si tiene más de un frame, su `.gif`. Escala 4.", ""]
    actual = None
    for sub_, nombre, n in hechos:
        if sub_ != actual:
            lin += ["", "## " + {"yara": "Yara", "yara_con_lanza": "Yara con la lanza en la mano",
                                 "enemigos": "Enemigos y lanza",
                                 "cazador_propuesta": "El Cazador (jefe del mundo 1, propuesta sin aprobar)"}[sub_], ""]
            actual = sub_
        lin.append("- `%s/%s`%s" % (sub_, nombre, " (%d frames)" % n if n > 1 else ""))
    open(os.path.join(carpeta, "LEEME.md"), "w", encoding="utf-8").write("\n".join(lin) + "\n")
    print("%s: %d animaciones" % (carpeta, len(hechos)))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "graficos/personajes")
