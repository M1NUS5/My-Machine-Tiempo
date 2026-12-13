# Máquina del tiempo

Espejo mágico: el niño presiona el botón, dice qué quiere ser de grande y la máquina le muestra una foto realista de cómo se vería de adulto en esa profesión.

## Cómo funciona

```
Botón → la máquina pregunta (voz Piper) → el niño responde (Whisper)
→ se reconoce la profesión (profesiones.py) → cuenta 3, 2, 1 y foto (cámara + YuNet)
→ la IA genera la imagen conservando su cara → se muestra en el espejo
```

| Archivo | Qué hace |
|---|---|
| `app.py` | Programa principal: pantalla del espejo y el recorrido completo |
| `config.py` | Todos los ajustes (pantalla, cámara, motor, tiempos, pines) |
| `profesiones.py` | Las 50 profesiones, las palabras que las activan y su descripción para la IA |
| `voz.py` / `oido.py` | Hablar (Piper) y escuchar (Whisper) |
| `camara.py` | Cámara, detección de cara y elección de la foto más nítida |
| `boton.py` | Botón y LED en la Raspberry (en la computadora: barra espaciadora) |
| `generador.py` | Elige el motor de imágenes o se conecta al servidor |
| `generador_ligero.py` | Motor ligero: SD 1.5 + IP-Adapter FaceID (Mac, PC sin NVIDIA) |
| `generador_calidad.py` | Motor de calidad: SDXL + InstantID (PC con NVIDIA de 12 GB o más) |
| `servidor.py` | Corre el motor en otra computadora para que la Raspberry le pida las imágenes |
| `probar_generador.py` | Prueba solo el generador con una foto |
| `descargar_modelos.py` | Descarga los modelos |

## Instalar (Mac o PC)

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install --no-build-isolation insightface==2.1
python descargar_modelos.py ligero
```

Para el motor de calidad (PC con NVIDIA): `python descargar_modelos.py calidad`.

## Usar

```bash
python app.py
```

- **Barra espaciadora** = botón. **Esc** = salir.
- La primera vez macOS pide permiso de cámara y micrófono para la terminal.

Probar solo el generador con una foto:

```bash
python probar_generador.py foto.jpg bombero doctora astronauta
```

Las imágenes quedan en `pruebas/`.

## Raspberry Pi + servidor

La Raspberry no puede generar las imágenes. Ella maneja el espejo (cámara, micrófono, botón, pantalla) y le pide la imagen a una computadora en la misma red:

1. En la computadora: `python servidor.py`. Al arrancar muestra la dirección que hay que copiar.
2. En la Raspberry: `pip install -r requirements_pi.txt`, `python descargar_modelos.py pi`, poner `SERVIDOR` en `config.py` y correr `python app.py`.

## Privacidad

Las fotos de los niños no se guardan: solo existen en memoria mientras se genera la imagen (`GUARDAR = False` en `config.py`). En el modo servidor, la foto viaja solo por la red local. Hay que pedir permiso a los padres y aclarar que la imagen es una fantasía, no una predicción.
