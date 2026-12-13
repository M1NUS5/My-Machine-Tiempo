import numpy as np
import sounddevice as sd
from piper import PiperVoice, SynthesisConfig

import config


class Voz:
    def __init__(self):
        self.piper = PiperVoice.load(str(config.VOZ))
        self.ajustes = SynthesisConfig(length_scale=1.0 / config.RAPIDEZ_VOZ)
        self.frecuencia = self.piper.config.sample_rate
        self.memoria = {}

    def audio(self, texto):
        if texto not in self.memoria:
            partes = [c.audio_float_array for c in self.piper.synthesize(texto, syn_config=self.ajustes)]
            self.memoria[texto] = np.concatenate(partes) if partes else np.zeros(1, dtype=np.float32)
        return self.memoria[texto]

    def preparar(self, *textos):
        for texto in textos:
            self.audio(texto)

    def decir(self, texto):
        sd.play(self.audio(texto), self.frecuencia)
        sd.wait()

    def tono(self, frecuencia=880, duracion=0.18):
        muestras = np.linspace(0, duracion, int(44100 * duracion), endpoint=False)
        onda = 0.3 * np.sin(2 * np.pi * frecuencia * muestras) * np.hanning(len(muestras))
        sd.play(onda.astype(np.float32), 44100)
        sd.wait()

    def obturador(self):
        muestras = int(44100 * 0.12)
        ruido = np.random.uniform(-0.4, 0.4, muestras) * np.exp(-np.linspace(0, 8, muestras))
        sd.play(ruido.astype(np.float32), 44100)
        sd.wait()
