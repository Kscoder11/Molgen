$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$env:UV_CACHE_DIR=Join-Path (Get-Location) '.runtime/uv-cache'
$uv='.\.venv\Scripts\uv.exe'
if (!(Test-Path '.venv-ra/Scripts/python.exe')) {
 & $uv venv --python .venv-generation/Scripts/python.exe .venv-ra
 if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
& $uv pip install --python .venv-ra/Scripts/python.exe 'numpy==1.26.4' 'scipy==1.13.1' 'scikit-learn==1.1.3' 'xgboost==1.0.2' 'rdkit==2022.9.5'
exit $LASTEXITCODE
