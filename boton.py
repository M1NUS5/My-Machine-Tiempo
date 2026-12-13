import threading

import config


class Boton:
    def __init__(self):
        self.evento = threading.Event()
        self.led = None
        if not config.ES_PI:
            return
        try:
            from gpiozero import LED, Button

            self._boton = Button(config.PIN_BOTON, bounce_time=0.1)
            self._boton.when_pressed = self.evento.set
            self.led = LED(config.PIN_LED)
        except Exception as error:
            print(f"⚠️  Sin botón físico: {error}")

    def presionar(self):
        self.evento.set()

    def tomar(self):
        if self.evento.is_set():
            self.evento.clear()
            return True
        return False

    def luz(self, modo):
        if self.led is None:
            return
        if modo == "encendido":
            self.led.on()
        elif modo == "parpadeo":
            self.led.blink(on_time=0.2, off_time=0.2)
        else:
            self.led.off()
