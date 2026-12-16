@echo off
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Maquina del tiempo.lnk" >nul 2>nul
echo Listo: la Maquina del tiempo ya no se abre sola al encender la laptop.
echo Para volver a activarlo, corre instalar_windows.bat otra vez.
pause
