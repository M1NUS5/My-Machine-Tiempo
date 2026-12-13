@echo off
setlocal
cd /d "%~dp0"
title Instalando la Maquina del tiempo

where py >nul 2>nul
if errorlevel 1 goto sinpython
py -3.12 --version >nul 2>nul
if errorlevel 1 goto sinpython

py -3.12 -c "import os,sys; d=os.getcwd(); sys.exit(0 if d.isascii() and ' ' not in d else 1)"
if errorlevel 1 (
  echo.
  echo AVISO: la carpeta tiene acentos o espacios:
  echo   %CD%
  echo Algunas librerias fallan asi en Windows. Lo mejor es mover la carpeta a C:\MaquinaTiempo
  echo Cierra esta ventana para moverla, o presiona una tecla para seguir de todos modos.
  pause
)

if not exist .venv\Scripts\python.exe (
  echo Creando el entorno de Python...
  py -3.12 -m venv .venv
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto error

where nvidia-smi >nul 2>nul
if errorlevel 1 (
  echo.
  echo No hay tarjeta NVIDIA: se instala PyTorch para procesador. Las imagenes van a tardar varios minutos.
  pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
) else (
  echo.
  echo Tarjeta NVIDIA detectada: se instala PyTorch con CUDA.
  pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu132
)
if errorlevel 1 goto error

pip install -r requirements.txt
if errorlevel 1 goto error

python descargar_modelos.py ligero
if errorlevel 1 goto error

python -c "import sys; from generador import motor_elegido; sys.exit(0 if motor_elegido() == 'calidad' else 1)"
if not errorlevel 1 (
  echo.
  echo Tu tarjeta tiene memoria suficiente para el motor de calidad. Descargando sus modelos...
  python descargar_modelos.py calidad
  if errorlevel 1 goto error
)

echo.
python -c "import torch; from generador import motor_elegido, memoria_grafica; g = torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'ninguna, se usa el procesador'; print('Tarjeta grafica:', g); print('Memoria grafica: %%.1f GB' %% memoria_grafica()); print('Motor de imagenes:', motor_elegido())"
where nvidia-smi >nul 2>nul
if not errorlevel 1 python -c "import sys, torch; sys.exit(0 if torch.cuda.is_available() else 1)" || echo AVISO: hay tarjeta NVIDIA pero PyTorch no la ve. Actualiza el driver de NVIDIA y vuelve a correr este instalador.

echo.
echo ============================================================
echo  Listo. Para usar la Maquina del tiempo:
echo    .venv\Scripts\activate
echo    python app.py
echo ============================================================
pause
exit /b 0

:sinpython
echo.
echo No encontre Python 3.12. Instalalo desde https://www.python.org/downloads/
echo y en el instalador marca la casilla "Add python.exe to PATH".
pause
exit /b 1

:error
echo.
echo Algo fallo. Copia todo el texto de esta ventana y compartelo con el equipo.
pause
exit /b 1
