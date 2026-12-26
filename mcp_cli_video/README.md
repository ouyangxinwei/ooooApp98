# 科普视频生成脚本：MCP 和 CLI 有什么区别

做法和 `sky_video` 相同：内置文案 → 插图 → edge-tts 配音 → 字幕 → FFmpeg 合成。与慢慢计划应用无关。

## 安装（Python 3.10 以上）

在 `mcp_cli_video` 目录中执行：

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 运行

```powershell
.\.venv\Scripts\python.exe make_video.py
```

输出在 `output/`：`mcp_cli.mp4`（1920×1080，字幕已烧录）、`subtitles.srt`、`script.json`。

常用选项和 `sky_video/README.md` 相同。`--images local` 不调用生图接口。
只有开场图尝试用 Pollinations 生成（带水印的底部会裁掉），其余插图在本地绘制。
配音需要联网，文案会发送给微软的在线语音服务。
