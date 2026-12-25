<#
mux.ps1 —— 把画面、配音音轨、烧录字幕合成最终成片。
用法：
  powershell -File mux.ps1                 # 中文解说 + 双语字幕 final-zh.mp4
  powershell -File mux.ps1 en              # 英文解说 + 英文字幕 final-en.mp4
  powershell -File mux.ps1 zh -InputFile recordings\headless-full.mp4
#>
param(
  [string]$Lang = "zh",
  [string]$InputFile = "recordings\headless-full.mp4"
)

$base = $PSScriptRoot
Set-Location $base
$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"
$sub = if ($Lang -eq "en") { "subs/en.ass" } else { "subs/bilingual.ass" }
$out = "final-$Lang.mp4"

if (-not (Test-Path $InputFile)) { Write-Error "缺少画面文件: $InputFile"; exit 1 }

& $ff -y -hide_banner -loglevel error `
  -i $InputFile `
  -i "narration\voice-track-$Lang.wav" `
  -vf "ass=$sub" `
  -map 0:v -map 1:a `
  -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p `
  -c:a aac -b:a 128k -t 300 $out

if ($LASTEXITCODE -eq 0) { Write-Output "OK: $out" } else { Write-Error "mux failed"; exit 1 }
