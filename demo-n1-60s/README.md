# demo-n1-60s · 日语 N1 语法 1 分钟短片

中文讲解 + 日语例句。每集只需要写一个 `content.json`，其余由脚本生成。

## 做新的一集

1. 复制 `episodes/yoginaku-sareru/content.json` 到 `episodes/<新名称>/content.json`，改内容（可以让 AI 写，发布前请懂日语的人确认）。
2. 在仓库根目录激活 `.venv` 后运行：

```powershell
python demo-n1-60s/build.py <新名称>
```

成片是 `episodes/<新名称>/final.mp4`（1920×1080，30fps）。同目录的 `index.html` 可以用浏览器打开预览画面（无声）。

## content.json 写法

- `slides[].cues[]`：一句旁白。`parts` 按顺序写 `{"zh": "..."}` 或 `{"ja": "..."}`，分别用中文、日语音色朗读，并自动成为字幕。
  - `read`：读音不对时，指定送去配音的文字（如写成假名），字幕不变。
  - `tr`：字幕第二行的翻译。
  - `pause`：这句之后停顿的秒数。
- `slides[].blocks[]`：画面内容。`cue` 表示从本页第几句开始出现（从 0 数起）。
  - `type`：`hero`、`chips`、`formula`、`example`、`pair`、`wrong`、`right`、`options`。
- 画面文字里，`{余儀|よぎ}` 是注音，`**文字**` 是强调。

## 说明

- 总时长由配音决定，不会截断；想接近 60 秒就增减文案。
- 配音按文案缓存在 `narration/`，改了哪句就只重新生成哪句（需联网）。
- 音色、字体、停顿时间在 `build.py` 顶部修改。
