$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$runtime=(Resolve-Path .runtime).Path
$env:UV_CACHE_DIR=Join-Path $runtime 'uv-cache'
$uv='.\.venv\Scripts\uv.exe'
if (!(Test-Path '.venv-routes/Scripts/python.exe')) {
 & $uv venv --python .venv-generation/Scripts/python.exe .venv-routes
 if ($LASTEXITCODE) {exit $LASTEXITCODE}
}
& $uv pip install --python .venv-routes/Scripts/python.exe 'aizynthfinder==4.4.1'
if ($LASTEXITCODE) {exit $LASTEXITCODE}
$assets=@(
 @('https://ndownloader.figshare.com/files/23086469','zinc_stock.hdf5','99D39A6F807C3E815487500BAFC2B4A9DC66A31AF189E3B1776874FB0D4A188D'),
 @('https://zenodo.org/records/7797465/files/uspto_model.onnx','uspto_model.onnx','BD0A3CB74CD7068DE474C8FB789A00A66BC42C75636D66510CCAC585EBE928F8'),
 @('https://zenodo.org/records/7341155/files/uspto_unique_templates.csv.gz','uspto_templates.csv.gz','A4F1945E90CFA195538320833D68AED38F14E2FCC2F8AFB5D958BC920EDCAFBE')
)
foreach ($asset in $assets) {
 $path=Join-Path $runtime $asset[1]
 if (!(Test-Path $path)) {curl.exe -fLsS --retry 2 $asset[0] -o $path; if ($LASTEXITCODE) {throw 'Asset download failed'}}
 if ((Get-FileHash $path).Hash -ne $asset[2]) {throw "Checksum mismatch for $path"}
}
$prefix=$runtime.Replace('\','/')
$yaml=@"
expansion:
  uspto:
    - '$prefix/uspto_model.onnx'
    - '$prefix/uspto_templates.csv.gz'
stock:
  zinc: '$prefix/zinc_stock.hdf5'
"@
[System.IO.File]::WriteAllText((Join-Path $runtime 'routes.yml'),$yaml,(New-Object System.Text.UTF8Encoding($false)))
