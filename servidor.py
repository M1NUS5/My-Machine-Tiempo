import io
import socket
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image

import config
import profesiones
from generador import Bloqueada, SinCara, crear_local, motor_elegido

generador = None


class Manejador(BaseHTTPRequestHandler):
    def responder(self, codigo, cuerpo=b"", tipo="text/plain", encabezados=None):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        for nombre, valor in (encabezados or {}).items():
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if urlparse(self.path).path == "/estado":
            self.responder(200, b"lista")
        else:
            self.responder(404)

    def do_POST(self):
        ruta = urlparse(self.path)
        if ruta.path != "/generar":
            self.responder(404)
            return
        datos = parse_qs(ruta.query)
        profesion = profesiones.buscar(datos.get("profesion", [""])[0])
        if profesion is None:
            self.responder(400, b"profesion desconocida")
            return
        genero = datos.get("genero", [""])[0] or None
        largo = int(self.headers.get("Content-Length", 0))
        foto = Image.open(io.BytesIO(self.rfile.read(largo))).convert("RGB")
        inicio = time.monotonic()
        try:
            imagen, genero = generador.generar(foto, profesion, genero)
        except SinCara:
            self.responder(422, b"sin cara")
            return
        except Bloqueada:
            self.responder(409, b"bloqueada")
            return
        buffer = io.BytesIO()
        imagen.save(buffer, "JPEG", quality=95)
        print(f"✅ {profesiones.nombre(profesion, genero)} en {time.monotonic() - inicio:.1f} s")
        self.responder(200, buffer.getvalue(), "image/jpeg", {"X-Genero": genero})

    def log_message(self, formato, *argumentos):
        pass


def mi_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as prueba:
        try:
            prueba.connect(("10.255.255.255", 1))
            return prueba.getsockname()[0]
        except OSError:
            return "127.0.0.1"


if __name__ == "__main__":
    print(f"⏳ Cargando el motor del tiempo ({motor_elegido()})...")
    generador = crear_local()
    generador.calentar()
    print(f"✅ Servidor listo. En la Raspberry pon en config.py:  SERVIDOR = \"http://{mi_ip()}:{config.PUERTO}\"")
    HTTPServer(("0.0.0.0", config.PUERTO), Manejador).serve_forever()
