# -*- coding: utf-8 -*-
"""
build.py —— 生成英语 C1 语法短片。实际代码在 common/lesson.py，这里只填 C1 的设置。

用法：python build.py                    # 生成所有新增或改过的条目
      python build.py 名称1 名称2      # 只生成指定的条目
      python build.py --check          # 只检查内容，不配音、不生成
"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "common"))
import lesson

CSS = """
  [lang=en]{font-family:"Segoe UI","Microsoft YaHei",sans-serif;font-weight:600}
  .hero .ja{font-size:120px} .hero .zh{font-size:52px} .chips span{font-size:50px}
  .card .ja{font-size:66px;line-height:1.35} .card .zh{font-size:44px;margin-top:12px}
  .options div{font-size:60px;line-height:1.4} .list div{font-size:76px;line-height:1.5;padding:22px 0}
  h2{font-size:58px}
"""
lesson.setup(BASE, css=CSS, lang="en", label="C1语法", tag="英语 C1 语法", blank="_____", blank_say="...", answer_last=True)

if __name__ == "__main__":
    lesson.main()
