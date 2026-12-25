<#
mux.ps1 —— 三分钟动画合成：拼接 Ken Burns 分段画面 + 英文解说轨 + 大号双语字幕。
前置：build_voice.py、gen_subtitles.py、build_segments.py 已跑完。
用法：powershell -File mux.ps1
#>
param([double]$Total = 180.0)

$base = $PSScriptRoot
Set-Location $base
$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"

if (-not (Test-Path "segments\list.txt")) { Write-Error "缺少 segments\list.txt，先跑 build_segments.py"; exit 1 }
if (-not (Test-Path "narration\voice-track-en.wav")) { Write-Error "缺少 narration\voice-track-en.wav"; exit 1 }
if (-not (Test-Path "subs\day.ass")) { Write-Error "缺少 subs\day.ass"; exit 1 }

& $ff -y -hide_banner -loglevel error `
  -f concat -safe 0 -i "segments\list.txt" `
  -i "narration\voice-track-en.wav" `
  -vf "ass=subs/day.ass" `
  -map 0:v -map 1:a `
  -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p `
  -c:a aac -b:a 128k -t $Total final-en.mp4

if ($LASTEXITCODE -eq 0) { Write-Output "OK: final-en.mp4 ($Total s)" } else { Write-Error "mux failed"; exit 1 }
