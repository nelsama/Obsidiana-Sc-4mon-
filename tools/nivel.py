"""Convierte un nivel en ASCII al formato del juego.

Uso: python tools/nivel.py gfx/metatiles.txt build/gfx.inc salida.inc NIVEL.txt...

Cada nivel es una rejilla de 13 filas de metatiles (16x16). Leyenda:
    .  aire: se decora solo según la fila (copa, selva lejana, muro, sotobosque)
    #  suelo (pasto si no hay suelo encima, tierra si lo hay)
    T  base de un árbol: tronco desde la fila 2 hasta aquí, raíces a los lados
    m  mata
    l  liana (la última de una columna lleva la punta)
    R  bloque de ruina (izquierda, centro, glifo o derecha según los vecinos)
    P  posición inicial de Yara (es aire)
    s  soldado, p  perro, a  arquero, c  el Cazador (jefe: sólo en su
       campamento, que trae sus patrones) (son aire; el enemigo está de pie ahí)
    E  pórtico de salida: un bloque de 3x3 E (el hueco central de las dos filas
       de abajo tiene la propiedad E y termina el nivel)
    1 2 3  sello del sol, de la luna, de la serpiente (como el jade)
    7 8 9  puerta del sol, de la luna, de la serpiente: columna de 3 (losa,
           medallón, losa), de pie sobre el suelo; se abre con su sello
    j  jade, f  fruta, x  altar (sólo donde el aire es liso: filas 2-6 fuera
       de los troncos lejanos, o 10-12; al recogerlos queda ese aire)
    ~  agua (filas 11 y 12; mata), = tablones de un puente (fila 11, con
       agua debajo), O tronco que flota (fila 11, de dos en dos: OO). Los
       tramos de puente miden 4k+1 columnas: un poste en cada punta y cada 4,
       y la barandilla encima (filas 9 y 10, que han de ser aire). Sobre el
       río el muro lejano acaba una fila antes (pie en la 8, nada en la 9).
       Sus tiles y metatiles: tools/rio.py (W1L4.CHR, tras los del mundo).

Leyenda del mundo 2, Templo hundido (niveles w2lN.txt; los metatiles salen de
build/templo.json, que escribe tools/templo.py datos). Sólo se ven las filas
6-12 (encima va el cielo): las 0-5 han de ser aire.
    .  aire (el color de fondo: el mar del atardecer)
    S  sillar: con borde arriba si no hay piedra encima, a veces agrietado;
       en las filas 11-12 (bajo el agua) se pinta hundido
    C  columna: capitel arriba, basa abajo, fuste en medio (sólida); bajo el
       agua sigue como S
    r  tocón de una columna ahogada (adorno, no se pisa)
    M  musgo (adorno sobre un sillar), L losa (sólo por arriba)
    ~  agua (filas 11 y 12; mata): la superficie lleva espuma junto a un muro
    P  inicio (Yara entra caminando desde ahí), j f x jade, fruta, altar
    E  la puerta del templo (3x3, salida; provisional)
La tabla de metatiles del mundo 2 guarda los índices que el código nombra
(MT_VACIO, el jade, la fruta, el altar, los sellos y las puertas, el
pórtico): el decorado de la selva queda vacío, del N_MT al 71 también (el
grupo «detrás» y los troncos del río) y lo del templo va del 72 en adelante.

Formato del nivel (bloque .LVL, igual en la SD y en el binario):
    'L', versión (2; 3 con dos tiles animados tras el nivel, en CARGA + $C00
    y + $D00: las llamas del 1-1; 4, igual pero con el río), ancho (20-182 columnas), nº de metatiles,
    columna y fila de inicio,
    6 tablas de n bytes: tile arriba-izq, arriba-der, abajo-izq, abajo-der,
    paletas (2 bits por tile: AI 1:0, AD 3:2, BI 5:4, BD 7:6) y propiedades,
    las columnas: ancho x 13 bytes (de arriba abajo),
    y los enemigos: cuántos (máx. 32) y, por cada uno, tipo, columna y fila.
Tipos de enemigo: 1 soldado, 2 perro, 3 arquero, 6 el Cazador.
Propiedades: bit 0 sólido, 1 sólo por arriba, 2 mortal, 3 se trepa,
4 jade, 5 fruta, 6 altar, 7 salida.
"""
import os
import re
import sys
import memoria  # noqa: E402  (direcciones de src/hardware.s)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FILAS = 13
ALDEA = "build/aldea.json"                 # la aldea del 1-1 (tools/aldea.py)
PROPIOS = {"W1L1": ALDEA,                  # niveles con metatiles propios en sus
           "W1L2": "build/final2.json",    # (el 1-2, sólo los de su final)
           "W1L5": "build/campamento.json"}  # primeras columnas (y tiles animados)
ANIM_OFS = (0xC00, 0xD00)                  # sus llamas animadas, en el búfer CARGA
RIO = "build/rio.json"                     # el río del 1-4 (tools/rio.py)
FINALES = {"w1l1": "SENDERO", "w1l2": "SENDERO"}              # el final de cada nivel (letra E): metatiles NOMBRE_rc
PROPS = {"S": 1, "A": 2, "M": 4, "L": 8, "J": 16, "F": 32, "X": 64, "E": 128, "-": 0}
OBJETOS = {"j": "JADE", "f": "FRUTA", "x": "ALTAR",
           "1": "SELLO_SOL", "2": "SELLO_LUNA", "3": "SELLO_SERP"}
PUERTAS = {"7": "SOL", "8": "LUNA", "9": "SERP"}
ENEMIGOS = {"s": 1, "p": 2, "a": 3, "c": 6}


def simbolos(ruta):
    s = {}
    for l in open(ruta):
        m = re.match(r"(\w+) = (\d+)$", l.strip())
        if m:
            s[m[1]] = int(m[2])
    return s


def lee_metatiles(ruta, sim):
    mts = []
    for l in open(ruta, encoding="utf-8"):
        p = l.split("#")[0].split()
        if not p:
            continue
        nombre, tiles, pals, props = p[0], p[1:5], p[5], p[6]
        val = [0 if t == "0" else eval(t, {}, dict(sim)) for t in tiles]
        pal = sum(int(c) << (2 * k) for k, c in enumerate(pals))
        prop = sum(PROPS[c] for c in props)
        mts.append((nombre, val, pal, prop))
    return mts


def construye(ruta, idx):
    filas = [l.rstrip("\n") for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho      # el mapa (NIVEL) tiene 182 columnas; camera.s, 224
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini = (1, 9)
    enemigos = []
    rio = [g[11][c] in "~=O" for c in range(ancho)]
    def aire(r, c):
        if rio[c] and r in (8, 9): return "MURO_PIE" if r == 8 else "VACIO"
        if r == 0: return "COPA"
        if r == 1: return ("COPA_BORDE", "COPA_BORDE2", "COPA_BORDE3", "COPA_BORDE4")[c % 4]
        if r == 2 and c % 6 == 3: return "LEJOS_ALTO"
        if r <= 6: return "LEJOS" if c % 6 == 3 else "VACIO"
        return {7: "MURO_TOPE", 8: "MURO", 9: "MURO_PIE"}.get(r, "VACIO")
    for r in range(FILAS):
        for c in range(ancho):
            ch = g[r][c]
            if ch == "P":
                ini, ch = (c, r), "."
            if ch in ENEMIGOS:
                enemigos.append((ENEMIGOS[ch], c, r))
                ch = "."
            if ch == ".":
                n = aire(r, c)
            elif ch == "#":
                n = "SUELO" if r == 0 or g[r - 1][c] not in "#u" else "TIERRA"
            elif ch == "m":
                n = "MATA"
            elif ch == "h":                  # el casco tirado (final del 1-1), sobre el suelo
                assert r == 10 and g[11][c] == "u", "%s: casco fuera de la fila 10 (col %d)" % (ruta, c)
                n = "CASCO"
            elif ch in "bk":                 # estandarte (3 filas) y antorcha (2), final del 1-2
                r0 = r
                while r0 > 0 and g[r0 - 1][c] == ch:
                    r0 -= 1
                n = ("ESTANDARTE_%d" if ch == "b" else "ANTORCHA_%d") % (r - r0)
            elif ch == "u":                  # pasto con pisadas (finales del 1-1 y el 1-2)
                assert r == 11, "%s: pisadas fuera de la fila 11 (col %d)" % (ruta, c)
                n = "SUELO_PISADAS"
            elif ch == "l":
                n = "LIANA" if r + 1 < FILAS and g[r + 1][c] == "l" else "LIANA_FIN"
            elif ch == "R":
                izq = c > 0 and g[r][c - 1] == "R"
                der = c + 1 < ancho and g[r][c + 1] == "R"
                n = ("RUINA_C" if c % 3 else "RUINA_G") if izq and der else \
                    "RUINA_D" if izq else "RUINA_I" if der else "RUINA_1"
            elif ch == "T":
                n = "TRONCO"
            elif ch == "~":
                assert r in (11, 12), "%s: agua fuera de las filas 11-12 (col %d)" % (ruta, c)
                n = "AGUA" if r == 11 else "HONDA"
            elif ch == "=":
                assert r == 11 and g[12][c] == "~", "%s: tablón sin agua debajo (col %d)" % (ruta, c)
                a, b = c, c
                while a > 0 and g[11][a - 1] == "=":
                    a -= 1
                while b + 1 < ancho and g[11][b + 1] == "=":
                    b += 1
                assert (b - a) % 4 == 0 and b > a, "%s: tramo de %d columnas" % (ruta, b - a + 1)
                o = c - a
                tipo = "INI" if o == 0 else "FIN" if c == b else "MED" if o % 4 == 0 else "R%d" % (o % 4)
                for rr in (9, 10):
                    assert g[rr][c] == ".", "%s: la barandilla pisa algo en col %d" % (ruta, c)
                    m[rr][c] = idx["BAR%d_%s" % (rr, tipo)]
                n = "TABLA_POSTE" if o % 4 == 0 else "TABLA"
            elif ch == "O":
                assert r == 11 and g[12][c] == "~", "%s: tronco sin agua debajo (col %d)" % (ruta, c)
                izq = c - 1
                while izq >= 0 and g[11][izq] == "O":
                    izq -= 1
                n = "TRONCO_I" if (c - izq) % 2 else "TRONCO_D"
                assert n == "TRONCO_I" or g[11][c - 1] == "O"
                assert n == "TRONCO_D" or (c + 1 < ancho and g[11][c + 1] == "O"),                     "%s: tronco sin pareja en col %d" % (ruta, c)
            elif ch == "E":
                r0, c0 = r, c
                while r0 > 0 and g[r0 - 1][c] == "E":
                    r0 -= 1
                while c0 > 0 and g[r][c0 - 1] == "E":
                    c0 -= 1
                assert r - r0 < 3 and c - c0 < 3, "%s: pórtico de más de 3x3" % ruta
                n = "%s_%d%d" % (FINALES.get(os.path.splitext(os.path.basename(ruta))[0].lower(), "PORTAL"),
                                 r - r0, c - c0)
            elif ch in PUERTAS:
                arriba = r > 0 and g[r - 1][c] == ch
                abajo = r + 1 < FILAS and g[r + 1][c] == ch
                assert not (arriba and abajo and r > 1 and g[r - 2][c] == ch), \
                    "%s: puerta de más de 3 en col %d" % (ruta, c)
                n = "PUERTA_%s_%s" % (PUERTAS[ch], "M" if arriba and abajo else "L")
            elif ch in OBJETOS:
                assert aire(r, c) == "VACIO", "%s: objeto %r en fila %d col %d sin aire liso" % (ruta, ch, r, c)
                n = OBJETOS[ch]
            else:
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
            if not (r in (9, 10) and g[11][c] == "="):
                m[r][c] = idx[n]
    for r in range(FILAS):               # troncos y raíces encima de lo demás
        for c in range(ancho):
            if g[r][c] == "T":
                for k in range(2, r):
                    m[k][c] = idx["TRONCO"]
                if c > 0 and g[r][c - 1] == ".":
                    m[r][c - 1] = idx["RAIZ_I"]
                if c + 1 < ancho and g[r][c + 1] == ".":
                    m[r][c + 1] = idx["RAIZ_D"]
    assert len(enemigos) <= 32, len(enemigos)
    enemigos.sort(key=lambda e: e[1])
    return ancho, ini, m, enemigos


TEMPLO = "build/templo.json"                # el mundo 2 (tools/templo.py datos)
BASE_W2 = 72                               # sus metatiles propios, tras los troncos del río
COMUNES = ("JADE", "FRUTA", "ALTAR", "ALTAR_ON", "SELLO_", "PUERTA_")


def tabla_w2(mts):
    """La tabla de metatiles del mundo 2 y su índice por nombre."""
    import json
    import templo
    t = json.load(open(TEMPLO))["metatiles"]
    def de_templo(n):
        tiles, pals, props = t[n]
        return (n, tiles, sum(int(c) << (2 * k) for k, c in enumerate(pals)),
                sum(PROPS[c] for c in props))
    vacio = ("VACIO", [0, 0, 0, 0], 0, 0)
    tabla, idx = [], {}
    for n, tiles, pal, prop in mts:
        if n.startswith(COMUNES):
            tabla.append((n, tiles, pal, prop))
        elif n.startswith("PORTAL_"):          # la puerta del templo
            tabla.append(de_templo(templo.puerta("PUERTA_" + n[-2:])))
            idx["PUERTA_" + n[-2:]] = len(tabla) - 1
        else:
            tabla.append(vacio)
        idx.setdefault(n, len(tabla) - 1)
    while len(tabla) < BASE_W2:
        tabla.append(vacio)
    for n in templo.PROPS2:
        idx[n] = len(tabla)
        tabla.append(de_templo(n))
    return tabla, idx


def construye_w2(ruta, idx):
    import templo
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, enemigos = (0, 9), []
    for r in range(FILAS):
        for c in range(ancho):
            ch = g[r][c]
            if ch != ".":
                assert r >= 6, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            if ch == "P":
                ini = (c, r)
                continue
            if ch in ENEMIGOS:
                enemigos.append((ENEMIGOS[ch], c, r))
                continue
            if ch in OBJETOS:
                m[r][c] = idx[OBJETOS[ch]]
                continue
            if ch == "~":
                assert r in (11, 12), "%s: agua fuera de las filas 11-12 (col %d)" % (ruta, c)
            n = templo.nombre_celda(g, r, c)
            if n is None:
                assert ch == ".", "%s: carácter %r en fila %d col %d" % (ruta, ch, r, c)
                continue
            m[r][c] = idx[n]
    assert len(enemigos) <= 32, len(enemigos)
    enemigos.sort(key=lambda e: e[1])
    return ancho, ini, m, enemigos


def empaqueta_anim(blob, anim, nombre):
    """Las cabeceras de los tiles animados van fijas en CARGA + $C00 y + $D00
    (main.s); los datos de cada fase (direcciones absolutas: tiles_anim.py),
    en cualquier hueco del búfer: tras el nivel, tras cada cabecera o al
    final (las llamas de la aldea apuran el 1-1 casi entero)."""
    import tiles_anim
    mem = list(blob) + [0] * (4096 - len(blob))
    cabs = []
    for ofs, g in zip(ANIM_OFS, anim):
        fases = g["fases"]
        n = len(fases[0])
        assert len(fases) & (len(fases) - 1) == 0, "fases: potencia de 2"
        assert (g["tile"] * 8) % 256 + n <= 256, "cruza una página de la VRAM"
        datos, refs = [], []
        for f in fases:
            d = bytes(tiles_anim.planos(f))
            if d not in datos:
                datos.append(d)
            refs.append(datos.index(d))
        cabs.append((ofs, g, n, datos, refs))
    huecos = [[len(blob), ANIM_OFS[0]]]
    for k, (ofs, g, n, datos, refs) in enumerate(cabs):
        fin = ANIM_OFS[k + 1] if k + 1 < len(ANIM_OFS) else 4096
        huecos.append([ofs + 4 + 2 * len(refs), fin])
    usado = len(blob)
    for ofs, g, n, datos, refs in cabs:
        dirs = []
        for d in datos:                         # el primer hueco donde quepa
            h = next((h for h in huecos if h[1] - h[0] >= len(d)), None)
            assert h, ("no caben los tiles animados de", nombre)
            mem[h[0]:h[0] + len(d)] = d
            dirs.append(memoria.CARGA + h[0])
            usado = max(usado, h[0] + len(d))
            h[0] += len(d)
        cab = [g["tile"], n, len(refs), g.get("frames", 8)]
        for r in refs:
            cab += [dirs[r] & 255, dirs[r] >> 8]
        mem[ofs:ofs + len(cab)] = cab
        usado = max(usado, ofs + len(cab))
    return mem[:usado]


def main(argv):
    sim = simbolos(argv[2])
    mts = lee_metatiles(argv[1], sim)
    idx = {n: k for k, (n, *_r) in enumerate(mts)}
    out = ["MT_%s = %d" % (n, k) for n, k in idx.items()]
    out.append("N_MT = %d" % len(mts))
    # el río (1-4): sus metatiles van tras los del mundo; el grupo «detrás»
    # (la barandilla) primero, de N_MT a MT_DETRAS_FIN - 1
    import json
    rio = json.load(open(RIO))
    mts_rio = [(n, list(t), p, PROPS[pr]) for n, t, p, pr in rio["metatiles"]]
    idx_rio = dict(idx)
    for k, (n, *_r) in enumerate(mts_rio):
        idx_rio[n] = len(mts) + k
        out.append("MT_%s = %d" % (n, len(mts) + k))
    out.append("MT_DETRAS_FIN = %d" % (len(mts) + rio["detras"]))
    out.append("FILAS_MT = %d" % FILAS)
    w1 = [r for r in argv[4:] if re.match(r"w1l\d\.txt$", os.path.basename(r).lower())]
    assert [os.path.basename(r).lower() for r in w1] == ["w1l%d.txt" % (k + 1) for k in range(len(w1))], w1
    out.append("N_NIV_W1 = %d" % len(w1))   # niveles del mundo 1 (W1L1..W1Ln)
    w2 = [r for r in argv[4:] if re.match(r"w2l\d\.txt$", os.path.basename(r).lower())]
    out.append("N_NIV_W2 = %d" % len(w2))
    if w2:
        tabla2, idx2 = tabla_w2(mts)
        out.append("BASE_W2 = %d" % BASE_W2)
    macros = []
    for ruta in argv[4:]:
        nombre = os.path.splitext(os.path.basename(ruta))[0].upper()
        idx_n, nombrados = idx_rio, []
        if nombre in PROPIOS and os.path.exists(PROPIOS[nombre]):
            import json
            al0 = json.load(open(PROPIOS[nombre]))
            nombrados = list(al0.get("nombrados", {}).items())     # (el final del nivel)
            idx_n = dict(idx_rio)
            for k, (nn, _t) in enumerate(nombrados):
                idx_n[nn] = len(mts) + len(al0.get("metatiles", [])) + k
        anim = None
        if ruta in w2:
            ancho, (ci, ri), m, enemigos = construye_w2(ruta, idx2)
            mts_n = tabla2
        else:
            ancho, (ci, ri), m, enemigos = construye(ruta, idx_n)
            mts_n = mts
        if ruta not in w2 and any(v >= len(mts) for f in m for v in f):
            mts_n = mts + mts_rio
            anim, version = rio["anim"], 4
        if nombre in PROPIOS and os.path.exists(PROPIOS[nombre]):
            # la aldea (tools/aldea.py) o el campamento (tools/campamento.py):
            # sus metatiles, tras los del mundo, en las primeras columnas (sus
            # tiles los trae W1Ln.CHR)
            import json
            al = json.load(open(PROPIOS[nombre]))
            base = len(mts)
            anim, version = al.get("anim"), 3
            mts_n = mts + [("ALDEA_%d" % k, list(t[:4]), t[4], PROPS[t[5]])
                           for k, t in enumerate(al.get("metatiles", []))] +                     [(nn, list(t[:4]), t[4], PROPS[t[5]]) for nn, t in nombrados]
            assert len(mts_n) <= 256
            for r in range(FILAS):
                for c, k in enumerate(al.get("rejilla", [[]] * FILAS)[r]):
                    m[r][c] = base + k
        blob = [ord("L"), 2, ancho & 255, len(mts_n), ci, ri]
        for k in range(4):
            blob += [t[1][k] for t in mts_n]
        blob += [t[2] for t in mts_n] + [t[3] for t in mts_n]
        for c in range(ancho):
            blob += [m[r][c] for r in range(FILAS)]
        blob.append(len(enemigos))
        for e in enemigos:
            blob += list(e)
        if anim:
            # tiles animados (las llamas de la aldea, el agua y los troncos
            # del río): tras el nivel, en CARGA + $C00 y + $D00 (main.s los
            # arranca si la versión es 3 o más)
            assert len(blob) <= ANIM_OFS[0], ("el nivel pisa sus tiles animados", len(blob))
            blob[1] = version
            blob = empaqueta_anim(blob, anim, nombre)
        assert len(blob) <= 4096, ("nivel de más de 4 KB (búfer CARGA)", nombre, len(blob))
        os.makedirs("output/sd", exist_ok=True)
        with open("output/sd/%s.LVL" % nombre, "wb") as f:
            f.write(bytes(blob))
        macros.append(".macro NIVEL_%s\n" % nombre + "".join(
            "  .byte %s\n" % ",".join(map(str, blob[i:i + 16]))
            for i in range(0, len(blob), 16)) + ".endmacro")
        out.append("; %s: %d columnas, %d bytes" % (nombre, ancho, len(blob)))
    with open(argv[3], "w") as f:
        f.write("\n".join(out + macros) + "\n")


if __name__ == "__main__":
    main(sys.argv)
