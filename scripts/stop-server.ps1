$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $projectRoot ".app.pid"

if (-not (Test-Path $pidFile)) {
  Write-Output "未发现 PID 文件，服务可能未启动。"
  exit 0
}

$pidText = (Get-Content $pidFile -Raw).Trim()
if (-not $pidText) {
  Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
  Write-Output "PID 文件为空，已清理。"
  exit 0
}

$proc = Get-Process -Id $pidText -ErrorAction SilentlyContinue
if (-not $proc) {
  Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
  Write-Output "进程不存在，已清理 PID 文件。"
  exit 0
}

Stop-Process -Id $pidText -Force
Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
Write-Output "服务已停止，PID=$pidText"
