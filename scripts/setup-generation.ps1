$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:UV_PYTHON_INSTALL_DIR = Join-Path (Get-Location) '.runtime/interpreters'
$env:UV_CACHE_DIR = Join-Path (Get-Location) '.runtime/uv-cache'
$uv = '.\.venv\Scripts\uv.exe'
if (!(Test-Path '.venv-generation/Scripts/python.exe')) {
 & $uv venv --python 3.10.18 --managed-python .venv-generation
 if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
& $uv pip install --python .venv-generation/Scripts/python.exe --find-links https://data.pyg.org/whl/torch-2.0.0+cpu.html -r configs/generation-windows.lock
exit $LASTEXITCODE
