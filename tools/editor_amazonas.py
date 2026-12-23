#!/usr/bin/env python3
"""Editor de las amazonas (se usa en el navegador). No toca a Yara.

Uso:   python tools/editor_amazonas.py [puerto]        (por defecto, 8767)

Sirve tools/editor_amazonas.html en http://localhost:PUERTO/. Lo que se edita es lo
propio de cada amazona: el peinado, la falda o el pareo, la diadema, las plumas, el
collar y los colores (piel, pelo, ropa). El cuerpo (cara, torso, piernas) es el de
Yara y no se puede cambiar desde aquí. Guardar escribe graficos/amazonas/<nombre>.txt
(la versión anterior queda en <nombre>.txt.bak); lo leen propuesta_amazonas.py y, con
él, la animación final, los enemigos del mundo 3 y las forjas: hay que volver a
compilar (make) para verlo en el juego.

La página enseña a la amazona en sus movimientos (quieta, andando, saltando, con el
brazo en alto), calculados con el mismo código de la película, y también «como en la
placa»: con la paleta de 3 colores por bloque de 8x8 que de verdad tendrá el sprite.
Sólo atiende a este equipo (127.0.0.1).
"""
import http.server
import json
import os
import re
import shutil
import sys
import threading
import urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.chdir(os.path.dirname(AQUI))                   # (animar.lee y la película leen gfx/... desde la raíz)
import animar  # noqa: E402
import fin  # noqa: E402
import propuesta_amazonas as am  # noqa: E402
import propuesta_fin as pf  # noqa: E402

CERRADURA = threading.Lock()
LETRAS_PEINADO = set(".HDLo")
LETRAS_TELA = set(".Ccoc")
TIPOS = tuple(am.DONDE)


def a_json(datos, k):
    nombre, piel, pelo, ropa, peinado, extras = datos
    return {"k": k, "nombre": nombre, "piel": list(piel), "pelo": list(pelo), "ropa": list(ropa),
            "ropa_fin": list(am.ROPA_FIN[k]) if k in am.ROPA_FIN else None,
            "trenza": peinado == "TRENZA", "peinado": [] if peinado == "TRENZA" else am.filas(peinado),
            "extras": [{"tipo": t, "filas": am.filas(a)} for t, a in extras]}


def de_json(j):
    """(datos, ropa_fin) desde lo que manda la página; lanza ValueError si algo no vale."""
    def color(c):
        if not (isinstance(c, list) and all(isinstance(v, int) and 0 <= v <= 0xFFF for v in c)):
            raise ValueError("color no válido")
        return tuple(c)
    piel, pelo, ropa = color(j["piel"]), color(j["pelo"]), color(j["ropa"])
    if len(piel) != 2 or len(pelo) != 3 or len(ropa) != 2:
        raise ValueError("faltan colores")
    rf = color(j["ropa_fin"]) if j.get("ropa_fin") else None

    def arte(filas, letras):
        if not (isinstance(filas, list) and 1 <= len(filas) <= am.H):
            raise ValueError("pieza vacía o demasiado alta")
        if any(not isinstance(f, str) or not 1 <= len(f) <= am.W or set(f) - letras for f in filas):
            raise ValueError("letras no válidas en una pieza")
        return "\n" + "\n".join(filas) + "\n"
    peinado = "TRENZA" if j.get("trenza") else arte(j["peinado"], LETRAS_PEINADO)
    extras, vistos = [], set()
    for e in j["extras"]:
        if e["tipo"] not in TIPOS or e["tipo"] in vistos:
            raise ValueError("pieza no válida")
        vistos.add(e["tipo"])
        extras.append((e["tipo"], arte(e["filas"], LETRAS_TELA)))
    return (j["nombre"], piel, pelo, ropa, peinado, tuple(extras)), rf


def rejilla(g):
    return [[-1 if c is None else c for c in f] for f in g]


def placa(g):
    """La rejilla como la verá la placa: cada bloque de 8x8 con su paleta de sprite de 3 colores."""
    H, W = len(g), len(g[0])
    out = [[-1] * W for _ in range(H)]
    malos = 0
    for by in range(0, H, 8):
        for bx in range(0, W, 8):
            r = fin.bloque_sprite(g, bx, by)
            if not r:
                continue
            pat, pal = r
            cols = pf.SPR[pal]
            for j in range(8):
                for i in range(8):
                    if pat[j][i] != "0" and by + j < H and bx + i < W:
                        c = cols[int(pat[j][i]) - 1]
                        out[by + j][bx + i] = c
                        if pf.dist(g[by + j][bx + i], c) > 12:
                            malos += 1
    return out, malos


POSES = (
    ("quieta", None, 0, False, 0), ("quieta, rebota", None, 0, True, 0),
    ("anda 1", 0, 0, False, 0), ("anda 2", 1, 0, False, 0), ("anda 3", 2, 0, True, 0), ("anda 4", 3, 0, True, 0),
    ("anda 5", 4, 0, False, 0), ("anda 6", 5, 0, False, 0), ("anda 7", 6, 0, True, 0), ("anda 8", 7, 0, True, 0),
    ("salta: sube", None, 0, False, -3), ("salta: cae", None, 0, False, 3), ("salta: cae alto", None, 0, False, 7),
    ("brazo en alto 1", None, 1, False, 0), ("brazo en alto 2", None, 2, True, 0),
)


def vista(j):
    datos, rf = de_json(j)
    k = j["k"]
    if not (isinstance(k, int) and 0 <= k < len(am.DEFECTO)):
        raise ValueError("amazona no válida")
    cfg = pf.cfg_de(False)
    sin = (datos[0], datos[1], datos[2], rf or datos[3], "", ())   # (la ropa que lleva en la película, si la tiene)
    guardado = (am.AMAZONAS[k], am.ROPA_FIN.get(k))
    with CERRADURA:
        try:
            lista = list(am.AMAZONAS)
            lista[k] = datos
            am.AMAZONAS = tuple(lista)
            if rf:
                am.ROPA_FIN[k] = rf
            else:
                am.ROPA_FIN.pop(k, None)
            cuerpo = am.amazona(cfg, sin)
            poses = []
            for nombre, paso, brazo, reb, aire in POSES:
                g = pf.cuerpo_amazona(k, paso, brazo, reb, aire)
                q, malos = placa(g)
                poses.append({"nombre": nombre, "ideal": rejilla(g), "placa": q, "malos": malos})
        finally:
            lista = list(am.AMAZONAS)
            lista[k] = guardado[0]
            am.AMAZONAS = tuple(lista)
            if guardado[1]:
                am.ROPA_FIN[k] = guardado[1]
            else:
                am.ROPA_FIN.pop(k, None)
    return {"cuerpo": rejilla(cuerpo), "poses": poses}


class Atiende(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responde(self, codigo, cuerpo, tipo="text/plain; charset=utf-8"):
        if isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        ruta = urllib.parse.urlparse(self.path).path
        if ruta == "/":
            with open(os.path.join(AQUI, "editor_amazonas.html"), "rb") as f:
                return self.responde(200, f.read(), "text/html; charset=utf-8")
        if ruta == "/datos":
            return self.responde(200, json.dumps({
                "amazonas": [a_json(d, k) for k, d in enumerate(am.AMAZONAS)],
                "donde": am.DONDE, "peinado": am.PEINADO_XY, "W": am.W, "H": am.H, "oro": am.ORO,
                "defecto": [a_json(d, k) for k, d in enumerate(am.DEFECTO)]}), "application/json")
        self.responde(404, "no hay")

    def do_POST(self):
        if not self.permitido():
            return self.responde(403, "no")
        j = self.cuerpo()
        try:
            if self.path == "/vista":
                return self.responde(200, json.dumps(vista(j)), "application/json")
        except (ValueError, KeyError, TypeError) as e:
            return self.responde(400, "datos no válidos: %s" % e)
        self.responde(404, "no hay")

    def do_PUT(self):
        if not self.permitido() or self.path != "/guardar":
            return self.responde(403, "no")
        j = self.cuerpo()
        try:
            datos, rf = de_json(j)
            k = j["k"]
            if not (isinstance(k, int) and 0 <= k < len(am.DEFECTO)) or datos[0] != am.DEFECTO[k][0]:
                raise ValueError("amazona no válida")
        except (ValueError, KeyError, TypeError) as e:
            return self.responde(400, "datos no válidos: %s" % e)
        os.makedirs(am.CARPETA, exist_ok=True)
        ruta = os.path.join(am.CARPETA, datos[0].lower() + ".txt")
        if os.path.exists(ruta):
            shutil.copyfile(ruta, ruta + ".bak")
        am.escribe_datos(ruta, datos, rf)
        with CERRADURA:
            lista = list(am.AMAZONAS)
            lista[k] = datos
            am.AMAZONAS = tuple(lista)
            if rf:
                am.ROPA_FIN[k] = rf
            else:
                am.ROPA_FIN.pop(k, None)
        self.responde(200, "guardado")

    def permitido(self):
        # (sólo desde la propia página: otra web abierta en el navegador no escribe)
        return re.fullmatch(r"http://(localhost|127\.0\.0\.1):\d+", self.headers.get("Origin", "")) is not None

    def cuerpo(self):
        n = int(self.headers.get("Content-Length", 0))
        try:
            return json.loads(self.rfile.read(min(n, 200000)).decode("utf-8"))
        except ValueError:
            return {}


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8767
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", puerto), Atiende)
    print("Editor de las amazonas: http://localhost:%d/  (Ctrl+C para cerrar)" % puerto, flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
