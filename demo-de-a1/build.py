# -*- coding: utf-8 -*-
"""
build.py —— 生成德语 A1 语法短片。实际代码在 common/lesson.py，这里只填德语 A1 的设置。

用法：python build.py                    # 生成所有新增或改过的条目
      python build.py 名称1 名称2      # 只生成指定的条目
      python build.py --check          # 只检查内容，不配音、不生成
"""
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "common"))
import video
video.VOICES["de"], video.FONTS["de"] = "de-DE-KatjaNeural", "Segoe UI"
import lesson

CSS = """
  [lang=de]{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-weight:600}
  .hero .ja{font-size:120px} .hero .zh{font-size:52px} .chips span{font-size:50px}
  .card .ja{font-size:66px;line-height:1.35} .card .zh{font-size:44px;margin-top:12px}
  .options div{font-size:60px;line-height:1.4} .list div{font-size:76px;line-height:1.5;padding:22px 0}
  .list:has(div:nth-child(5)) div{font-size:60px;padding:6px 0}
  h2{font-size:58px}
"""
TITLES = {i["name"]: i["title"] for v in json.loads((BASE / "videos.json").read_text(encoding="utf-8")) for i in v["items"]}
lesson.setup(BASE, TITLES, css=CSS, lang="de", label="A1语法", tag="德语 A1 语法", blank="_____", blank_say="...", answer_last=True,
             video={"list": "videos.json", "prefix": "de-a1", "title": "Deutsch A1 Grammatik", "series": "德语A1语法",
                    "start": "一共{n}条，我们开始吧。", "tags": "#德语学习 #德语语法 #A1", "one_per_line": True})

if __name__ == "__main__":
    lesson.main()
