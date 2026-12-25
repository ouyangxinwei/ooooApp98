# 样片：demo-todo-html · 本地待办清单 Todo List

## 定位

复刻 Upwork/Fiverr 上常见的前端微需求：**纯前端、离线可用、无需后端的待办清单**。
本片用于售前能力展示（作品集 / 提案附件），视频不交付源码；正式成交后按合同交付代码。

## 复刻的客户需求（页面顶部直接展示）

1. 输入任务，回车或点按钮添加；
2. 自动统计待办条数；
3. 每条可单独删除，计数同步更新；
4. 一键清空列表。

## 文件说明

| 文件 | 作用 |
|---|---|
| `todo.html` | 真实可运行源码：单文件 HTML/CSS/JS，双击即可离线打开 |
| `todo-demo.mp4` | 约 14 秒演示片：6 段真实操作状态帧 + 字幕条 + 结束卡 |
| `todo-demo-continuous.mp4` | 约 30 秒连续桌面录屏：ffmpeg 裁剪至页面区域、含鼠标指针、无字幕条 |
| `final-with-voice.mp4` | 30 秒成片：中文解说（edge-tts）+ 烧录双语字幕（英上中下）+ 连续录屏画面 |
| `final-en.mp4` | 30 秒英文版成片：en-US-AriaNeural 解说 + 英文字幕烧录 + 同一画面 |
| `narration/` | 解说构建脚本（中/英两套）、双语 ASS/SRT 字幕、五句 TTS 配音片段 |
| `build_video.py` | 帧合成 MP4 的脚本，后续样片可复用 |
| `frames/` | 视频使用的 6 张真实操作截图 |

## 运行方式

直接用浏览器打开 `todo.html`；无任何依赖、无网络请求、无后端。

## 版本说明

`todo-demo.mp4` 为**真实操作状态帧合成片**：每一帧都是页面在浏览器中实际操作后的截图（添加、删除、清空均真实生效），帧间配字幕条；与原生连续录屏（含鼠标移动过程）有质感差异。

`todo-demo-continuous.mp4` 为 **ffmpeg 桌面连续录屏**（30 秒、10fps、裁剪到页面区域、保留鼠标指针、无字幕条），操作序列：添加 3 条 → 删除 1 条 → 一键清空，状态计数全程真实变化。

`final-with-voice.mp4` 为**客户版成片**：画面沿用连续录屏；音轨由 `narration/build_voice.py` 用 edge-tts（zh-CN-XiaoxiaoNeural）生成五句中文解说并按时间轴对齐；字幕由 `narration/bilingual.ass` 烧录（英文小字在上、中文大字在下），`bilingual.srt` 为同款纯文本字幕备用。

`final-en.mp4` 为**英文版成片**：`narration/build_voice_en.py` 用 `en-US-AriaNeural` 生成英文解说，`narration/bilingual-en.ass` 烧录单行英文字幕；切换语言只需改 `VOICE` 变量、文案与字幕文件，合成命令不变。
