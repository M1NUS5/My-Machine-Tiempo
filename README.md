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

## Instalar en Mac

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python descargar_modelos.py ligero
```

## Instalar en Windows

1. Instala [Python 3.12](https://www.python.org/downloads/) y marca la casilla **Add python.exe to PATH**.
2. Clona el repositorio en una carpeta corta, **sin acentos ni espacios**, por ejemplo `C:\MaquinaTiempo`. Con acentos (como `Estadías`) algunas librerías no abren los modelos.

   ```bat
   git clone https://github.com/M1NUS5/My-Machine-Tiempo.git C:\MaquinaTiempo
   ```

3. Doble clic en `instalar_windows.bat`. Crea el entorno, instala PyTorch con CUDA si hay tarjeta NVIDIA (o para procesador si no hay) y descarga los modelos. Al final dice qué tarjeta y qué motor va a usar.
4. Para usarlo:

   ```bat
   cd C:\MaquinaTiempo
   .venv\Scripts\activate
   python app.py
   ```

Si algo falla, copia todo el texto de la ventana y compártelo con el equipo.

| Computadora | Motor | Tiempo por imagen |
|---|---|---|
| NVIDIA con 12 GB o más | Calidad (SDXL + InstantID) | segundos |
| NVIDIA con menos de 12 GB | Ligero | segundos |
| Sin NVIDIA (Intel/AMD) | Ligero en el procesador | varios minutos (aprox.) |

Para elegir el motor a mano: `MOTOR = "ligero"` o `MOTOR = "calidad"` en `config.py`.

## Usar

```bash
python app.py
```

- **Barra espaciadora** = botón. **Esc** = salir.
- La primera vez macOS pide permiso de cámara y micrófono para la terminal.
- En Windows, si no ve la cámara o el micrófono: Configuración → Privacidad y seguridad → Cámara / Micrófono → activar **Permitir que las aplicaciones de escritorio accedan**. Cierra Zoom, Teams o cualquier programa que esté usando la cámara.

Probar solo el generador con una foto:

```bash
python probar_generador.py foto.jpg bombero doctora astronauta
```

Las imágenes quedan en `pruebas/`.

## Raspberry Pi + servidor

La Raspberry no puede generar las imágenes. Ella maneja el espejo (cámara, micrófono, botón, pantalla) y le pide la imagen a una computadora en la misma red:

1. En la computadora: `python servidor.py`. Al arrancar muestra la dirección que hay que copiar. En Windows, cuando el Firewall pregunte, permite el acceso en **redes privadas**.
2. En la Raspberry: `pip install -r requirements_pi.txt`, `python descargar_modelos.py pi`, poner `SERVIDOR` en `config.py` y correr `python app.py`.

## Privacidad

Cada imagen generada pasa por el **filtro de seguridad** oficial de Stable Diffusion antes de mostrarse. Si detecta desnudez, la descarta y genera otra (hasta 3 veces); si todas fallan, la máquina dice que se trabó y no muestra nada. El filtro no es perfecto: siempre debe haber un adulto supervisando.

Las fotos de los niños no se guardan: solo existen en memoria mientras se genera la imagen (`GUARDAR = False` en `config.py`). En el modo servidor, la foto viaja solo por la red local. Hay que pedir permiso a los padres y aclarar que la imagen es una fantasía, no una predicción.
