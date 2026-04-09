param(
  [int]$Port = 5050,
  [string]$PythonExe = "C:\Users\NINGMEI\AppData\Local\Programs\Python\Python315\python.exe"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $projectRoot ".app.pid"
$outLog = Join-Path $projectRoot "run.out.log"
$errLog = Join-Path $projectRoot "run.err.log"

if (Test-Path $pidFile) {
  $oldPid = (Get-Content $pidFile -Raw).Trim()
  if ($oldPid) {
    $oldProc = Get-Process -Id $oldPid -ErrorAction SilentlyContinue
    if ($oldProc) {
      Write-Output "服务已在运行，PID=$oldPid，地址=http://127.0.0.1:$Port"
      exit 0
    }
  }
  Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
}

if (-not (Test-Path $PythonExe)) {
  Write-Error "Python 不存在: $PythonExe"
}

$proc = Start-Process -FilePath $PythonExe `
  -ArgumentList "app\app.py" `
  -WorkingDirectory $projectRoot `
  -RedirectStandardOutput $outLog `
  -RedirectStandardError $errLog `
  -PassThru

$proc.Id | Set-Content -Path $pidFile -Encoding ASCII

Write-Output "已后台启动，PID=$($proc.Id)"
Write-Output "访问地址: http://127.0.0.1:$Port"
Write-Output "日志文件: $outLog, $errLog"
