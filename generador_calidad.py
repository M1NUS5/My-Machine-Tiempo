import gc
import time

import numpy as np
import torch
import torch.nn.functional as F
from diffusers import AutoencoderKL, ControlNetModel, DPMSolverMultistepScheduler
from diffusers.models.attention_processor import AttnProcessor2_0
from insightface.app import FaceAnalysis
from PIL import Image

import config
import profesiones
from generador import Filtro, SinCara, con_filtro, elegir_dispositivo, liberar, rebanar_atencion
from terceros.pipeline_instantid import IPAttnProcessor, StableDiffusionXLInstantIDPipeline, draw_kps


class AtencionIP(IPAttnProcessor):
    def __call__(self, attn, hidden_states, encoder_hidden_states=None, attention_mask=None, temb=None):
        residual = hidden_states
        if attn.spatial_norm is not None:
            hidden_states = attn.spatial_norm(hidden_states, temb)
        dimensiones = hidden_states.ndim
        if dimensiones == 4:
            lote, canales, alto, ancho = hidden_states.shape
            hidden_states = hidden_states.view(lote, canales, alto * ancho).transpose(1, 2)
        lote = hidden_states.shape[0]
        if attn.group_norm is not None:
            hidden_states = attn.group_norm(hidden_states.transpose(1, 2)).transpose(1, 2)
        consulta = attn.to_q(hidden_states)
        imagen = None
        if encoder_hidden_states is None:
            encoder_hidden_states = hidden_states
        else:
            corte = encoder_hidden_states.shape[1] - self.num_tokens
            encoder_hidden_states, imagen = encoder_hidden_states[:, :corte], encoder_hidden_states[:, corte:]
            if attn.norm_cross:
                encoder_hidden_states = attn.norm_encoder_hidden_states(encoder_hidden_states)
        cabezas = attn.heads

        def separar(x):
            return x.view(lote, -1, cabezas, x.shape[-1] // cabezas).transpose(1, 2)

        consulta = separar(consulta)
        salida = F.scaled_dot_product_attention(
            consulta, separar(attn.to_k(encoder_hidden_states)), separar(attn.to_v(encoder_hidden_states))
        )
        if imagen is not None:
            salida = salida + self.scale * F.scaled_dot_product_attention(
                consulta, separar(self.to_k_ip(imagen)), separar(self.to_v_ip(imagen))
            )
        salida = salida.transpose(1, 2).reshape(lote, -1, salida.shape[1] * salida.shape[3]).to(consulta.dtype)
        salida = attn.to_out[1](attn.to_out[0](salida))
        if dimensiones == 4:
            salida = salida.transpose(-1, -2).reshape(lote, canales, alto, ancho)
        if attn.residual_connection:
            salida = salida + residual
        return salida / attn.rescale_output_factor


class PipelineInstantID(StableDiffusionXLInstantIDPipeline):
    def check_inputs(
        self,
        prompt,
        prompt_2,
        image,
        callback_steps,
        negative_prompt=None,
        negative_prompt_2=None,
        prompt_embeds=None,
        negative_prompt_embeds=None,
        pooled_prompt_embeds=None,
        negative_pooled_prompt_embeds=None,
        controlnet_conditioning_scale=1.0,
        control_guidance_start=0.0,
        control_guidance_end=1.0,
        callback_on_step_end_tensor_inputs=None,
    ):
        return super().check_inputs(
            prompt,
            prompt_2,
            image,
            callback_steps,
            negative_prompt=negative_prompt,
            negative_prompt_2=negative_prompt_2,
            prompt_embeds=prompt_embeds,
            negative_prompt_embeds=negative_prompt_embeds,
            pooled_prompt_embeds=pooled_prompt_embeds,
            negative_pooled_prompt_embeds=negative_pooled_prompt_embeds,
            controlnet_conditioning_scale=controlnet_conditioning_scale,
            control_guidance_start=control_guidance_start,
            control_guidance_end=control_guidance_end,
            callback_on_step_end_tensor_inputs=callback_on_step_end_tensor_inputs,
        )


def _atencion_rapida(unet):
    procesadores = {}
    for nombre, procesador in unet.attn_processors.items():
        if isinstance(procesador, IPAttnProcessor):
            procesador.__class__ = AtencionIP
            procesadores[nombre] = procesador
        else:
            procesadores[nombre] = AttnProcessor2_0()
    unet.set_attn_processor(procesadores)


def _acomodar(puntos, ancho, alto):
    puntos = np.asarray(puntos, dtype=np.float32)
    distancia = float(np.linalg.norm(puntos[1] - puntos[0]))
    escala = config.TAMANO_CARA * ancho / max(distancia, 1.0)
    centro = puntos.mean(axis=0)
    destino = np.array([ancho / 2, alto * config.ALTURA_CARA], dtype=np.float32)
    return (puntos - centro) * escala + destino


class GeneradorCalidad:
    def __init__(self):
        self.dispositivo = elegir_dispositivo()
        self.tipo = torch.float32 if self.dispositivo == "cpu" else torch.float16
        self.caras = FaceAnalysis(
            name=str(config.MODELOS / "insightface" / "models" / "antelopev2"),
            allowed_modules=["detection", "recognition", "genderage"],
            providers=["CPUExecutionProvider"],
        )
        self.caras.prepare(ctx_id=0, det_size=(640, 640))
        controlnet = ControlNetModel.from_pretrained(
            config.MODELOS / "instantid" / "ControlNetModel", dtype=self.tipo
        )
        vae = AutoencoderKL.from_pretrained(config.MODELOS / "vae-fp16-fix", dtype=self.tipo)
        self.pipe = PipelineInstantID.from_pretrained(
            config.MODELO_CALIDAD,
            controlnet=controlnet,
            vae=vae,
            dtype=self.tipo,
            variant="fp16",
        )
        self.pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            self.pipe.scheduler.config,
            algorithm_type="sde-dpmsolver++",
            use_karras_sigmas=True,
        )
        self.pipe.to(self.dispositivo)
        self.filtro = Filtro(self.dispositivo)
        self.pipe.load_ip_adapter_instantid(config.MODELOS / "instantid" / "ip-adapter.bin")
        _atencion_rapida(self.pipe.unet)
        rebanar_atencion(self.pipe.unet, self.dispositivo)
        self.pipe.set_ip_adapter_scale(config.FUERZA_CARA_CALIDAD)
        self.pipe.set_progress_bar_config(disable=True)
        self.pipe.vae.enable_tiling()
        self.textos = {}
        with torch.inference_mode():
            for profesion in profesiones.PROFESIONES:
                for genero in ("m", "f"):
                    self.textos[(profesion["nombre"][0], genero)] = self.pipe.encode_prompt(
                        prompt=profesiones.prompt(profesion, genero, config.EDAD),
                        negative_prompt=profesiones.NEGATIVO,
                        device=self.dispositivo,
                        do_classifier_free_guidance=config.GUIA_CALIDAD > 1,
                    )
        self.pipe.text_encoder = None
        self.pipe.text_encoder_2 = None
        gc.collect()
        liberar(self.dispositivo)

    def cara(self, foto):
        rgb = np.asarray(foto.convert("RGB"))
        caras = self.caras.get(np.ascontiguousarray(rgb[:, :, ::-1]))
        if not caras:
            raise SinCara()
        return max(caras, key=lambda c: (c.bbox[2] - c.bbox[0]) * (c.bbox[3] - c.bbox[1]))

    def _dibujar(self, textos, embedding, guia, pasos, semilla, progreso=None):
        positivo, negativo, positivo_resumen, negativo_resumen = textos
        extra = {}
        if progreso:

            def avance(pipe, paso, momento, datos):
                progreso((paso + 1) / pasos)
                return datos

            extra["callback_on_step_end"] = avance
        return self.pipe(
            prompt_embeds=positivo,
            negative_prompt_embeds=negativo,
            pooled_prompt_embeds=positivo_resumen,
            negative_pooled_prompt_embeds=negativo_resumen,
            image_embeds=embedding,
            image=guia,
            controlnet_conditioning_scale=config.FUERZA_POSE_CALIDAD,
            num_inference_steps=pasos,
            guidance_scale=config.GUIA_CALIDAD,
            width=config.ANCHO_CALIDAD,
            height=config.ALTO_CALIDAD,
            generator=torch.Generator("cpu").manual_seed(semilla),
            **extra,
        ).images[0]

    def calentar(self):
        guia = Image.new("RGB", (config.ANCHO_CALIDAD, config.ALTO_CALIDAD))
        self._dibujar(next(iter(self.textos.values())), np.zeros(512, dtype=np.float32), guia, 1, 0)

    def generar(self, foto, profesion, genero, progreso=None):
        cara = self.cara(foto)
        if genero is None:
            genero = "m" if int(cara.gender) == 1 else "f"
        puntos = _acomodar(cara.kps, config.ANCHO_CALIDAD, config.ALTO_CALIDAD)
        guia = draw_kps(Image.new("RGB", (config.ANCHO_CALIDAD, config.ALTO_CALIDAD)), puntos)
        semilla = config.SEMILLA if config.SEMILLA is not None else int(time.time())
        textos = self.textos[(profesion["nombre"][0], genero)]
        try:
            imagen = con_filtro(
                self.filtro, lambda s: self._dibujar(textos, cara.embedding, guia, config.PASOS_CALIDAD, s, progreso), semilla
            )
        finally:
            liberar(self.dispositivo)
        return imagen, genero
