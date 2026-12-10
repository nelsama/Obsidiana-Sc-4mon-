#!/usr/bin/env python3
"""Editor de sprites de Obsidiana (se usa en el navegador).

Uso:   python tools/editor_sprites.py [puerto]        (por defecto, 8765)

Sirve tools/editor/ en http://localhost:PUERTO/ y lee y escribe los archivos de
gfx/*.txt (tiles.txt, enemigos.txt, paletas.txt...). Al guardar deja la versión
anterior en gfx/NOMBRE.txt.bak (sólo la primera vez en cada ejecución). Sólo
atiende a este equipo (127.0.0.1) y sólo toca archivos .txt de gfx/.

Después de editar, regenerar el juego como siempre con make.
"""
import http.server
import json
import os
import shutil
import sys
import threading
import urllib.parse
import webbrowser

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "tools", "editor")
GFX = os.path.join(RAIZ, "gfx")
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".png": "image/png"}
respaldados = set()


def ruta_gfx(nombre):
    """Ruta de gfx/NOMBRE.txt, o None si el nombre no vale."""
    if not nombre or os.path.basename(nombre) != nombre or not nombre.endswith(".txt"):
        return None
    return os.path.join(GFX, nombre)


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

    def nombre(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return ruta_gfx(q.get("n", [""])[0])

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        if url.path == "/api/archivos":
            self.responde(200, json.dumps(sorted(f for f in os.listdir(GFX) if f.endswith(".txt"))),
                          "application/json")
        elif url.path == "/api/archivo":
            ruta = self.nombre()
            if not ruta or not os.path.isfile(ruta):
                self.responde(404, "no existe")
            else:
                with open(ruta, "rb") as f:
                    self.responde(200, f.read())
        else:
            n = "index.html" if url.path in ("/", "") else os.path.basename(url.path)
            ruta = os.path.join(WEB, n)
            if not os.path.isfile(ruta):
                self.responde(404, "no existe")
            else:
                with open(ruta, "rb") as f:
                    self.responde(200, f.read(), TIPOS.get(os.path.splitext(n)[1], "application/octet-stream"))

    def do_PUT(self):
        ruta = self.nombre()
        if not ruta or not os.path.isfile(ruta):
            self.responde(404, "no existe")
            return
        n = int(self.headers.get("Content-Length", "0"))
        datos = self.rfile.read(n)
        if ruta not in respaldados:
            shutil.copyfile(ruta, ruta + ".bak")
            respaldados.add(ruta)
        with open(ruta, "wb") as f:               # sin tocar los saltos de línea que trae el texto
            f.write(datos)
        self.responde(200, "ok")


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", puerto), Atiende)
    url = "http://localhost:%d/" % puerto
    print("Editor de sprites en", url, "(Ctrl+C para cerrar)")
    if "--sin-navegador" not in sys.argv:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
