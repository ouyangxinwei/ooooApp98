# -*- coding: utf-8 -*-
"""lesson_content.py —— 读取精简格式的 content.json，检查内容，并展开成画面块和旁白。

格式见各项目的 README.md。画面块里的 ja 字段放目标语言：N1 是日语，C1 是英语。
"""
import json, re

# 各项目的差异，由 lesson.setup() 改写；默认是日语 N1
CONFIG = {"lang": "ja", "label": "N1语法", "tag": "JLPT N1 语法", "blank": "（　　　）", "blank_say": "……",
          "answer_last": False}  # True：译文和完整句子等公布答案后才出现，避免提前泄露答案

RUBY = re.compile(r"\{([^|{}]+)\|([^{}!]+)(!?)\}")  # {漢字|かな}；{漢字|かな!} 表示配音时也读假名
KANJI = re.compile(r"[\u4e00-\u9fff々]")
KANA = re.compile(r"[\u3040-\u30ff]")
FIELDS = {"hero": ["ja"], "example": ["ja"], "pair": ["ja"], "wrong": ["ja"], "right": ["ja"],
          "formula": ["left", "right"], "chips": ["items"], "options": ["items", "answer"], "list": ["items"]}
SUB_MAX, TR_MAX = 32, 43  # 字幕主行、翻译行最多容纳的全角字数


SHORT = {"f": ("formula", "left", "right", "say"), "c": ("chips", "items", "say"), "e": ("example", "ja", "zh"),
         "p": ("pair", "ja", "zh", "say"), "w": ("wrong", "ja", "say"), "r": ("right", "ja", "zh", "say")}


def full_line(line):
    """["e", 日语, 中文] 这样的简写 -> 完整写法；本来就是完整写法的原样返回。"""
    if isinstance(line, dict):
        return line
    show, *keys = SHORT.get(line[0], (None,))
    if not show or len(line) != len(keys) + 1:
        raise ValueError(f"简写有误，应为 {[line[0], *keys]}：{line}" if show else f"不认识的简写：{line}")
    out = {"show": show, **dict(zip(keys, line[1:]))}
    return {**out, "items": re.split(r"\|(?![^{}]*\})", out["items"])} if show == "chips" else out


def full(raw):
    """把简写的 content.json 展开成完整写法，格式见 README.md。"""
    if "hero" not in raw:
        return raw
    ja, zh, read = (*raw["hero"], re.sub("〜|（.*?）", "", plain(raw["hero"][0])))[:3]
    quiz, tr, a, b, answer, why = raw["quiz"]
    if answer not in ("A", "B"):
        raise ValueError("quiz 的答案应为 A 或 B")
    quiz = quiz.replace("（）", CONFIG["blank"])
    ending = raw.get("ending")  # 可选：[页标题, 行……]，放在小练习后面
    question = {"show": "example", "ja": quiz, "zh": tr, "say": f"[{quiz.replace(CONFIG['blank'], CONFIG['blank_say'])}]", "tr": tr}
    reveal = [{"reveal": True, "say": f"答案是{answer}，{why}", "pause": 1.2}]
    if CONFIG["answer_last"]:
        del question["zh"], question["tr"]
        reveal[0]["pause"] = 0.35
        reveal.append({"show": "right", "ja": quiz.replace(CONFIG["blank"], f"**{a if answer == 'A' else b}**"), "zh": tr})
    return {"title": raw["title"], "slides": [
        {"heading": raw["meaning"], "lines": [{"show": "hero", "ja": ja, "zh": zh, "say": f"{CONFIG['label']}：[{read}]"},
                                              full_line(["c", raw["chips"], raw["say"]])]},
        *({"heading": head, "lines": [full_line(x) for x in lines]} for head, *lines in raw["slides"]),
        {"heading": "小练习", "lines": [
            question,
            {"show": "options", "items": [f"A　{a}", f"B　{b}"], "answer": "AB".index(answer), "say": "该选哪一个？", "pause": 2.5},
            *reveal]},
        *([{"heading": ending[0], "lines": [full_line(x) for x in ending[1:]]}] if ending else [])]}


def read(ep):
    """读取一条语法的文案，返回完整写法。"""
    return full(json.loads((ep / "content.json").read_text(encoding="utf-8")))


def plain(s):
    return RUBY.sub(r"\1", s).replace("**", "")


def ja_part(s):
    lang = CONFIG["lang"]
    part = {lang: plain(s)}
    read = RUBY.sub(lambda m: m[2] if m[3] else m[1], s).replace("**", "")
    return part if read == part[lang] else {**part, "read": read}


def parse_say(say, ja):
    """[...] 里是目标语言，其余是中文；[] 代表本行的 ja。"""
    parts = []
    for i, seg in enumerate(re.split(r"\[(.*?)\]", say)):
        if i % 2:
            if not (seg or ja):
                raise ValueError("say 里用了 []，但本行没有 ja")
            parts.append(ja_part(seg or ja))
        elif re.search(r"\w", seg):
            parts.append({"zh": seg})
        elif seg.strip() and parts:  # 只有标点：并入前一段
            for k in parts[-1]:
                parts[-1][k] += seg
    return parts


def width(s):
    return sum(0.5 if ord(c) < 128 else 1 for c in s)


def expand_line(line, n, blocks, problems):
    show, ja = line.get("show"), line.get("ja")
    if show:
        missing = [k for k in FIELDS.get(show, []) if k not in line]
        if show not in FIELDS or missing:
            raise ValueError(f"show 类型未知: {show}" if show not in FIELDS else f"{show} 缺少 {missing}")
        block = {"type": show, "cue": n}
        for k in ("ja", "zh", "left", "right", "items", "answer"):
            if k in line:
                strip = lambda s: RUBY.sub(r"{\1|\2}", s)
                v = line[k]
                block[k] = strip(v) if isinstance(v, str) else [strip(x) for x in v] if isinstance(v, list) else v
        items = line.get("items", [])
        if show == "chips":
            block["ja"] = any(RUBY.search(x) or KANA.search(x) for x in items) or (
                CONFIG["lang"] == "en" and all(x.isascii() for x in items))
        for s in ([ja] if ja else []) + (items if show in ("options", "list") or block.get("ja") is True else []):
            bare = "".join(KANJI.findall(RUBY.sub("", s)))
            if bare and CONFIG["lang"] == "ja":
                problems.append(f"「{bare}」没有注音：{plain(s)}")
        if show == "options" and not 0 <= line["answer"] < len(items):
            raise ValueError("answer 超出选项范围")
        blocks.append(block)
    if line.get("reveal"):
        next(b for b in reversed(blocks) if b["type"] == "options")["answerCue"] = n
    if not (line.get("say") or ja):
        raise ValueError("没有 say，也没有可以朗读的 ja")
    cue = {"parts": parse_say(line.get("say") or "[]", ja)}
    tr = line.get("tr") or (line.get("zh") if "[]" in line.get("say", "[]") else None)
    if tr:
        cue["tr"] = tr
    if "pause" in line:
        cue["pause"] = line["pause"]
    text = "".join(p.get(CONFIG["lang"]) or p["zh"] for p in cue["parts"])
    if width(text) > SUB_MAX:
        problems.append(f"字幕过长（{width(text):.0f}/{SUB_MAX} 字）：{text}")
    if tr and width(tr) > TR_MAX:
        problems.append(f"翻译过长（{width(tr):.0f}/{TR_MAX} 字）：{tr}")
    return cue


def expand(raw):
    """返回 (展开后的内容, 问题列表)。"""
    out, problems = {"title": raw["title"], "tag": raw.get("tag", CONFIG["tag"]), "slides": []}, []
    for i, s in enumerate(raw["slides"], 1):
        blocks, cues = [], []
        for n, line in enumerate(s["lines"]):
            try:
                cues.append(expand_line(line, n, blocks, problems))
            except (ValueError, StopIteration) as e:
                problems.append(f"第 {i} 页第 {n + 1} 行：{e or 'reveal 之前没有 options'}")
        problems += [f"第 {i} 页的 options 没有 reveal 行" for b in blocks if b["type"] == "options" and "answerCue" not in b]
        out["slides"].append({"heading": s["heading"], "blocks": blocks, "cues": cues})
    return out, problems
