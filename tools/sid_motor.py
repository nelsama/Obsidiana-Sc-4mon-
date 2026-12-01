"""El motor de música de Obsidiana (src/sound.s) visto desde el PC:

  - compila las canciones de tools/musica.py al formato de MUSICA.SND;
  - Motor: el mismo reproductor que sound.s, frame a frame, leyendo esos
    bytes; da las escrituras en los registros del SID de cada frame;
  - Sid: convierte esas escrituras en sonido (envolventes con los tiempos del
    SID, ondas, y el filtro con la curva del NetSID de la FPGA).

Así los WAV de la propuesta salen de los mismos datos y de la misma lógica que
toca la placa.

Formato de MUSICA.SND (se carga en MUS, ver src/hardware.s):
  n, y n punteros a las cabeceras de las canciones (absolutos).
  Cabecera: frames por paso, voz de los efectos de Yara, voz de los de los
    enemigos, resonancia (<< 4), corte mínimo, corte máximo, frames por
    unidad de corte (0 = filtro quieto), órdenes de las voces 0-2 (3
    punteros), instrumentos (puntero), patrones (puntero a la tabla).
  Instrumento (INS_TAM bytes): control (onda + gate), AD, SR mientras suena,
    SR al soltar, frames de gate, ancho de pulso (alto: x16), cambio del ancho
    por frame (con signo), vibrato (0 o el desplazamiento: f >> n), banderas
    (bit 0: filtro; bits 4-7: frames por nota del arpegio), frecuencia fija
    (percusión).
  Orden: (patrón, transporte) ...; $FF vuelve al principio; $FE termina.
  Patrón: $00-$5F nota (+ transporte) | $60-$7F duración 1-32 pasos |
    $80-$8F instrumento | $90-$9F acorde (0 = nota sola) | $A0 soltar |
    $A1 esperar | $C0-$CF golpe de percusión (instrumento) | $FF fin.
  Nota, soltar, esperar y golpe esperan la duración vigente.

El volumen: el SID no tiene volumen por voz. La música suena a la mitad que
los efectos cortando el gate en pleno ataque: con un ataque de A ms y g frames
de gate, la nota llega a g * 16,7 / A del máximo y luego se apaga con el SR
«mientras suena» (la suelta). Los efectos van con su ADSR entero.
"""
import math
import os
import random
import re

RATE = 22050
FPS = 60
SID_CLK = 964286
ATAQUE = [2, 8, 16, 24, 38, 56, 68, 80, 100, 250, 500, 800, 1000, 3000, 5000, 8000]
CAIDA = [6, 24, 48, 72, 114, 168, 204, 240, 300, 750, 1500, 2400, 3000, 9000, 15000, 24000]
NOTA0 = 24                      # la nota 0 de la tabla: Do 1 (32,7 Hz)
N_NOTAS = 83                    # hasta La# 7 (cabe en 16 bits)
INS_TAM = 11
CAB_TAM = 17
NIVEL_MUSICA = 0.5              # la música frente a los efectos
LFO = [0, 1, 2, 1, 0, -1, -2, -1]
ONDAS = {"tri": 0x11, "sierra": 0x21, "pulso": 0x41, "ruido": 0x81}

C_DUR, C_INS, C_ACO, C_SUELTA, C_ESPERA, C_GOLPE, C_FIN = 0x5F, 0x80, 0x90, 0xA0, 0xA1, 0xC0, 0xFF
O_VUELVE, O_TERMINA = 0xFF, 0xFE


def frec(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def reg(f):
    """Hz -> registro de frecuencia del SID."""
    return max(0, min(65535, round(f * 16777216 / SID_CLK)))


NOTA_REG = [reg(frec(NOTA0 + i)) for i in range(N_NOTAS)]


def reg_ruido(m):
    """El ruido del SID cambia 16 veces por ciclo: el registro que da al ruido
    el «color» de la nota m (como en la propuesta)."""
    return reg(frec(m) / 16)


# ------------------------------------------------------------ instrumentos
def _cerca(tabla, ms):
    return min(range(16), key=lambda i: abs(math.log(tabla[i] / ms)))


def ins_musica(i, golpe=None):
    """Instrumento de la propuesta -> los 11 bytes del SID, a NIVEL_MUSICA.
    golpe: la tabla de un golpe de percusión ((control, frecuencia alta) por
    frame); sus bytes 9-10 apuntarán a ella (los pone compila)."""
    s = i.s / 15
    nivel = i.vol * NIVEL_MUSICA * (1 if i.s == 0 else (1 + s) / 2)
    nivel = min(nivel, 0.95)
    ta = ATAQUE[i.a]
    g = max(1, min(8, round(ta / 16.7)))
    a = _cerca(ATAQUE, g * 16.7 / nivel)
    hold = i.d if i.s == 0 else max(i.d, 10 if i.s >= 10 else 9)
    if i.onda == "ruido" or golpe is not None:
        hold = i.d
    pw = round(i.pw * 4095) >> 4
    barrido = round(i.barrido * 4095)
    vib = 0 if i.vib == 0 else (7 if i.vib >= 0.18 else 8)
    fl = (1 if i.filtro else 0) | (min(15, max(1, i.arp_frames)) << 4)
    ctl = golpe[0][0] if golpe is not None else ONDAS[i.onda]
    return bytearray([ctl, (a << 4) | hold, hold, i.r, g, pw, barrido & 0xFF, vib, fl, 0, 0])


# ------------------------------------------------------------ compilador
class Acordes:
    """Tabla de acordes compartida por la música y los efectos (va en el
    código, build/musica.inc): el 0 es la nota sola."""

    def __init__(self):
        self.lista = [()]

    def idx(self, offs):
        offs = tuple(offs)
        if offs not in self.lista:
            self.lista.append(offs)
        assert len(self.lista) <= 16, "demasiados acordes"
        return self.lista.index(offs)


def compila(canciones, acordes, NOTAS, ACORDES, midi, base):
    """canciones: [Cancion] en el orden de PISTA_*. Devuelve los bytes de
    MUSICA.SND para cargarlos en base."""
    bloques = []                  # (cabecera, insts, tabla, patrones, órdenes) por canción
    for c in canciones:
        insts, ins_bytes, tablas = {}, [], {}

        def ins_de(inst, golpe=None):
            k = (id(inst), golpe)
            if k not in insts:
                insts[k] = len(ins_bytes)
                ins_bytes.append(ins_musica(inst, golpe))
                if golpe is not None:
                    tablas[insts[k]] = golpe
            assert len(ins_bytes) <= 16
            return insts[k]

        pats, pat_idx, ordenes = [], {}, []
        for insts_v, fichas in c.voces:
            orden = []
            assert len(fichas) % 16 == 0, (c.nombre, len(fichas))
            for b0 in range(0, len(fichas), 16):
                ev = []                       # eventos del compás
                for p in range(16):
                    t = fichas[b0 + p]
                    if t == "." and p > 0:
                        ev[-1][-1] += 1
                        continue
                    if t == ".":
                        ev.append(["esp", 1])
                    elif t == "-":
                        ev.append(["sue", 1])
                    elif isinstance(insts_v, dict) and t in insts_v:
                        inst, nota = insts_v[t]
                        ev.append(["gol", ins_de(inst, nota), 1])
                    else:
                        inst = insts_v["_"] if isinstance(insts_v, dict) else insts_v
                        if t[0] in NOTAS and t[-1].isdigit():
                            m, aco = midi(t), 0
                        else:
                            raiz = t[:2] if len(t) > 1 and t[1] in "#b" else t[:1]
                            m = NOTAS[raiz] + 12 * (getattr(inst, "octava", 4) + 1)
                            aco = acordes.idx(ACORDES[t[len(raiz):]])
                        ev.append(["not", ins_de(inst), aco, m, 1])
                notas = [e[3] for e in ev if e[0] == "not"]
                ref = notas[0] if notas else 0
                clave = tuple(tuple(e[:3]) + ((e[3] - ref,) if e[0] == "not" else ()) + (e[-1],)
                              for e in ev)
                if clave not in pat_idx:
                    pat_idx[clave] = (len(pats), ref)
                    pats.append(_bytes_patron(ev))
                n, ref0 = pat_idx[clave]
                orden += [n, (ref - ref0) & 0xFF]
            orden.append(O_TERMINA if not c.repite else O_VUELVE)
            ordenes.append(bytes(orden))
        bloques.append((c, ins_bytes, tablas, pats, ordenes))
    # colocar: tabla de canciones, y cada canción
    out = bytearray([len(canciones)] + [0, 0] * len(canciones))
    for k, (c, ins_l, tablas, pats, ordenes) in enumerate(bloques):
        dir_cab = base + len(out)
        out[1 + 2 * k:3 + 2 * k] = dir_cab.to_bytes(2, "little")
        cab = len(out)
        out += bytes(CAB_TAM)
        dir_ins = base + len(out)
        out += bytes(INS_TAM * len(ins_l))
        for n, t in tablas.items():                  # las tablas de los golpes
            d = base + len(out)
            ins_l[n][9:11] = d.to_bytes(2, "little")
            out += bytes(b for e in t for b in e) + bytes([0])
        out[dir_ins - base:dir_ins - base + INS_TAM * len(ins_l)] = b"".join(ins_l)
        dir_tab = base + len(out)
        out += bytes(2 * len(pats))
        for n, p in enumerate(pats):
            d = base + len(out)
            out[dir_tab - base + 2 * n:dir_tab - base + 2 * n + 2] = d.to_bytes(2, "little")
            out += p
        dir_ord = []
        for o in ordenes:
            dir_ord.append(base + len(out))
            out += o
        f = c.filtro_sid or (0, 0, 0, 0)
        out[cab:cab + CAB_TAM] = bytes([c.fp, c.voz_fx[0], c.voz_fx[1], f[0] << 4, f[1], f[2], f[3]]) + \
            b"".join(d.to_bytes(2, "little") for d in dir_ord + [dir_ins, dir_tab])
    return bytes(out)


def _bytes_patron(ev):
    out = []
    ins = aco = dur = None
    for e in ev:
        if e[-1] != dur:
            dur = e[-1]
            assert 1 <= dur <= 32
            out.append(C_DUR + dur)
        if e[0] == "esp":
            out.append(C_ESPERA)
        elif e[0] == "sue":
            out.append(C_SUELTA)
        elif e[0] == "gol":
            out.append(C_GOLPE | e[1])
        else:
            if e[1] != ins:
                ins = e[1]
                out.append(C_INS | ins)
            if e[2] != aco:
                aco = e[2]
                out.append(C_ACO | aco)
            n = e[3] - NOTA0
            assert 0 <= n < N_NOTAS, e
            out.append(n)
    out.append(C_FIN)
    return bytes(out)


# ------------------------------------------------------------ efectos
def efecto(slot, pri, onda, a, d, s, r, nota, dur, pw=0.5, desliza=0.0, arp=None, arp_frames=4,
           acordes=None, frec_reg=None):
    """Un efecto (13 bytes, en el orden de FX_*): voz (0 Yara, 1 enemigos),
    prioridad, control, AD, SR, frecuencia, cambio por frame, frames, ancho de
    pulso, arpegio (acorde << 4 | frames por nota), nota (para el arpegio)."""
    if frec_reg is None:
        f0 = reg_ruido(nota) if onda == "ruido" else NOTA_REG[nota - NOTA0]
    else:
        f0 = frec_reg
    delta = round((f0 * 2 ** (desliza * dur / 12) - f0) / dur) if desliza else 0
    aco = acordes.idx(arp) if arp else 0
    n = (nota - NOTA0) if arp else 0
    return bytes([slot, pri, ONDAS[onda], (a << 4) | d, (s << 4) | r, f0 & 0xFF, f0 >> 8,
                  delta & 0xFF, (delta >> 8) & 0xFF, dur, round(pw * 4095) >> 4,
                  (aco << 4) | (arp_frames if arp else 0), n])


def efecto_crudo(slot, pri, ctl, ad, sr, f, delta, dur):
    """Un efecto del motor anterior, tal cual."""
    onda = {v: k for k, v in ONDAS.items()}[ctl]
    return bytes([slot, pri, ctl, ad, sr, f & 0xFF, f >> 8, delta & 0xFF, (delta >> 8) & 0xFF,
                  dur, 0x80, 0, 0])


# ------------------------------------------------------------ el motor
class Motor:
    """sound.s frame a frame: escrituras en el SID (registro, valor) por frame."""

    def __init__(self, datos, base, sfx, acordes):
        self.m, self.base, self.sfx, self.aco = datos, base, sfx, acordes
        self.pista = 0xFF
        self.vol = 15
        self.frm = 0
        self.robada = [0, 0, 0]
        self.fx = [None, None]
        self.on = [0, 0, 0]
        self.voz_fx = [0, 1]
        self.w = []

    def b(self, d):
        return self.m[d - self.base]

    def wd(self, d):
        return self.b(d) | (self.b(d + 1) << 8)

    def sid(self, r, v):
        self.w.append((r, v & 0xFF))

    # --- canciones
    def pon_pista(self, p):
        if p == self.pista:
            return
        self.pista = p
        for v in range(3):
            if not self.robada[v]:
                self.sid(7 * v + 4, 0)
            self.on[v] = 0
        if p == 0xFF:
            self.sid(0x17, 0)
            self.voz_fx = [0, 1]
            return
        h = self.wd(self.base + 1 + 2 * p)
        self.fp = self.b(h)
        self.voz_fx = [self.b(h + 1), self.b(h + 2)]
        self.res, self.c_lo, self.c_hi, self.c_div = self.b(h + 3), self.b(h + 4), self.b(h + 5), self.b(h + 6)
        self.ins = self.wd(h + 13)
        self.tab = self.wd(h + 15)
        self.tic = 1
        self.c = []
        for v in range(3):
            o = self.wd(h + 7 + 2 * v)
            c = dict(ini=o, ord=o, espera=1, fin=0, dur=1, ins=0, aco=0, tra=0, nota=0, k=0, kt=1,
                     gt=0, ctl=0, pw=0, pws=0, act=0, golpe=0)
            self.c.append(c)
            self.sig_patron(c)
        self.corte, self.c_dir, self.c_t = self.c_lo, 1, self.c_div
        self.sid(0x15, 0)

    def sig_patron(self, c):
        while True:
            n = self.b(c["ord"])
            if n == O_VUELVE:
                c["ord"] = c["ini"]
                continue
            if n == O_TERMINA:
                c["fin"] = 1
                return
            c["pat"] = self.wd(self.tab + 2 * n)
            c["tra"] = self.b(c["ord"] + 1)
            c["ord"] += 2
            return

    def inst(self, i, k):
        return self.b(self.ins + i * INS_TAM + k)

    def eventos(self, v):
        c = self.c[v]
        while True:
            x = self.b(c["pat"])
            c["pat"] += 1
            if x == C_FIN:
                self.sig_patron(c)
                if c["fin"]:
                    return
                continue
            if x < 0x60:
                self.nota_on(v, (x + c["tra"]) & 0xFF, c["ins"], 0)
            elif x < 0x80:
                c["dur"] = x - C_DUR
                continue
            elif x < 0x90:
                c["ins"] = x & 15
                continue
            elif x < 0xA0:
                c["aco"] = x & 15
                continue
            elif x == C_SUELTA:
                if self.on[v] and not self.robada[v]:
                    self.sid(7 * v + 6, self.inst(c["act"], 3))
                    self.sid(7 * v + 4, c["ctl"] & 0xFE)
                c["gt"] = 0
            elif x >= C_GOLPE:
                self.nota_on(v, 0, x & 15, 1)
            c["espera"] = c["dur"]
            return

    def nota_on(self, v, n, i, golpe):
        c = self.c[v]
        c.update(act=i, nota=n, golpe=golpe, k=0, kt=self.inst(i, 8) >> 4, gt=self.inst(i, 4),
                 ctl=self.inst(i, 0), pw=self.inst(i, 5) << 4, pws=self.inst(i, 6))
        if golpe:
            c["aco_n"] = 0
        else:
            c["aco_n"] = c["aco"]
        self.on[v] = 1
        if self.robada[v]:
            return
        o = 7 * v
        self.sid(o + 4, c["ctl"] & 0xFE)
        self.sid(o + 5, self.inst(i, 1))
        self.sid(o + 6, self.inst(i, 2))
        self.pon_frec(v)
        self.sid(o + 2, c["pw"] & 0xFF)
        self.sid(o + 3, c["pw"] >> 8)
        self.sid(o + 4, c["ctl"])

    def pon_frec(self, v):
        c = self.c[v]
        i = c["act"]
        if c["golpe"]:                                # la tabla: onda y tono
            t = self.inst(i, 9) | (self.inst(i, 10) << 8)
            self.sid(7 * v + 4, (self.b(t + 2 * c["k"]) & 0xFE) | (c["ctl"] & 1))
            f = self.b(t + 2 * c["k"] + 1) << 8
        else:
            n = c["nota"] + self.aco[c["aco_n"]][c["k"]]
            f = NOTA_REG[n]
            sh = self.inst(i, 7)
            if sh:
                t = LFO[(self.frm >> 1) & 7]
                f = (f + (f >> sh) * t) & 0xFFFF
        self.sid(7 * v, f & 0xFF)
        self.sid(7 * v + 1, f >> 8)

    def frame_voz(self, v):
        c = self.c[v]
        if not self.on[v] or self.robada[v]:
            return
        o = 7 * v
        if c["gt"]:
            c["gt"] -= 1
            if c["gt"] == 0:
                c["ctl"] &= 0xFE
                self.sid(o + 4, c["ctl"])
        if c["golpe"]:
            t = self.inst(c["act"], 9) | (self.inst(c["act"], 10) << 8)
            if self.b(t + 2 * c["k"] + 2):
                c["k"] += 1
        elif c["aco_n"]:
            c["kt"] -= 1
            if c["kt"] == 0:
                c["kt"] = self.inst(c["act"], 8) >> 4
                c["k"] += 1
                if c["k"] >= len(self.aco[c["aco_n"]]):
                    c["k"] = 0
        self.pon_frec(v)
        if c["pws"]:
            s = c["pws"] - 256 if c["pws"] >= 128 else c["pws"]
            c["pw"] = (c["pw"] + s) & 0xFFFF
            if (s > 0 and c["pw"] >> 8 >= 0x0E) or (s < 0 and c["pw"] >> 8 < 0x02):
                c["pws"] = (-s) & 0xFF
            self.sid(o + 2, c["pw"] & 0xFF)
            self.sid(o + 3, c["pw"] >> 8)

    # --- efectos
    def play(self, n):
        r = self.sfx[n]
        slot = r[0]
        e = self.fx[slot]
        if e and r[1] < e["pri"]:
            return
        v = self.voz_fx[slot]
        if e and e["voz"] != v:
            self.fin_fx(slot)
        self.robada[v] = 1
        aco, af = r[11] >> 4, r[11] & 15
        self.fx[slot] = dict(pri=r[1], voz=v, ctl=r[2], f=r[5] | (r[6] << 8), d=r[7] | (r[8] << 8),
                             dur=r[9], aco=aco, af=af, kt=af, k=0, nota=r[12], des=0)
        o = 7 * v
        self.sid(o + 4, 0)
        self.sid(o + 5, r[3])
        self.sid(o + 6, r[4])
        self.sid(o + 2, (r[10] << 4) & 0xFF)
        self.sid(o + 3, r[10] >> 4)
        self.frec_fx(slot)
        self.sid(o + 4, r[2])

    def frec_fx(self, slot):
        e = self.fx[slot]
        f = NOTA_REG[e["nota"] + self.aco[e["aco"]][e["k"]]] if e["aco"] else e["f"]
        f = (f + e["des"]) & 0xFFFF
        self.sid(7 * e["voz"], f & 0xFF)
        self.sid(7 * e["voz"] + 1, f >> 8)

    def fin_fx(self, slot):
        e = self.fx[slot]
        self.sid(7 * e["voz"] + 4, e["ctl"] & 0xFE)
        self.robada[e["voz"]] = 0
        self.on[e["voz"]] = 0
        self.fx[slot] = None

    def frame(self, efectos=()):
        """Un frame: efectos que se piden en él (antes de snd_frame, como el
        juego) y snd_frame. Devuelve las escrituras."""
        self.w = []
        for n in efectos:
            self.play(n)
        self.sid(0x18, 0x10 | self.vol)
        for slot in (1, 0):
            e = self.fx[slot]
            if not e:
                continue
            e["dur"] -= 1
            if e["dur"] == 0:
                self.fin_fx(slot)
                continue
            e["des"] = (e["des"] + e["d"]) & 0xFFFF
            if e["aco"]:
                e["kt"] -= 1
                if e["kt"] == 0:
                    e["kt"] = e["af"]
                    e["k"] = (e["k"] + 1) % len(self.aco[e["aco"]])
            self.frec_fx(slot)
        if self.pista != 0xFF:
            for v in range(3):
                self.frame_voz(v)
            self.tic -= 1
            if self.tic == 0:
                self.tic = self.fp
                for v in range(3):
                    c = self.c[v]
                    if c["fin"]:
                        continue
                    c["espera"] -= 1
                    if c["espera"] == 0:
                        self.eventos(v)
            ruta = 0
            for v in range(3):
                if self.on[v] and not self.robada[v] and self.inst(self.c[v]["act"], 8) & 1:
                    ruta |= 1 << v
            if self.c_div:
                self.c_t -= 1
                if self.c_t == 0:
                    self.c_t = self.c_div
                    self.corte += self.c_dir
                    if self.corte >= self.c_hi:
                        self.c_dir = -1
                    elif self.corte <= self.c_lo:
                        self.c_dir = 1
            self.sid(0x16, self.corte)
            self.sid(0x17, self.res | ruta)
        self.frm += 1
        return self.w


# ------------------------------------------------------------ el SID
_RUTA_COEF = r"D:\Proyectos\fpga-6502-16k\src\NetSID\src\sid_coeffs.vhd"


def _coeficientes():
    try:
        return [int(x, 16) for x in re.findall(r'x"([0-9a-f]{4})"', open(_RUTA_COEF).read())]
    except OSError:                 # aproximación de la curva del 6581
        return [int(725 + 57000 / (1 + math.exp(-(i - 1100) / 140))) for i in range(2048)]


COEF = _coeficientes()


def corte_hz(alto):
    """Registro alto del corte -> Hz (NetSID: w0 por µs >> 19)."""
    return COEF[alto * 8] / 3.294


def corte_reg(hz):
    return min(range(256), key=lambda a: abs(corte_hz(a) - hz))


class Sid:
    def __init__(self):
        self.r = [0] * 32
        self.env = [0.0] * 3
        self.et = ["suelta"] * 3
        self.fase = [0.0] * 3
        self.ruido = [0.0] * 3
        self.low = self.band = 0.0

    def escribe(self, ws):
        for r, v in ws:
            if r % 7 == 4 and r < 21:
                k = r // 7
                antes = self.r[r] & 1
                if v & 1 and not antes:
                    self.et[k] = "ataque"
                elif not v & 1 and antes:
                    self.et[k] = "suelta"
            self.r[r] = v

    def muestras(self, n):
        out = []
        r = self.r
        vol = (r[0x18] & 15) / 15
        f_c = corte_hz(r[0x16])
        g = 2 * math.sin(math.pi * min(f_c, RATE / 6) / RATE)
        q = 1 / (0.707 + (r[0x17] >> 4) / 15)
        ruta = r[0x17] & 7
        par = []
        for k in range(3):
            o = 7 * k
            f = (r[o] | (r[o + 1] << 8)) * SID_CLK / 16777216
            pw = ((r[o + 2] | ((r[o + 3] & 15) << 8)) or 1) / 4096
            a, d = r[o + 5] >> 4, r[o + 5] & 15
            s, rr = r[o + 6] >> 4, r[o + 6] & 15
            par.append((f / RATE, pw, ATAQUE[a] / 1000 * RATE, CAIDA[d] / 1000 * RATE, s / 15,
                        CAIDA[rr] / 1000 * RATE, r[o + 4] & 0xF0))
        for _ in range(n):
            seco = filt = 0.0
            for k in range(3):
                inc, pw, ta, td, s, tr, onda = par[k]
                et = self.et[k]
                e = self.env[k]
                if et == "ataque":
                    e += 1 / max(ta, 1)
                    if e >= 1:
                        e, self.et[k] = 1.0, "caida"
                elif et == "caida":
                    e -= (e - s) * 3 / max(td, 1)
                else:
                    e -= e * 3 / max(tr, 1)
                self.env[k] = e
                antes = self.fase[k]
                self.fase[k] = (antes + inc) % 1.0
                ph = self.fase[k]
                if onda & 0x80:
                    if int(ph * 16) != int(antes * 16) or inc > 1 / 16:
                        self.ruido[k] = random.uniform(-1, 1)
                    x = self.ruido[k]
                elif onda & 0x40:
                    x = 1.0 if ph < pw else -1.0
                elif onda & 0x20:
                    x = 2 * ph - 1
                elif onda & 0x10:
                    x = 4 * abs(ph - 0.5) - 1
                else:
                    x = 0.0
                x *= e
                if ruta >> k & 1:
                    filt += x
                else:
                    seco += x
            self.low += g * self.band
            hi = filt - self.low - q * self.band
            self.band += g * hi
            out.append((seco + self.low) * vol * 0.3)
        return out


def toca(motor, frames, efectos=None):
    """Hace sonar el motor frames frames; efectos: {frame: [FX...]}."""
    sid = Sid()
    out = []
    spf = RATE / FPS
    for fr in range(frames):
        sid.escribe(motor.frame((efectos or {}).get(fr, ())))
        out += sid.muestras(int(spf * (fr + 1)) - int(spf * fr))
    return out
