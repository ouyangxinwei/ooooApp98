# 20-ai开发视频给客户演示 · 使用说明与制作流水线

> 用途：把“真实写出来的代码”录成售前演示视频。视频只用于让客户判断能力、决定是否委托开发；**源码不随视频交付**，正式成交后按合同交付代码。
> 本目录第一条样片：前端微需求「本地待办清单」，位于 `demo-todo-html/`。

---

## 一、这条样片里有什么

| 文件 / 目录 | 作用 |
|---|---|
| `demo-todo-html/todo.html` | 真实可运行源码：单文件 HTML/CSS/JS，双击离线打开；需求点直接写在页面顶部 |
| `demo-todo-html/todo-demo.mp4` | 14 秒帧合成版：6 张真实操作截图 + 字幕条 + 结束卡 |
| `demo-todo-html/todo-demo-continuous.mp4` | 30 秒连续录屏版：ffmpeg 桌面采集、裁剪到页面区域、含鼠标指针 |
| `demo-todo-html/final-with-voice.mp4` | **客户版成片**：30 秒连续画面 + 中文解说（edge-tts）+ 烧录双语字幕 |
| `demo-todo-html/build_video.py` | 帧合成 MP4 脚本（PIL 字幕条 + imageio 编码） |
| `demo-todo-html/frames/` | 帧合成版使用的 6 张真实操作截图 |
| `demo-todo-html/narration/build_voice.py` | 解说生成脚本：edge-tts 五句配音 + 时间轴对齐混成 30 秒音轨 |
| `demo-todo-html/narration/bilingual.ass` | 烧录用双语字幕（英文小字在上、中文大字在下，带描边样式） |
| `demo-todo-html/narration/bilingual.srt` | 同款纯文本双语字幕，可做可开关软字幕轨 |
| `demo-todo-html/narration/cues/` | 五句 TTS 配音片段 `c1.mp3`–`c5.mp3` |
| `demo-todo-html/README.md` | 样片目录说明与文件清单 |

另：上级目录中的 `organizer.py`、`prep_demo.py` 为 Python 文件整理脚本样片（第一批作品）。

---

## 二、怎么用（两个视角）

### 给客户看
1. 直接发送 `final-with-voice.mp4`（成片含解说和双语字幕）。
2. 提案里附一句对照说明：视频对应哪些需求点、实现方式、时长。
3. **不附源码**；客户确认合作后，再进入正式开发并按合同交付代码。

### 自己复现 / 做下一条样片
环境依赖（一次安装）：

```powershell
python -m pip install pillow imageio imageio-ffmpeg edge-tts
```

- 看源码：浏览器打开 `todo.html`，无网络、无后端依赖。
- 复现帧合成版：运行 `python build_video.py`（截图放在 `frames/`）。
- 复现连续录屏版：见下方命令清单第 3 步。
- 重做解说与成片：改 `narration/build_voice.py` 里的 `CUES` 文案和时间点，依次跑第 4、5 步。

---

## 三、制作流水线（六步）

| 步骤 | 做什么 | 主要工具 |
|---|---|---|
| 1. 需求拆解 | 把客户 JD 翻成 3–5 条可演示功能点，写进页面顶部 | AI 理解与归纳 |
| 2. 写真实代码 | 小而完整、离线可跑、每条功能点可独立演示 | AI 编写；运行零 AI |
| 3. 演示操作与录制 | 两种方式：① 关键状态截图（帧合成）；② ffmpeg 连续桌面录屏 | 浏览器工具 / ffmpeg `gdigrab` |
| 4. 解说配音 | 按时间轴写 5–6 句中文稿，edge-tts 分句生成并对齐 | `build_voice.py`（调用云端 TTS 模型） |
| 5. 双语字幕 | 中文主行 + 英文对照行；`ass` 烧录，`srt` 备用 | ffmpeg `ass` 滤镜 |
| 6. 合成与归档 | 画面 + 音轨 + 字幕合并；提交 GitHub 作品集 | ffmpeg 命令、git |

### 命令清单（Windows PowerShell，可直接改路径复用）

```powershell
# 3) 连续录屏（30 秒，裁剪到右侧页面区域）
$ff = python -c "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"
& $ff -y -f gdigrab -framerate 10 -draw_mouse 1 -i desktop -t 30 `
  -vf "crop=1382:1244:1178:148" `
  -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p -an todo-demo-continuous.mp4

# 4) 生成解说音轨（先改 narration/build_voice.py 的 CUES 文案与起始秒数；需联网）
python narration/build_voice.py

# 5+6) 解说音轨 + 双语字幕烧录，合成客户版成片
& $ff -y -i todo-demo-continuous.mp4 -i narration\voice-track.wav `
  -vf "ass=narration/bilingual.ass" `
  -map 0:v -map 1:a -c:v libx264 -crf 23 -pix_fmt yuv420p `
  -c:a aac -b:a 128k -shortest final-with-voice.mp4

# 6) 归档推送（仓库根目录执行）
git add -A
git commit -m "Add sample: <样片名>"
git push origin main
```

---

## 四、哪些靠 AI，哪些是脚本完成

**AI 一次性创作（沉淀后复用）**：选题与功能拆解、源码、解说稿、双语文案、字幕样式与时间初排、commit 信息。

**脚本/命令自动完成**：演示数据生成、截图/录屏、TTS 分句调用与时间对齐、字幕烧录、视频编码合并、git 提交推送。

**每次仍需 AI（或人工）判断**：
1. 读懂新需求并翻译成功能点；
2. 写/改新代码；
3. 编排演示操作顺序并执行；
4. 质检音画同步、字幕位置并微调时间点；
5. 客户提案话术与发布文案。

**混合项**：解说声音由 `edge-tts` 神经网络生成——流程是脚本跑的，声音本身是 AI 模型产物。

---

## 五、复用做样片 2 的步骤

1. 选同类小需求（建议：爬虫导出 CSV、Excel 自动报表、浏览器小工具）。
2. 复制本目录结构：`源码文件 + frames/ + narration/ + 两个构建脚本`。
3. AI 只做：新代码、新解说稿、新字幕文案；录制、TTS、合成、推送按第三节命令执行。
4. 发布前对照检查：功能点 ↔ 画面时间戳对照表、计数/结果真实变化、字幕无裁切、音画同步。

## 六、已知限制与改进方向

- 未安装 OBS；连续录屏为 ffmpeg `gdigrab` 桌面采集，鼠标为合成操作落点，轨迹不如真人自然。
- 帧合成版无鼠标移动过程，仅适合展示功能逻辑。
- TTS 为神经网络语音、接近自然但非真人；英文解说可把语音换成 `en-US-AriaNeural` 重跑 `build_voice.py`。
- 字幕位置在 `bilingual.ass` 的 `MarginV` 字段调整；音画同步微调 `build_voice.py` 的 `CUES` 起始秒数。
- 客户版优先烧录字幕版；另存 `srt` 软字幕轨可开关备用。
