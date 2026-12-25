# demo-n1-60s · 日语 N1 语法短片

中文讲解 + 日语例句。每条语法只写一个 `content.json`，其余由脚本生成；每 5 条再拼成一个约 5 分钟的视频。

## 做一个视频（5 条语法）

1. 在 [catalog.json](catalog.json) 里找到视频编号对应的 5 条语法（共 14 个视频、70 条）。
2. 按下文写好每条的 `episodes/<name>/content.json`。`source` 是[题库](https://github.com/ouyangxinwei/ooooWiki/tree/main/jlpt-n1-video-bank)里的原编号，接续、释义和例句可以参考。
3. 运行：

```powershell
python demo-n1-60s/assemble.py 1 --check   # 只检查文案和排版，几秒钟
python demo-n1-60s/assemble.py 1           # 生成视频 01，没做好的语法会先生成
```

成片是 `videos/n1-01/n1-01.mp4`，同目录的 `chapters.txt` 是每条语法的开始时间。片头由脚本自动生成。

`python demo-n1-60s/post.py 1` 把视频里的文字整理成适合发社交媒体的 `n1-01.md`，并显示字数。

编排原则：

- 每个视频从简单讲到较难，“较难”最多一条；易混淆的语法尽量前后挨着。
- 总长约 4 分半到 6 分钟，不强求正好 5 分钟。
- 单条参考时长：简单 45～60 秒，中等 60～75 秒，较难（两种用法）90～120 秒。
- 文案里不写“第几条”，这样单条也能另外当短视频发；第一句统一为 `N1语法：[...]`。
- 小练习的正确答案不要总是同一个选项。

## 只做单条语法

1. 按[命名规约](#命名规约)新建 `episodes/<名称>/content.json`，写法参照下文和 `episodes/yoginaku-sareru/content.json`。可以让 AI 写，发布前请懂日语的人确认内容和读音。
2. 激活 `.venv` 后生成：

```powershell
python demo-n1-60s/build.py            # 生成所有新增或改过的集
python demo-n1-60s/build.py --check    # 只检查文案和排版，几秒钟
python demo-n1-60s/build.py --force    # 全部重新生成
```

3. 把开销记到 [COSTS.md](../common/COSTS.md)：`python common/usage.py --add "第 N 集 xxx"`（统计最近一次提问以来的开销；一次做多集就合记一行）。

成片是 `episodes/<名称>/<名称>.mp4`（1920×1080，30fps），同目录的 `index.html` 可在浏览器预览画面（无声）。成片和配音只留在本地，不上传到仓库；换电脑后运行 `build.py` 会重新生成。

**省 token**：一次写好多集再统一生成；每批新视频开新会话；自动检查通过就不必让 AI 逐张看截图。

## 命名规约

| 对象 | 规约 | 例子 |
|---|---|---|
| 目录 `<名称>` | `三位序号-罗马字` | `001-yoginaku-sareru` |
| 成片 | 和目录同名，由脚本决定 | `001-yoginaku-sareru.mp4` |
| 拼好的视频 | `n1-两位视频编号` | `n1-01.mp4` |
| 其他文件 | 名字固定 | `content.json`、`index.html` |

- **序号**：用 `catalog.json` 里的号码，补足三位，定下后不再改。
- **罗马字**：全小写，用连字符分隔，省略「〜」和开头的助词（を、に等）；省略后和别的语法重名时保留助词。
- **一个语法拆成几集**：序号后加字母，如 `003a-tokoro-o`、`003b-tokoro-o`。
- 日语原名不放进文件名。
- 改目录名时把成片一起改名，否则脚本会重新生成。

不合规约或序号重复时，脚本只提醒，照常生成。

## content.json 写法

`slides[]` 是一页，`lines[]` 的每一行是一句旁白，可同时带一个画面块，读到这句时出现。

| 字段 | 作用 |
|---|---|
| `show` | 画面块类型，见下表；不写则只有旁白 |
| `ja` / `zh` | 画面上的日语 / 中文 |
| `say` | 旁白。`[...]` 里用日语音色，其余用中文；`[]` 代表本行的 `ja`。不写则直接朗读 `ja` |
| `tr` | 字幕第二行的翻译；朗读本行 `ja` 时自动用 `zh` |
| `pause` | 这句之后停顿的秒数 |
| `reveal` | 写 `true` 时，读到这句就公布上面选项的答案 |

| `show` | 需要的字段 |
|---|---|
| `hero` `example` `pair` `wrong` `right` | `ja`，可加 `zh` |
| `formula` | `left`、`right` |
| `chips` `list` | `items` |
| `options` | `items`、`answer`（从 0 数起），后面要有一行 `reveal` |

文字标记：`{余儀|よぎ}` 是注音；`{怪我|けが!}` 表示配音也按假名读，用来纠正读音；`**文字**` 是强调。

## 自动检查

内容有问题时不会生成：格式错误、画面上的日语汉字漏注音、字幕过长、画面放不下、标题和 `catalog.json` 不一致。单条不在 40～120 秒之间、整个视频超过 6 分钟只提醒。检查不了日语是否正确、配音是否自然。

配音按文案缓存在 `narration/`，改哪句就只重新生成哪句（需联网）。停顿时间在 `build.py` 顶部，音色和字体在 `common/video.py`。

只有文案、`template.html`、音色字体或停顿设置变了才会重新生成。如果改的是 `build.py` 里会影响成片的代码（字幕样式、编码参数等），把其中的 `VERSION` 加 1。
