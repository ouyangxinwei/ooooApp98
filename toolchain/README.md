# toolchain · 长片（5 分钟级）工具链

三个脚本把现有 30 秒流程扩展到任意时长：**自动排班配音 → 分段录制拼接 → 自动生成字幕 → ffmpeg 合成成片**。

## 文件清单

| 文件 | 职责 | 输入 | 输出 |
|---|---|---|---|
| `build_voice_v2.py` | edge-tts 分句生成中英配音；按每条音频实际时长自动排班 | `CUES` 文案列表 | `narration/voice-track-zh.wav`、`voice-track-en.wav`、`timeline.json` |
| `record_segments.ps1` | gdigrab 分段录屏（默认每段 75 秒）并 concat 拼接 | 参数：总时长/单段时长/窗口标题 | `recordings/segNN.mp4`、`recording-full.mp4`、`list.txt` |
| `focus_window.ps1` | 录制前把目标窗口最大化并置顶（TopMost）；本机 gdigrab 无 `title` 选项、不能按标题抓窗，用它保证目标画面在最前 | `-TitlePrefix` 窗口标题前缀 | 置顶最大化的目标窗口 |
| `gen_subtitles.py` | 由 `timeline.json` 自动生成字幕 | `timeline.json` | `subs/bilingual.ass`、`bilingual.srt`、`en.ass` |

## 依赖

```powershell
python -m pip install edge-tts imageio imageio-ffmpeg
```

ffmpeg 使用 `imageio-ffmpeg` 静态二进制，无需系统安装。

## 标准流程

```powershell
# 1) 改 build_voice_v2.py 里的 CUES（seg / zh / en 文案），然后生成双语音轨与时间轴
python build_voice_v2.py

# 2) 自动生成双语字幕（时间轴来自 timeline.json，无需手写秒数）
python gen_subtitles.py

# 3) 分段录制 5 分钟（300s / 每段 75s）；先把演示窗口置顶最大化
powershell -File focus_window.ps1 -TitlePrefix "Five-Minute"
powershell -File record_segments.ps1 -OutDir recordings -TotalSeconds 300 -SegmentSeconds 75
#   说明：本机无 pwsh，用 powershell -File 或直接 & 调用；录制期间不要切换窗口。

# 4) 合成中文客户版成片（英文版把音轨和字幕换成 en 对应文件）
$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"
& $ff -y -i recordings\recording-full.mp4 -i narration\voice-track-zh.wav `
  -vf "ass=subs/bilingual.ass" `
  -map 0:v -map 1:a -c:v libx264 -crf 26 -pix_fmt yuv420p `
  -c:a aac -b:a 128k -shortest final-zh.mp4
```

## 参数说明

### `build_voice_v2.py`
- `VOICES`：语言音色映射；可换 `ja-JP-NanamiNeural`、`en-US-JennyNeural` 等；
- `GAP`：句间停顿秒数，默认 0.8；
- `CUES[i] = {seg, zh, en}`：新样片只替换文案，排班自动完成；
- 已有 `cues/lang/c{i}.mp3` 会复用，不重复请求 TTS。

### `record_segments.ps1`
| 参数 | 默认 | 说明 |
|---|---|---|
| `-OutDir` | `recordings/` | 片段与拼接结果目录 |
| `-SegmentSeconds` | 75 | 单段秒数；失败只丢一段 |
| `-TotalSeconds` | 300 | 总秒数（5 分钟） |
| `-WindowTitle` | 空 | 预留参数；**本机 imageio 自带 ffmpeg 的 gdigrab 不支持 `title` 选项**，实际改用 `focus_window.ps1` 置顶目标窗口 |
| `-SkipConcat` | 关 | 只录片段不拼接 |

### `gen_subtitles.py`
- `STYLE_BLOCK` 集中管理字体、字号、`MarginV`；
- `bilingual.ass`：英小字在上 / 中文大字在下；`en.ass`：单行英文；`bilingual.srt`：软字幕备用。

## 复用约定

1. 新样片复制本目录结构；程序内容、CUES 文案、窗口标题是唯一需要改的部分；
2. `narration/*.wav` 母带体积大，不入库；`cues/*.mp3`、`timeline.json`、字幕文件可入库；
3. 长片编码用 `-crf 26` 控制体积；超过 50MB 的成片走 Release 或网盘链接；
4. 录制前关闭通知、固定窗口置顶、禁止休眠；每段结束抽一帧备查。

## 与短样片的关系

- `demo-todo-html/build_video.py`（帧合成）继续用于 15 秒内短片；
- 本工具链用于 1 分钟以上长片；两者共用 ffmpeg、edge-tts、字幕样式和 git 归档约定。
