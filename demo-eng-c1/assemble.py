# -*- coding: utf-8 -*-
"""把几条语法拼成一个视频：python assemble.py 1 [--check]。产物在 videos/c1-01/。"""
import build  # 填入本项目的设置
import lesson
import lesson_video

# 片头正好列 4 条时，原字号放不下，改小一些。只作用于这种片头，不会让已做好的视频重做。
SMALLER = "<style>.list:has(div:nth-child(4)) div{font-size:64px;padding:14px 0}</style></head>"
page_html = lesson.page_html


def intro_page(content):
    html, block = page_html(content), content["slides"][0]["blocks"][0]
    is_intro = content["title"] == lesson.VIDEO["title"] and block["type"] == "list"
    return html.replace("</head>", SMALLER, 1) if is_intro and len(block["items"]) == 4 else html


lesson.page_html = intro_page

if __name__ == "__main__":
    lesson_video.main()
