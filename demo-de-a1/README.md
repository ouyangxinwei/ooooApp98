# demo-de-a1 · 德语 A1 语法短片

中文讲解 + 德语例句，面向零基础学习者，共 30 条、6 期，每期 5 条，每条约 50～60 秒。每条要讲的要点见 [catalog.md](catalog.md)，视频和条目的对应关系见 [videos.json](videos.json)（做到哪一期就写到哪一期）。

先在 `catalog.md` 列要点并核对语法，再写 `content.json`，字段见 [N1 的写法](../demo-n1-60s/README.md#contentjson-写法)。德语例句写在日语的位置，不用注音；其他约定：

- 只讲最必要的几点，例句短而常用，用词不超出 A1。
- 德语例句都要读出来，旁白里的德语全部放进 `[...]`；讲解和例句写在同一行：`["p", 德语, 译文, "讲解：[]"]`。
- 每条里新名词第一次出现时，在译文后面标出冠词，如 `我饿了 · der Hunger`；人名、城市和国名不标。
- `["w", ...]`（✗）只用于真正的语法错误，地区或口语差别不算错。
- 小练习只能有一个正确答案，译文在公布答案后才出现；A、B 作答案的次数大致均匀。
- 旁白加德语字幕合计不超过 32 个全角字（字母、空格算半个，ä ö ü ß 算一个）。
- 结尾用 `ending` 列出两三点总结。

```powershell
$env:PYTHONUTF8 = 1
.venv/Scripts/python.exe demo-de-a1/build.py --check
.venv/Scripts/python.exe demo-de-a1/build.py 001-sein
.venv/Scripts/python.exe demo-de-a1/assemble.py 1
.venv/Scripts/python.exe demo-de-a1/assemble_all.py   # 全部做完后拼成合集 videos/de-a1-all/
```

- 目录名是 `三位序号-小写英文字母短名`，不含 ä ö ü ß；每期视频是 `de-a1-两位期号.mp4`。
- 德语音色和字体在 `build.py` 里设置，不改 `common/`。
- 选题按 A1 教材的常见范围整理；文案为 AI 编写，未经母语者审校。
- 成片和配音只留在本地。共用代码在 `common/lesson.py`。
