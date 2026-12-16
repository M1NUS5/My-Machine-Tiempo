Option Explicit
Dim shell, fso, carpeta, python, intentos, codigo
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
carpeta = fso.GetParentFolderName(WScript.ScriptFullName)
python = carpeta & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(python) Then
  MsgBox "Falta instalar la Maquina del tiempo: corre instalar_windows.bat", 48, "Maquina del tiempo"
  WScript.Quit 1
End If
If WScript.Arguments.Count > 0 Then WScript.Sleep 20000
shell.CurrentDirectory = carpeta
shell.Environment("PROCESS")("PYTHONUTF8") = "1"
intentos = 0
Do
  codigo = shell.Run("""" & python & """ """ & carpeta & "\app.py""", 1, True)
  If codigo = 0 Then Exit Do
  intentos = intentos + 1
  If intentos >= 5 Then Exit Do
  WScript.Sleep 5000
Loop
