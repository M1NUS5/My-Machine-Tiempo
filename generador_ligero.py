import time

import numpy as np
import torch
from diffusers import AutoencoderKL, DPMSolverMultistepScheduler, StableDiffusionPipeline
from insightface.app import FaceAnalysis
from insightface.utils import face_align
from PIL import Image
from transformers import CLIPVisionModelWithProjection

import config
import profesiones
from generador import Filtro, SinCara, con_filtro, elegir_dispositivo, liberar, memoria_grafica, rebanar_atencion


class GeneradorLigero:
    def __init__(self):
        self.dispositivo = elegir_dispositivo()
        self.tipo = torch.float32 if self.dispositivo == "cpu" else torch.float16
        self.caras = FaceAnalysis(
            name=str(config.MODELOS / "insightface" / "models" / "buffalo_l"),
            allowed_modules=["detection", "recognition", "genderage"],
            providers=["CPUExecutionProvider"],
        )
        self.caras.prepare(ctx_id=0, det_size=(640, 640))
        codificador = CLIPVisionModelWithProjection.from_pretrained(
            config.MODELOS / "ip-adapter" / "models" / "image_encoder", dtype=self.tipo
        )
        vae = AutoencoderKL.from_pretrained(config.MODELOS / "vae-ft-mse", dtype=self.tipo)
        self.pipe = StableDiffusionPipeline.from_pretrained(
            config.MODELO_LIGERO,
            vae=vae,
            image_encoder=codificador,
            safety_checker=None,
            requires_safety_checker=False,
            dtype=self.tipo,
        )
        self.pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            self.pipe.scheduler.config, use_karras_sigmas=True
        )
        self.pipe.load_ip_adapter(
            str(config.MODELOS / "faceid"),
            subfolder=None,
            weight_name="ip-adapter-faceid-plusv2_sd15.bin",
            image_encoder_folder=None,
        )
        if config.LORA_LIGERO:
            self.pipe.load_lora_weights(
                str(config.MODELOS / "faceid"), weight_name="ip-adapter-faceid-plusv2_sd15_lora.safetensors"
            )
            self.pipe.fuse_lora(lora_scale=config.LORA_LIGERO)
            self.pipe.unload_lora_weights()
        self.pipe.set_ip_adapter_scale(config.FUERZA_CARA_LIGERO)
        rebanar_atencion(self.pipe.unet, self.dispositivo)
        if self.dispositivo == "cuda" and memoria_grafica() < config.VRAM_MINIMA:
            self.pipe.enable_model_cpu_offload()
            self.filtro = Filtro("cpu")
        else:
            self.pipe.to(self.dispositivo)
            self.filtro = Filtro(self.dispositivo)
        self.pipe.set_progress_bar_config(disable=True)
        self.proyeccion = self.pipe.unet.encoder_hid_proj.image_projection_layers[0]
        self.proyeccion.shortcut = True
        self.proyeccion.shortcut_scale = config.PARECIDO_LIGERO
        self.cfg = config.GUIA_LIGERO > 1

    def cara(self, foto):
        bgr = np.ascontiguousarray(np.asarray(foto.convert("RGB"))[:, :, ::-1])
        caras = self.caras.get(bgr)
        if not caras:
            raise SinCara()
        cara = max(caras, key=lambda c: (c.bbox[2] - c.bbox[0]) * (c.bbox[3] - c.bbox[1]))
        recorte = face_align.norm_crop(bgr, landmark=cara.kps, image_size=224)
        return cara, Image.fromarray(recorte[:, :, ::-1].copy())

    def _identidad(self, embedding, recorte):
        identidad = torch.from_numpy(np.asarray(embedding, dtype=np.float32)).reshape(1, 1, 1, -1)
        if self.cfg:
            identidad = torch.cat([torch.zeros_like(identidad), identidad])
        clip = self.pipe.prepare_ip_adapter_image_embeds([[recorte]], None, torch.device(self.dispositivo), 1, self.cfg)[0]
        self.proyeccion.clip_embeds = clip.to(self.tipo)
        return identidad.to(self.dispositivo, self.tipo)

    def _dibujar(self, prompt, identidad, pasos, semilla, progreso=None):
        extra = {}
        if progreso:

            def avance(pipe, paso, momento, datos):
                progreso((paso + 1) / pasos)
                return datos

            extra["callback_on_step_end"] = avance
        return self.pipe(
            prompt=prompt,
            negative_prompt=profesiones.NEGATIVO,
            ip_adapter_image_embeds=[identidad],
            num_inference_steps=pasos,
            guidance_scale=config.GUIA_LIGERO,
            width=config.ANCHO_LIGERO,
            height=config.ALTO_LIGERO,
            generator=torch.Generator("cpu").manual_seed(semilla),
            **extra,
        ).images[0]

    def calentar(self):
        recorte = Image.new("RGB", (224, 224), (128, 128, 128))
        identidad = self._identidad(np.zeros(512, dtype=np.float32), recorte)
        self._dibujar("portrait photo", identidad, 1, 0)
        liberar(self.dispositivo)

    def generar(self, foto, profesion, genero, progreso=None):
        cara, recorte = self.cara(foto)
        if genero is None:
            genero = "m" if int(cara.gender) == 1 else "f"
        identidad = self._identidad(cara.normed_embedding, recorte)
        semilla = config.SEMILLA if config.SEMILLA is not None else int(time.time())
        prompt = profesiones.prompt(profesion, genero, config.EDAD)
        try:
            imagen = con_filtro(
                self.filtro, lambda s: self._dibujar(prompt, identidad, config.PASOS_LIGERO, s, progreso), semilla
            )
        finally:
            liberar(self.dispositivo)
        return imagen, genero
