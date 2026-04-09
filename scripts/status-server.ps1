$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pidFile = Join-Path $projectRoot ".app.pid"

if (-not (Test-Path $pidFile)) {
  Write-Output "状态: 未运行"
  exit 0
}

$pidText = (Get-Content $pidFile -Raw).Trim()
if (-not $pidText) {
  Write-Output "状态: 未运行（PID 文件无效）"
  exit 0
}

$proc = Get-Process -Id $pidText -ErrorAction SilentlyContinue
if ($proc) {
  Write-Output "状态: 运行中 (PID=$pidText)"
  Write-Output "地址: http://127.0.0.1:5050"
} else {
  Write-Output "状态: 未运行（进程不存在）"
}
