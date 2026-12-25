# -*- coding: utf-8 -*-
"""
lesson_post.py —— 把一个视频里的文字整理成适合发社交媒体的 md（无注音、无空行），并统计字数。

生成视频时会自动运行；也可以单独用：python post.py 1      # 生成 videos/n1-01/n1-01.md
"""
import re, sys

import lesson as b
from lesson_content import plain, read

NUMS = "①②③④⑤⑥⑦⑧⑨⑩"
text = lambda s: re.sub(r"（　+）", "（＿＿）", plain(s))
quote = lambda s: re.sub(r" ?([^\s：]*[ぁ-ヶ][^\s：]*) ?", r"「\1」", s) if " " in s else s  # 标题里用空格隔开的日语改用引号
with_zh = lambda l: text(l["ja"]) + (f"（{l['zh'].rstrip('。')}）" if l.get("zh") else "")


def grammar(no, raw):
    """返回 (正文各行, 练习, 答案)。"""
    out, quiz, answer = [f"{no}{plain(raw['title'])}｜{raw['slides'][0]['heading']}"], "", ""
    for s in raw["slides"][1:]:
        by = lambda *kinds: [l for l in s["lines"] if l.get("show") in kinds]
        head = quote(s["heading"])
        if by("options"):
            o = by("options")[0]
            quiz = f"{no}{text(by('example')[0]['ja'])} " + " ".join(plain(i).replace("　", ".") for i in o["items"])
            answer = no + plain(o["items"][o["answer"]])[0]
            continue
        if by("formula"):
            out += [] if head == "接续" else [head]  # 多种用法时，先写是哪一种
            out += ["接续：" + "；".join([f"{plain(l['left'])}＋{plain(l['right'])}" for l in by("formula")] + [with_zh(l) for l in by("pair")])]
        elif by("pair") and b.VIDEO.get("one_per_line"):  # 句子较长：标题一行，例句每句一行
            out += [head, *("・" + with_zh(l) for l in by("pair"))]
            head = None
        elif by("pair"):
            out += [f"{head}：" + "；".join(f"{text(l['ja'])}＝{l['zh']}" for l in by("pair"))]
        out += ["例：" + with_zh(l) for l in by("example")]
        if by("wrong", "right"):
            out += [*([head] if head else []), *({"wrong": "❌", "right": "✅"}[l["show"]] + with_zh(l) for l in by("wrong", "right"))]
    return out, quiz, answer


def export(no):
    """写入 md，返回 (全文, 字数说明)。"""
    video = next(v for v in b.videos() if v["no"] == no)
    lines, quizzes, answers = [f"{b.VIDEO['series']} 第{no}期：{video['theme']}"], [], []
    for i, item in enumerate(video["items"]):
        raw = read(b.BASE / "episodes" / item["name"])
        body, quiz, answer = grammar(NUMS[i], raw)
        lines += body
        quizzes.append(quiz)
        answers.append(answer)
    lines += ["小练习", *quizzes, "答案：" + " ".join(answers), b.VIDEO["tags"]]
    out = b.BASE / "videos" / f"{b.VIDEO['prefix']}-{no:02}" / f"{b.VIDEO['prefix']}-{no:02}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    result = "\n".join(lines)
    out.write_text("  \n".join(lines) + "\n", encoding="utf-8")  # 行尾两个空格：md 预览里才会换行
    return result, (f"{out.relative_to(b.BASE)}：{len(''.join(result.split()))} 字（不含空格换行），{len(result)} 字符（全部计入），{len(lines)} 行")


def main():
    print("\n---\n".join(export(int(sys.argv[1]))))
