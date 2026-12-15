@echo off
setlocal
cd /d "%~dp0"
title Instalando la Maquina del tiempo - modo disfraz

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

pip install -r requirements_disfraz.txt
if errorlevel 1 goto error

python descargar_modelos.py disfraz
if errorlevel 1 goto error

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
