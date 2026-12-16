import sys
import time
from pathlib import Path

from PIL import Image

import config
import profesiones
from generador import SinCara, crear_local, motor_elegido


def foto_de_camara():
    from camara import Camara

    camara = Camara()
    print("📸 Mira a la cámara: foto en 3 segundos...")
    time.sleep(3)
    foto = camara.mejor_foto(1.0)
    camara.cerrar()
    return foto


def main():
    argumentos = [a for a in sys.argv[1:] if not a.startswith("--")]
    motor = next((a[2:] for a in sys.argv[1:] if a in ("--calidad", "--ligero", "--disfraz")), None) or motor_elegido()
    if argumentos and Path(argumentos[0]).exists():
        foto = Image.open(argumentos.pop(0)).convert("RGB")
    else:
        foto = foto_de_camara()
    if foto is None:
        print("❌ No vi ninguna cara")
        return
    profesiones_pedidas = argumentos or ["bombero", "doctora", "astronauta"]
    config.CARPETA_GUARDADO.mkdir(exist_ok=True)
    marca = time.strftime("%Y-%m-%d_%H-%M-%S")
    foto.save(config.CARPETA_GUARDADO / f"{marca}_foto.jpg")

    inicio = time.monotonic()
    generador = crear_local(motor)
    print(f"⏳ Motor {motor} cargado en {time.monotonic() - inicio:.0f} s ({generador.dispositivo})")
    inicio = time.monotonic()
    generador.calentar()
    print(f"🔥 Calentado en {time.monotonic() - inicio:.0f} s")

    for texto in profesiones_pedidas:
        profesion, genero = profesiones.reconocer(texto)
        if profesion is None:
            print(f"❓ No conozco «{texto}»")
            continue
        inicio = time.monotonic()
        try:
            imagen, genero = generador.generar(foto, profesion, genero)
        except SinCara:
            print("❌ No encontré la cara en la foto")
            return
        duracion = time.monotonic() - inicio
        nombre = profesiones.nombre(profesion, genero)
        archivo = config.CARPETA_GUARDADO / f"{marca}_{motor}_{profesiones.normalizar(nombre).replace(' ', '_')}.jpg"
        imagen.save(archivo, quality=95)
        print(f"✅ {nombre}: {duracion:.1f} s → {archivo.name}")


if __name__ == "__main__":
    main()
