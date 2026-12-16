import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

import config
import profesiones

FRECUENCIA = 16000


class Oido:
    def __init__(self):
        self.modelo = WhisperModel(str(config.WHISPER), device="cpu", compute_type="int8", cpu_threads=4)

    def probar(self):
        frecuencia = int(sd.query_devices(kind="input")["default_samplerate"])
        audio = sd.rec(int(frecuencia * 0.5), samplerate=frecuencia, channels=1, dtype="float32")
        sd.wait()
        return float(np.abs(audio).max())

    def grabar(self, nivel=None, parar=None):
        frecuencia = int(sd.query_devices(kind="input")["default_samplerate"])
        bloque = frecuencia // 10
        partes = []
        hablando = False
        silencio = 0.0
        with sd.InputStream(samplerate=frecuencia, channels=1, dtype="float32", blocksize=bloque) as entrada:
            for _ in range(int(config.ESCUCHA_MAX * 10)):
                datos, _ = entrada.read(bloque)
                datos = datos[:, 0].copy()
                partes.append(datos)
                fuerza = float(np.sqrt(np.mean(datos**2)))
                if nivel:
                    nivel(fuerza)
                if parar and parar():
                    break
                if fuerza > config.UMBRAL_VOZ:
                    hablando = True
                    silencio = 0.0
                elif hablando:
                    silencio += 0.1
                    if silencio >= config.SILENCIO_FIN:
                        break
        if nivel:
            nivel(0.0)
        audio = np.concatenate(partes)
        if frecuencia != FRECUENCIA:
            tiempo = np.arange(len(audio)) / frecuencia
            nuevo = np.arange(0, tiempo[-1], 1 / FRECUENCIA)
            audio = np.interp(nuevo, tiempo, audio).astype(np.float32)
        return audio

    def transcribir(self, audio, pista=None):
        segmentos, _ = self.modelo.transcribe(
            audio,
            language="es",
            beam_size=5,
            vad_filter=True,
            initial_prompt=pista or profesiones.PISTA,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        return " ".join(s.text.strip() for s in segmentos).strip()
