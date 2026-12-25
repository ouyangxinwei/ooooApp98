# -*- coding: utf-8 -*-
"""
build.py —— 生成日语 N1 语法短片。实际代码在 common/lesson.py，这里只填 N1 的设置。

用法：python build.py                    # 生成所有新增或改过的集
      python build.py 名称1 名称2      # 只生成指定的集
      python build.py --check          # 只检查内容，不配音、不生成
      python build.py --force          # 全部重新生成（改过 common/video.py 且想应用到旧集时用）
"""
import json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "common"))
import lesson

lesson.setup(BASE, {i["name"]: i["ja"] for v in json.loads((BASE / "catalog.json").read_text(encoding="utf-8")) for i in v["items"]},
             video={"list": "catalog.json", "prefix": "n1", "title": "{日本語|にほんご} N1 {文法|ぶんぽう}", "series": "日语N1语法",
                    "start": "一共{n}条，从简单到难，我们开始吧。", "tags": "#日语学习 #日语语法 #JLPT #N1"})

if __name__ == "__main__":
    lesson.main()
