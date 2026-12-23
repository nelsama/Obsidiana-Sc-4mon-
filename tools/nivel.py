"""Convierte un nivel en ASCII al formato del juego.

Uso: python tools/nivel.py gfx/fondo/metatiles.txt build/gfx.inc salida.inc NIVEL.txt...

Cada nivel es una rejilla de 13 filas de metatiles (16x16). Leyenda:
    .  aire: se decora solo según la fila (copa, selva lejana, muro, sotobosque)
    #  suelo (pasto si no hay suelo encima, tierra si lo hay)
    T  base de un árbol: tronco desde la fila 2 hasta aquí, raíces a los lados
    m  mata
    l  liana (la última de una columna lleva la punta)
    R  bloque de ruina (izquierda, centro, glifo o derecha según los vecinos)
    P  posición inicial de Yara (es aire)
    / \\  rampa 1:2 que sube / baja, de dos en dos (// o \\\\ suben o bajan una
       fila); debajo, suelo (#). Son los metatiles 252-255 (tools/rampas.py)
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
    WW colmillos de piedra (trampa): dos sillares de suelo con ranuras; de ellas
       salen colmillos que ocupan la celda de arriba (ha de ser aire)
    HH losa que se hunde (trampa): se agrieta al pisarla y, a los 40 frames (esté Yara encima o no),
       desaparece un rato (poner agua debajo, o nada: Yara cae); aire encima
    K  estalactita (trampa): de 1 metatile, bajo una cornisa (S o C) y con aire
       debajo; tiembla cuando Yara pasa bajo ella y cae a los 24 frames
    Z  losa de presión, a ras del suelo (aire encima); B  bloque de 2x2: la boca
       de dardos (cabeza de serpiente que sale de una pared a su derecha y mira
       a la izquierda; su fila de arriba = la de la losa - 3). Cada boca va
       con la losa que tiene antes en el mapa: al pisarla, avisa y dispara.
La tabla de metatiles del mundo 2 guarda los índices que el código nombra
(MT_VACIO, el jade, la fruta, el altar, los sellos y las puertas, el
pórtico): el decorado de la selva queda vacío, del N_MT al 71 también (el
grupo «detrás» y los troncos del río) y lo del templo va del 72 en adelante.

Formato del nivel (bloque .LVL, igual en la SD y en el binario):
    'L', versión (2; 3 con tiles animados, en WmLn.AN1 y .AN2: las llamas del
    1-1; 4, igual pero con el río), ancho (20-182 columnas), nº de metatiles,
    columna y fila de inicio,
    6 tablas de n bytes: tile arriba-izq, arriba-der, abajo-izq, abajo-der,
    paletas (2 bits por tile: AI 1:0, AD 3:2, BI 5:4, BD 7:6) y propiedades,
    las columnas: ancho x 13 bytes (de arriba abajo),
    y los enemigos: cuántos (máx. 32) y, por cada uno, tipo, columna y fila.
Tipos de enemigo: 1 soldado, 2 perro, 3 arquero, 6 el Cazador.
Propiedades: bit 0 sólido, 1 sólo por arriba, 2 mortal, 3 se trepa,
4 jade, 5 fruta, 6 altar, 7 salida.
"""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rampas  # noqa: E402

FILAS = 13
ALDEA = "build/aldea.json"                 # la aldea del 1-1 (tools/aldea.py)
PROPIOS = {"W1L1": ALDEA,                  # niveles con metatiles propios en sus
           "W1L2": "build/final2.json",    # (el 1-2, sólo los de su final)
           "W1L5": "build/campamento.json"}  # primeras columnas (y tiles animados)
RIO = "build/rio.json"                     # el río del 1-4 (tools/rio.py)
FINALES = {"w1l1": "SENDERO", "w1l2": "SENDERO"}              # el final de cada nivel (letra E): metatiles NOMBRE_rc
PROPS = {"S": 1, "A": 2, "M": 4, "L": 8, "J": 16, "F": 32, "X": 64, "E": 128, "-": 0}
OBJETOS = {"j": "JADE", "f": "FRUTA", "x": "ALTAR",
           "1": "SELLO_SOL", "2": "SELLO_LUNA", "3": "SELLO_SERP"}
PUERTAS = {"7": "SOL", "8": "LUNA", "9": "SERP"}
ENEMIGOS = {"s": 1, "p": 2, "a": 3, "c": 6}
T_TRAMPA_DERRUMBE = 26                     # la losa que se derrumba (mundo 3, mundo3.s)
CARROS = {"<": 27, ">": 28}                # los carros del mundo 3 (hacia dónde ruedan)
T_TRAMPA_MARTILLO, T_TRAMPA_CHORRO, T_TRAMPA_GANCHO = 29, 30, 31   # las forjas
T_TRAMPA_LLAVE, T_TRAMPA_REJA = 32, 33       # la celda de la cautiva
T_TRAMPA_FUEGO = 34                           # el puente que arde (3-3)
T_SOLDADO = 1
T_TRAMPA_SERP = 25                         # la Serpiente de piedra (jefe del mundo 2: letra Q)
T_TRAMPA_ESTAL = 24                        # la estalactita (cuelga de una cornisa)
T_TRAMPA_HUNDE = 23                        # la losa que se hunde (sobre el agua)
T_TRAMPA_PLACA, T_TRAMPA_BOCA = 21, 22      # la losa de presión y la boca de dardos
T_TRAMPA_COLM = 20                         # «enemigos» que no lo son: las trampas (mundo2.s)
ENEMIGOS_W2 = {"a": 8, "t": 11, "c": 14,    # arquero, portador y carcelero (mundo2.s)
               "m": 15, "p": 16, "v": 17}  # murciélago, piraña y culebra de agua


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
                n = "SUELO" if r == 0 or g[r - 1][c] not in "#u/\\" else "TIERRA"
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
            elif ch in "/\\":              # rampa 1:2: parejas (16 px cada mitad)
                a = c
                while a > 0 and g[r][a - 1] == ch:
                    a -= 1
                n = "RAMPA%d" % ((ch == "\\") * 2 + (c - a) % 2)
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
COMUNES = ("MATA", "JADE", "FRUTA", "ALTAR", "ALTAR_ON", "SELLO_", "PUERTA_")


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


def separa_w2(ruta, enemigos):
    """Lo que cabe en una pantalla del mundo 2 (20 columnas): uno de la escolta
    solo, o dos bestias (17 sprites y dos canales de cuadros); entre dos de la
    escolta, 28 columnas o más (el segundo no aparece mientras viva el otro)."""
    escolta = {ENEMIGOS_W2[k] for k in "atc"}
    cols = [(c, t in escolta) for t, c, _ in enemigos]      # (ya ordenados)
    for k, (c, e) in enumerate(cols):
        for c2, e2 in cols[k + 1:]:
            minimo = 28 if e and e2 else 20 if e or e2 else 0
            assert c2 - c >= minimo, "%s: enemigos en las cols %d y %d (mínimo %d)" % (ruta, c, c2, minimo)
        if not e:
            cerca = [c2 for c2, e2 in cols[k:] if not e2 and c2 - c < 20]
            assert len(cerca) <= 2, "%s: tres bestias en una pantalla: cols %s" % (ruta, cerca)


def construye_w2(ruta, idx):
    import templo
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, enemigos, trampas = (0, 9), [], []
    for r in range(FILAS):
        for c in range(ancho):
            ch = g[r][c]
            if ch != ".":
                assert r >= 6, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            if ch == "P":
                ini = (c, r)
                continue
            if ch == "Q":                       # la Serpiente de piedra: nace al empezar el nivel
                trampas.append((T_TRAMPA_SERP, c, r))
                g[r][c] = "."
                continue
            if ch in ENEMIGOS_W2:
                enemigos.append((ENEMIGOS_W2[ch], c, r))
                g[r][c] = "."               # (para los vecinos es aire)
                continue
            if ch in OBJETOS:
                m[r][c] = idx[OBJETOS[ch]]
                continue
            if ch == "H" and templo.nombre_celda(g, r, c) == "HUNDE_I":   # losas que se hunden: HH
                assert c + 1 < ancho and g[r][c + 1] == "H", "%s: losa sin pareja (col %d)" % (ruta, c)
                assert g[r - 1][c] == "." and g[r - 1][c + 1] == ".",                     "%s: sobre la losa (col %d) ha de haber aire" % (ruta, c)
                trampas.append((T_TRAMPA_HUNDE, c, r))
            if ch == "K":                       # estalactita: bajo una cornisa, con aire debajo
                assert g[r - 1][c] in "SC" and g[r + 1][c] == ".",                     "%s: la estalactita (col %d) cuelga de una cornisa y deja aire debajo" % (ruta, c)
                trampas.append((T_TRAMPA_ESTAL, c, r))
            if ch == "Z":                       # losa de presión (en el suelo, con aire encima)
                assert g[r - 1][c] == ".", "%s: sobre la losa (col %d) ha de haber aire" % (ruta, c)
                trampas.append((T_TRAMPA_PLACA, c, r))
            if ch == "B" and templo.nombre_celda(g, r, c) == "BOCA0_0":   # boca: bloque de 2x2
                assert g[r][c + 1] == g[r + 1][c] == g[r + 1][c + 1] == "B", "%s: boca incompleta (col %d)" % (ruta, c)
                assert g[r][c + 2] in "SC" and g[r + 1][c + 2] in "SC",                     "%s: la boca (col %d) ha de salir de una pared a su derecha" % (ruta, c)
                trampas.append((T_TRAMPA_BOCA, c, r))
            if ch == "W" and templo.nombre_celda(g, r, c) == "COLM_I":    # colmillos: pares WW
                assert c + 1 < ancho and g[r][c + 1] == "W", "%s: colmillos sueltos (col %d)" % (ruta, c)
                assert g[r - 1][c] == "." and g[r - 1][c + 1] == ".", \
                    "%s: sobre los colmillos (col %d) ha de haber aire" % (ruta, c)
                trampas.append((T_TRAMPA_COLM, c, r))
            if ch == "~":
                assert r in (11, 12), "%s: agua fuera de las filas 11-12 (col %d)" % (ruta, c)
            n = templo.nombre_celda(g, r, c)
            if n is None:
                assert ch == ".", "%s: carácter %r en fila %d col %d" % (ruta, ch, r, c)
                continue
            m[r][c] = idx[n]
    for t, c, r in [x for x in trampas if x[0] == T_TRAMPA_PLACA]:  # cada losa, con su gemela
        # (a ras del suelo como su gemela, o sobresaliendo un escalón)
        assert g[r - 1][c + 2] == "." and (g[r][c + 2] in "SC" or g[r][c + 2] == "." and g[r + 1][c + 2] in "SC"),             "%s: no cabe la segunda losa (col %d)" % (ruta, c + 2)
        m[r][c + 2] = m[r][c]
    for t, c, r in [x for x in trampas if x[0] == T_TRAMPA_BOCA]:   # cada boca, con su losa
        antes = [x for x in trampas if x[0] == T_TRAMPA_PLACA and x[1] < c]
        assert antes and max(antes, key=lambda x: x[1])[2] == r + 3 and             2 <= c - max(antes, key=lambda x: x[1])[1] <= 24,             "%s: la boca (col %d, fila %d) no tiene su losa (3 filas más abajo, a 2-24 columnas a la izquierda)" % (ruta, c, r)
        assert not [x for x in trampas if x[0] == T_TRAMPA_BOCA and max(antes, key=lambda y: y[1])[1] < x[1] < c],             "%s: dos bocas con la misma losa (col %d)" % (ruta, c)
    enemigos.sort(key=lambda e: e[1])
    separa_w2(ruta, enemigos)
    enemigos = sorted(enemigos + trampas, key=lambda e: (e[1], e[0]))
    assert len(enemigos) <= 32, len(enemigos)
    return ancho, ini, m, enemigos


def anim_w2():
    """El agua del templo: los 16 tiles animados (seguidos) en dos grupos de
    8, cada uno con sus 16 pasos."""
    import json
    a = json.load(open(TEMPLO))["anim"]
    t0 = min(int(n) for n in a)
    assert sorted(int(n) for n in a) == list(range(t0, t0 + 16)), sorted(a)
    return [{"tile": g, "frames": 4,
             "fases": [sum((a[str(g + j)][k] for j in range(8)), []) for k in range(16)]}
            for g in (t0, t0 + 8)]


VOLCAN = "build/volcan.json"                # el mundo 3 (tools/volcan.py)
BASE_W3 = 72
MT_PRIO0, MT_PRIO_N = 240, 12              # (= hardware.s)
ROPE_PAIRS = ((0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 1), (1, 0))   # (= murallas.py)
# La cornisa con soga va en los huecos de los puentes CAÍDOS (160-191), no en los de los
# puentes (128-159): el motor reconoce un puente por esa familia (puente.s, es_puente) y la
# tomaba por uno al pisarla (la redibujaba con tablones y baranda)
CS_HUECO = {4: 165, 2: 166, 1: 167, 3: 173, 0: 174, 5: 175}
MT_PUENTE = 128                            # los puentes del 3-3 (comba): 128-159; caídos, 160-191
FORJAS = "build/forjas.json"              # el 3-2 (tools/forjas.py)
MURALLAS = "build/murallas.json"          # el 3-3 (tools/murallas.py)
COLADA = "build/colada.json"              # el 3-4 (tools/colada.py)
SALA = "build/sala.json"                  # el 3-5 (tools/sala.py)


def tabla_w3(mts, ruta=VOLCAN):
    """La tabla del mundo 3: los objetos comunes en los índices del motor (en
    bronce; la fruta, en la paleta de la lava), lo del volcán desde BASE_W3 y
    las rampas al final."""
    import json
    t = json.load(open(ruta))["metatiles"]
    vacio = ("VACIO", [0, 0, 0, 0], 0, 0)
    tabla, idx = [], {}
    for n, tiles, pal, prop in mts:
        if n.startswith("SELLO_"):          # las 3 cuentas del cordón
            tabla.append((n, t["CUENTA"][0], 0xAA, prop))
        elif n.startswith(COMUNES):
            tabla.append((n, tiles, (0x55 if n in ("FRUTA", "MATA") else 0xAA), prop))
        else:
            tabla.append(vacio)
        idx.setdefault(n, len(tabla) - 1)
    while len(tabla) < BASE_W3:
        tabla.append(vacio)
    def de_volcan(n):
        tiles, pals, props = t[n]
        return (n, tiles, sum(int(c) << (2 * k) for k, c in enumerate(pals)),
                sum(PROPS[c] for c in props))
    for n in t:
        if not n.startswith(("RAMPA", "PRIO_", "PV_", "PO_", "SO_", "PN_", "SN_", "CS_")):
            idx[n] = len(tabla)
            tabla.append(de_volcan(n))
    # el puente con comba (PV_<hondura izquierda><e>): MT_PUENTE + hondura | e << 3;
    # tras ellos, hasta MT_PUENTE + 63, los caídos (vacíos: el puente + 32)
    pv = [n for n in t if n.startswith("PV_")]
    if pv:
        assert len(tabla) <= MT_PUENTE
        tabla += [vacio] * (MT_PUENTE - len(tabla))
        tabla += [vacio] * 96                      # (192: los caídos son el puente + 32)
        for n in pv:
            k = int(n[3]) | int(n[4]) << 3
            tabla[MT_PUENTE + k] = de_volcan(n)
            idx[n] = MT_PUENTE + k
        # la soga de arriba, con la variante k de ROPE_PAIRS: poste 192 + k (ennegrecido, + 8),
        # soga 208 + k (+ 8); con cornisa, en los huecos libres de 160-191 (CS_HUECO)
        for n in t:
            k = int(n[3:]) if n[2:3] == "_" and n[:2] in ("PO", "SO", "PN", "SN", "CS") else None
            if k is None:
                continue
            pos = {"PO": 192, "PN": 200, "SO": 208, "SN": 216}.get(n[:2])
            if pos is None:
                pos = CS_HUECO.get(k)
                if pos is None:
                    continue
            tabla[pos + (k if n[:2] != "CS" else 0)] = de_volcan(n)
            idx[n] = pos + (k if n[:2] != "CS" else 0)
    # los de PRIO_*: tapan a los sprites (level.s: MT_PRIO0 .. + MT_PRIO_N - 1)
    prio = [n for n in t if n.startswith("PRIO_")]
    assert len(prio) <= MT_PRIO_N and len(tabla) <= MT_PRIO0, (len(prio), len(tabla))
    tabla += [vacio] * (MT_PRIO0 - len(tabla))
    for n in prio:
        idx[n] = len(tabla)
        tabla.append(de_volcan(n))
    tabla += [vacio] * (rampas.MT_RAMPA - len(tabla))
    for k in range(4 if "RAMPA0" in t else 0):
        idx["RAMPA%d" % k] = len(tabla)
        tabla.append(de_volcan("RAMPA%d" % k))
    return tabla, idx


def construye_w3(ruta, idx):
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, trampas = (1, 10), []
    for c in range(ancho):
        for r in range(FILAS):
            ch = g[r][c]
            if ch == "P":
                ini = (c, r)
                continue
            if ch == ".":
                continue
            assert r >= 7, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            if ch in ENEMIGOS:                  # de pie sobre el suelo de debajo
                assert g[r + 1][c] in "#=", "%s: enemigo sin suelo (col %d)" % (ruta, c)
                trampas.append((ENEMIGOS[ch], c, r))
                continue
            if ch in CARROS:                    # sale rodando desde el suelo de debajo
                assert g[r + 1][c] in "#=", "%s: carro sin suelo (col %d)" % (ruta, c)
                trampas.append((CARROS[ch], c, r + 1))
                continue
            par = 0                             # posición en su tira de iguales
            while c > par and g[r][c - par - 1] == ch:
                par += 1
            if ch == "#":
                k = r - 1                       # ¿hay una rampa encima de esta tira?
                while g[k][c] == "#":
                    k -= 1
                if g[k][c] in "/\\":
                    q = 0
                    while c > q and g[k][c - q - 1] == g[k][c]:
                        q += 1
                    n = ("RBAJO%d" % ((g[k][c] == "\\") * 2 + q % 2)) if k == r - 1 \
                        else "CAB_D" if q % 2 else "CAB_I"
                else:
                    n = ("BAS_TOP" if k == r - 1 else "BAS") + ("P" if r == 11 else "")
            elif ch in "/\\":
                n = "RAMPA%d" % ((ch == "\\") * 2 + par % 2)
            elif ch == "=":
                n = "CORN"
            elif ch == "L":
                n = "LOSA_D" if par % 2 else "LOSA_I"
            elif ch == "~":
                assert r == 12, "%s: lava fuera de la fila 12 (col %d)" % (ruta, c)
                n = "LAVA_B" if c % 2 else "LAVA_A"
            elif ch == "E":
                r0 = r
                while g[r0 - 1][c] == "E":
                    r0 -= 1
                n = "PUERTA_%d%d" % (r - r0, par)
            elif ch in OBJETOS:
                n = OBJETOS[ch]
            else:
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
            m[r][c] = idx[n]
            if n == "LOSA_I":                   # la que se derrumba (mundo3.s)
                trampas.append((T_TRAMPA_DERRUMBE, c, r))
    tipos = [t for t, _, _ in trampas]
    assert tipos.count(T_TRAMPA_DERRUMBE) <= 8, "%s: más de 8 losas" % ruta
    assert len([t for t in tipos if t in CARROS.values()]) <= 3, "%s: más de 3 carros" % ruta
    assert len(trampas) <= 32, len(trampas)
    trampas.sort(key=lambda e: (e[1], e[0]))
    return ancho, ini, m, trampas


def construye_forja(ruta, idx):
    """El 3-2: suelo, canales, viga, cadenas, trampas y enemigos."""
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, trampas, crisoles = (1, 10), [], []
    for c in range(ancho):
        for r in range(FILAS):
            ch = g[r][c]
            if ch == "P":
                ini = (c, r)
                continue
            if ch == ".":
                continue
            if ch in "<>":                      # el recorrido de un gancho (fila 4)
                if ch == "<":
                    b = g[r].index(">", c)
                    trampas.append((T_TRAMPA_GANCHO, c, b - c))
                continue
            assert r >= 5, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            if ch == "M":                       # un martillo (columnas c..c+3)
                trampas.append((T_TRAMPA_MARTILLO, c, r))
                continue
            if ch in "LF":                      # Lancero y Forjador: soldados para
                # actors.s; el Forjador, con el bit 7 en la fila (forja.s)
                trampas.append((T_SOLDADO, c, r | (0x80 if ch == "F" else 0)))
                continue
            if ch == "R":                       # la celda (c..c+2): dintel y reja
                trampas.append((T_TRAMPA_REJA, c, r))
                for k in range(3):
                    m[6][c + k] = idx["DINTEL"]
                for f in range(7, 11):
                    assert m[f][c] == 0
                    m[f][c] = idx["REJA"]
                continue
            if ch == "k":
                trampas.append((T_TRAMPA_LLAVE, c, r))
                m[r][c] = idx["LLAVE"]
                continue
            if ch == "K":                       # un crisol (c..c+2); el chorro, en c+1
                trampas.append((T_TRAMPA_CHORRO, c, r))
                crisoles.append(c)
                continue
            par = 0                             # posición en su tira de iguales
            while c > par and g[r][c - par - 1] == ch:
                par += 1
            if ch == "#":
                n = ("PISO_B" if c % 2 else "PISO") if r == 11 else "ZOCALO"   # chapas de 2 metatiles
            elif ch == "~":
                assert r in (11, 12), "%s: metal fuera de las filas 11-12 (col %d)" % (ruta, c)
                n = ("CANAL_B" if c % 2 else "CANAL_A") if r == 11 else "CANAL_F"
            elif ch == "=":
                n = "VIGA"
            elif ch == "|":
                n = "CADENA"
            elif ch == "+":
                n = "VIGA_CAD"
            elif ch == "T":
                n = "COL_TOP" if g[r - 1][c] != "T" else "COL_PIE" if g[r + 1][c] != "T" else "COL"
            elif ch == "Y":
                n = "YUNQUE_D" if par % 2 else "YUNQUE_I"
            elif ch == "E":
                r0 = r
                while g[r0 - 1][c] == "E":
                    r0 -= 1
                n = "PUERTA_%d%d" % (r - r0, par)
            elif ch in OBJETOS:
                n = OBJETOS[ch]
            else:
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
            m[r][c] = idx[n]
    for c in crisoles:
        for r in range(3):
            for k in range(3):
                assert m[6 + r][c + k] in (0, idx["VIGA"]), "%s: algo bajo el crisol (col %d)" % (ruta, c)
                m[6 + r][c + k] = idx["CRIS_%d%d" % (r, k)]
    assert len(trampas) <= 32
    trampas.sort(key=lambda e: (e[1], e[0]))
    return ancho, ini, m, trampas


def construye_murallas(ruta, idx):
    """El 3-3: torres, puentes de cuerda, cornisas y lava."""
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, trampas = (1, 10), []
    for c in range(ancho):
        for r in range(FILAS):
            ch = g[r][c]
            if ch == "P":
                ini = (c, r)
                continue
            if ch == ".":
                continue
            assert r >= 6, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            par = 0                             # posición en su tira de iguales
            while c > par and g[r][c - par - 1] == ch:
                par += 1
            if ch == "#":
                izq = c == 0 or g[r][c - 1] != "#"
                der = c == ancho - 1 or g[r][c + 1] != "#"
                lado = "I" if izq else "D" if der else "C"
                if g[r - 1][c] != "#":
                    n = "ALMENA_" + lado
                elif g[r - 2][c] != "#" and lado == "C" and par == 5:
                    n = "SAETERA"
                else:
                    n = "MURO_" + lado
            elif ch in "=%":
                c0 = c                          # el puente con comba: su tramo, y la hondura de las
                while c0 > 0 and g[r][c0 - 1] in "=%":      # dos mitades de la casilla (seno de 4 px)
                    c0 -= 1
                c1 = c
                while c1 < ancho - 1 and g[r][c1 + 1] in "=%":
                    c1 += 1
                hond = [round(4 * math.sin(math.pi * (h + .5) / (2 * (c1 - c0 + 1)))) for h in range(2 * (c1 - c0 + 1))]
                dl, dr = hond[2 * (c - c0)], hond[2 * (c - c0) + 1]
                kr = ROPE_PAIRS.index(((dl + 1) // 2, (dr + 1) // 2))
                n = "PV_%d%d" % (dl, dr - dl + 1)
                if ch == "%" and g[r][c - 1] != "%":      # el que arde: (columna,
                    largo = 1                             # largo y, en el bit 7,
                    while c + largo < ancho and g[r][c + largo] == "%":   # fila 10)
                        largo += 1
                    assert largo < 128 and r in (9, 10), (ruta, c, r)
                    trampas.append((T_TRAMPA_FUEGO, c, largo | (0x80 if r == 10 else 0)))
                if g[r - 1][c] == ".":              # la baranda: poste y soga
                    m[r - 1][c] = idx["PO_%d" % kr]
                    if r - 2 >= 6 and g[r - 2][c] == ".":
                        m[r - 2][c] = idx["SO_%d" % kr]
            elif ch == "-":
                n = "CORNISA"
                if r + 2 < FILAS and g[r + 1][c] == "." and g[r + 2][c] in "=%":   # sobre un puente: con su soga
                    c0, c1 = c, c
                    while c0 > 0 and g[r + 2][c0 - 1] in "=%":
                        c0 -= 1
                    while c1 < ancho - 1 and g[r + 2][c1 + 1] in "=%":
                        c1 += 1
                    hond = [round(4 * math.sin(math.pi * (h + .5) / (2 * (c1 - c0 + 1)))) for h in range(2 * (c1 - c0 + 1))]
                    j = 2 * (c - c0)
                    n = "CS_%d" % ROPE_PAIRS.index(((hond[j] + 1) // 2, (hond[j + 1] + 1) // 2))
            elif ch == "|":
                n = "CUERDA"
            elif ch == "~":
                assert r == 12, "%s: lava fuera de la fila 12 (col %d)" % (ruta, c)
                n = "LAVA_B" if c % 2 else "LAVA_A"
            elif ch == "E":
                r0 = r
                while g[r0 - 1][c] == "E":
                    r0 -= 1
                n = "PUERTA_%d%d" % (r - r0, par)
            elif ch in OBJETOS:
                n = OBJETOS[ch]
            elif ch == "c":                     # columna rota (delante de Yara): pie, fuste, rotura
                n = ("PRIO_COL_BASE" if g[r + 1][c] != "c" else
                     "PRIO_COL_MID" if g[r - 1][c] == "c" else "PRIO_COL_TOP_%s" % "AB"[c % 2])
            elif ch == "h":                     # jirón de humo (delante de Yara)
                n = "PRIO_HUMO_%d" % ((c + r) % 3)
            elif ch in "aem":                   # Arquero (3), Escudero (soldado): de pie;
                if ch == "m":                   # murciélago: un Arquero con el bit 7 de la fila
                    trampas.append((3, c, r | 0x80))
                    continue
                assert g[r + 1][c] in "#=%", "%s: enemigo sin suelo (col %d)" % (ruta, c)
                trampas.append((3 if ch == "a" else T_SOLDADO, c, r))
                continue
            else:
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
            m[r][c] = idx[n]
    assert sum(1 for e in trampas if e[0] == T_TRAMPA_FUEGO) <= 4
    trampas.sort(key=lambda e: (e[1], e[0]))
    return ancho, ini, m, trampas


def construye_colada(ruta, idx):
    """El 3-4: cornisas de basalto, repisas, cadenas y la lava de la fila 12."""
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert 20 <= ancho <= 182, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini, trampas = (1, 10), []
    for c in range(ancho):
        for r in range(FILAS):
            ch = g[r][c]
            if ch == "P":
                ini = (c, r)
                continue
            if ch == ".":
                continue
            assert r >= 4, "%s: %r en la fila %d (no se ve: col %d)" % (ruta, ch, r, c)
            par = 0                             # posición en su tira de iguales
            while c > par and g[r][c - par - 1] == ch:
                par += 1
            if ch == "#":
                if g[r - 1][c] != "#":
                    n = "BASALTO_%d" % (c % 4)
                elif g[r - 2][c] != "#":
                    n = "BASALTO_NUCLEO"
                else:
                    n = "BASALTO_CUERPO"
            elif ch == "-":
                n = "REPISA"
            elif ch == "|":
                n = "CADENA"
            elif ch == "~":
                assert r == 12, "%s: lava fuera de la fila 12 (col %d)" % (ruta, c)
                n = "PRIO_LAVA_%d" % (c % 4)    # (con prioridad: tapa a las balsas)
            elif ch == "b":
                n = "BALSA"
            elif ch == "m":                     # murciélago: un Arquero con el bit 7 de la fila
                trampas.append((3, c, r | 0x80))
                continue
            elif ch in "spale":                 # enemigos de pie sobre lo de debajo; el Lancero (bit 6) y
                assert g[r + 1][c] in "#-", "%s: enemigo sin suelo (col %d)" % (ruta, c)   # el Escudero
                trampas.append((ENEMIGOS.get(ch, 1), c, r | {"l": 0x40, "e": 0x80}.get(ch, 0)))    # (bit 7) son soldados con marca
                continue
            elif ch in "uvwy":                  # el caldero: cadenas y cuerpo
                n = ("CAL_CAD_0", "CAL_CAD_1", "CAL_I", "CAL_D")["uvwy".index(ch)]
            elif ch == "E":
                r0 = r
                while g[r0 - 1][c] == "E":
                    r0 -= 1
                n = "PUERTA_%d%d" % (r - r0, par)
            elif ch in OBJETOS:
                n = OBJETOS[ch]
            else:
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
            m[r][c] = idx[n]
    trampas.sort(key=lambda e: (e[1], e[0]))
    return ancho, ini, m, trampas


def construye_sala(ruta, idx):
    """El 3-5: pantalla fija de 20 columnas; losas (S) y lava (~) en las filas 11 y 12."""
    filas = [l.rstrip() for l in open(ruta, encoding="utf-8")
             if l.strip() and not l.startswith(";")]
    assert len(filas) == FILAS, (ruta, len(filas))
    ancho = max(len(f) for f in filas)
    assert ancho == 20, ancho
    g = [list(f.ljust(ancho, ".")) for f in filas]
    m = [[0] * ancho for _ in range(FILAS)]
    ini = (1, 10)
    for c in range(ancho):
        for r in range(FILAS):
            ch = g[r][c]
            if ch == "P":
                ini = (c, r)
            elif ch == "S":
                assert r == 11, "%s: losa fuera de la fila 11 (col %d)" % (ruta, c)
                m[r][c] = idx["LOSA"]
            elif ch == "r":                 # un saliente de columna (invisible: lo dibuja el fondo)
                assert r < 11, "%s: saliente en la losa (col %d)" % (ruta, c)
                m[r][c] = idx["REPISA"]
            elif ch == "~":
                assert r == 12, "%s: lava fuera de la fila 12 (col %d)" % (ruta, c)
                m[r][c] = idx["LAVA_%d" % (c % 2)]
            elif ch != ".":
                raise SystemExit("%s: carácter %r en fila %d col %d" % (ruta, ch, r, c))
    return ancho, ini, m, []


def main(argv):
    sim = simbolos(argv[2])
    mts = lee_metatiles(argv[1], sim)
    idx = {n: k for k, (n, *_r) in enumerate(mts)}
    out = ["MT_%s = %d" % (n, k) for n, k in idx.items()]
    out.append("MT_RAMPA = %d" % rampas.MT_RAMPA)
    for k in range(4):
        idx["RAMPA%d" % k] = rampas.MT_RAMPA + k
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
        out.append("MT_COLM = %d" % idx2["COLM_I"])     # y detrás: COLM_D, ALTO4_I, ALTO4_D...
        out.append("MT_BOCA = %d" % idx2["BOCA0_0"])    # 3 estados de 4 metatiles
        out.append("MT_PLACA = %d" % idx2["PLACA"])     # y PLACA_P (pisada)
        out.append("MT_EST = %d" % idx2["EST"])         # EST_T (temblando), EST_M (el muñón)
        out.append("MT_HUNDE = %d" % idx2["HUNDE_I"])   # HUNDE_D, HUNDEA_I, HUNDEA_D (agrietada)
        out.append("MT_SILLAR = %d" % idx2["SILLAR"])   # la pared que sube en el 2-5
        out.append("MT_SILLAR_TOPE = %d" % idx2["SILLAR_TOPE"])
    w3 = [r for r in argv[4:] if re.match(r"w3l\d\.txt$", os.path.basename(r).lower())]
    if w3:
        tabla3, idx3 = tabla_w3(mts)
        out.append("MT_W3_LOSA = %d" % idx3["LOSA_I"])  # _D, temblando _I y _D
        tablaf, idxf = tabla_w3(mts, FORJAS)
        tablam, idxm = tabla_w3(mts, MURALLAS)
        tablac, idxc = tabla_w3(mts, COLADA)
        tablas, idxs = tabla_w3(mts, SALA)
        out.append("MT_MU_PUENTE = %d" % MT_PUENTE)     # (la familia: y el caído, + 32)
        out.append("MT_MU_POSTEV = 192")               # y + 8 ennegrecidos; la soga, 208
        out.append("MT_MU_SOGAV = 208")
        out.append(".macro ROPE_VAR")                  # por casilla del piso (hondura izq | e << 3): su variante de soga
        tv = [0] * 21
        for dl_ in range(5):
            for e_ in range(3):
                dr_ = dl_ + e_ - 1
                if 0 <= dr_ <= 4:
                    tv[dl_ | e_ << 3] = ROPE_PAIRS.index(((dl_ + 1) // 2, (dr_ + 1) // 2))
        out.append("  .byte " + ",".join(map(str, tv)))
        out.append(".endmacro")
        out.append("MT_CO_BALSA = %d" % idxc["BALSA"])   # (el 3-4: el suelo invisible de las balsas)
        for n in ("CAL_I", "CAL_D", "CAL_IV", "CAL_DV", "CHORRO_A", "CHORRO_B", "GOTA", "SALPICA"):
            out.append("MT_CO_%s = %d" % (n, idxc[n]))    # (el 3-4: el caldero y su chorro)
        for n in ("LOSA", "LOSA_G", "LOSA_R", "LANZA_A", "LANZA_B"):     # el 3-5: la losa y su rotura
            out.append("MT_SA_%s = %d" % (n, idxs[n]))
        for n in ("FUEGO",):    # los que cambia el fuego
            out.append("MT_MU_%s = %d" % (n, idxm[n]))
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
            anim, version = anim_w2(), 3        # el agua (W2Ln.AN1 y .AN2)
        elif ruta in w3 and nombre == "W3L2":
            import json
            ancho, (ci, ri), m, enemigos = construye_forja(ruta, idxf)
            mts_n = tablaf
            anim, version = json.load(open(FORJAS))["anim"], 3     # el metal y las llamas
        elif ruta in w3 and nombre == "W3L3":
            import json
            ancho, (ci, ri), m, enemigos = construye_murallas(ruta, idxm)
            mts_n = tablam
            anim, version = json.load(open(MURALLAS))["anim"], 3   # la lava y los incendios
        elif ruta in w3 and nombre == "W3L4":
            import json
            ancho, (ci, ri), m, enemigos = construye_colada(ruta, idxc)
            mts_n = tablac
            anim, version = json.load(open(COLADA))["anim"], 3     # la lava
        elif ruta in w3 and nombre == "W3L5":
            import json
            ancho, (ci, ri), m, enemigos = construye_sala(ruta, idxs)
            mts_n = tablas
            anim, version = json.load(open(SALA))["anim"], 3
        elif ruta in w3:
            import json
            ancho, (ci, ri), m, enemigos = construye_w3(ruta, idx3)
            mts_n = tabla3
            anim, version = json.load(open(VOLCAN))["anim"], 3   # lava y llamas
        else:
            ancho, (ci, ri), m, enemigos = construye(ruta, idx_n)
            mts_n = mts
        if ruta not in w2 + w3 and any(len(mts) <= v < rampas.MT_RAMPA for f in m for v in f):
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
        if ruta not in w2 + w3 and any(v >= rampas.MT_RAMPA for f in m for v in f):
            # las rampas van al final de la tabla (el motor las conoce por el índice)
            mts_n = mts_n + [("HUECO", [0, 0, 0, 0], 0, 0)] * (rampas.MT_RAMPA - len(mts_n))
            mts_n += rampas.metatiles(sim)
        blob = [ord("L"), 2, ancho & 255, len(mts_n) & 255, ci, ri]
        for k in range(4):
            blob += [t[1][k] for t in mts_n]
        blob += [t[2] for t in mts_n] + [t[3] for t in mts_n]
        for c in range(ancho):
            blob += [m[r][c] for r in range(FILAS)]
        blob.append(len(enemigos))
        for e in enemigos:
            blob += list(e)
        if anim:
            blob[1] = version
        os.makedirs("output/sd", exist_ok=True)
        for k in (1, 2, 3):              # tiles animados: WmLn.AN1, .AN2 y .AN3 (huecos 1, 2 y 0)
            ruta_an = "output/sd/%s.AN%d" % (nombre, k)
            if anim and k <= len(anim):
                import tiles_anim
                g = anim[k - 1]
                with open(ruta_an, "wb") as f:
                    f.write(tiles_anim.binario(g["tile"], g["fases"], g.get("frames", 8), g.get("banco", 0)))
            elif os.path.exists(ruta_an):
                os.remove(ruta_an)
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
