import math
import random
import socket
import sys
import threading
import time
import traceback

import cv2
import pygame

import config
import profesiones
from boton import Boton
from camara import Camara
from generador import Bloqueada, SinCara, crear
from oido import Oido
from voz import Voz

NEGRO = (0, 0, 0)
DORADO = (255, 196, 64)
CIAN = (90, 220, 255)
BLANCO = (240, 240, 240)
ROJO = (255, 110, 90)

SALUDO = "¡Hola! Soy la máquina del tiempo. ¿Qué quieres ser de grande?"
REPETIR = "No te entendí bien. ¿Me lo repites? ¿Qué quieres ser de grande?"
OTRA_VEZ = "Inténtalo otra vez en un momento." if config.INICIO_CON_CARA else "Presiona el botón para intentarlo otra vez."
INVITACION = "Párate frente al espejo para viajar al futuro" if config.INICIO_CON_CARA else "Presiona el botón para viajar al futuro"
NO_ENTENDI = f"Lo siento, no te entendí. {OTRA_VEZ}"
NO_TE_VEO = "No te veo bien. Párate frente al espejo y mira al centro."
VIAJE = "¡Agárrate fuerte! Vamos a viajar al futuro."
SIN_CARA = f"No pude ver bien tu cara. {OTRA_VEZ}"
TRABADA = f"Uy, la máquina se trabó. {OTRA_VEZ}"
GENERO = "Una pregunta más: ¿eres niño o niña?"
CUENTA = [(3, "tres"), (2, "dos"), (1, "uno")]

OPCIONES = [p for p in map(profesiones.buscar, config.OPCIONES or []) if p]
if OPCIONES:
    LISTA = profesiones.enumerar(profesiones.alternados(OPCIONES))
    SALUDO = f"¡Hola! Soy la máquina del tiempo. ¿Qué quieres ser de grande? Puedes ser {LISTA}."
    REPETIR = f"No te entendí bien. ¿Qué quieres ser? Puedes ser {LISTA}."
PISTA = profesiones.pista(OPCIONES) if OPCIONES else None
NO_LA_TENGO = f"¡Esa todavía no la tengo! Escoge una: {LISTA}." if OPCIONES else REPETIR

MICROFONO = {
    "Darwin": (
        "🎤 El micrófono no manda sonido. Dale permiso en Ajustes del Sistema → Privacidad y seguridad "
        "→ Micrófono → «Visual Studio Code» (o «Terminal») y vuelve a abrir la app."
    ),
    "Windows": (
        "🎤 El micrófono no manda sonido. Revisa en Configuración → Privacidad y seguridad → Micrófono "
        "→ «Permitir que las apps de escritorio accedan al micrófono», y que sea el micrófono predeterminado."
    ),
}


def preparar_registro():
    if sys.stdout is not None and sys.stderr is not None:
        return
    archivo = open(config.RAIZ / "registro.txt", "a", encoding="utf-8", buffering=1)
    archivo.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
    sys.stdout = sys.stderr = archivo


def unica():
    candado = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        candado.bind(("127.0.0.1", config.PUERTO + 1))
    except OSError:
        candado.close()
        return None
    return candado


def salir(evento):
    if evento.type == pygame.QUIT:
        return True
    if evento.type != pygame.KEYDOWN:
        return False
    if evento.key == pygame.K_q and evento.mod & pygame.KMOD_CTRL:
        return True
    return evento.key == pygame.K_ESCAPE and not config.PANTALLA_COMPLETA


def tamano_ventana():
    if config.VENTANA:
        return config.VENTANA
    pantalla = pygame.display.Info()
    alto = int(pantalla.current_h * 0.85)
    return int(alto * 9 / 16), alto


class Estado:
    def __init__(self):
        self.candado = threading.Lock()
        self.fase = "preparando"
        self.titulo = "Máquina del tiempo"
        self.texto = "Encendiendo..."
        self.cuenta = None
        self.progreso = None
        self.lista = False
        self.imagen = None
        self.inicio = time.monotonic()
        self.nivel = 0.0
        self.destello = 0.0

    def cambiar(self, fase, titulo="", texto="", **otros):
        with self.candado:
            self.fase = fase
            self.titulo = titulo
            self.texto = texto
            self.cuenta = None
            self.progreso = None
            self.lista = False
            self.inicio = time.monotonic()
            for nombre, valor in otros.items():
                setattr(self, nombre, valor)

    def foto(self):
        with self.candado:
            return dict(vars(self))


class Maquina:
    def __init__(self, estado, boton, camara):
        self.estado = estado
        self.boton = boton
        self.camara = camara
        self.listo = False
        self.ocupada = False
        self.eleccion = None
        self.armada = True
        self.vista = None
        self.ultima_cara = None
        self.ultima_revision = 0.0
        threading.Thread(target=self._preparar, daemon=True).start()

    def _preparar(self):
        e = self.estado
        try:
            e.cambiar("preparando", "Máquina del tiempo", "Cargando la voz...")
            self.voz = Voz()
            self.voz.preparar(SALUDO, REPETIR, NO_LA_TENGO, NO_ENTENDI, NO_TE_VEO, VIAJE, SIN_CARA, TRABADA, GENERO, *[p for _, p in CUENTA])
            e.cambiar("preparando", "Máquina del tiempo", "Cargando el oído...")
            self.oido = Oido()
            if self.oido.probar() == 0.0:
                print(MICROFONO.get(config.SISTEMA, "🎤 El micrófono no manda sonido: revisa que esté conectado."))
            e.cambiar("preparando", "Máquina del tiempo", "Encendiendo el motor del tiempo...")
            inicio = time.monotonic()
            self.generador = crear()
            if config.CALENTAR:
                e.cambiar("preparando", "Máquina del tiempo", "Calentando el motor del tiempo...")
                self.generador.calentar()
            print(f"✅ Lista en {time.monotonic() - inicio:.0f} s")
            self.listo = True
            self.esperar()
        except Exception as error:
            traceback.print_exc()
            e.cambiar("error", "No pude encender", str(error))

    def esperar(self):
        self.boton.luz("encendido")
        self.estado.cambiar("espera", "Máquina del tiempo", INVITACION, imagen=None)

    def boton_presionado(self, eleccion=None):
        if not self.listo:
            return
        if self.ocupada:
            if eleccion is not None and self.estado.lista:
                self.eleccion = eleccion
            return
        if self.estado.fase == "resultado" and eleccion is None:
            self.esperar()
            return
        self.iniciar(eleccion)

    def iniciar(self, eleccion=None):
        self.eleccion = eleccion
        self.ocupada = True
        threading.Thread(target=self._sesion, daemon=True).start()

    def revisar(self):
        e = self.estado
        ahora = time.monotonic()
        if e.fase == "resultado" and not self.ocupada and ahora - e.inicio > config.TIEMPO_RESULTADO:
            self.esperar()
        if config.INICIO_CON_CARA:
            self._vigilar(ahora)

    def _vigilar(self, ahora):
        e = self.estado
        if not self.listo or self.ocupada or e.fase not in ("espera", "resultado") or ahora - self.ultima_revision < 0.25:
            return
        self.ultima_revision = ahora
        cuadro = self.camara.actual()
        if cuadro is not None and any(min(caja[2], caja[3]) >= config.CARA_INICIO for caja, _ in self.camara.caras(cuadro)):
            if self.ultima_cara is None or ahora - self.ultima_cara > 0.6:
                self.vista = ahora
            self.ultima_cara = ahora
        presente = self.ultima_cara is not None and ahora - self.ultima_cara <= 0.6
        if not self.armada:
            fuera = self.ultima_cara is None or ahora - self.ultima_cara >= config.SIN_CARA_PARA_REARMAR
            cansada = e.fase == "espera" and ahora - e.inicio >= config.REPETIR_DESPUES
            self.armada = fuera or cansada
        if self.armada and presente and ahora - self.vista >= config.SEGUNDOS_CARA:
            self.iniciar()

    def _sesion(self):
        try:
            self._viaje()
        except Exception:
            traceback.print_exc()
            self.estado.cambiar("error", "¡Uy!", "La máquina se trabó")
            self.voz.decir(TRABADA)
        finally:
            self.eleccion = None
            self.armada = False
            self.ultima_cara = self.vista = time.monotonic()
            self.ocupada = False
            if self.estado.fase != "resultado":
                self.esperar()

    def _escuchar(self):
        e, v = self.estado, self.voz
        for intento in range(config.INTENTOS + 1):
            if self.eleccion is not None:
                return self.eleccion, None
            e.cambiar("escuchando", "Te escucho...", "Di: «quiero ser...»", lista=bool(OPCIONES))
            self.boton.luz("parpadeo")
            v.tono()
            audio = self.oido.grabar(lambda nivel: setattr(e, "nivel", nivel), lambda: self.eleccion is not None)
            self.boton.luz("apagado")
            if self.eleccion is not None:
                return self.eleccion, None
            e.cambiar("pensando", "Mmm...")
            texto = self.oido.transcribir(audio, PISTA)
            profesion, genero = profesiones.reconocer(texto, OPCIONES)
            print(f"🗣️  «{texto}» → {profesion['nombre'][0] if profesion else '¿?'}")
            if profesion:
                return profesion, genero
            if self.eleccion is not None:
                return self.eleccion, None
            if intento < config.INTENTOS:
                if OPCIONES and profesiones.reconocer(texto)[0]:
                    e.cambiar("pregunta", "¡Esa no la tengo!", "Escoge una de estas:", lista=True)
                    v.decir(NO_LA_TENGO)
                else:
                    e.cambiar("pregunta", "No te entendí", "¿Qué quieres ser de grande?", lista=bool(OPCIONES))
                    v.decir(REPETIR)
        return None, None

    def _preguntar_genero(self):
        e, v = self.estado, self.voz
        for _ in range(2):
            e.cambiar("pregunta", "Una pregunta más", "¿Eres niño o niña?")
            v.decir(GENERO)
            e.cambiar("escuchando", "Te escucho...", "Di: «niño» o «niña»")
            self.boton.luz("parpadeo")
            v.tono()
            audio = self.oido.grabar(lambda nivel: setattr(e, "nivel", nivel))
            self.boton.luz("apagado")
            e.cambiar("pensando", "Mmm...")
            texto = self.oido.transcribir(audio, profesiones.PISTA_GENERO)
            genero = profesiones.genero_de(texto)
            print(f"🗣️  «{texto}» → {genero or '¿?'}")
            if genero:
                return genero
        return None

    def _tomar_foto(self):
        e, v = self.estado, self.voz
        for _ in range(3):
            for numero, palabra in CUENTA:
                e.cambiar("foto", cuenta=numero)
                inicio = time.monotonic()
                v.decir(palabra)
                time.sleep(max(0.0, 1.0 - (time.monotonic() - inicio)))
            e.cambiar("foto")
            foto = self.camara.mejor_foto()
            e.destello = time.monotonic()
            v.obturador()
            if foto is not None:
                return foto
            e.cambiar("pregunta", "No te veo", "Párate frente al espejo")
            v.decir(NO_TE_VEO)
        return None

    def _viaje(self):
        e, v = self.estado, self.voz
        if self.eleccion is not None:
            profesion, genero = self.eleccion, None
        else:
            e.cambiar("pregunta", "¡Hola!", "¿Qué quieres ser de grande?", lista=bool(OPCIONES))
            v.decir(SALUDO)
            profesion, genero = self._escuchar()
        if profesion is None:
            e.cambiar("error", "No te entendí", OTRA_VEZ.rstrip("."))
            v.decir(NO_ENTENDI)
            return
        if genero is None:
            genero = self._preguntar_genero()
        nombre = profesiones.nombre(profesion, genero)
        e.cambiar("entendi", f"¡{nombre[0].upper()}{nombre[1:]}!", "Mírate en el espejo y sonríe")
        v.decir(f"¡{nombre}! Muy bien. Mírate en el espejo y sonríe.")
        foto = self._tomar_foto()
        if foto is None:
            e.cambiar("error", "No te veo", OTRA_VEZ.rstrip("."))
            return
        e.cambiar("viajando", "Viajando al futuro...", nombre, progreso=0.0)
        self.boton.luz("parpadeo")
        threading.Thread(target=v.decir, args=(VIAJE,), daemon=True).start()
        inicio = time.monotonic()
        try:
            imagen, genero = self.generador.generar(foto, profesion, genero, lambda p: setattr(e, "progreso", p))
        except SinCara:
            e.cambiar("error", "No vi tu cara", OTRA_VEZ.rstrip("."))
            v.decir(SIN_CARA)
            return
        except Bloqueada:
            e.cambiar("error", "¡Uy!", OTRA_VEZ.rstrip("."))
            v.decir(TRABADA)
            return
        print(f"⏱️  Imagen en {time.monotonic() - inicio:.1f} s")
        time.sleep(max(0.0, config.VIAJE_MINIMO - (time.monotonic() - inicio)))
        nombre = profesiones.nombre(profesion, genero)
        if config.GUARDAR:
            config.CARPETA_GUARDADO.mkdir(exist_ok=True)
            marca = time.strftime("%Y-%m-%d_%H-%M-%S")
            foto.save(config.CARPETA_GUARDADO / f"{marca}_foto.jpg")
            imagen.save(config.CARPETA_GUARDADO / f"{marca}_resultado.jpg", quality=95)
        self.boton.luz("encendido")
        e.cambiar("resultado", "Así te verías de grande:", nombre.upper(), imagen=imagen)
        v.decir(f"¡Mira! Así te verías de grande como {nombre}.")


class Pantalla:
    def __init__(self):
        if config.SISTEMA == "Windows":
            try:
                import ctypes

                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                pass
        pygame.display.init()
        pygame.font.init()
        if config.PANTALLA_COMPLETA:
            self.ventana = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            pygame.mouse.set_visible(False)
        else:
            self.ventana = pygame.display.set_mode(tamano_ventana())
        pygame.display.set_caption("Máquina del tiempo")
        self.ancho, self.alto = self.ventana.get_size()
        self.base = min(self.ancho, self.alto)
        self.fuentes = {
            "titulo": pygame.font.Font(None, int(self.base * 0.13)),
            "texto": pygame.font.Font(None, int(self.base * 0.085)),
            "chica": pygame.font.Font(None, int(self.base * 0.055)),
            "opcion": pygame.font.Font(None, int(self.base * 0.07)),
            "cuenta": pygame.font.Font(None, int(self.base * 0.75)),
        }
        self.guardada = (None, None)
        self.estrellas = [(random.random(), random.random(), random.uniform(0.4, 1.0)) for _ in range(140)]

    def escribir(self, texto, fuente, color, centro_y, alfa=255):
        if not texto:
            return
        letra = self.fuentes[fuente]
        limite = self.ancho * 0.88
        lineas, actual = [], ""
        for palabra in texto.split():
            prueba = f"{actual} {palabra}".strip()
            if letra.size(prueba)[0] <= limite or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
        alto_linea = letra.get_linesize()
        y = centro_y - alto_linea * len(lineas) / 2
        for linea in lineas:
            superficie = letra.render(linea, True, color)
            superficie.set_alpha(alfa)
            self.ventana.blit(superficie, superficie.get_rect(midtop=(self.ancho / 2, y)))
            y += alto_linea

    def reloj(self, centro, radio, t, velocidad):
        pygame.draw.circle(self.ventana, DORADO, centro, radio, max(3, radio // 30))
        pygame.draw.circle(self.ventana, DORADO, centro, int(radio * 0.08))
        for marca in range(12):
            angulo = marca * math.pi / 6
            largo = 0.15 if marca % 3 == 0 else 0.08
            inicio = (centro[0] + math.sin(angulo) * radio * (1 - largo), centro[1] - math.cos(angulo) * radio * (1 - largo))
            fin = (centro[0] + math.sin(angulo) * radio * 0.95, centro[1] - math.cos(angulo) * radio * 0.95)
            pygame.draw.line(self.ventana, DORADO, inicio, fin, max(2, radio // 50))
        for largo, vueltas, grosor in ((0.55, velocidad / 12, 0.05), (0.8, velocidad, 0.03)):
            angulo = t * vueltas * 2 * math.pi
            punta = (centro[0] + math.sin(angulo) * radio * largo, centro[1] - math.cos(angulo) * radio * largo)
            pygame.draw.line(self.ventana, CIAN, centro, punta, max(2, int(radio * grosor)))

    def vortice(self, t, centro):
        maximo = self.base * 0.75
        for angulo0, distancia0, rapidez in self.estrellas:
            distancia = ((distancia0 - t * 0.25 * rapidez) % 1.0) ** 1.5
            angulo = angulo0 * 2 * math.pi + t * rapidez * 2.5 + distancia * 6
            x = centro[0] + math.cos(angulo) * distancia * maximo
            y = centro[1] + math.sin(angulo) * distancia * maximo
            mezcla = min(1.0, distancia * 1.4)
            color = tuple(int(c1 * mezcla + c2 * (1 - mezcla)) for c1, c2 in zip(DORADO, CIAN))
            pygame.draw.circle(self.ventana, color, (int(x), int(y)), max(1, int(1 + distancia * 6)))
        for anillo in range(3):
            radio = int(self.base * (0.12 + anillo * 0.08))
            giro = t * (1.5 - anillo * 0.4) * (1 if anillo % 2 else -1)
            caja = pygame.Rect(0, 0, radio * 2, radio * 2)
            caja.center = centro
            pygame.draw.arc(self.ventana, DORADO, caja, giro, giro + math.pi * 1.2, 3)

    def camara(self, cuadro, caja):
        if cuadro is None:
            return
        alto, ancho = cuadro.shape[:2]
        escala = min(caja.width / ancho, caja.height / alto)
        tamano = (int(ancho * escala), int(alto * escala))
        chico = cv2.cvtColor(cv2.resize(cuadro, tamano), cv2.COLOR_BGR2RGB)
        superficie = pygame.image.frombuffer(chico.tobytes(), tamano, "RGB")
        destino = superficie.get_rect(center=caja.center)
        self.ventana.blit(superficie, destino)
        pygame.draw.rect(self.ventana, DORADO, destino, 2)

    def opciones(self, arriba):
        letra = self.fuentes["opcion"]
        alto = letra.get_linesize() * 1.25
        for numero, profesion in enumerate(OPCIONES, 1):
            superficie = letra.render(f"{numero}   {profesiones.rotulo(profesion)}", True, BLANCO)
            self.ventana.blit(superficie, superficie.get_rect(midtop=(self.ancho / 2, arriba + (numero - 1) * alto)))

    def superficie(self, imagen):
        if self.guardada[0] is not imagen:
            self.guardada = (imagen, pygame.image.frombuffer(imagen.tobytes(), imagen.size, "RGB"))
        return self.guardada[1]

    def resultado(self, imagen):
        superficie = self.superficie(imagen)
        espacio = (self.ancho * 0.92, self.alto * 0.74)
        escala = min(espacio[0] / superficie.get_width(), espacio[1] / superficie.get_height())
        tamano = (int(superficie.get_width() * escala), int(superficie.get_height() * escala))
        destino = pygame.Rect((0, 0), tamano)
        destino.midtop = (self.ancho / 2, self.alto * 0.03)
        self.ventana.blit(pygame.transform.smoothscale(superficie, tamano), destino)
        pygame.draw.rect(self.ventana, DORADO, destino.inflate(8, 8), 4)
        return destino.bottom

    def dibujar(self, estado, camara):
        datos = estado.foto()
        fase, t = datos["fase"], time.monotonic()
        centro = (self.ancho // 2, self.alto // 2)
        self.ventana.fill(NEGRO)
        if fase in ("preparando", "espera"):
            self.escribir(datos["titulo"].upper(), "titulo", DORADO, self.alto * 0.12)
            self.reloj((centro[0], int(self.alto * 0.45)), int(self.base * 0.3), t, 0.15 if fase == "espera" else 1.5)
            alfa = 255 if fase == "preparando" else int(160 + 95 * math.sin(t * 3))
            self.escribir(datos["texto"], "texto", BLANCO, self.alto * 0.78, alfa)
        elif fase in ("pregunta", "entendi", "error"):
            arriba = 0.22 if datos["lista"] else 0.3
            self.escribir(datos["titulo"], "titulo", ROJO if fase == "error" else DORADO, self.alto * arriba)
            self.escribir(datos["texto"], "texto", CIAN, self.alto * (arriba + 0.15))
            if datos["lista"]:
                self.opciones(self.alto * 0.48)
        elif fase == "escuchando":
            fuerza = min(1.0, datos["nivel"] * 10)
            for anillo in range(3):
                radio = int(self.base * (0.1 + 0.05 * anillo + 0.12 * fuerza))
                pygame.draw.circle(self.ventana, CIAN, (centro[0], int(self.alto * 0.42)), radio, 3)
            pygame.draw.circle(self.ventana, DORADO, (centro[0], int(self.alto * 0.42)), int(self.base * 0.07))
            self.escribir(datos["titulo"], "titulo", DORADO, self.alto * 0.2)
            self.escribir(datos["texto"], "texto", BLANCO, self.alto * 0.66)
            if datos["lista"]:
                self.opciones(self.alto * 0.72)
        elif fase == "pensando":
            for punto in range(3):
                brillo = 0.5 + 0.5 * math.sin(t * 5 - punto * 0.8)
                color = tuple(int(c * (0.3 + 0.7 * brillo)) for c in DORADO)
                x = centro[0] + (punto - 1) * self.base * 0.12
                pygame.draw.circle(self.ventana, color, (int(x), centro[1]), int(self.base * 0.035))
        elif fase == "foto":
            if config.MOSTRAR_CAMARA:
                self.camara(camara.actual(), pygame.Rect(0, 0, self.ancho * 0.94, self.alto * 0.7).move(self.ancho * 0.03, self.alto * 0.15))
            if datos["cuenta"]:
                crecimiento = min(1.0, (t - datos["inicio"]) * 3)
                superficie = self.fuentes["cuenta"].render(str(datos["cuenta"]), True, DORADO)
                superficie.set_alpha(int(255 * crecimiento))
                self.ventana.blit(superficie, superficie.get_rect(center=centro))
        elif fase == "viajando":
            self.vortice(t, (centro[0], int(self.alto * 0.5)))
            self.escribir(datos["titulo"], "titulo", DORADO, self.alto * 0.1)
            self.escribir(datos["texto"].upper(), "texto", CIAN, self.alto * 0.2)
            if datos["progreso"] is not None:
                barra = pygame.Rect(0, 0, self.ancho * 0.7, self.base * 0.03)
                barra.center = (centro[0], int(self.alto * 0.9))
                pygame.draw.rect(self.ventana, DORADO, barra, 2)
                lleno = barra.inflate(-6, -6)
                lleno.width = int(lleno.width * datos["progreso"])
                pygame.draw.rect(self.ventana, DORADO, lleno)
        elif fase == "resultado" and datos["imagen"] is not None:
            abajo = self.resultado(datos["imagen"])
            espacio = self.alto - abajo
            self.escribir(datos["titulo"], "chica", BLANCO, abajo + espacio * 0.3)
            self.escribir(datos["texto"], "titulo", DORADO, abajo + espacio * 0.65)
        if config.MOSTRAR_CAMARA and fase in ("espera", "pregunta", "escuchando", "entendi"):
            ancho = self.ancho * 0.3
            self.camara(camara.actual(), pygame.Rect(self.ancho - ancho - 10, self.alto - ancho * 0.75 - 10, ancho, ancho * 0.75))
        brillo = 1.0 - (t - datos["destello"]) / 0.5
        if brillo > 0:
            blanco = pygame.Surface((self.ancho, self.alto))
            blanco.fill(BLANCO)
            blanco.set_alpha(int(255 * brillo))
            self.ventana.blit(blanco, (0, 0))
        pygame.display.flip()


def main():
    preparar_registro()
    candado = unica()
    if candado is None:
        print("La máquina del tiempo ya está abierta")
        return
    estado = Estado()
    boton = Boton()
    pantalla = Pantalla()
    camara = Camara()
    maquina = Maquina(estado, boton, camara)
    reloj = pygame.time.Clock()
    while True:
        for evento in pygame.event.get():
            if salir(evento):
                camara.cerrar()
                pygame.quit()
                return
            if evento.type == pygame.KEYDOWN and evento.key in (pygame.K_SPACE, pygame.K_RETURN):
                boton.presionar()
            if evento.type == pygame.KEYDOWN and OPCIONES and evento.unicode in "123456789"[: len(OPCIONES)] and evento.unicode:
                maquina.boton_presionado(OPCIONES[int(evento.unicode) - 1])
        if boton.tomar():
            maquina.boton_presionado()
        maquina.revisar()
        pantalla.dibujar(estado, camara)
        reloj.tick(30)


if __name__ == "__main__":
    main()
