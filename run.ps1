$PythonExe = "C:\Users\lenovo\AppData\Roaming\uv\python\cpython-3.15-windows-x86_64-none\python.exe"
if (-not (Test-Path $PythonExe)) {
    $PythonExe = "python"
}
Set-Location $PSScriptRoot
& $PythonExe -m backend.server
