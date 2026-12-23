#!/usr/bin/env python3
"""Editor de la Yara del título (se usa en el navegador).

Uso:   python tools/editor_titulo.py [puerto]        (por defecto, 8766)

Sirve tools/editor_titulo.html en http://localhost:PUERTO/ y lee y escribe los
dibujos de graficos/yara_titulo/: rejillas de 80 x 128 (la zona de la pantalla
del título desde x = 48, y = 64), un carácter por píxel ('.' transparente, 1-9
los colores; en fondo.txt, además, a y b del cielo). Guardar escribe mio.txt (la
versión anterior queda en mio.txt.bak). Sólo atiende a este equipo (127.0.0.1).
"""
import http.server
import os
import re
import shutil
import sys
import urllib.parse

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(os.path.dirname(AQUI), "graficos", "yara_titulo")
NOMBRES = ("fondo", "original", "braga", "brazo", "mio")
ANCHO, ALTO = 80, 128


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
        url = urllib.parse.urlparse(self.path)
        if url.path == "/":
            with open(os.path.join(AQUI, "editor_titulo.html"), "rb") as f:
                return self.responde(200, f.read(), "text/html; charset=utf-8")
        if url.path == "/dibujo":
            n = urllib.parse.parse_qs(url.query).get("n", [""])[0]
            ruta = os.path.join(DATOS, n + ".txt")
            if n in NOMBRES and os.path.exists(ruta):
                with open(ruta, "rb") as f:
                    return self.responde(200, f.read())
        self.responde(404, "no hay")

    def do_PUT(self):
        # (sólo desde la propia página: otra web abierta en el navegador no escribe)
        origen = self.headers.get("Origin", "")
        if self.path != "/guardar" or not re.fullmatch(r"http://(localhost|127\.0\.0\.1):\d+", origen):
            return self.responde(403, "no")
        n = int(self.headers.get("Content-Length", 0))
        texto = self.rfile.read(min(n, 20000)).decode("ascii", "replace")
        filas = texto.split()
        if len(filas) != ALTO or any(not re.fullmatch(r"[.1-9]{%d}" % ANCHO, f) for f in filas):
            return self.responde(400, "rejilla no válida")
        os.makedirs(DATOS, exist_ok=True)
        ruta = os.path.join(DATOS, "mio.txt")
        if os.path.exists(ruta):
            shutil.copyfile(ruta, ruta + ".bak")
        with open(ruta, "w", newline="\n") as f:
            f.write("\n".join(filas) + "\n")
        self.responde(200, "guardado")


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", puerto), Atiende)
    print("Editor de la Yara del título: http://localhost:%d/  (Ctrl+C para cerrar)" % puerto, flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
