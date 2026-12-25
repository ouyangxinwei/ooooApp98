<#
record_segments.ps1 —— 长片分段录屏 + concat 拼接。

用法（在 toolchain 目录或任意位置调用）：
  pwsh -File record_segments.ps1 -TotalSeconds 300 -SegmentSeconds 75
  pwsh -File record_segments.ps1 -TotalSeconds 300 -WindowTitle "待办清单"

参数：
  -OutDir           片段与拼接结果目录，默认 recordings/
  -SegmentSeconds  单段时长（秒），默认 75；失败只丢一段
  -TotalSeconds     总时长（秒），默认 300（5 分钟）
  -WindowTitle      填窗口标题则用 gdigrab title= 只录该窗口；留空录整个桌面
  -SkipConcat       只录片段，不拼接

说明：ffmpeg 路径取自 imageio_ffmpeg 静态二进制，无需系统安装 ffmpeg。
#>
param(
    [string]$OutDir = (Join-Path $PSScriptRoot "recordings"),
    [int]$SegmentSeconds = 75,
    [int]$TotalSeconds = 300,
    # 注意：本机 imageio_ffmpeg 的 gdigrab 不支持 title 选项；单窗口采集请先用 focus_window.ps1 置顶。
  [string]$WindowTitle = "",
    [switch]$SkipConcat
)

$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"
if (-not $ff) { Write-Error "未找到 imageio_ffmpeg，请先 pip install imageio imageio-ffmpeg"; exit 1 }

New-Item -ItemType Directory -Force $OutDir | Out-Null
$segments = @()
$index = 1
$remaining = $TotalSeconds

while ($remaining -gt 0) {
    $dur = [Math]::Min($SegmentSeconds, $remaining)
    $file = Join-Path $OutDir ("seg{0:D2}.mp4" -f $index)

    $args = @("-hide_banner", "-loglevel", "error", "-y",
              "-f", "gdigrab", "-framerate", "10")
    if ($WindowTitle -ne "") { $args += @("-title", $WindowTitle) }
    $args += @("-i", "desktop", "-t", $dur,
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
               "-pix_fmt", "yuv420p", "-an", $file)

    & $ff @args
    if ($LASTEXITCODE -ne 0) { Write-Error "第 $index 段录制失败"; exit 1 }

    $segments += $file
    Write-Output ("seg{0:D2} done ({1}s)" -f $index, $dur)
    $remaining -= $dur
    $index++
}

$list = Join-Path $OutDir "list.txt"
$lines = $segments | ForEach-Object { "file '" + ($_ -replace "'", "'\''") + "'" }
[IO.File]::WriteAllLines($list, $lines, (New-Object System.Text.UTF8Encoding($false)))

if (-not $SkipConcat) {
    $merged = Join-Path $OutDir "recording-full.mp4"
    & $ff -hide_banner -loglevel error -y -f concat -safe 0 -i $list -c copy $merged
    if ($LASTEXITCODE -eq 0) { Write-Output "merged: $merged" }
    else { Write-Warning "concat -c copy 失败，改用重编码：ffmpeg -f concat -safe 0 -i list.txt -c:v libx264 -crf 26 recording-full.mp4" }
}

Write-Output ("segments: {0}" -f $segments.Count)
