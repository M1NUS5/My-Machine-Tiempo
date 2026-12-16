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
| `generador_disfraz.py` | Modo disfraz: pone la cara del niño en una foto ya preparada (cualquier computadora) |
| `crear_plantillas.py` | Crea las fotos de adultos para el modo disfraz (en la Mac) |
| `plantillas/` | Las fotos de adultos del modo disfraz |
| `servidor.py` | Corre el motor en otra computadora para que la Raspberry le pida las imágenes |
| `probar_generador.py` | Prueba solo el generador con una foto |
| `descargar_modelos.py` | Descarga los modelos |

## Modo disfraz (rama `modo-disfraz`)

Versión para computadoras sin tarjeta NVIDIA, como la Dell Inspiron 5559. En lugar de dibujar una imagen nueva, la máquina ya tiene fotos de adultos preparadas (las **plantillas**) y solo pone la cara del niño encima, como un disfraz.

- El niño escoge entre 5 opciones: **bombero, doctor, astronauta, policía y chef**. La máquina las dice y las muestra en pantalla.
- Si pide otra profesión, la máquina le dice que todavía no la tiene.
- Las teclas **1 a 5** escogen la opción directo (sirve si hay mucho ruido).
- Hay dos plantillas por profesión y por género (piel más clara y más morena). La máquina escoge la que más se parece al tono de piel del niño.
- Tarda unos 3 s en la Mac. En la Dell calculo entre 10 y 15 s (sin medir).

Cómo funciona: insightface encuentra la cara → **inswapper** pone la cara del niño sobre la del adulto → **GFPGAN** le devuelve nitidez a la cara.

Los modelos de insightface (incluido inswapper) solo se permiten para uso no comercial. Para un proyecto escolar está bien.

### Cambiar las opciones

1. Edita `OPCIONES` en `config.py` (los nombres de `profesiones.py`).
2. En la Mac, con los modelos del motor ligero y el filtro de seguridad (`python descargar_modelos.py ligero filtro`), crea candidatas:

   ```bash
   python crear_plantillas.py veterinario --cantidad=3
   ```

3. Revisa `plantillas/candidatas/` y copia las mejores a `plantillas/` con el nombre `profesion_ga.jpg`: `g` es `m` o `f` y `a` es la piel clara, `b` la morena. Por ejemplo, `veterinario_fb.jpg`.

Que en la plantilla la cara se vea completa, de frente y sin nada encima (lentes, cubrebocas, visera).

El filtro de seguridad descarta las imágenes con desnudez, pero revisa cada plantilla antes de usarla: la IA a veces pone ropa inapropiada (escotes, tops cortos) aunque se le pida que no.

## Instalar en Mac

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python descargar_modelos.py ligero
```

## Instalar en la laptop (Windows)

La laptop es el espejo: al encenderla, la máquina del tiempo se abre sola en pantalla completa.

1. Descarga esta rama: [My-Machine-Tiempo-modo-disfraz.zip](https://github.com/M1NUS5/My-Machine-Tiempo/archive/refs/heads/modo-disfraz.zip) (o `git clone -b modo-disfraz https://github.com/M1NUS5/My-Machine-Tiempo.git C:\MaquinaTiempo`).
2. Descomprímela en una carpeta corta, **sin acentos ni espacios**: `C:\MaquinaTiempo` (que `app.py` quede directo en esa carpeta).
3. Doble clic en **`instalar_windows.bat`**, con internet. Tarda varios minutos y hace todo solo:
   - si la laptop no tiene Python 3.12, lo descarga y lo instala dentro de la carpeta;
   - instala las librerías y descarga los modelos (unos 1.5 GB);
   - crea el acceso **Maquina del tiempo** en el escritorio;
   - hace que se abra sola al encender la laptop, unos 20 segundos después de entrar a Windows;
   - conectada a la corriente, la pantalla ya no se apaga ni se suspende.
   - el botón de encendido apaga la laptop (en lugar de suspenderla).
4. Reinicia la laptop para comprobar que se abre sola.

Ya instalada no necesita internet.

### En la exposición (sin tocar la laptop)

1. **Encender:** botón de encendido de la laptop. La máquina se abre sola.
2. **Usar:** el niño se para frente al espejo. Cuando su cara se ve de cerca por 1.5 segundos, la máquina lo saluda y empieza. Todo lo demás es por voz.
3. Cuando termina, no vuelve a empezar con el mismo niño hasta que se quite del espejo (o después de 15 segundos si se queda parado). Si llega otro niño, empieza con él.
4. **Apagar:** botón de encendido de la laptop.

La gente que pasa lejos no la activa. Si se activa desde muy lejos o le cuesta activarse, ajusta `CARA_INICIO` en `config.py` (tamaño mínimo de la cara en pixeles: más alto = hay que acercarse más). La barra espaciadora y las teclas 1 a 5 siguen funcionando por si acaso.

| Qué | Cómo |
|---|---|
| Cerrar la máquina | **Ctrl + Q** (Esc no la cierra en pantalla completa, para que un niño no la cierre por accidente) |
| Abrirla otra vez | Acceso **Maquina del tiempo** del escritorio |
| Que ya no se abra sola | `quitar_inicio_automatico.bat` |
| Ver errores | `registro.txt` en la carpeta del proyecto |

- Si el programa se cae, se vuelve a abrir solo (hasta 5 veces).
- Si Windows pide contraseña al encender, la máquina no se abre hasta que alguien entre. Para la exposición conviene quitar la contraseña o activar el inicio de sesión automático.
- Cámara USB: conéctala a cualquier puerto **antes** de abrir la máquina y la usa sola; si no está conectada, usa la integrada. En `registro.txt` dice cuál abrió (`📷 Cámara 1: ...`). Para forzar una, pon su número en `config.py`: `CAMARA = 1`.
- Si montan la laptop de lado, pon la pantalla en **Vertical** en Configuración → Pantalla → Orientación; la máquina se acomoda sola.
- Si Windows dice «Windows protegió su PC» al abrir el instalador: **Más información → Ejecutar de todas formas**.
- Si algo falla al instalar, copia todo el texto de la ventana y compártelo con el equipo.

## Usar

```bash
python app.py
```

- **Barra espaciadora** o **Enter** = botón. **Esc** = salir (en pantalla completa: **Ctrl + Q**).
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
