# demo-grammar-60s · 60 秒 C1 语法讲解片（Third Conditional · 第三条件句）

用途：语言学习样片，不是客户交付演示；无“成交后交源码”类话术。流程复用长片工具链，时长压缩到 60 秒，双语字幕加大。

## 内容结构（6 张幻灯片，每张约 10 秒）

1. 主题引入：第三条件句 = 过去假想情况
2. 结构：If + had + 过去分词；would/could/might + have + 过去分词
3. 用法：与过去事实相反的假想结果
4. 三个例句（含中文对照）
5. 常见错误：`if I would have known` ✗ → `if I had known` ✓
6. 小练习：`if she had taken the job, she would have moved to Osaka.`

## 文件结构

```
demo-grammar-60s/
├─ index.html               # 6 页幻灯片自动播放（离线单文件）
└─ pipeline/
   ├─ build_voice.py        # 6 条英文解说 -> timeline.json + voice-track-en.wav（60s 补齐）
   ├─ gen_subtitles.py      # timeline.json -> subs/grammar.ass（EnBig 42 / ZhMid 26）+ grammar.srt
   ├─ record_headless.py    # CDP 无头采集页面（复用自长片工具链）
   ├─ mux.ps1               # 画面 + 英文音轨 + 大字幕 -> final-en.mp4
   ├─ timeline.json
   ├─ narration/c*.mp3      # 英文分句；wav 母带不入库
   └─ subs/
```

## 复现步骤

```powershell
cd demo-grammar-60s\pipeline
python build_voice.py
python gen_subtitles.py
python record_headless.py --seconds 60 --url "file:///.../demo-grammar-60s/index.html" --out recordings\headless-full.mp4
powershell -File mux.ps1
```

## 字幕规格（比 5 分钟样片加大）

- 英文 EnBig：Arial 42 号、粗体、白色，底部主字幕
- 中文 ZhMid：Microsoft YaHei 26 号，英文上方对照
- 画布 2544×1360，烧录进画面；另附 `grammar.srt` 软字幕备用

## 已知取舍

- 解说按配音时长排班，幻灯片按 10 秒匀速切换，二者为粗略对应；正式课片需按 CUES 实际时间改 `index.html` 的切换间隔。
- 旁白为英文 Aria 女声；中文只出现在字幕，未做中文配音轨。
