"""Música y efectos de Obsidiana (aprobados el 2026-11-30): las canciones, los
efectos, y su paso a los datos del juego.

Uso:
  python tools/musica.py build/musica.inc output/sd/MUSICA.SND
      los datos: MUSICA.SND (las canciones, se carga en MUS) y musica.inc
      (efectos, tabla de notas y acordes, para src/sound.s);
  python tools/musica.py --wav carpeta
      los WAV de todo, tocado por el modelo del motor (tools/sid_motor.py):
      suenan como sonará la placa.

Las canciones se escriben por compases de 16 pasos (semicorcheas): notas
como «A4», «-» suelta la nota, «.» la sigue; acordes «Am», «F»... (en
arpegio); en la voz del bajo, «K» bombo, «S» caja, «T» timbal, «H» charles
(ruido). Los instrumentos (Inst) se describen como en la propuesta y
sid_motor.ins_musica los pasa al SID, a la mitad de volumen que los efectos.
"""
import math
import os
import random
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sid_motor as S  # noqa: E402

RATE = S.RATE
NOTAS = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6,
         "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
ACORDES = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "5": (0, 7, 12), "7": (0, 4, 7, 10),
           "m7": (0, 3, 7, 10), "sus": (0, 5, 7)}


def midi(nombre):
    """«A4» -> 69."""
    n = nombre[:-1]
    return NOTAS[n] + 12 * (int(nombre[-1]) + 1)


def acorde(nombre, octava=4):
    """«Am» -> notas midi del acorde en esa octava."""
    raiz = nombre[:2] if len(nombre) > 1 and nombre[1] in "#b" else nombre[:1]
    tipo = nombre[len(raiz):]
    base = NOTAS[raiz] + 12 * (octava + 1)
    return [base + i for i in ACORDES[tipo]]


# ------------------------------------------------------------ instrumentos
class Inst:
    def __init__(self, onda, a, d, s, r, pw=0.5, barrido=0.0, vib=0.0, vib_v=5.0,
                 filtro=False, vol=1.0, desliza=0.0, arp_frames=1):
        self.onda, self.a, self.d, self.s, self.r = onda, a, d, s, r
        self.pw, self.barrido = pw, barrido           # ancho de pulso y su cambio por frame
        self.vib, self.vib_v = vib, vib_v             # vibrato: semitonos y Hz
        self.filtro, self.vol = filtro, vol
        self.desliza = desliza                        # semitonos por frame (efectos)
        self.arp_frames = arp_frames


# ------------------------------------------------------------ canciones
def pasos(compases):
    """Lista de compases (cadenas de 16 fichas separadas por espacios) -> fichas."""
    out = []
    for c in compases:
        t = c.split()
        assert len(t) == 16, (len(t), c)
        out += t
    return out


def larga(*notas):
    """(nota, pasos), ... -> fichas: la nota y «.» hasta completar."""
    out = []
    for n, l in notas:
        out += [n] + ["."] * (l - 1)
    return out


class Cancion:
    """frames_paso: frames por semicorchea. voz_fx: las voces que toman los
    efectos de Yara y los de los enemigos. filtro: (Hz más bajo, Hz más alto,
    frames de una punta a otra, resonancia 0-1): el corte va y viene."""

    def __init__(self, nombre, frames_paso, voces, filtro=None, voz_fx=(1, 2), repite=True):
        self.nombre, self.fp = nombre, frames_paso
        largo = len(voces[0][1])
        largo += -largo % 16
        self.voces = [(i, (f + ["."] * largo)[:largo]) for i, f in voces]
        self.voz_fx, self.repite = voz_fx, repite
        self.filtro_sid = None
        if filtro:
            lo, hi, medio, reso = filtro
            a, b = S.corte_reg(lo), S.corte_reg(hi)
            self.filtro_sid = (min(15, round(reso * 18)), a, b, max(1, round(medio / max(1, b - a))))


def guarda(ruta, mu):
    pico = max(0.01, max(abs(x) for x in mu))
    g = 0.9 / pico if pico > 0.9 else 1.0
    with open(ruta, "wb") as f:
        datos = b"".join(struct.pack("<h", int(max(-1, min(1, x * g)) * 32000)) for x in mu)
        f.write(b"RIFF" + struct.pack("<I", 36 + len(datos)) + b"WAVEfmt " +
                struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16) +
                b"data" + struct.pack("<I", len(datos)) + datos)


# ------------------------------------------------------------ percusión
# Golpes como se hacen en el SID: una tabla de (onda, frecuencia alta) por
# frame. El bombo es un clic de ruido y un triángulo que cae; la caja, un
# golpe de pulso y ruido brillante; el timbal, un triángulo que cae más
# despacio; el charles, ruido muy agudo y corto.
TRI, PUL, RUI = 0x11, 0x41, 0x81
T_BOMBO = ((RUI, 0x30), (TRI, 0x0C), (TRI, 0x09), (TRI, 0x07), (TRI, 0x05), (TRI, 0x04), (TRI, 0x03))
T_CAJA = ((PUL, 0x0E), (RUI, 0x60), (RUI, 0x50), (RUI, 0x48), (RUI, 0x40))
T_TIMBAL = ((TRI, 0x10), (TRI, 0x0D), (TRI, 0x0B), (TRI, 0x09), (TRI, 0x08), (TRI, 0x07), (TRI, 0x06))
T_CHARLES = ((RUI, 0x90),)


def percusion(cuerpo=None, fuerza=1.0):
    """La voz del bajo con la percusión."""
    k = Inst("ruido", 0, 6, 0, 6, vol=1.7 * fuerza)
    s = Inst("ruido", 0, 6, 0, 6, vol=1.5 * fuerza)
    h = Inst("ruido", 0, 2, 0, 2, vol=0.8 * fuerza)
    t = Inst("ruido", 0, 7, 0, 7, vol=1.6 * fuerza)
    d = {"K": (k, T_BOMBO), "S": (s, T_CAJA), "H": (h, T_CHARLES), "T": (t, T_TIMBAL)}
    if cuerpo:
        d["_"] = cuerpo
    return d


def bajo_con(notas_bajo, ritmo):
    """Mezcla un bajo (fichas) con un ritmo (fichas de K/S/H/T o «.»): el
    golpe gana el paso; tras él el bajo vuelve a sonar si tenía nota."""
    out = []
    for b, r in zip(notas_bajo, ritmo):
        out.append(r if r in "KSHT" else b)
    return out


# ------------------------------------------------------------ 1. historia
def historia():
    """Re menor, lenta: un arpa (arpegio quebrado, triángulo), una melodía de
    pulso con vibrato y entrada suave, y un bajo de triángulo."""
    acordes = ["Dm", "Bb", "F", "C", "Dm", "Gm", "A", "A",
               "Dm", "Bb", "F", "C", "Dm", "Gm", "A", "Dm"]
    arpa_i = Inst("tri", 0, 8, 0, 8, vol=0.55)
    arpa = []
    for ac in acordes:                                 # arpa: sube y baja el acorde
        n = acorde(ac, 4)
        orden = [n[0] - 12, n[1] - 12, n[2] - 12, n[0], n[1], n[2], n[0] + 12, n[2],
                 n[1], n[0], n[2] - 12, n[1] - 12, n[0] - 12, n[1] - 12, n[2] - 12, n[0]]
        for m in orden:
            arpa.append("%s%d" % ([k for k, v in NOTAS.items() if v == m % 12 and len(k) <= 2 and "b" not in k][0],
                                  m // 12 - 1))
    mel_i = Inst("pulso", 8, 9, 11, 9, pw=0.3, barrido=0.002, vib=0.15, vib_v=5, vol=0.75)
    mel = larga(("A4", 8), ("G4", 4), ("F4", 4), ("D4", 12), ("F4", 4),
                ("C5", 8), ("A4", 4), ("F4", 4), ("G4", 12), ("E4", 4),
                ("F4", 6), ("E4", 2), ("D4", 8), ("A#4", 8), ("A4", 4), ("G4", 4),
                ("A4", 8), ("C#5", 4), ("E5", 4), ("A4", 14), ("-", 2),
                ("D5", 8), ("C5", 4), ("A4", 4), ("A#4", 8), ("A4", 4), ("F4", 4),
                ("A4", 6), ("G4", 2), ("F4", 8), ("E4", 8), ("G4", 8),
                ("F4", 4), ("A4", 4), ("D5", 8), ("D5", 4), ("C5", 4), ("A#4", 8),
                ("A4", 8), ("G4", 4), ("E4", 4), ("D4", 14), ("-", 2))
    bajo_i = Inst("tri", 2, 9, 9, 9, vol=0.8)
    bajo_d = percusion(bajo_i, 0.7)
    bajo = []
    for k, ac in enumerate(acordes):                   # bombo y nota; timbal al final del par
        n = acorde(ac, 2)
        r, q = _nom(n[0]), _nom(n[2])
        bajo += ["K", r, ".", ".", ".", ".", ".", ".",
                 "K" if k % 2 == 0 else "T", q, ".", ".", ".", ".", "." if k % 2 == 0 else "T", "."]
    return Cancion("historia", 7, [(mel_i, mel), (arpa_i, arpa), (bajo_d, bajo)])


def _nom(m):
    nombres = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    return "%s%d" % (nombres[m % 12], m // 12 - 1)


# ------------------------------------------------------------ 2. aldea en llamas
def aldea():
    """Mi frigio, lenta y opresiva: un bordón grave de pulso filtrado (el
    filtro se abre y se cierra como el fuego), tambores de guerra lejanos y
    crepitar de brasas, y una melodía que gime (semitono Mi-Fa)."""
    drones = ["E1", "E1", "F1", "E1", "E1", "E1", "G1", "F1"] * 2
    bordon_i = Inst("pulso", 9, 9, 13, 10, pw=0.15, barrido=0.003, filtro=True, vol=1.0)
    bordon = []
    for d in drones:
        bordon += larga((d, 16))
    tamb_i = percusion()
    tamb = pasos(["K . H . T . H T K . H . T . H H",
                  "K . H . T . H T K . K . T T T T"] * 8)
    gemido_i = Inst("pulso", 10, 10, 12, 11, pw=0.42, vib=0.25, vib_v=4, vol=0.6)
    gemido = larga(("-", 32),
                   ("B4", 8), ("C5", 8), ("B4", 16),
                   ("-", 16),
                   ("G4", 8), ("F4", 8), ("E4", 16),
                   ("-", 16),
                   ("E5", 8), ("F5", 8), ("E5", 12), ("D5", 4),
                   ("C5", 8), ("B4", 8), ("A4", 8), ("G4", 8),
                   ("F4", 16), ("E4", 16))
    gemido += ["."] * (len(bordon) - len(gemido))

    return Cancion("aldea", 8, [(gemido_i, gemido), (tamb_i, tamb), (bordon_i, bordon)],
                   filtro=(330, 700, 150, 0.75), voz_fx=(1, 0))


# ------------------------------------------------------------ 3. el viaje
def viaje():
    """La menor, de aventura sombría: bajo en corcheas con bombo y caja en
    la misma voz, acordes en arpegio rápido (pulso fino) y una melodía."""
    acordes = ["Am", "Am", "F", "G", "Am", "Am", "Dm", "E",
               "Am", "Am", "F", "G", "Am", "F", "Dm", "E"]
    arp_i = Inst("pulso", 0, 6, 6, 6, pw=0.2, barrido=0.004, vol=0.38, arp_frames=1)
    arp = []
    for a in acordes:                                  # el acorde, a contratiempo
        for k in range(16):
            arp.append(a if k % 4 == 2 else ("-" if k % 4 == 3 else "."))
    bajo_i = Inst("pulso", 0, 6, 8, 5, pw=0.5, filtro=True, vol=1.0)
    bajo = []
    for a in acordes:
        n = acorde(a, 2)
        r, q, o = _nom(n[0]), _nom(n[2]), _nom(n[0] + 12)
        bajo += [r, "-", r, o, q, "-", r, o, r, "-", r, o, q, "-", o, q]
    ritmo = pasos(["K . H . S . H . K . K H S . H H"] * 16)
    bajo = bajo_con(bajo, ritmo)
    mel_i = Inst("pulso", 2, 8, 10, 8, pw=0.25, barrido=0.003, vib=0.12, vib_v=6, vol=0.8)
    mel = larga(("E4", 4), ("A4", 4), ("B4", 4), ("C5", 4), ("B4", 8), ("A4", 4), ("E4", 4),
                ("F4", 4), ("A4", 4), ("C5", 4), ("A4", 4), ("B4", 8), ("D5", 8),
                ("C5", 4), ("B4", 4), ("A4", 8), ("E5", 8), ("D5", 4), ("C5", 4),
                ("D5", 4), ("F5", 4), ("E5", 4), ("D5", 4), ("E5", 12), ("G#4", 4),
                ("A4", 8), ("C5", 8), ("E5", 12), ("D5", 4),
                ("C5", 4), ("D5", 4), ("E5", 8), ("D5", 8), ("B4", 8),
                ("C5", 4), ("B4", 4), ("A4", 4), ("G4", 4), ("A4", 8), ("C5", 8),
                ("F4", 8), ("A4", 8), ("E4", 8), ("G#4", 8))
    bajo_d = percusion(bajo_i)
    return Cancion("viaje", 6, [(mel_i, mel), (arp_i, arp), (bajo_d, bajo)],
                   filtro=(700, 1100, 280, 0.55))


# ------------------------------------------------------------ 4. el Cazador
def cazador():
    """Si menor, rápida y agresiva: bajo de sierra filtrado en semicorcheas,
    golpes de acorde con la caja, y una melodía urgente con el tritono."""
    acordes = ["Bm", "Bm", "G", "F#", "Bm", "Bm", "C", "F#"] * 2
    bajo_i = Inst("sierra", 0, 5, 7, 4, filtro=True, vol=1.0)
    bajo = []
    for a in acordes:
        n = acorde(a, 1)
        r, o, q = _nom(n[0]), _nom(n[0] + 12), _nom(n[2])
        bajo += [r, r, o, r, r, q, r, o, r, r, o, r, q, r, o, q]
    ritmo = pasos(["K . . . . . . . K . K . . . . ."] * 16)
    bajo_d = percusion(bajo_i)
    bajo = bajo_con(bajo, ritmo)
    golpe_i = Inst("pulso", 0, 5, 4, 5, pw=0.35, vol=0.5)
    golpes = []
    caja = percusion()
    for a in acordes:
        n = a.replace("m", "") + "5"
        golpes += [n, "-", ".", ".", "S", ".", ".", ".", n, "-", n, "-", "S", ".", ".", "."]
    caja["_"] = golpe_i
    mel_i = Inst("sierra", 1, 7, 10, 6, vib=0.18, vib_v=7, vol=0.6)
    mel = larga(("F#4", 4), ("B4", 4), ("C5", 4), ("B4", 4), ("F#4", 4), ("B4", 4), ("D5", 4), ("C#5", 4),
                ("B4", 8), ("G4", 8), ("A#4", 8), ("F#4", 8),
                ("F#4", 4), ("B4", 4), ("C5", 4), ("B4", 4), ("D5", 4), ("E5", 4), ("F5", 4), ("E5", 4),
                ("D5", 8), ("C5", 8), ("C#5", 8), ("A#4", 8),
                ("B4", 2), ("B4", 2), ("F5", 4), ("E5", 4), ("D5", 4), ("C#5", 4), ("D5", 4), ("B4", 8),
                ("G4", 8), ("A#4", 8), ("C#5", 8), ("F#5", 8),
                ("B4", 4), ("D5", 4), ("F5", 8), ("E5", 4), ("D5", 4), ("C5", 8),
                ("C#5", 8), ("A#4", 8), ("F#4", 16))
    return Cancion("cazador", 4, [(mel_i, mel), (caja, golpes), (bajo_d, bajo)],
                   filtro=(450, 1350, 125, 0.8))


# ------------------------------------------------------------ 6. la Serpiente
def serpiente():
    """Mi frigio dominante (Mi Fa Sol# La Si Do Re), lenta y amenazante: un bajo
    de sierra filtrado que repta (Mi-Fa), tambores de guerra (bombo, timbal),
    golpes de acorde espaciados y una melodía que se enrosca con el semitono."""
    raices = ["E", "E", "F", "E", "E", "G", "F", "E"] * 2
    bajo_i = Inst("sierra", 0, 6, 8, 5, filtro=True, vol=1.0)
    bajo = []
    for r in raices:
        n = r + "1"
        o = r + "2"
        bajo += [n, "-", n, ".", "-", n, ".", "-", n, "-", n, "-", ".", o, n, "-"]
    ritmo = pasos(["K . . H . . T . K . K H . . T H"] * 16)
    bajo_d = percusion(bajo_i)
    bajo = bajo_con(bajo, ritmo)
    golpe_i = Inst("pulso", 0, 6, 5, 6, pw=0.3, vol=0.5)
    caja = percusion()
    golpes = []
    for k, r in enumerate(raices):
        n = r + "4"
        golpes += [n, "-", ".", ".", ".", ".", ".", ".", n, "-", ".", ".", "S", ".", ".", "."]
    caja["_"] = golpe_i
    mel_i = Inst("pulso", 2, 8, 10, 8, pw=0.25, barrido=0.003, vib=0.2, vib_v=5, vol=0.65)
    frase = larga(("-", 8), ("E4", 4), ("F4", 2), ("E4", 2), ("G#4", 8), ("-", 8),
                  ("A4", 4), ("G#4", 4), ("F4", 8), ("E4", 4), ("F4", 2), ("E4", 2), ("D4", 8),
                  ("B4", 8), ("A4", 4), ("G#4", 4), ("F4", 8), ("G#4", 4), ("A4", 4),
                  ("B4", 4), ("C5", 4), ("B4", 4), ("A4", 4), ("G#4", 8), ("F4", 4), ("E4", 4))
    mel = frase + frase                                # (8 compases dos veces: ahorra datos)
    return Cancion("serpiente", 5, [(mel_i, mel), (caja, golpes), (bajo_d, bajo)],
                   filtro=(400, 1000, 140, 0.75))


# ------------------------------------------------------------ 5. victoria
def victoria():
    """La fanfarria a tres voces: arpegio que sube, acordes y bajo."""
    mel_i = Inst("pulso", 1, 8, 10, 9, pw=0.3, vib=0.1, vol=0.8)
    mel = larga(("A4", 2), ("C#5", 2), ("E5", 2), ("A5", 6), ("G5", 2), ("A5", 2),
                ("F#5", 4), ("D5", 4), ("E5", 4), ("B4", 4),
                ("C#5", 4), ("E5", 4), ("A5", 16), ("-", 8))
    arp_i = Inst("pulso", 0, 7, 8, 8, pw=0.2, vol=0.35)
    arp = larga(("A", 16), ("D", 8), ("E", 8), ("A", 24), ("-", 8))
    bajo_i = Inst("tri", 0, 8, 10, 9, vol=0.8)
    bajo = larga(("A2", 8), ("E2", 8), ("D2", 8), ("E2", 8), ("A2", 24), ("-", 8))
    return Cancion("victoria", 5, [(mel_i, mel), (arp_i, arp), (bajo_i, bajo)], repite=False)


# ------------------------------------------------------------ 7 y 8. el templo (mundo 2)
def _fin(mel):
    """La melodía rellena hasta los 16 compases (256 pasos)."""
    assert len(mel) <= 256, len(mel)
    return mel + ["."] * (256 - len(mel))


def _bajos(acordes, patron, octava=2):
    """El patrón de bajo de un compás (r raíz, o octava, q quinta) sobre cada acorde."""
    out = []
    for ac in acordes:
        n = acorde(ac, octava)
        d = {"r": _nom(n[0]), "o": _nom(n[0] + 12), "q": _nom(n[2])}
        out += [d.get(t, t) for t in patron.split()]
    return out


def templo_a():
    """2-1 y 2-2: marcha solemne en Re menor, lenta: bajo de triángulo con timbal, acordes largos
    en arpegio lento (con la caja a destiempo) y una trompa de sierra de ataque lento. Los efectos
    toman la melodía y los acordes: el bajo y la percusión no se cortan."""
    ac = ["Dm", "Dm", "Bb", "C", "Dm", "Dm", "Gm", "A", "Dm", "Bb", "C", "A", "Gm", "Bb", "A", "Dm"]
    bajo = bajo_con(_bajos(ac, "r . . . . . q . r . . . o . q ."), pasos(["K . . . . . . . T . . . . . T ."] * 16))
    bajo_d = percusion(Inst("tri", 0, 8, 10, 8, vol=0.9), 0.9)
    pad = []
    for a in ac:
        pad += [a, "-"] + ["."] * 14
    for i in range(len(pad)):
        if i % 16 == 12:
            pad[i] = "S"
    caja = percusion(None, 0.8)
    caja["_"] = Inst("pulso", 4, 9, 9, 9, pw=0.3, vol=0.4, arp_frames=3)
    mel = larga(("A4", 8), ("D5", 8), ("F5", 8), ("E5", 4), ("D5", 4), ("D5", 8), ("F5", 8), ("E5", 8), ("C5", 8),
                ("A4", 8), ("D5", 8), ("A5", 8), ("G5", 4), ("F5", 4), ("G5", 8), ("F5", 8), ("E5", 8), ("C#5", 8),
                ("F5", 8), ("A5", 8), ("G5", 8), ("F5", 8), ("E5", 8), ("G5", 8), ("E5", 8), ("C#5", 8),
                ("D5", 8), ("G5", 8), ("F5", 8), ("D5", 8), ("E5", 8), ("C#5", 8), ("D5", 16))
    mel_i = Inst("sierra", 3, 8, 10, 8, vib=0.15, vib_v=5, vol=0.75)
    return Cancion("templo_a", 8, [(mel_i, _fin(mel)), (caja, pad), (bajo_d, bajo)],
                   filtro=(500, 900, 320, 0.5), voz_fx=(0, 1))


def templo_b():
    """2-3 y 2-4: persecución en Do menor, rápida: bajo de pulso a galope con bombo, caja y charles
    y golpes de acorde de sierra en la segunda voz, y una melodía urgente de pulso estrecho. Los
    efectos toman la melodía y los golpes: el bajo y la percusión no se cortan."""
    ac = ["Cm", "Cm", "Ab", "Bb", "Cm", "Cm", "Fm", "G"] * 2
    bajo = bajo_con(_bajos(ac, "r . r r . r . r r . r r . o r q", 1), pasos(["K . . . . . . . K . . . . . . ."] * 16))
    bajo_d = percusion(Inst("pulso", 0, 6, 8, 5, pw=0.3, filtro=True, vol=1.0))
    caja = percusion(None, 0.9)
    caja["_"] = Inst("sierra", 0, 5, 3, 5, vol=0.5)
    g = []
    for a in ac:
        n = _nom(acorde(a, 4)[0])
        g += [n, "-", "H", ".", "S", ".", "H", ".", n, "-", "H", n, "S", ".", "H", "H"]
    p1 = larga(("G4", 4), ("C5", 2), ("D#5", 2), ("G5", 8), ("F5", 4), ("D#5", 4), ("D5", 4), ("C5", 4))
    p2 = larga(("C5", 4), ("D#5", 4), ("G#5", 8), ("F5", 4), ("D5", 4), ("A#4", 8))
    p3 = larga(("G4", 4), ("C5", 2), ("D#5", 2), ("G5", 8), ("A#5", 4), ("G#5", 4), ("G5", 8))
    p4 = larga(("G#5", 4), ("F5", 4), ("C5", 8), ("B4", 4), ("D5", 4), ("G5", 8))
    mel_i = Inst("pulso", 0, 7, 8, 6, pw=0.25, barrido=0.003, vib=0.1, vib_v=6, vol=0.8)
    return Cancion("templo_b", 5, [(mel_i, _fin((p1 + p2 + p3 + p4) * 2)), (caja, g), (bajo_d, bajo)],
                   filtro=(700, 1300, 200, 0.6), voz_fx=(0, 1))


# ------------------------------------------------------------ 9. suspenso (2-5, antes del jefe)
def suspenso():
    """La espera ante la Serpiente: dos graves que se rozan (un triángulo en Do 2 y, un semitono
    arriba, un bordón de pulso filtrado) y baten como un temblor de fondo, con latidos de timbal
    (uno por compás), y una nota aguda suelta que roza el tritono. 4 compases en bucle; los
    efectos toman la melodía y el triángulo grave: el bordón y los latidos no se cortan."""
    bordon_i = Inst("pulso", 9, 9, 12, 10, pw=0.2, barrido=0.002, filtro=True, vol=2.0)
    bordon = []
    for _ in range(4):
        bordon += ["C#2", "."] + ["."] * 14
    ritmo = pasos(["T . . T . . . . . . . . . . . ."] * 4)
    bajo_d = percusion(bordon_i, 1.0)
    bajo = bajo_con(bordon, ritmo)
    sub_i = Inst("tri", 9, 9, 13, 11, vol=2.0)
    sub = larga(("C2", 32), ("F#1", 32))
    mel_i = Inst("pulso", 10, 10, 10, 11, pw=0.3, vib=0.25, vib_v=4, vol=0.6)
    mel = larga(("-", 16), ("F#5", 6), ("-", 10), ("-", 16), ("G5", 4), ("F#5", 12))
    return Cancion("suspenso", 10, [(mel_i, mel), (sub_i, sub), (bajo_d, bajo)],
                   filtro=(300, 600, 400, 0.7), voz_fx=(0, 1))


# ------------------------------------------------------------ 10-12. el volcán (mundo 3)
# Tres pistas graves que suben de tensión (motivo del tiburón, bajo cromático de castillo, tema
# heroico). Van en MUSICA3.SND (se cambia por MUSICA.SND al entrar y salir del mundo 3: no caben
# juntas en la RAM); sus números de pista (PISTA_VOLCAN_*) cuentan desde 9 y en ese archivo desde 0.
def bajo_dict(ac, patron, octava=1):
    out = []
    for a in ac:
        n = acorde(a, octava)
        d = {"r": _nom(n[0]), "o": _nom(n[0] + 12), "q": _nom(n[2]), "s": _nom(n[0] + 1), "-": "-", ".": "."}
        out += [d[t] for t in patron.split()]
    return out


def tiburon(ac, longitudes):
    """El motivo del tiburón: la raíz de cada compás (octava 3) y su semitono, alternados; cuanto
    más corta la nota, más cerca parece."""
    out = []
    for a, l in zip(ac, longitudes):
        r = acorde(a, 3)[0]
        for k in range(16 // l):
            out += larga((_nom(r + (k & 1)), l))
    return out


def baja(nota, octavas):
    return _nom(midi(nota) - 12 * octavas)


def graves(ac, desde, patron="N - . . . . . . N - . . S . . ."):
    """Notas graves de metal (octava 3) en cada compás desde el `desde`, con la caja; antes, sólo la caja."""
    out = []
    for k, a in enumerate(ac):
        n = _nom(acorde(a, 3)[0])
        out += [(n if t == "N" else t) if k >= desde else ("S" if t == "S" else ".") for t in patron.split()]
    return out


# ------------------------------------------------------------ el final
def volcan_fin():
    """La fiesta de las amazonas al amanecer (2026-12-17): Re mayor, alegre y bailable. Melodía
    saltarina en corcheas con síncopas, acordes a contratiempo y un bajo de galope con timbales y
    charles (I IV V I, dos veces, y a casa). 12 compases a 5 frames por paso (~16 s); en bucle (la escena final no acaba hasta que se pulsa el botón)."""
    ac = ["D", "G", "A", "D", "D", "G", "A", "D", "D", "G", "A", "D"]
    mel = larga(("F#5", 2), ("A5", 2), ("F#5", 2), ("D5", 2), ("E5", 2), ("F#5", 2), ("A5", 4),
                ("B5", 2), ("A5", 2), ("G5", 2), ("B5", 2), ("A5", 4), ("G5", 4),
                ("A5", 2), ("C#6", 2), ("A5", 2), ("E5", 2), ("F#5", 2), ("E5", 2), ("C#5", 4),
                ("D5", 2), ("F#5", 2), ("A5", 2), ("D6", 6), ("A5", 4),
                ("D6", 2), ("D6", 2), ("A5", 2), ("F#5", 2), ("A5", 2), ("D6", 2), ("F#6", 4),
                ("B5", 2), ("D6", 2), ("B5", 2), ("G5", 2), ("B5", 4), ("D6", 4),
                ("C#6", 2), ("E6", 2), ("C#6", 2), ("A5", 2), ("B5", 2), ("C#6", 2), ("E6", 4),
                ("D6", 8), ("A5", 4), ("F#5", 4),
                ("F#5", 2), ("A5", 2), ("F#5", 2), ("D5", 2), ("E5", 2), ("F#5", 2), ("A5", 4),
                ("B5", 2), ("A5", 2), ("G5", 2), ("B5", 2), ("A5", 4), ("G5", 4),
                ("A5", 2), ("C#6", 2), ("A5", 2), ("E5", 2), ("F#5", 2), ("E5", 2), ("C#5", 4),
                ("D6", 16))
    stab = []
    for a in ac:
        n = {"D": "A4", "G": "D5", "A": "C#5"}[a]
        stab += larga(("-", 2), (n, 2), ("-", 2), (n, 2), ("-", 2), (n, 2), ("-", 2), (n, 2))
    bajo_n = bajo_dict(ac, "r . . r . . o . r . . r . . q .", 2)
    ritmo = pasos(["T . H . S . H . T . H . S . H H"] * 11 + ["T . . . . . . . . . . . . . . ."])
    bajo = bajo_con(bajo_n, ritmo)
    mel_i = Inst("pulso", 0, 6, 9, 5, pw=0.5, vib=0.08, vib_v=6, vol=0.85)
    stab_i = Inst("pulso", 0, 3, 0, 3, pw=0.25, vol=0.45)
    bajo_d = percusion(Inst("tri", 0, 6, 8, 6, vol=1.0), 1.0)
    return Cancion("volcan_fin", 5, [(mel_i, mel), (stab_i, stab), (bajo_d, bajo)], repite=True)


# ------------------------------------------------------------ 3-1 y 3-2
def volcan_a():
    """Mi menor. Ocho compases de tiburón (Mi-Fa en el grave, cada vez más deprisa, sólo con latidos de
    timbal) y ocho de tema grave de metal con el bajo al galope."""
    ac = ["Em", "Em", "C", "D", "Em", "Em", "C", "B", "Em", "Em", "G", "D", "C", "C", "B", "B"]
    mel = tiburon(ac[:8], [4, 4, 2, 2, 2, 2, 1, 1])
    for fr in ([("E3", 8), ("G3", 4), ("B3", 4)], [("E4", 8), ("D4", 4), ("B3", 4)],
               [("G3", 8), ("B3", 4), ("D4", 4)], [("F#4", 8), ("A3", 4), ("D4", 4)],
               [("C4", 8), ("G3", 4), ("E3", 4)], [("C4", 4), ("D4", 4), ("E4", 8)],
               [("B3", 8), ("D#4", 4), ("F#4", 4)], [("F#4", 4), ("F4", 4), ("E4", 4), ("D#4", 4)]):
        mel += larga(*fr)
    suave = bajo_dict(ac[:8], "r . . . . . . . . . . . . . . .")
    ritmo1 = pasos(["T . . . . . T . T . . . . . T ."] * 8)
    galope = bajo_dict(ac[8:], "r r o r r o r r r r o r r o q r")
    ritmo2 = pasos(["K . . . . . . . K . . . . . . ."] * 8)
    bajo = bajo_con(suave, ritmo1) + bajo_con(galope, ritmo2)
    bajo_d = percusion(Inst("sierra", 0, 5, 7, 4, filtro=True, vol=1.0))
    caja = percusion(None, 0.9)
    caja["_"] = Inst("pulso", 0, 5, 4, 5, pw=0.35, vol=0.5)
    mel_i = Inst("sierra", 2, 7, 10, 6, vib=0.12, vib_v=6, vol=0.8)
    return Cancion("volcan_a", 5, [(mel_i, mel), (caja, graves(ac, 8)), (bajo_d, bajo)],
                   filtro=(380, 1000, 140, 0.8))


# ------------------------------------------------------------ 3-3 y 3-4
def volcan_b():
    """Do menor: bajo cromático en semicorcheas (como el castillo de Mario) con bombo y caja, tema grave
    con tritonos (Do-Fa#) y una subida cromática antes de repetir."""
    ac = ["Cm", "Cm", "Db", "G", "Cm", "Cm", "Ab", "G", "Fm", "Fm", "Db", "G", "Cm", "Db", "G", "G"]
    bajo = bajo_con(bajo_dict(ac, "r r s r r s r r r r s r r o s r"),
                    pasos(["K . . . S . . . K . . . S . H H"] * 16))
    bajo_d = percusion(Inst("pulso", 0, 6, 8, 5, pw=0.3, filtro=True, vol=1.0))
    caja = percusion(None, 0.9)
    caja["_"] = Inst("sierra", 0, 5, 3, 5, vol=0.5)
    mel = []
    for fr in ([("C4", 8), ("G3", 4), ("F#3", 4)], [("G3", 4), ("A#3", 4), ("C4", 8)],
               [("C#4", 8), ("G#3", 4), ("G3", 4)], [("B3", 4), ("D4", 4), ("G3", 8)],
               [("C4", 4), ("D#4", 4), ("G4", 8)], [("F#4", 8), ("F4", 4), ("D#4", 4)],
               [("G#3", 4), ("C4", 4), ("D#4", 4), ("C4", 4)], [("D4", 4), ("B3", 4), ("G3", 4), ("B3", 4)],
               [("F3", 8), ("G#3", 4), ("C4", 4)], [("F4", 8), ("D#4", 4), ("C#4", 4)],
               [("C#4", 4), ("F4", 4), ("G#4", 8)], [("G4", 4), ("F4", 4), ("D4", 4), ("B3", 4)],
               [(n, 2) for n in ("C3", "C#3", "D3", "D#3", "E3", "F3", "F#3", "G3")],
               [(n, 2) for n in ("G#3", "A3", "A#3", "B3", "C4", "C#4", "D4", "D#4")],
               [("D4", 4), ("B3", 4), ("G3", 4), ("B3", 4)], [("G3", 8), ("F#3", 4), ("G3", 4)]):
        mel += larga(*fr)
    mel_i = Inst("pulso", 1, 7, 9, 6, pw=0.4, barrido=0.002, vib=0.1, vib_v=6, vol=0.85)
    return Cancion("volcan_b", 4, [(mel_i, mel), (caja, graves(ac, 0, "N - . N - . N - . . S . . S . . .")),
                                   (bajo_d, bajo)], filtro=(600, 1300, 180, 0.7))


# ------------------------------------------------------------ 3-5, el General
def volcan_jefe():
    """Fa# menor, la más rápida: cuatro compases de tiburón que se aceleran hasta el golpe, y el tema
    heroico, grave y de metal, sobre un bajo cromático, bombo a negras y redobles de timbal."""
    ac = ["F#m"] * 4 + ["F#m", "F#m", "D", "E", "F#m", "F#m", "D", "C#", "Bm", "Bm", "D", "E"]
    mel = tiburon(ac[:4], [4, 2, 1, 1])
    for fr in ([("F#5", 4), ("C#6", 4), ("A5", 2), ("F#5", 2), ("A5", 4)],
               [("C#6", 8), ("A5", 4), ("F#5", 4)], [("D6", 4), ("A5", 4), ("F#5", 4), ("A5", 4)],
               [("B5", 4), ("G#5", 4), ("E6", 8)], [("F#6", 4), ("C#6", 4), ("A5", 4), ("C#6", 4)],
               [("E6", 2), ("F#6", 2), ("E6", 4), ("C#6", 8)], [("D6", 4), ("F#6", 4), ("A6", 4), ("F#6", 4)],
               [("F6", 4), ("G#5", 4), ("C#6", 8)], [("B5", 4), ("D6", 4), ("F#6", 8)],
               [("E6", 4), ("D6", 4), ("C#6", 4), ("B5", 4)], [("A5", 4), ("D6", 4), ("F#6", 4), ("A6", 4)],
               [("G#6", 8), ("E6", 4), ("B5", 4)]):
        mel += larga(*[(baja(n, 2), l) for n, l in fr])
    ritmos = []
    for k in range(16):
        ritmos.append("T . . . . . T . T . . . . . T ." if k < 4 else
                      ("K . T . K . T . K T K T T T T T" if k % 4 == 3 else "K . . . K . . . K . . . K . T T"))
    bajo = bajo_con(bajo_dict(ac, "r r r s r r r s r r o s r q o s"), pasos(ritmos))
    bajo_d = percusion(Inst("sierra", 0, 4, 8, 4, filtro=True, vol=1.0), 1.1)
    caja = percusion(None, 1.0)
    caja["_"] = Inst("pulso", 0, 4, 5, 4, pw=0.3, vol=0.55)
    mel_i = Inst("sierra", 1, 6, 11, 5, vib=0.15, vib_v=7, vol=0.8)
    return Cancion("volcan_jefe", 3, [(mel_i, mel), (caja, graves(ac, 4, "N - . N - . N - . . S . S S S S")),
                                      (bajo_d, bajo)], filtro=(450, 1300, 96, 0.8))


# ------------------------------------------------------------ efectos
HW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "hardware.s")


def constantes(prefijo):
    """{nombre: valor} de las constantes prefijo* de src/hardware.s."""
    d = {}
    for l in open(HW, encoding="utf-8"):
        m = re.match(r"%s(\w*)\s*=\s*(\$?)([0-9A-Fa-f]+)" % prefijo, l)
        if m:
            d[m[1]] = int(m[3], 16 if m[2] else 10)
    return d


def efectos(aco):
    """Los efectos en el orden de FX_*: los rediseñados con la propuesta y los
    demás como estaban en el motor anterior."""
    E, C = S.efecto, S.efecto_crudo
    m = midi
    tabla = {
        "SALTO": E(0, 2, "pulso", 0, 5, 0, 5, m("A3"), 9, pw=0.4, desliza=0.6),
        "ESTOCADA": E(0, 1, "ruido", 0, 5, 0, 5, m("C7"), 7, desliza=-1.5),
        "LANZAR": C(0, 2, 0x81, 0x08, 0x00, 0x1800, 0x0300, 10),
        "CLAVA": C(0, 3, 0x81, 0x05, 0x00, 0x0C00, 0x0000, 4),
        "RUEDA": C(0, 1, 0x81, 0x4A, 0x00, 0x0700, 0x0000, 14),
        "HERIDA": E(0, 5, "sierra", 0, 8, 0, 8, m("A4"), 18, desliza=-0.5),
        "MUERE": C(0, 7, 0x21, 0x0B, 0xA0, 0x1C00, -0x0040, 80),
        "JADE": E(0, 3, "pulso", 0, 5, 0, 5, m("E6"), 8, pw=0.25, arp=(0, 7), arp_frames=2, acordes=aco),
        "FRUTA": E(0, 4, "tri", 0, 6, 0, 5, m("C5"), 10, arp=(0, 4, 7, 12), arp_frames=2, acordes=aco),
        "ALTAR": E(0, 6, "pulso", 0, 8, 8, 8, m("D5"), 24, pw=0.2, arp=(0, 4, 7, 12), arp_frames=2,
                   acordes=aco),
        "VIDA": E(0, 7, "pulso", 0, 8, 6, 7, m("A5"), 30, pw=0.3, arp=(0, 4, 7, 12), arp_frames=3,
                  acordes=aco),
        "EN_HERIDO": E(1, 3, "sierra", 0, 6, 0, 6, m("E5"), 10, desliza=-0.9),
        "EN_MUERE": C(1, 4, 0x81, 0x09, 0x00, 0x1400, -0x00C0, 18),
        "FLECHA": C(1, 1, 0x21, 0x07, 0x00, 0x1600, -0x0140, 9),
        "ESPADA": C(1, 2, 0x81, 0x06, 0x00, 0x5000, -0x0500, 6),
        "PERRO": C(1, 2, 0x21, 0x07, 0x00, 0x0C00, 0x0280, 6),
        "FIN": E(0, 7, "sierra", 2, 10, 8, 11, m("A3"), 90, desliza=-0.08),
        "SELLO": E(0, 6, "tri", 0, 8, 8, 8, m("E5"), 28, arp=(0, 7, 12, 16), arp_frames=3, acordes=aco),
        "PUERTA": C(0, 6, 0x81, 0x0B, 0x00, 0x0500, -0x0008, 40),
        "IMPACTO": C(1, 7, 0x81, 0x09, 0x00, 0x0C00, -0x0028, 48),
        "SILBIDO": E(1, 5, "tri", 2, 0, 15, 6, m("C7"), 44, desliza=0.18),
        "GOLPE": C(1, 6, 0x81, 0x08, 0x00, 0x2400, -0x0190, 16),
        "GRITO": E(1, 4, "sierra", 0, 7, 0, 7, m("D6"), 14, desliza=-1.1),
    }
    fx = constantes("FX_")
    n = fx.pop("N_FX" if "N_FX" in fx else "", None)
    orden = sorted(fx, key=fx.get)
    assert sorted(tabla) == sorted(orden), set(tabla) ^ set(orden)
    return [tabla[k] for k in orden], fx


def canciones(volcan=False):
    """Las canciones en el orden de PISTA_* (src/hardware.s): las de MUSICA.SND, o con volcan=True
    las del mundo 3 (MUSICA3.SND, desde PISTA_VOLCAN_A)."""
    p = constantes("PISTA_")
    fn = {"HISTORIA": historia, "ALDEA": aldea, "VIAJE": viaje, "CAZADOR": cazador,
          "VICTORIA": victoria, "SERPIENTE": serpiente, "TEMPLO_A": templo_a, "TEMPLO_B": templo_b,
          "SUSPENSO": suspenso, "VOLCAN_A": volcan_a, "VOLCAN_B": volcan_b, "VOLCAN_JEFE": volcan_jefe,
          "VOLCAN_FIN": volcan_fin}
    w3 = p["VOLCAN_A"]
    return [fn[k]() for k in sorted(p, key=p.get) if (p[k] >= w3) == volcan]


def datos(volcan=False):
    """(MUSICA.SND o, con volcan=True, MUSICA3.SND; efectos, acordes, base). Los dos archivos
    comparten los acordes (van en el código): el del mundo 3 no puede añadir ninguno."""
    mus = constantes("MUS")
    base = mus[""]
    aco = S.Acordes()
    sfx, fx = efectos(aco)
    snd = S.compila(canciones(), aco, NOTAS, ACORDES, midi, base)
    assert len(snd) <= mus["_MAX"], "MUSICA.SND: %d bytes, caben %d" % (len(snd), mus["_MAX"])
    if volcan:
        n = len(aco.lista)
        snd = S.compila(canciones(True), aco, NOTAS, ACORDES, midi, base)
        assert len(aco.lista) == n, "MUSICA3.SND añade acordes"
        assert len(snd) <= mus["_MAX"], "MUSICA3.SND: %d bytes, caben %d" % (len(snd), mus["_MAX"])
    return snd, sfx, fx, aco, base


def escribe_inc(ruta, snd, sfx, aco):
    l = ["; Generado por tools/musica.py: no editar.",
         "MUSICA_TAM = %d" % len(snd),
         "SFX_TAM = 13",
         "N_ACORDES = %d" % len(aco.lista),
         "; Efectos (FX_*): voz, prioridad, control, AD, SR, frecuencia, cambio por",
         "; frame, frames, ancho de pulso, acorde << 4 | frames por nota, nota.",
         "sfx:"]
    for r in sfx:
        l.append("    .byte " + ", ".join("$%02X" % b for b in r))
    l.append("; Acordes: dónde empieza cada uno en aco_off ($FF al final).")
    pos, offs = [], []
    for a in aco.lista:
        pos.append(len(offs))
        offs += list(a or (0,)) + [0xFF]
    l.append("aco_ini: .byte " + ", ".join(str(p) for p in pos))
    l.append("aco_off: .byte " + ", ".join("$%02X" % o for o in offs))
    l.append("; Notas desde Do 1 (SID a %d Hz)" % S.SID_CLK)
    l.append("nota_l: .byte " + ", ".join("$%02X" % (f & 0xFF) for f in S.NOTA_REG))
    l.append("nota_h: .byte " + ", ".join("$%02X" % (f >> 8) for f in S.NOTA_REG))
    open(ruta, "w", encoding="utf-8").write("\n".join(l) + "\n")


def acordes_lista(aco):
    """Las listas de offsets tal como las recorre el motor."""
    return [list(a or (0,)) for a in aco.lista]


def motor(volcan=False):
    snd, sfx, fx, aco, base = datos(volcan)
    return S.Motor(snd, base, sfx, acordes_lista(aco)), fx


def wavs(carpeta):
    os.makedirs(carpeta, exist_ok=True)
    random.seed(7)
    p = constantes("PISTA_")
    for nombre, vueltas in (("HISTORIA", 1), ("ALDEA", 1), ("VIAJE", 2), ("CAZADOR", 2), ("VICTORIA", 1), ("SERPIENTE", 2),
                            ("TEMPLO_A", 1), ("TEMPLO_B", 2), ("SUSPENSO", 2)):
        m, fx = motor()
        c = canciones()[p[nombre]]
        m.pon_pista(p[nombre])
        frames = len(c.voces[0][1]) * c.fp * vueltas + 90
        guarda(os.path.join(carpeta, "%s.wav" % nombre.lower()), S.toca(m, frames))
        print("%-9s %5.1f s" % (nombre.lower(), frames / 60))
    p3 = constantes("PISTA_")["VOLCAN_A"]
    for k, c in enumerate(canciones(True)):
        m, fx = motor(True)
        m.pon_pista(k)
        guarda(os.path.join(carpeta, "%s.wav" % c.nombre), S.toca(m, len(c.voces[0][1]) * c.fp * 2 + 60))
    m, fx = motor()
    orden = ["JADE", "VIDA", "FRUTA", "ALTAR", "SALTO", "ESTOCADA", "EN_HERIDO", "HERIDA", "SELLO", "FIN"]
    ef, fr = {}, 10
    for k in orden:
        ef[fr] = [fx[k]]
        fr += m.sfx[fx[k]][9] + 40
    guarda(os.path.join(carpeta, "efectos.wav"), S.toca(m, fr + 60, ef))
    m, fx = motor()
    m.pon_pista(p["VIAJE"])
    sec = ["JADE", "ESTOCADA", "EN_HERIDO", "JADE", "JADE", "SALTO", "SALTO", "JADE", "EN_HERIDO",
           "FRUTA", "JADE", "ESTOCADA"]
    ef = {f: [fx[sec[k % len(sec)]]] for k, f in enumerate(range(90, 900, 70))}
    guarda(os.path.join(carpeta, "viaje_con_efectos.wav"), S.toca(m, 1000, ef))


def main(a):
    if a and a[0] == "--wav":
        wavs(a[1] if len(a) > 1 else "graficos/propuestas/musica")
        return
    snd, sfx, fx, aco, base = datos()
    escribe_inc(a[0], snd, sfx, aco)
    open(a[1], "wb").write(snd)
    print("MUSICA.SND: %d bytes en $%04X (acordes: %d)" % (len(snd), base, len(aco.lista)))
    snd3 = datos(True)[0]
    open(os.path.join(os.path.dirname(a[1]), "MUSICA3.SND"), "wb").write(snd3)
    print("MUSICA3.SND: %d bytes" % len(snd3))


if __name__ == "__main__":
    main(sys.argv[1:])
