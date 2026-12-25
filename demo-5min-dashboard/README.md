# demo-5min-dashboard · 300 秒长片测试样片

用长片工具链产出的第一个 5 分钟（300 秒）测试样片：离线单文件多功能面板 + 自动演示引擎，验证“真实程序 → 自动排班配音 → 画面采集 → 自动字幕 → 合成成片”全流程。

## 程序内容（10 个真实功能模块，每模块约 30 秒）

1. 开场概览（功能清单逐条打勾）
2. 待办清单（添加 / 删除 / 清空 / 计数）
3. 计数器（加 / 减 / 重置）
4. 便签笔记（多行输入 / 保存列表 / 计数）
5. 简易计算器（四则运算 / 历史计数）
6. 知识小测验（三题自动判分累计得分）
7. 数据柱状图（六柱重排 / 合计）
8. 偏好设置（深浅主题 / 两个开关 / 变更日志）
9. 导出 CSV（状态汇总文本 / 行数与字符数）
10. 总结面板（关键指标卡片 / 完成横幅）

所有交互都由真实函数驱动；`setInterval` 只按时间调用这些函数，不绘制假画面。

## 文件结构

```
demo-5min-dashboard/
├─ index.html                  # 演示程序本体（离线单文件，无外部依赖）
├─ README.md
└─ pipeline/
   ├─ build_voice_v2.py        # 20 条中英解说自动排班 -> timeline.json + 双音轨
   ├─ gen_subtitles.py         # timeline.json -> bilingual.ass / bilingual.srt / en.ass
   ├─ record_headless.py       # CDP 无头采集页面画面（不依赖桌面前台窗口）
   ├─ mux.ps1                  # 画面 + 音轨 + 字幕 -> final-zh.mp4
   ├─ timeline.json            # 自动排班时间轴（20 条，解说覆盖约 292s，音轨补齐 300s）
   ├─ narration/               # cues mp3 入库；wav 母带不入库
   ├─ subs/                    # 烧录字幕
   └─ recordings/              # 画面产物（不入库）
```

## 复现步骤

```powershell
cd demo-5min-dashboard\pipeline
python build_voice_v2.py          # 1) 中英配音 + timeline.json（需联网取 edge-tts）
python gen_subtitles.py            # 2) 自动生成字幕
python record_headless.py --seconds 300 --out recordings\headless-full.mp4   # 3) 无头采集 300s
powershell -File mux.ps1 zh       # 4) 合成中文成片；mux.ps1 en 出英文版
```

## 画面采集方式说明（重要）

- 本机静态 ffmpeg 的 `gdigrab` 不支持 `title` 按窗口抓屏，且桌面前台常被其他窗口占用，直接桌面录制会录到无关画面；
- 因此 `record_headless.py` 用 Chrome DevTools Protocol 的 `Page.startScreencast` 在无头实例里采集页面画面，输出无音频 mp4，再由 `mux.ps1` 叠加配音和烧录字幕；
- 依赖：`pip install websocket-client imageio imageio-ffmpeg pillow`；本机已装 Chrome。

## 测试结论与边界

- 工具链能力：300 秒排班配音、CDP 画面采集、分段备用录屏、双语烧录字幕、AAC 合成均跑通；音轨补齐到 300 秒。
- 本样片为功能验证：解说条目按配音时长排班，页面阶段按 30 秒切换，二者不逐帧对齐；正式接单样片需按真实程序操作节奏重写 `CUES` 与阶段时长。
- 无头采集只含页面本身，不带浏览器外框与系统通知，更适合作品集样片。
- 合规边界不变：样片只展示能力与交互效果，不附带源码；客户签合同付款后再交付正式代码。
