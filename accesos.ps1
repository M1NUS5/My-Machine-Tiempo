$carpeta = Split-Path -Parent $MyInvocation.MyCommand.Path
$vbs = Join-Path $carpeta 'maquina.vbs'
$wscript = Join-Path $env:WINDIR 'System32\wscript.exe'
$shell = New-Object -ComObject WScript.Shell
$accesos = @(
    @{ Ruta = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Maquina del tiempo.lnk'; Argumentos = "`"$vbs`"" },
    @{ Ruta = Join-Path ([Environment]::GetFolderPath('Startup')) 'Maquina del tiempo.lnk'; Argumentos = "`"$vbs`" inicio" }
)
foreach ($datos in $accesos) {
    $acceso = $shell.CreateShortcut($datos.Ruta)
    $acceso.TargetPath = $wscript
    $acceso.Arguments = $datos.Argumentos
    $acceso.WorkingDirectory = $carpeta
    $acceso.Save()
    Write-Host "  Acceso creado: $($datos.Ruta)"
}
