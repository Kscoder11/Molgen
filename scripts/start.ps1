param([int]$ApiPort=8000,[int]$WebPort=3000)
$ErrorActionPreference='Stop'
$base=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$logs=Join-Path $base '.runtime/logs'
New-Item -ItemType Directory -Force $logs | Out-Null
if ($ApiPort -ne 8000) {throw "Build frontend with API_ORIGIN for a custom backend port, then run its services independently."}
function Start-ServiceProcess($name,$exe,$serviceArgs,$work,$port) {
 if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {throw "Port $port is occupied."}
 $proc=Start-Process -WindowStyle Hidden -FilePath $exe -ArgumentList $serviceArgs -WorkingDirectory $work -RedirectStandardOutput (Join-Path $logs "$name.out.log") -RedirectStandardError (Join-Path $logs "$name.err.log") -PassThru
 Write-Output "$name process $($proc.Id) on port $port"
}
Start-ServiceProcess 'backend' (Join-Path $base '.venv/Scripts/python.exe') @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port',"$ApiPort") (Join-Path $base 'backend') $ApiPort
Start-ServiceProcess 'frontend' (Get-Command node.exe).Source @('node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p',"$WebPort") (Join-Path $base 'frontend') $WebPort
