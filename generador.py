import io
from urllib.parse import urlencode

import requests
from PIL import Image

import config


class SinCara(Exception):
    pass


class Bloqueada(Exception):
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


class Filtro:
    def __init__(self, dispositivo):
        import torch
        from diffusers.pipelines.stable_diffusion.safety_checker import StableDiffusionSafetyChecker
        from transformers import CLIPImageProcessor

        self.dispositivo = dispositivo
        self.tipo = torch.float32 if dispositivo == "cpu" else torch.float16
        carpeta = config.MODELOS / "filtro"
        self.modelo = StableDiffusionSafetyChecker.from_pretrained(
            carpeta / "safety_checker", variant="fp16", dtype=self.tipo
        ).to(dispositivo)
        self.extractor = CLIPImageProcessor.from_pretrained(carpeta / "feature_extractor")

    def seguro(self, imagen):
        import numpy as np
        import torch

        entrada = self.extractor(imagen, return_tensors="pt").pixel_values.to(self.dispositivo, self.tipo)
        with torch.inference_mode():
            _, marcadas = self.modelo(clip_input=entrada, images=np.zeros((1, 1, 1, 3), dtype=np.float32))
        return not any(marcadas)


def con_filtro(filtro, dibujar, semilla):
    for intento in range(config.INTENTOS_FILTRO):
        imagen = dibujar(semilla + intento)
        if filtro.seguro(imagen):
            return imagen
        print("🚫 Imagen descartada por el filtro de seguridad")
    raise Bloqueada()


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
        if respuesta.status_code == 409:
            raise Bloqueada()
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
