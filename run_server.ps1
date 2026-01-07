param(
  [int]$Port = 8080,
  [int]$RestartDelaySeconds = 5
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$app = Join-Path $root 'app.py'

function Resolve-Python {
  $venvPy = Join-Path $root '.venv\\Scripts\\python.exe'
  if(Test-Path $venvPy){ return $venvPy }
  $candidates = @('py -3.11','py -3','py','python')
  foreach($cmd in $candidates){
    try {
      $null = Invoke-Expression "$cmd --version" 2>$null
      return $cmd
    } catch {}
  }
  throw "ไม่พบ Python (ต้องมี Python 3.11+ หรือสร้าง .venv)"
}

$pythonCmd = Resolve-Python
Write-Host "[run_server.ps1] Serving $app ผ่าน $pythonCmd" -ForegroundColor Cyan
Write-Host "[run_server.ps1] เปิดที่ http://localhost:$Port (กด Ctrl+C เพื่อหยุด)"
$env:PORT = $Port
$env:FLASK_DEBUG = '0'
$env:FLASK_ENV = 'production'

while($true){
  try{
    if($pythonCmd -match '^py( |$)'){
      & cmd /c "$pythonCmd `"$app`""
    } else {
      & $pythonCmd $app
    }
    $code = $LASTEXITCODE
  } catch {
    $code = 1
    Write-Host "[run_server.ps1] เกิดข้อผิดพลาด: $($_.Exception.Message)" -ForegroundColor Red
  }
  if($code -eq 0){
    Write-Host "[run_server.ps1] เซิร์ฟเวอร์หยุดทำงานตามปกติ" -ForegroundColor Green
    break
  }
  Write-Host "[run_server.ps1] เซิร์ฟเวอร์ปิดด้วยโค้ด $code. จะลองใหม่ใน $RestartDelaySeconds วินาที" -ForegroundColor Yellow
  Start-Sleep -Seconds $RestartDelaySeconds
}
