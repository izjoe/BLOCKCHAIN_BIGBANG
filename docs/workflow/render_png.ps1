# Sinh lại sơ đồ và xuất PNG độ phân giải 2x (dùng Edge headless có sẵn trên Windows).
# Chạy trong thư mục workflow:   ./render_png.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
python "$here/generate_workflow.py"

$svg = Join-Path $here "workflow.svg"
[xml]$x = Get-Content $svg -Encoding UTF8
$w = [int]$x.svg.width; $h = [int]$x.svg.height

$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
if (-not (Test-Path $edge)) { $edge = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" }

$png = Join-Path $here "workflow.png"
& $edge --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 `
  "--window-size=$w,$h" "--screenshot=$png" ("file:///" + ($svg -replace '\\', '/')) | Out-Null
Start-Sleep -Milliseconds 500
Write-Host "PNG: $png ($($w*2)x$($h*2))"
