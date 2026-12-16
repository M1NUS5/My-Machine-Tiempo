import shutil
import sys
import urllib.request
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from huggingface_hub import hf_hub_download, snapshot_download

RAIZ = Path(__file__).resolve().parent
MODELOS = RAIZ / "modelos"
TRADUCTOR = Path.home() / "Desktop" / "TraductorAnime"

VOZ = "es_MX-claude-high"
YUNET = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
PIPELINE = "https://raw.githubusercontent.com/huggingface/diffusers/{rama}/examples/community/pipeline_stable_diffusion_xl_instantid.py"


def paso(nombre):
    print(f"\n⬇️  {nombre}", flush=True)


def base():
    paso("Modelo de imagen (RealVisXL V5 Lightning, ~6.8 GB)")
    snapshot_download(
        "SG161222/RealVisXL_V5.0_Lightning",
        local_dir=MODELOS / "realvisxl-lightning",
        allow_patterns=[
            "model_index.json",
            "scheduler/*",
            "tokenizer/*",
            "tokenizer_2/*",
            "text_encoder/config.json",
            "text_encoder/model.fp16.safetensors",
            "text_encoder_2/config.json",
            "text_encoder_2/model.fp16.safetensors",
            "unet/config.json",
            "unet/diffusion_pytorch_model.fp16.safetensors",
            "vae/config.json",
        ],
    )


def vae():
    paso("VAE fp16 (~0.3 GB)")
    for archivo in ["config.json", "diffusion_pytorch_model.safetensors"]:
        hf_hub_download("madebyollin/sdxl-vae-fp16-fix", archivo, local_dir=MODELOS / "vae-fp16-fix")


def instantid():
    paso("InstantID (~4.2 GB)")
    for archivo in [
        "ControlNetModel/config.json",
        "ControlNetModel/diffusion_pytorch_model.safetensors",
        "ip-adapter.bin",
    ]:
        hf_hub_download("InstantX/InstantID", archivo, local_dir=MODELOS / "instantid")


def caras():
    paso("Reconocimiento de caras (antelopev2, ~0.4 GB)")
    snapshot_download(
        "DIAMONIK7777/antelopev2",
        local_dir=MODELOS / "insightface" / "models" / "antelopev2",
        allow_patterns=["*.onnx"],
    )


def yunet():
    paso("Detector de caras ligero (YuNet)")
    destino = MODELOS / "face_detection_yunet_2023mar.onnx"
    if not destino.exists():
        urllib.request.urlretrieve(YUNET, destino)


def whisper():
    paso("Reconocimiento de voz en español (Whisper small, ~0.5 GB)")
    snapshot_download("Systran/faster-whisper-small", local_dir=MODELOS / "whisper-small")


def voz():
    paso(f"Voz de la máquina ({VOZ})")
    for extension in [".onnx", ".onnx.json"]:
        destino = MODELOS / f"{VOZ}{extension}"
        if destino.exists():
            continue
        local = TRADUCTOR / f"{VOZ}{extension}"
        if local.exists():
            shutil.copy(local, destino)
        else:
            ruta = hf_hub_download("rhasspy/piper-voices", f"es/es_MX/claude/high/{VOZ}{extension}", local_dir=MODELOS / "piper")
            shutil.copy(ruta, destino)


def sd15():
    paso("Modelo de imagen ligero (Realistic Vision V6, ~3.9 GB)")
    snapshot_download(
        "SG161222/Realistic_Vision_V6.0_B1_noVAE",
        local_dir=MODELOS / "realistic-vision-v6",
        allow_patterns=[
            "model_index.json",
            "scheduler/*",
            "tokenizer/*",
            "feature_extractor/*",
            "text_encoder/*",
            "unet/*",
            "vae/config.json",
        ],
    )


def vae15():
    paso("VAE para SD 1.5 (~0.3 GB)")
    for archivo in ["config.json", "diffusion_pytorch_model.safetensors"]:
        hf_hub_download("stabilityai/sd-vae-ft-mse", archivo, local_dir=MODELOS / "vae-ft-mse")


def clip():
    paso("Codificador de imágenes CLIP ViT-H (~2.5 GB)")
    for archivo in ["models/image_encoder/config.json", "models/image_encoder/model.safetensors"]:
        hf_hub_download("h94/IP-Adapter", archivo, local_dir=MODELOS / "ip-adapter")


def faceid():
    paso("IP-Adapter FaceID Plus v2 (~0.2 GB)")
    for archivo in ["ip-adapter-faceid-plusv2_sd15.bin", "ip-adapter-faceid-plusv2_sd15_lora.safetensors"]:
        hf_hub_download("h94/IP-Adapter-FaceID", archivo, local_dir=MODELOS / "faceid")


def buffalo():
    paso("Reconocimiento de caras (buffalo_l, ~0.2 GB)")
    for archivo in ["det_10g.onnx", "w600k_r50.onnx", "genderage.onnx"]:
        ruta = hf_hub_download("public-data/insightface", f"models/buffalo_l/{archivo}", local_dir=MODELOS / "descargas")
        destino = MODELOS / "insightface" / "models" / "buffalo_l" / archivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists():
            shutil.move(ruta, destino)


def filtro():
    paso("Filtro de seguridad de Stable Diffusion (~0.6 GB)")
    for archivo in ["safety_checker/config.json", "safety_checker/model.fp16.safetensors", "feature_extractor/preprocessor_config.json"]:
        hf_hub_download("stable-diffusion-v1-5/stable-diffusion-v1-5", archivo, local_dir=MODELOS / "filtro")


def facefusion(archivo):
    destino = MODELOS / archivo
    if not destino.exists():
        ruta = hf_hub_download("facefusion/models-3.0.0", archivo, local_dir=MODELOS / "descargas")
        shutil.move(ruta, destino)


def intercambio():
    paso("Intercambio de caras (inswapper 128, ~0.5 GB)")
    facefusion("inswapper_128.onnx")


def mejora():
    paso("Mejora de caras (GFPGAN 1.4, ~0.3 GB)")
    facefusion("gfpgan_1.4.onnx")


def pipeline():
    paso("Código del pipeline InstantID (diffusers community)")
    destino = RAIZ / "terceros" / "pipeline_instantid.py"
    destino.parent.mkdir(exist_ok=True)
    try:
        rama = f"v{version('diffusers')}"
    except PackageNotFoundError:
        rama = "main"
    try:
        urllib.request.urlretrieve(PIPELINE.format(rama=rama), destino)
    except Exception:
        urllib.request.urlretrieve(PIPELINE.format(rama="main"), destino)
    (destino.parent / "__init__.py").touch()
    print(f"   {rama}")


PASOS = {
    "voz": voz,
    "yunet": yunet,
    "whisper": whisper,
    "sd15": sd15,
    "vae15": vae15,
    "clip": clip,
    "faceid": faceid,
    "buffalo": buffalo,
    "filtro": filtro,
    "intercambio": intercambio,
    "mejora": mejora,
    "caras": caras,
    "vae": vae,
    "instantid": instantid,
    "base": base,
    "pipeline": pipeline,
}

GRUPOS = {
    "pi": ["voz", "yunet", "whisper"],
    "disfraz": ["voz", "yunet", "whisper", "buffalo", "intercambio", "mejora"],
    "ligero": ["voz", "yunet", "whisper", "sd15", "vae15", "clip", "faceid", "buffalo", "filtro"],
    "calidad": ["voz", "yunet", "whisper", "caras", "vae", "instantid", "base", "pipeline", "filtro"],
}


if __name__ == "__main__":
    MODELOS.mkdir(exist_ok=True)
    elegidos = []
    for nombre in sys.argv[1:] or ["disfraz"]:
        for paso_ in GRUPOS.get(nombre, [nombre]):
            if paso_ not in elegidos:
                elegidos.append(paso_)
    for nombre in elegidos:
        PASOS[nombre]()
    print("\n✅ Listo", flush=True)
