# -*- coding: utf-8 -*-
"""
build.py —— 生成“MCP 和 CLI 的区别”讲解短片。实际代码在 common/lesson.py，这里只填本片的设置。

用法：python build.py            # 生成
      python build.py --check    # 只检查内容和排版
"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "common"))
import lesson

# 画面以中文为主；lang="en" 只让命令和术语按英文处理，旁白仍用中文音色
CSS = """
  .hero .ja{font-size:104px} .hero .zh{font-size:50px} .chips span{font-size:46px}
  .card .ja{font-size:60px;line-height:1.5} .card .zh{font-size:42px;margin-top:12px}
  .list div{font-size:48px;padding:12px 0} h2{font-size:56px}
  /* 每条要点单独出现，是各自的列表，序号改由整页连续计数 */
  .slide{counter-reset:item} .list i{font-size:0}
  .list i::after{counter-increment:item;content:counter(item);font-size:48px}
"""
lesson.setup(BASE, css=CSS, lang="en", tag="概念讲解")

if __name__ == "__main__":
    lesson.main()
