# 三分钟动画《My Ordinary Day / 我的平凡一天》分镜脚本

- 时长：180 秒（3:00），16 场；扁平插画 + Ken Burns 缓慢推拉 + 首尾淡入淡出
- 旁白：英文 `en-US-AriaNeural`；字幕：英文主字幕 36 号粗体（自动换行两行内）+ 中文对照 26 号
- 蓝本：在东京的一天 —— 写代码为主线，穿插日语 / 英语 / 德语 / 俄语学习与规律作息
- 场次边界来自 `pipeline/timeline.json`：第 i 场从第 i 条解说开始，到下一条开始为止；S16 补齐 180 秒（含安静尾段）

## 角色与视觉设定

- 主角：年轻东亚上班族，黑色短发，浅海军蓝连帽衫，深色长裤，圆角简笔造型
- 配色：米色底 `#F5EBDD`、青蓝 `#3E7C8C`、暖橙 `#E8A06A`、藏蓝 `#2E3A59`；柔和阴影；插画内不写可读文字
- 画幅：1920×1080（16:9）；字幕固定底部安全区

## 分场表（时间轴 = 画面段边界）

| # | 时间段 | 画面场景 | 英文旁白（en） | 中文对照（zh） |
|---|---|---|---|---|
| S1 | 00:00–00:10.7 | 清晨卧室，晨光透过百叶窗，主角伸懒腰，闹钟 | It's six forty in the morning. My day begins in a small Tokyo apartment, soft light through the window, and the city still quiet outside the shutters. | 清晨六点四十，一天从东京小公寓开始，晨光透进窗板，街上还很安静。 |
| S2 | 00:10.7–00:19.3 | 洗漱台旁整理床铺、叠毯子 | After stretches and a quick wash, I make the bed, fold the blanket, and prepare for the small routine that keeps the whole day steady. | 舒展洗漱后整理床铺、叠好毯子，用固定的小仪式稳住一整天。 |
| S3 | 00:19.3–00:28.6 | 小餐桌：吐司、咖啡、手写笔记 | Breakfast is simple but steady: toast, hot coffee, and a few handwritten notes for the day, while morning light reaches the small table. | 早餐简单而固定：吐司、热咖啡，在小桌边手写当天几条笔记。 |
| S4 | 00:28.6–00:40.0 | 通勤列车，手机语言卡片，窗外樱花街景 | On the train, I use spare minutes for language cards. Today's focus: Japanese phrases I can reuse in shops, stations, and casual small talk. | 通勤列车上用碎片时间刷语言卡片，重点是商店、车站和闲聊里能直接用的日语。 |
| S5 | 00:40.0–00:49.7 | 工位双屏：代码编辑器 + 笔记，绿植马克杯 | By nine I am at the desk, two monitors open, code editor on one side and notes on the other, with a plant and a mug keeping the corner calm. | 九点前坐到工位：双屏打开，代码与笔记并排，一盆绿植和马克杯让角落安静下来。 |
| S6 | 00:49.7–00:59.6 | 深度编码：便签、流程图、水杯，手机静音扣放 | The morning deep-work block is for focused coding: one task at a time, phone silent, sticky notes tracking progress and marking the next step. | 上午深度工作时间专注编码：一次一件事，手机静音，便签记录进度并标出下一步。 |
| S7 | 00:59.6–01:10.0 | 日语学习：假名卡片、例句本、手机录音 | A short study break keeps Japanese alive: hiragana notes, example sentences read aloud, and a short self-recording to check my pronunciation. | 短暂学习间隙巩固日语：假名笔记、大声朗读例句，再录一小段核对发音。 |
| S8 | 01:10.0–01:20.4 | 公园樱花树下吃便当，复习英语卡片 | Lunch is a bento at the park under the cherry tree. Between bites I review English flashcards, look up new words, and let the walk reset my eyes. | 在公园樱花树下吃便当，间隙复习英语卡片、查新词，走几步让眼睛休息。 |
| S9 | 01:20.4–01:29.7 | 下午白板设计：流程图、便签、日历 | The afternoon design session uses a whiteboard of sketches and flow diagrams; the calendar protects the next block from meeting overload. | 下午是设计时段：白板上的草图与流程图；日历为下一个深度时段挡住过多会议。 |
| S10 | 01:29.7–01:39.7 | 英语播客：耳机、波形、笔记本 | English listening practice follows: a twenty-minute podcast with headphones on, key sentences written down, new phrasal verbs saved in a notebook. | 接着是英语听力：戴耳机听二十分钟播客，记下关键句，把新短语动词收进笔记。 |
| S11 | 01:39.7–01:49.5 | 德语 + 俄语教材，彩色标签，卡片堆 | Then I rotate to German and Russian: short textbook units, colored sticky tabs on hard pages, and small daily streaks that never break. | 然后轮换德语和俄语：短小课文单元、难点页贴彩色标签，保持每天不断的小连续记录。 |
| S12 | 01:49.5–02:00.2 | 傍晚街区：售货机、灯笼、晚霞散步 | At sunset I take a short neighborhood walk. Vending machines glow, lanterns flicker, and the ordinary streets of Tokyo feel unusually calm. | 日落时分在街区散步：自动售货机亮着光，灯笼轻轻晃动，平常的东京街道格外安静。 |
| S13 | 02:00.2–02:10.3 | 家中厨房：米饭、味噌汤、蔬菜 | Dinner at home is light: rice, miso soup, and seasonal vegetables. Cooking with my hands gives the mind a real break from screens. | 在家晚餐清淡：米饭、味噌汤与时令蔬菜；动手做饭让大脑真正离开屏幕。 |
| S14 | 02:10.3–02:20.7 | 晚间书桌：日记、明日三要事、四语笔记本 | Evening review closes the loop: one journal page, tomorrow's three priorities, and four notebooks for Japanese, English, German, and Russian. | 晚间复盘收尾：一页日记、明天三件要事，日英德俄四个笔记本排成一排。 |
| S15 | 02:20.7–02:31.6 | 沙发暖灯下读书，茶饮，窗外夜景 | Before sleep, a few pages of reading in warm lamplight. No notifications, no scrolling, just a book, a quiet room, and slow rest. | 睡前在暖灯下读几页书：不看通知、不刷手机，只有一本书、一间安静的屋子。 |
| S16 | 02:31.6–03:00.0 | 入睡，窗外东京天际线与月亮（含安静收尾） | The lights go out over the Tokyo skyline. It was a small, steady day: some code, some language practice, enough rest, worth recording. | 东京天际线的灯一盏盏暗下。平凡稳定的一天：写代码、练语言、休息足，值得记录。 |

## 制作流水线

1. `pipeline/build_voice.py`：16 条英文 TTS 自动排班 → `narration/c*.mp3`、`timeline.json`、`narration/voice-track-en.wav`（spoken_until≈161.9s，补齐 180s）
2. `pipeline/gen_subtitles.py`：时间轴 → `subs/day.ass`（EnBig 36 / ZhMid 26，WrapStyle 0 自动换行）+ `subs/day.srt`
3. `pipeline/build_segments.py`：每张插画按排班时间做 Ken Burns 推拉淡入淡出 → `pipeline/segments/segXX.mp4`
4. `pipeline/mux.ps1`：拼接画面 + 混音轨 + 烧录字幕 → `pipeline/final-en.mp4`（180 秒，1920×1080，H.264 + AAC）

## 复用与修改

- 换新主题：改 `build_voice.py` 的 `CUES` 与 `images/` 插画；脚本其余不变
- 改时长：改 `TOTAL`；改风格：替换 `images/` 时保持 16:9 与角色描述一致
