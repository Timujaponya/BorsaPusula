# İlk çalıştırmada kurulumu yapar, sonra uygulamayı başlatır. Durdurmak için Ctrl+C.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Denetle($ad) { if ($LASTEXITCODE -ne 0) { throw "$ad başarısız oldu." } }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js 20.9 veya üstü gerekli: https://nodejs.org" }
$py = Join-Path $PSScriptRoot "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { py -3.12 -m venv backend\.venv; Denetle "Python 3.12 ortamı (https://www.python.org/downloads/)" }
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$isaret = "backend\.venv\.kuruldu"
if (-not (Test-Path $isaret) -or (Get-Item backend\requirements.txt).LastWriteTime -gt (Get-Item $isaret).LastWriteTime) {
  & $py -m pip install -q -r backend\requirements.txt; Denetle "Python paketleri"
  & $py -m playwright install chromium; Denetle "PDF motoru"
  Set-Content $isaret "tamam"
}
Push-Location frontend
if (-not (Test-Path node_modules)) { npm.cmd ci; Denetle "Web paketleri" }
npm.cmd run build; Denetle "Web derlemesi"
$arka = Start-Process $py -ArgumentList "-m uvicorn borsapusula.api.ana:app --app-dir ..\backend --port 8000" -NoNewWindow -PassThru
try {
  Write-Host "BorsaPusula hazır: http://127.0.0.1:3000"
  npm.cmd run start
} finally {
  if (-not $arka.HasExited) { Stop-Process -Id $arka.Id }
  Pop-Location
}
