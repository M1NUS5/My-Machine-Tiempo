import threading
import time

import cv2
import numpy as np
from PIL import Image

import config

SIN_PERMISO = {
    "Darwin": (
        "No pude abrir la cámara. Dale permiso en: Ajustes del Sistema → Privacidad y seguridad → Cámara "
        "→ activa «Visual Studio Code» (o «Terminal»), cierra y vuelve a abrir VS Code, y corre otra vez la app."
    ),
    "Windows": (
        "No pude abrir la cámara. Revisa que esté conectada y que ninguna otra app la use (Zoom, Teams, Cámara), "
        "y dale permiso en: Configuración → Privacidad y seguridad → Cámara → «Permitir que las apps de escritorio "
        "accedan a la cámara». Si tienes varias cámaras y usa la que no es, cambia CAMARA en config.py (0, 1, 2...)."
    ),
}

ESPERANDO = {
    "Darwin": "📷 Esperando la cámara... Si macOS pregunta, dale «Permitir».",
    "Windows": "📷 Esperando la cámara... Si Windows pregunta, dale «Permitir».",
}


def candidatas():
    if config.CAMARA is not None:
        return [(config.CAMARA, "elegida en config.py")]
    if config.SISTEMA != "Windows":
        return [(0, "principal")]
    try:
        from cv2_enumerate_cameras import enumerate_cameras

        lista = [(c.index, c.name) for c in enumerate_cameras(cv2.CAP_DSHOW)]
    except Exception as error:
        print(f"⚠️ No pude leer los nombres de las cámaras: {error}", flush=True)
        return [(1, "USB"), (0, "integrada")]
    return sorted(lista, key=lambda c: turno(c[1]))


def turno(nombre):
    for lugar, palabra in enumerate(config.CAMARAS_AL_FINAL, 1):
        if palabra in nombre.lower():
            return lugar
    return 0


def da_imagen(captura, segundos=3):
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        ok, cuadro = captura.read()
        if ok and cuadro is not None:
            return True
        time.sleep(0.05)
    return False


def abrir_camara(espera=30):
    fin = time.monotonic() + espera
    aviso = False
    while True:
        opciones = candidatas()
        for numero, nombre in opciones:
            if config.SISTEMA == "Windows":
                captura = cv2.VideoCapture(numero, cv2.CAP_DSHOW)
            else:
                captura = cv2.VideoCapture(numero)
            if captura.isOpened():
                captura.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                captura.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                if len(opciones) == 1 or da_imagen(captura):
                    ancho = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH))
                    alto = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    print(f"📷 Cámara {numero}: {nombre} ({ancho}x{alto})", flush=True)
                    return captura
            captura.release()
        if time.monotonic() > fin:
            raise RuntimeError(SIN_PERMISO.get(config.SISTEMA, "No encontré ninguna cámara."))
        if not aviso:
            print(ESPERANDO.get(config.SISTEMA, "📷 Esperando la cámara..."), flush=True)
            aviso = True
        time.sleep(1)


class Camara:
    def __init__(self):
        self.captura = abrir_camara()
        modelo = np.frombuffer((config.MODELOS / "face_detection_yunet_2023mar.onnx").read_bytes(), dtype=np.uint8)
        self.detector = cv2.FaceDetectorYN.create(
            "onnx", modelo, np.empty(0, dtype=np.uint8), (320, 320), 0.7
        )
        self.cuadro = None
        self.candado = threading.Lock()
        self.activa = True
        threading.Thread(target=self._leer, daemon=True).start()

    def _leer(self):
        while self.activa:
            ok, cuadro = self.captura.read()
            if not ok:
                time.sleep(0.05)
                continue
            if config.ESPEJO:
                cuadro = cv2.flip(cuadro, 1)
            with self.candado:
                self.cuadro = cuadro

    def actual(self):
        with self.candado:
            return None if self.cuadro is None else self.cuadro.copy()

    def caras(self, cuadro):
        alto, ancho = cuadro.shape[:2]
        escala = 640 / max(alto, ancho)
        chico = cv2.resize(cuadro, None, fx=escala, fy=escala)
        self.detector.setInputSize((chico.shape[1], chico.shape[0]))
        _, encontradas = self.detector.detect(chico)
        if encontradas is None:
            return []
        caras = [(c[:4] / escala, float(c[-1])) for c in encontradas]
        return [c for c in caras if min(c[0][2], c[0][3]) >= config.CARA_MINIMA]

    def mejor_foto(self, segundos=0.8):
        mejor = None
        fin = time.monotonic() + segundos
        while time.monotonic() < fin or mejor is None and time.monotonic() < fin + 1.5:
            cuadro = self.actual()
            if cuadro is not None:
                caras = self.caras(cuadro)
                if caras:
                    caja, _ = max(caras, key=lambda c: c[0][2] * c[0][3])
                    x, y, ancho, alto = (int(v) for v in caja)
                    rostro = cuadro[max(y, 0) : y + alto, max(x, 0) : x + ancho]
                    if rostro.size:
                        nitidez = cv2.Laplacian(cv2.cvtColor(rostro, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
                        if mejor is None or nitidez > mejor[0]:
                            mejor = (nitidez, cuadro, caja)
            time.sleep(0.04)
        if mejor is None:
            return None
        return recortar(mejor[1], mejor[2])

    def cerrar(self):
        self.activa = False
        time.sleep(0.1)
        self.captura.release()


def recortar(cuadro, caja, margen=2.6, tamano=768):
    alto, ancho = cuadro.shape[:2]
    x, y, w, h = caja
    centro_x, centro_y = x + w / 2, y + h / 2
    lado = int(min(max(w, h) * margen, alto, ancho))
    x0 = int(min(max(centro_x - lado / 2, 0), ancho - lado))
    y0 = int(min(max(centro_y - lado / 2, 0), alto - lado))
    recorte = cuadro[y0 : y0 + lado, x0 : x0 + lado]
    if lado > tamano:
        recorte = cv2.resize(recorte, (tamano, tamano), interpolation=cv2.INTER_AREA)
    return Image.fromarray(cv2.cvtColor(recorte, cv2.COLOR_BGR2RGB))
