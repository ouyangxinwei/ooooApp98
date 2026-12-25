# demo-day-3min —— 三分钟动画《My Ordinary Day / 我的平凡一天》

扁平插画分镜 + Ken Burns 缓慢推拉，英文旁白（`en-US-AriaNeural`），大号中英双语字幕；180 秒，16 场。
故事蓝本：在东京的一天 —— 写代码为主线，穿插日语 / 英语 / 德语 / 俄语学习与规律作息。

## 目录结构

```
demo-day-3min/
├── storyboard.md            # 16 场分镜脚本（画面 + 英文旁白 + 中文对照）
├── images/scene01.png … 16.png   # 统一风格插画分镜（角色与配色固定）
├── README.md
└── pipeline/
    ├── build_voice.py       # 16 条英文 TTS 自动排班 → timeline.json + voice-track-en.wav
    ├── gen_subtitles.py     # timeline.json → subs/day.ass（EnBig 42 / ZhMid 26）+ day.srt
    ├── build_segments.py    # 插画按排班时间做推拉淡入淡出 → segments/segXX.mp4
    ├── mux.ps1              # 拼接画面 + 音轨 + 烧录字幕 → final-en.mp4
    ├── timeline.json
    ├── narration/c1.mp3 … c16.mp3
    └── subs/day.ass / day.srt
```

## 复现步骤

1. `python pipeline/build_voice.py`（联网合成 TTS；重复运行复用已有 mp3）
2. `python pipeline/gen_subtitles.py`
3. 确认 `images/` 下 16 张插画齐全后 `python pipeline/build_segments.py`
4. `powershell -File pipeline/mux.ps1`
5. 产物：`pipeline/final-en.mp4`（180 秒，1920×1080，H.264 + AAC）

## 规格与约定

- 画面 1920×1080；字幕样式 `EnBig` Arial 42 Bold、`ZhMid` 微软雅黑 26，底部安全区排布
- 每场时长 = 下一条解说开始时间 − 当前开始时间；最后一场补齐 180 秒，画面节奏跟随配音排班
- 不入库：`segments/` 中间分段、`narration/*.wav` 母带、`checkframes/` 验证帧；入库：脚本、mp3、时间轴、字幕、插画、成片 mp4

## 修改一个新主题

只改两处：`storyboard.md` 与 `build_voice.py` 的 `CUES`；插画按场景重生成；其余脚本不变。
