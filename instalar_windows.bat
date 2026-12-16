@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set "PASO=revisar Python"
title Instalando la Maquina del tiempo

echo ============================================================
echo  Instalando la Maquina del tiempo. Tarda varios minutos y
echo  necesita internet. No cierres esta ventana.
echo  Carpeta: %CD%
echo ============================================================

set "PY="
if exist "%CD%\python\python.exe" set "PY="%CD%\python\python.exe""
if not defined PY (
  py -3.12 -c "import sys" >nul 2>nul && set "PY=py -3.12"
)
if not defined PY (
  set "PASO=descargar Python 3.12"
  echo.
  echo [1/5] Descargando Python 3.12...
  curl -L --fail -o python-paquete.zip https://www.nuget.org/api/v2/package/python/3.12.10 || powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -UseBasicParsing -Uri 'https://www.nuget.org/api/v2/package/python/3.12.10' -OutFile 'python-paquete.zip'"
  if not exist python-paquete.zip goto error
  set "PASO=descomprimir Python 3.12"
  echo       Descomprimiendo Python 3.12 dentro de esta carpeta...
  if exist python-tmp rmdir /s /q python-tmp
  powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; Expand-Archive -Force -LiteralPath 'python-paquete.zip' -DestinationPath 'python-tmp'"
  if exist python rmdir /s /q python
  move python-tmp\tools python >nul
  rmdir /s /q python-tmp
  del python-paquete.zip
  if not exist "%CD%\python\python.exe" goto error
  set "PY="%CD%\python\python.exe""
)

set "PASO=revisar la carpeta"
%PY% -c "import os,sys; d=os.getcwd(); sys.exit(0 if d.isascii() and ' ' not in d else 1)"
if errorlevel 1 (
  echo.
  echo AVISO: la carpeta tiene acentos o espacios:
  echo   %CD%
  echo Algunas librerias fallan asi. Lo mejor es mover la carpeta a C:\MaquinaTiempo
  echo Cierra esta ventana para moverla, o presiona una tecla para seguir de todos modos.
  pause
)

if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -c "import sys" >nul 2>nul || rmdir /s /q .venv
)
if not exist .venv\Scripts\python.exe (
  set "PASO=crear el entorno de Python"
  echo.
  echo [2/5] Creando el entorno de Python...
  %PY% -m venv .venv
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
set "PASO=actualizar pip"
python -m pip install --upgrade pip
if errorlevel 1 goto error

set "PASO=instalar librerias"
echo.
echo [3/5] Instalando librerias...
pip install -r requirements_disfraz.txt
if errorlevel 1 goto error

set "PASO=descargar modelos"
echo.
echo [4/5] Descargando modelos...
python descargar_modelos.py disfraz
if errorlevel 1 goto error

set "PASO=crear accesos directos"
echo.
echo [5/5] Accesos directos, inicio automatico y energia...
powershell -NoProfile -Command "Get-ChildItem -LiteralPath '%CD%' -File | Unblock-File"
powershell -NoProfile -ExecutionPolicy Bypass -File "%CD%\accesos.ps1"
if errorlevel 1 goto error
powercfg /change monitor-timeout-ac 0
powercfg /change standby-timeout-ac 0
powercfg /setacvalueindex SCHEME_CURRENT SUB_BUTTONS PBUTTONACTION 3
powercfg /setdcvalueindex SCHEME_CURRENT SUB_BUTTONS PBUTTONACTION 3
powercfg /setactive SCHEME_CURRENT

echo.
echo ============================================================
echo  Listo.
echo  - En el escritorio hay un acceso "Maquina del tiempo".
echo  - Al encender la laptop se abre sola despues de unos segundos.
echo  - Conectada a la corriente, la pantalla ya no se apaga sola.
echo  - El boton de encendido apaga la laptop.
echo  - Para cerrarla: Ctrl + Q.
echo  - Para que ya no se abra sola: quitar_inicio_automatico.bat
echo ============================================================
pause
exit /b 0

:error
echo.
echo ============================================================
echo  Algo fallo en el paso: %PASO%
echo  Carpeta: %CD%
echo  Toma foto de esta ventana completa y compartela con el equipo.
echo ============================================================
pause
exit /b 1
