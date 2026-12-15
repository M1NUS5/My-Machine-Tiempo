from dataclasses import dataclass

import cv2
import numpy as np
import onnxruntime
from insightface.app import FaceAnalysis
from insightface.model_zoo import get_model
from PIL import Image

import config
import profesiones
from generador import SinCara

PROVEEDORES = ["CPUExecutionProvider"]
FFHQ = np.array(
    [[192.98138, 239.94708], [318.90277, 240.1936], [256.63416, 314.01935], [201.26117, 371.41043], [313.08905, 371.15118]],
    dtype=np.float32,
)
LADO = 512


def clave(profesion):
    return profesiones.normalizar(profesion["nombre"][0]).replace(" ", "_")


def mayor(caras):
    return max(caras, key=lambda c: (c.bbox[2] - c.bbox[0]) * (c.bbox[3] - c.bbox[1]))


def tono(bgr, cara):
    x1, y1, x2, y2 = cara.bbox
    ancho, alto = x2 - x1, y2 - y1
    arriba, abajo = max(0, int(y1 + alto * 0.35)), max(1, int(y1 + alto * 0.75))
    izquierda, derecha = max(0, int(x1 + ancho * 0.25)), max(1, int(x2 - ancho * 0.25))
    zona = bgr[arriba:abajo, izquierda:derecha]
    if zona.size == 0:
        return np.zeros(3, dtype=np.float32)
    return np.median(cv2.cvtColor(zona, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32), axis=0)


def mascara_suave(borde=0.3):
    desenfoque = int(LADO * 0.5 * borde)
    area = max(desenfoque // 2, 1)
    mascara = np.ones((LADO, LADO), np.float32)
    mascara[:area, :] = 0
    mascara[-area:, :] = 0
    mascara[:, :area] = 0
    mascara[:, -area:] = 0
    return cv2.GaussianBlur(mascara, (0, 0), desenfoque * 0.25)


@dataclass
class Plantilla:
    nombre: str
    bgr: np.ndarray
    cara: object
    tono: np.ndarray


class GeneradorDisfraz:
    def __init__(self):
        self.dispositivo = "cpu"
        self.caras = FaceAnalysis(
            name=str(config.MODELOS / "insightface" / "models" / "buffalo_l"),
            allowed_modules=["detection", "recognition", "genderage"],
            providers=PROVEEDORES,
        )
        self.caras.prepare(ctx_id=0, det_size=(640, 640))
        self.intercambio = get_model(str(config.MODELOS / "inswapper_128.onnx"), providers=PROVEEDORES)
        self.mejora = None
        if config.MEJORAR_CARA:
            self.mejora = onnxruntime.InferenceSession(str(config.MODELOS / "gfpgan_1.4.onnx"), providers=PROVEEDORES)
            self.entrada = self.mejora.get_inputs()[0].name
            self.mascara = mascara_suave()
        self.plantillas = self._cargar_plantillas()

    def _cargar_plantillas(self):
        plantillas = {}
        for archivo in sorted(config.PLANTILLAS.glob("*.jpg")):
            nombre, sufijo = archivo.stem.rsplit("_", 1)
            bgr = cv2.imdecode(np.fromfile(str(archivo), dtype=np.uint8), cv2.IMREAD_COLOR)
            caras = self.caras.get(bgr) if bgr is not None else []
            if not caras:
                print(f"⚠️  No encontré la cara en la plantilla {archivo.name}")
                continue
            cara = mayor(caras)
            plantillas.setdefault((nombre, sufijo[0]), []).append(Plantilla(archivo.name, bgr, cara, tono(bgr, cara)))
        for opcion in config.OPCIONES:
            profesion = profesiones.buscar(opcion)
            if profesion is None:
                print(f"⚠️  «{opcion}» no está en profesiones.py")
                continue
            for genero in ("m", "f"):
                if (clave(profesion), genero) not in plantillas:
                    print(f"⚠️  Falta la plantilla de {profesiones.nombre(profesion, genero)} en {config.PLANTILLAS.name}/")
        return plantillas

    def mejorar(self, bgr, cara):
        matriz = cv2.estimateAffinePartial2D(cara.kps, FFHQ, method=cv2.LMEDS)[0]
        recorte = cv2.warpAffine(bgr, matriz, (LADO, LADO), borderMode=cv2.BORDER_REPLICATE)
        entrada = (recorte[:, :, ::-1].astype(np.float32) / 255.0 - 0.5) / 0.5
        salida = self.mejora.run(None, {self.entrada: entrada.transpose(2, 0, 1)[None]})[0][0]
        salida = ((np.clip(salida, -1, 1) + 1) * 127.5).transpose(1, 2, 0)[:, :, ::-1]
        inversa = cv2.invertAffineTransform(matriz)
        alto, ancho = bgr.shape[:2]
        pegada = cv2.warpAffine(salida.astype(np.float32), inversa, (ancho, alto), borderMode=cv2.BORDER_REPLICATE)
        peso = cv2.warpAffine(self.mascara, inversa, (ancho, alto))[:, :, None] * config.MEZCLA_MEJORA
        return np.clip(pegada * peso + bgr.astype(np.float32) * (1 - peso), 0, 255).astype(np.uint8)

    def _vestir(self, plantilla, cara):
        resultado = self.intercambio.get(plantilla.bgr.copy(), plantilla.cara, cara, paste_back=True)
        if self.mejora is not None:
            resultado = self.mejorar(resultado, plantilla.cara)
        return resultado

    def calentar(self):
        for opciones in list(self.plantillas.values())[:1]:
            self._vestir(opciones[0], opciones[0].cara)

    def generar(self, foto, profesion, genero, progreso=None):
        avance = progreso or (lambda valor: None)
        bgr = cv2.cvtColor(np.asarray(foto.convert("RGB")), cv2.COLOR_RGB2BGR)
        caras = self.caras.get(bgr)
        if not caras:
            raise SinCara()
        cara = mayor(caras)
        if genero is None:
            genero = "m" if int(cara.gender) == 1 else "f"
        opciones = self.plantillas.get((clave(profesion), genero))
        if not opciones:
            raise RuntimeError(f"No hay plantilla de {profesiones.nombre(profesion, genero)}")
        avance(0.3)
        piel = tono(bgr, cara)
        plantilla = min(opciones, key=lambda p: float(np.linalg.norm(p.tono - piel)))
        resultado = self._vestir(plantilla, cara)
        avance(1.0)
        return Image.fromarray(cv2.cvtColor(resultado, cv2.COLOR_BGR2RGB)), genero
