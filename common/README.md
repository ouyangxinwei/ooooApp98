# common · 各个视频共用的脚本

| 文件 | 内容 |
|---|---|
| `video.py` | 配音（按文案缓存）、音频处理、轻音乐、无头浏览器、逐帧录制和合成 |
| `lesson.py` `lesson_content.py` `lesson_video.py` `lesson_post.py` `lesson.html` | 语法短片（日语 N1、英语 C1 共用）：生成单条、检查文案、拼成视频、社交媒体文字、画面模板。改 `lesson.html` 会让所有语法重做 |
| `app_demo.py` `app_stage.html` | 慢慢计划功能演示的录制模板，见下文 |
| `usage.py` | 从会话日志统计时间和 token |
| `COSTS.md` | 所有视频的开销记录 |

记录开销：`python common/usage.py --add "说明"`，统计最近一次提问以来的开销；跨多次提问时加 `--since 时间`。

改 `video.py` 不会让已完成的语法短片自动重做；想应用到旧集，运行 `python demo-n1-60s/build.py --force`。

`record()` 按“画面指纹”缓存截图（各视频目录的 `.cache/`，不入库，可随时删除）：只有变化的画面会重新截取，画面完全没变时只重新合成声音。页面的 `render(t)` 必须把所有影响画面的内容算进返回的指纹，否则会误用旧截图。

## 用 app_demo 做新的功能演示

1. 复制 `demo-planner-ics` 或 `demo-planner-ai` 目录，改 `demo.json` 和 `panels.html`，一般不用改脚本。
2. `python common/app_demo.py 目录 --check`：约 5 秒，走一遍全部操作并检查画面。
3. `python common/app_demo.py 目录 --still 9 25 46 --out 目录`：截取这几秒看效果。
4. `python common/app_demo.py 目录`：生成 `final.mp4`。首次约 2 分钟；没改画面约 11 秒；只改一处画面约 1 分钟。

先激活 `.venv`；`daily_weekly_planner` 仓库要放在本仓库旁边（或用 `--app` 指定），脚本只读取它。旁白改了文字才需要联网。

| demo.json 字段 | 作用 |
|---|---|
| `total` `today` | 片长（秒）；应用里固定使用的“今天” |
| `narration` | 旁白和开始时间，同时是字幕；上一句没说完会自动顺延 |
| `captions` | 左下角的短标语 |
| `steps` | 对应用的操作：`click` 点击、`fill` 填入（`$名称` 取 demo.json 的字段）、`zoom` 镜头、`ring` 框选 |
| `panels` | 说明画面的起止时间；`bar` 是标题栏文字，应用之外的画面要写明“示意” |
| `music` | 可选，`bar` 越小越轻快，`mood` 为 `calm` 或 `bright` |

- `target` 可写 CSS 选择器、`text=按钮文字` 或 `text^=按钮文字开头`。
- `panels.html` 放说明画面的样式和内容，`<!--OUTSIDE-->` 之后的画面盖住整个屏幕。`window.hooks` 可写 `prepare`（准备内容）、`seed`（写入演示数据）、`copied`（应用复制了文字）、`render(t)`（动画）、`verify`（返回结果核对出的问题）。
- 有意裁掉的长内容加 `data-crop`，检查时会跳过。

录制前的检查会指出第几秒有问题：按钮或框选区超出画面、点击时被说明画面挡住、镜头没停稳就进入下一步、文字放不下、字幕超过一行、应用里找不到目标。检查不了配音是否自然、画面是否好看；镜头特写时旁边的文字被裁掉属于正常，不会提示。
