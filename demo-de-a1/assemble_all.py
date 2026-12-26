# -*- coding: utf-8 -*-
"""把 videos.json 里的全部视频按顺序拼成一个合集：python assemble_all.py。产物在 videos/de-a1-all/。

保留每期的片头；只拼接已做好的短片，不重新生成。拼好后自动核对音画同步。
"""
import sys

import assemble  # 填入本项目的设置
import lesson
import lesson_video


def main():
    eps, labels = [], []
    for video in lesson.videos():
        eps.append(lesson.BASE / "videos" / f"{lesson.VIDEO['prefix']}-{video['no']:02}" / "intro")
        labels.append(f"【{video['no']:02} {video['theme']}】")
        for item in video["items"]:
            eps.append(lesson.BASE / "episodes" / item["name"])
            labels.append(item["title"])
    stale = [str(ep.relative_to(lesson.BASE)) for ep in eps if not lesson.up_to_date(ep)]
    if stale:
        sys.exit("这些还没做好或已改过，请先运行 assemble.py 生成：" + "、".join(stale))

    out = lesson.BASE / "videos" / f"{lesson.VIDEO['prefix']}-all" / f"{lesson.VIDEO['prefix']}-all.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    starts, total = lesson_video.join(out, eps)
    chapters = "\n".join(f"{int(s) // 60}:{int(s) % 60:02} {l}" for s, l in zip(starts, labels))
    out.with_name("chapters.txt").write_text(chapters + "\n", encoding="utf-8")
    print(f"{chapters}\n完成：{out.relative_to(lesson.BASE)}，片长 {int(total) // 60} 分 {int(total) % 60:02} 秒")


if __name__ == "__main__":
    main()
