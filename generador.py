import io
from urllib.parse import urlencode

import requests
from PIL import Image

import config


class SinCara(Exception):
    pass


def elegir_dispositivo():
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def memoria_grafica():
    import torch

    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.get_device_properties(0).total_memory / 1024**3


def rebanar_atencion(unet, dispositivo):
    if dispositivo == "cuda" or not config.REBANADAS:
        return
    from diffusers.models.attention_processor import SlicedAttnProcessor

    procesadores = {
        nombre: SlicedAttnProcessor(config.REBANADAS) if nombre.endswith("attn1.processor") else procesador
        for nombre, procesador in unet.attn_processors.items()
    }
    unet.set_attn_processor(procesadores)


def liberar(dispositivo):
    import torch

    if dispositivo == "mps":
        torch.mps.empty_cache()
    elif dispositivo == "cuda":
        torch.cuda.empty_cache()


class GeneradorRemoto:
    def __init__(self, url=None):
        self.url = (url or config.SERVIDOR).rstrip("/")

    def calentar(self):
        requests.get(f"{self.url}/estado", timeout=10).raise_for_status()

    def generar(self, foto, profesion, genero, progreso=None):
        buffer = io.BytesIO()
        foto.save(buffer, "JPEG", quality=92)
        consulta = urlencode({"profesion": profesion["nombre"][0], "genero": genero or ""})
        respuesta = requests.post(
            f"{self.url}/generar?{consulta}",
            data=buffer.getvalue(),
            headers={"Content-Type": "image/jpeg"},
            timeout=600,
        )
        if respuesta.status_code == 422:
            raise SinCara()
        respuesta.raise_for_status()
        imagen = Image.open(io.BytesIO(respuesta.content)).convert("RGB")
        return imagen, respuesta.headers.get("X-Genero") or genero


def motor_elegido():
    if config.MOTOR != "auto":
        return config.MOTOR
    return "calidad" if memoria_grafica() >= config.VRAM_CALIDAD else "ligero"


def crear_local(motor=None):
    motor = motor or motor_elegido()
    if motor == "disfraz":
        from generador_disfraz import GeneradorDisfraz

        return GeneradorDisfraz()
    if motor == "calidad":
        from generador_calidad import GeneradorCalidad

        return GeneradorCalidad()
    from generador_ligero import GeneradorLigero

    return GeneradorLigero()


def crear():
    if config.GENERADOR == "remoto":
        return GeneradorRemoto()
    return crear_local()
