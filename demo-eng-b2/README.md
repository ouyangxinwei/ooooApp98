# demo-eng-b2 · 英语 B2 语法短片

中文讲解 + 英语例句，共 30 条、6 期，每期 5 条。每条要讲的要点见 [catalog.md](catalog.md)，视频和条目的对应关系见 [videos.json](videos.json)。

文案写法和 [C1](../demo-eng-c1/README.md#生成短片) 完全相同，不另写长内容卡：先在 `catalog.md` 列 3～4 个要点并核对语法，再写 `content.json`。

```powershell
python demo-eng-b2/build.py --check
python demo-eng-b2/build.py 001-present-perfect-past-simple
python demo-eng-b2/assemble.py 1
python demo-eng-b2/assemble_all.py   # 把全部视频拼成合集 videos/b2-all/
```

- 目录名是 `三位序号-英文短名`，每期视频是 `b2-两位期号.mp4`。
- 级别按常见教材的范围判断，不是官方清单；文案为 AI 编写，未经母语者审校。
- 和 C1 相关的条目（008、019、025）只讲基础用法。
- 成片和配音只留在本地。共用代码在 `common/lesson.py`。
