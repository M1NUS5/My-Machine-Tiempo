import random
import sys
import time

import torch
from diffusers import AutoencoderKL, DPMSolverMultistepScheduler, StableDiffusionImg2ImgPipeline, StableDiffusionPipeline
from diffusers.pipelines.stable_diffusion.safety_checker import StableDiffusionSafetyChecker
from PIL import Image
from transformers import CLIPImageProcessor

import config
import profesiones
from generador import elegir_dispositivo, liberar, rebanar_atencion

PIELES = {"a": "light skin", "b": "brown skin"}
NEGATIVO = (
    "child, kid, teenager, baby face, cartoon, anime, illustration, deformed, bad anatomy, blurry, lowres, "
    "sunglasses, mask, face covered, profile, side view, looking away, closed eyes, nsfw, nude, topless, "
    "nipples, bare chest, cleavage, low-cut neckline, bare midriff, crop top, revealing clothes"
)
INTENTOS = 4
ROPA = {
    "doctor": "medical doctor wearing a buttoned white lab coat over a navy turtleneck sweater, stethoscope around the neck, hospital corridor in the background",
}
ANCHO, ALTO = 512, 768
ESCALA = 1.5
PASOS = 25
PASOS_DETALLE = 20
DETALLE = 0.35
GUIA = 5.0


def clave(profesion):
    return profesiones.normalizar(profesion["nombre"][0]).replace(" ", "_")


def texto(profesion, genero, piel):
    persona = {
        "m": f"Latino man in his {config.EDAD}s with {piel} and light stubble",
        "f": f"Latina woman in her {config.EDAD}s with {piel}",
    }[genero]
    return (
        f"photorealistic photo of a {persona}, {ROPA.get(clave(profesion), profesion['prompt'])}, "
        "upper body portrait, facing the camera, looking at the camera, gentle smile, realistic skin, sharp focus"
    )


def cargar():
    dispositivo = elegir_dispositivo()
    tipo = torch.float32 if dispositivo == "cpu" else torch.float16
    vae = AutoencoderKL.from_pretrained(config.MODELOS / "vae-ft-mse", dtype=tipo)
    filtro = StableDiffusionSafetyChecker.from_pretrained(
        config.MODELOS / "filtro" / "safety_checker", variant="fp16", dtype=tipo
    )
    extractor = CLIPImageProcessor.from_pretrained(config.MODELOS / "filtro" / "feature_extractor")
    pipe = StableDiffusionPipeline.from_pretrained(
        config.MODELO_LIGERO, vae=vae, safety_checker=filtro, feature_extractor=extractor, dtype=tipo
    )
    pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config, use_karras_sigmas=True)
    rebanar_atencion(pipe.unet, dispositivo)
    pipe.to(dispositivo)
    pipe.set_progress_bar_config(disable=True)
    detalle = StableDiffusionImg2ImgPipeline(**pipe.components)
    detalle.set_progress_bar_config(disable=True)
    return pipe, detalle, dispositivo


def main():
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    cantidad = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--cantidad=")), 2)
    generos = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--genero=")), "mf")
    elegidas = [profesiones.buscar(nombre) or profesiones.reconocer(nombre)[0] for nombre in argumentos or config.OPCIONES]
    pipe, detalle, dispositivo = cargar()
    salida = config.PLANTILLAS / "candidatas"
    salida.mkdir(parents=True, exist_ok=True)
    for profesion in elegidas:
        if profesion is None:
            continue
        for genero in generos:
            for letra, piel in PIELES.items():
                prompt = texto(profesion, genero, piel)
                fichas = len(pipe.tokenizer(prompt).input_ids)
                if fichas > pipe.tokenizer.model_max_length:
                    print(f"⚠️  Prompt muy largo ({fichas} fichas): {prompt}")
                hechas = 0
                for _ in range(cantidad * INTENTOS):
                    if hechas == cantidad:
                        break
                    semilla = random.randrange(2**31)
                    inicio = time.monotonic()
                    azar = torch.Generator("cpu").manual_seed(semilla)
                    primera = pipe(
                        prompt=prompt,
                        negative_prompt=NEGATIVO,
                        num_inference_steps=PASOS,
                        guidance_scale=GUIA,
                        width=ANCHO,
                        height=ALTO,
                        generator=azar,
                    )
                    if any(primera.nsfw_content_detected):
                        liberar(dispositivo)
                        print(f"🚫 Descartada por el filtro de seguridad ({clave(profesion)}_{genero}{letra})", flush=True)
                        continue
                    grande = primera.images[0].resize((int(ANCHO * ESCALA), int(ALTO * ESCALA)), Image.LANCZOS)
                    final = detalle(
                        prompt=prompt,
                        negative_prompt=NEGATIVO,
                        image=grande,
                        strength=DETALLE,
                        num_inference_steps=PASOS_DETALLE,
                        guidance_scale=GUIA,
                        generator=azar,
                    )
                    liberar(dispositivo)
                    if any(final.nsfw_content_detected):
                        print(f"🚫 Descartada por el filtro de seguridad ({clave(profesion)}_{genero}{letra})", flush=True)
                        continue
                    archivo = salida / f"{clave(profesion)}_{genero}{letra}_{semilla}.jpg"
                    final.images[0].save(archivo, quality=93)
                    hechas += 1
                    print(f"✅ {archivo.name} en {time.monotonic() - inicio:.0f} s", flush=True)


if __name__ == "__main__":
    main()
