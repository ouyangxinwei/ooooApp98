<#
mux.ps1 —— 语法片合成：60 秒画面 + 英文解说 + 大号双语字幕。
用法：powershell -File mux.ps1
#>
param([string]$InputFile = "recordings\headless-full.mp4")

$base = $PSScriptRoot
Set-Location $base
$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"
if (-not (Test-Path $InputFile)) { Write-Error "缺少画面文件: $InputFile"; exit 1 }

& $ff -y -hide_banner -loglevel error `
  -i $InputFile `
  -i "narration\voice-track-en.wav" `
  -vf "ass=subs/grammar.ass" `
  -map 0:v -map 1:a `
  -c:v libx264 -preset veryfast -crf 24 -pix_fmt yuv420p `
  -c:a aac -b:a 128k -t 60 final-en.mp4

if ($LASTEXITCODE -eq 0) { Write-Output "OK: final-en.mp4" } else { Write-Error "mux failed"; exit 1 }
