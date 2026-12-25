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
  .hero .ja{font-size:104px} .card .ja{line-height:1.5}
"""
lesson.setup(BASE, css=CSS, lang="en", label="C1语法", tag="英语 C1 语法", blank="_____", blank_say="...")

if __name__ == "__main__":
    lesson.main()
