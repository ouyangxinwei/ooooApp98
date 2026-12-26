# 科普视频生成脚本：天空为什么是蓝色的

与慢慢计划应用无关的独立小工具。

## 安装（Python 3.10 以上）

在 `sky_video` 目录中执行：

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

输出在 `output/`：`sky_blue.mp4`（1920×1080，字幕已烧录）、`subtitles.srt`、`script.json`。

## 常用选项

| 选项 | 作用 |
|---|---|
| `--images local` | 不调用生图接口，全部本地绘制 |
| `--script output\script.json` | 修改文案后重新生成（建议先复制一份再改） |
| `--llm <模型名>` | 用本地 Ollama 写文案，配合 `--topic` 可换主题 |
| `--voice zh-CN-YunxiNeural` | 换成男声 |
| `--rate +10%` | 调整语速 |

## 用到的方案

| 环节 | 方案 | 说明 |
|---|---|---|
| 文案 | 内置文案，或本地 Ollama | 大模型生成的内容请人工核对 |
| 配图 | Pillow 本地绘制 + Pollinations | 原理示意图固定本地绘制，避免 AI 画错；只有风景场景调用 AI |
| 配音 | edge-tts | 免费但需联网，文案会发送给微软的在线语音服务，并非离线开源模型 |
| 合成 | Pillow 逐帧渲染 + FFmpeg 编码 | 画面静止，字幕烧录 |

Pollinations 匿名访问有限制，图片带水印；脚本会裁掉 AI 图底部 8% 再放大铺满。2026-12-26 实测有一次返回 `402 Payment Required`，之后重跑又成功了；
失败时脚本自动改用本地插图。想要结果稳定，请用 `--images local`。
公开发布前请确认各服务的使用条款。
