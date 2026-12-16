@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
title Instalando la Maquina del tiempo

echo ============================================================
echo  Instalando la Maquina del tiempo. Tarda varios minutos y
echo  necesita internet. No cierres esta ventana.
echo ============================================================

set "PY="
if exist "%CD%\python\python.exe" set "PY="%CD%\python\python.exe""
if not defined PY (
  py -3.12 -c "import sys" >nul 2>nul && set "PY=py -3.12"
)
if not defined PY (
  echo.
  echo [1/5] Descargando Python 3.12...
  curl -L --fail -o python-instalador.exe https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe || powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile 'python-instalador.exe'"
  if not exist python-instalador.exe goto error
  echo       Instalando Python 3.12 dentro de esta carpeta...
  start /wait "" python-instalador.exe /quiet InstallAllUsers=0 "TargetDir=%CD%\python" Include_launcher=0 PrependPath=0 Include_test=0 Shortcuts=0 AssociateFiles=0
  del python-instalador.exe
  if not exist "%CD%\python\python.exe" goto error
  set "PY="%CD%\python\python.exe""
)

%PY% -c "import os,sys; d=os.getcwd(); sys.exit(0 if d.isascii() and ' ' not in d else 1)"
if errorlevel 1 (
  echo.
  echo AVISO: la carpeta tiene acentos o espacios:
  echo   %CD%
  echo Algunas librerias fallan asi. Lo mejor es mover la carpeta a C:\MaquinaTiempo
  echo Cierra esta ventana para moverla, o presiona una tecla para seguir de todos modos.
  pause
)

if not exist .venv\Scripts\python.exe (
  echo.
  echo [2/5] Creando el entorno de Python...
  %PY% -m venv .venv
  if errorlevel 1 goto error
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto error

echo.
echo [3/5] Instalando librerias...
pip install -r requirements_disfraz.txt
if errorlevel 1 goto error

echo.
echo [4/5] Descargando modelos...
python descargar_modelos.py disfraz
if errorlevel 1 goto error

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
echo Algo fallo. Copia todo el texto de esta ventana y compartelo con el equipo.
pause
exit /b 1
