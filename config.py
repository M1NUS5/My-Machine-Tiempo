import platform
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
MODELOS = RAIZ / "modelos"


def _es_raspberry():
    modelo = Path("/proc/device-tree/model")
    return modelo.exists() and "Raspberry" in modelo.read_text(errors="ignore")


SISTEMA = platform.system()
ES_PI = _es_raspberry()

PANTALLA_COMPLETA = ES_PI or SISTEMA == "Windows"
VENTANA = None
MOSTRAR_CAMARA = not ES_PI

CAMARA = None
CAMARAS_AL_FINAL = ["integrated", "integrada", "built-in", "internal", "virtual"]
ESPEJO = True
CARA_MINIMA = 80

VOZ = MODELOS / "es_MX-claude-high.onnx"
RAPIDEZ_VOZ = 1.0

WHISPER = MODELOS / "whisper-small"
ESCUCHA_MAX = 6.0
SILENCIO_FIN = 1.2
UMBRAL_VOZ = 0.02
INTENTOS = 2

GENERADOR = "remoto" if ES_PI else "local"
SERVIDOR = "http://192.168.1.100:8765"
PUERTO = 8765

MOTOR = "disfraz"
EDAD = 30
SEMILLA = None
CALENTAR = True
INTENTOS_FILTRO = 3
REBANADAS = 2
VRAM_CALIDAD = 12
VRAM_MINIMA = 7

MODELO_LIGERO = MODELOS / "realistic-vision-v6"
PASOS_LIGERO = 20
GUIA_LIGERO = 4.5
ANCHO_LIGERO = 512
ALTO_LIGERO = 704
FUERZA_CARA_LIGERO = 0.7
PARECIDO_LIGERO = 1.0
LORA_LIGERO = 0.6

MODELO_CALIDAD = MODELOS / "realvisxl-lightning"
PASOS_CALIDAD = 6
GUIA_CALIDAD = 1.5
ANCHO_CALIDAD = 832
ALTO_CALIDAD = 1216
FUERZA_CARA_CALIDAD = 0.6
FUERZA_POSE_CALIDAD = 0.45
TAMANO_CARA = 0.14
ALTURA_CARA = 0.33

OPCIONES = ["bombero", "doctor", "astronauta", "policía", "chef"]
PLANTILLAS = RAIZ / "plantillas"
MEJORAR_CARA = True
MEZCLA_MEJORA = 0.8
VIAJE_MINIMO = 4.0

INICIO_CON_CARA = True
CARA_INICIO = 110
SEGUNDOS_CARA = 1.5
SIN_CARA_PARA_REARMAR = 1.0
REPETIR_DESPUES = 15

TIEMPO_RESULTADO = 30
GUARDAR = False
CARPETA_GUARDADO = RAIZ / "pruebas"

PIN_BOTON = 17
PIN_LED = 27
