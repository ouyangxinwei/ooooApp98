# -*- coding: utf-8 -*-
"""
lesson.py —— 由 episodes/<名称>/content.json 生成语法短片，可一次生成多集。

各项目用自己的 build.py 调用 setup() 填入语言和标题检查，再运行 main()。

流程：分句配音（中文和目标语言各用各的音色）-> 按实际时长排时间轴 -> 字幕 -> 逐帧采集页面并合成 <名称>.mp4
用法：python build.py                    # 生成所有新增或改过的集
      python build.py 名称1 名称2      # 只生成指定的集
      python build.py --check          # 只检查内容，不配音、不生成
      python build.py --force          # 全部重新生成（改过 common/video.py 且想应用到旧集时用）
依赖：仓库根目录 requirements.txt；Chrome 或 Edge；新文案首次配音需联网
"""
import argparse, asyncio, copy, hashlib, json, re, subprocess, sys, tempfile, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import lesson_content
from lesson_content import expand, plain, read
from video import FF, FONTS, FPS, RATE, VOICES, Page, lang_of, load_audio, stamp, synthesize, voice_file, write_wav

HERE = Path(__file__).resolve().parent
BASE = None  # 项目目录，由 setup() 填入
TITLES = {}  # 目录名 -> 标题，用来核对 content.json；没有列出的不核对
CSS = ""  # 项目自己的样式，加在模板样式之后
VIDEO = {}  # 拼接成一个视频时用的设置，见各项目的 build.py
NAME = re.compile(r"(\d{3}[a-z]?)-[a-z0-9]+(-[a-z0-9]+)*")  # 命名规约见 README
VERSION = 2  # 改了字幕样式、编码参数等会影响成片的代码时加 1，所有语法会重新生成；改提示文字、检查规则等不用动
TARGET = (40, 120)  # 单条语法的期望时长范围（秒），超出只提醒
WORKERS = 2  # 并行采集画面的浏览器数；截图本身很吃 CPU，再多不会更快
PART_GAP, CUE_GAP, SLIDE_GAP = 0.12, 0.35, 0.6  # 句内切换语言 / 句间 / 翻页的停顿秒数
READ_GAP = 1.2  # 带翻译的日语句子读完后的停顿秒数，留给观众看翻译


def videos():
    """拼接清单：[{no, theme, items: [{name, ja 或 title}]}]"""
    return json.loads((BASE / VIDEO["list"]).read_text(encoding="utf-8"))


def setup(base, titles=None, css="", video=None, **config):
    """填入项目目录、标题和语言设置；config 的字段见 lesson_content.CONFIG。"""
    global BASE, TITLES, CSS, VIDEO
    BASE, TITLES, CSS, VIDEO = Path(base), titles or {}, css, video or {}
    lesson_content.CONFIG.update(config)


def template():
    html, lang = (HERE / "lesson.html").read_text(encoding="utf-8"), lesson_content.CONFIG["lang"]
    if lang != "ja":
        html = html.replace('lang="ja"', f'lang="{lang}"').replace("JLPT N1", lesson_content.CONFIG["tag"])
    return html.replace("</style>", CSS + "</style>") if CSS else html


def build_timeline(ep, content):
    """给每页、每句写入 start/end，同时输出音轨。"""
    t, clips = 0.3, []
    for slide in content["slides"]:
        slide["start"] = round(t, 3)
        for cue in slide["cues"]:
            cue["start"] = round(t, 3)
            for i, part in enumerate(cue["parts"]):
                t += PART_GAP if i else 0
                audio = load_audio(voice_file(ep, part)[0])
                clips.append((t, audio))
                t += len(audio) / RATE
            cue["end"] = round(t, 3)
            pause = cue.get("pause", READ_GAP if cue.get("tr") else CUE_GAP)
            cue["hold"] = min(pause, 1.0) if cue.get("tr") else 0.2  # 字幕在读完后多留的秒数
            t += pause
        t += SLIDE_GAP - CUE_GAP
    content["slides"][0]["start"] = 0
    content["total"] = round(t, 3)

    track = np.zeros(int(t * RATE) + RATE, dtype=np.float32)
    for start, audio in clips:
        i = int(start * RATE)
        track[i:i + len(audio)] += audio
    write_wav(ep / "voice.wav", track[:int(t * RATE)])
    (ep / "timeline.json").write_text(json.dumps(
        {"total": content["total"], "cues": [
            {"start": c["start"], "end": c["end"], "text": "".join(p[lang_of(p)] for p in c["parts"])}
            for s in content["slides"] for c in s["cues"]]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_subtitles(ep, content):
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 0", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
           "MarginL, MarginR, MarginV, Encoding",
           f"Style: Main,{FONTS['zh']},54,&H00FFFFFF,&H000000FF,&H00202020,&H78000000,1,0,0,0,100,100,0,0,1,3,0,8,90,90,890,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    srt = []
    cues = [c for s in content["slides"] for c in s["cues"]]
    for n, c in enumerate(cues, 1):
        line = "".join(f"{{\\fn{FONTS[lang_of(p)]}}}{p[lang_of(p)]}" for p in c["parts"])
        plain = "".join(p[lang_of(p)] for p in c["parts"])
        if c.get("tr"):
            line += f"\\N{{\\fn{FONTS['zh']}\\fs40\\b0\\c&HD8E2F4&}}{c['tr']}"
            plain += "\n" + c["tr"]
        ass.append(f"Dialogue: 0,{stamp(c['start'])},{stamp(c['end'] + c['hold'])},Main,,0,0,0,,{line}")
        srt.append(f"{n}\n{stamp(c['start'], True)} --> {stamp(c['end'] + c['hold'], True)}\n{plain}\n")
    (ep / "subs.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (ep / "subs.srt").write_text("\n".join(srt), encoding="utf-8")


def page_html(content):
    data = json.dumps(content, ensure_ascii=False).replace("</", "<\\/")
    return template().replace("__DATA__", data)


def load(ep):
    """读取并检查一条语法的文案，返回 (展开后的内容, 问题列表)；读不出来时内容为 None。"""
    try:
        content, problems = expand(read(ep))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as e:
        return None, [f"content.json 无法读取：{e!r}"]
    title = plain(content["title"])
    if TITLES.get(ep.name, title) != title:
        problems.append(f"标题「{title}」和 catalog.json 的「{TITLES[ep.name]}」不一致")
    return content, problems


def layout_problems(contents):
    """不配音，用假的时间轴量一遍排版；一个浏览器依次打开所有内容。返回每份内容的问题列表。"""
    results, page = [], None
    with tempfile.TemporaryDirectory(prefix="n1-layout-") as tmp:
        try:
            for n, content in enumerate(contents):
                content, t = copy.deepcopy(content), 0
                for slide in content["slides"]:
                    slide["start"] = t
                    for cue in slide["cues"]:
                        cue["start"], cue["end"] = t, t + 1
                        t += 1
                    t += 1  # 翻页前留空，否则量到的是下一页
                content["total"] = t
                f = Path(tmp) / f"{n}.html"
                f.write_text(page_html(content), encoding="utf-8")
                url = f.as_uri() + "#capture"
                if page:
                    page.call("Page.navigate", url=url)
                    deadline = time.time() + 20
                    while not page.eval(f"location.pathname.endsWith('/{n}.html') && document.readyState === 'complete' && typeof check === 'function'"):
                        if time.time() > deadline:
                            raise RuntimeError("排版检查：页面加载超时")
                        time.sleep(0.05)
                    page.eval("document.fonts.ready.then(() => true)")
                else:
                    page = Page(url)
                results.append([f"画面放不下：{x}" for x in page.eval("check()")])
        finally:
            if page:
                page.close()
    return results


def check_all(eps):
    """检查文案和排版并打印问题；返回 (通过的 [(目录, 内容)], 有问题的目录)。"""
    loaded = [(ep, *load(ep)) for ep in eps]
    good = [(ep, content) for ep, content, problems in loaded if not problems]
    layout = dict(zip([ep for ep, _ in good], layout_problems([content for _, content in good])))
    ready, failed = [], []
    for ep, content, problems in loaded:
        problems = problems or layout[ep]
        for p in problems:
            print(f"[{ep.name}] {p}")
        if problems:
            failed.append(ep)
        else:
            ready.append((ep, content))
    print(f"检查：{len(ready)} 条通过，{len(failed)} 条有问题")
    return ready, failed


def capture(url, indexes):
    """采集一段连续的帧；画面没变就复用上一张。"""
    page = Page(url)
    try:
        overflow = page.eval("check()")
        if overflow:
            raise RuntimeError("画面放不下：" + "；".join(overflow))
        frames, last, shots = [], None, 0
        for i in indexes:
            sig = page.eval(f"render({i / FPS})")
            if sig != last:
                last, frame, shots = sig, page.shot(), shots + 1
            frames.append(frame)
        return frames, shots
    finally:
        page.close()


def final_path(ep):
    """成片和目录同名，拷到一起也不会重名。"""
    return ep / f"{ep.name}.mp4"


def name_warnings(names):
    """不合命名规约的目录、重复的序号；只提醒，不影响生成。"""
    matches = {n: NAME.fullmatch(n) for n in names}
    numbers = Counter(m[1] for m in matches.values() if m)
    return ([f"{n} 不合命名规约，应为 三位序号-罗马字，如 001-yoginaku-sareru" for n, m in matches.items() if not m]
            + [f"序号 {k} 重复：" + "、".join(n for n, m in matches.items() if m and m[1] == k)
               for k, count in numbers.items() if count > 1])


def render_video(ep, content):
    (ep / "index.html").write_text(page_html(content), encoding="utf-8")
    url = (ep / "index.html").as_uri() + "#capture"
    chunks = np.array_split(range(round(content["total"] * FPS)), WORKERS)
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda c: capture(url, c.tolist()), chunks))
    print(f"画面：采集 {sum(shots for _, shots in results)} 张")
    subprocess.run(
        [FF, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-i", "voice.wav",
         "-vf", "ass=subs.ass,scale=out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", "final.tmp.mp4"],
        cwd=ep, input=b"".join(f for frames, _ in results for f in frames), check=True)
    (ep / "final.tmp.mp4").replace(final_path(ep))


def build_key(ep):
    """只由影响成片的内容决定：展开后的文案、画面模板、音色字体和停顿设置。"""
    used = ("zh", lesson_content.CONFIG["lang"])  # 只看本项目用到的语言，给别的项目加语言时不会触发重做
    settings = [VERSION, FPS, RATE, {k: VOICES[k] for k in used}, {k: FONTS[k] for k in used}, PART_GAP, CUE_GAP, SLIDE_GAP, READ_GAP]
    data = json.dumps([load(ep)[0], settings], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1((data + template()).encode("utf-8")).hexdigest()[:12]


def up_to_date(ep):
    try:
        done = json.loads((ep / "timeline.json").read_text(encoding="utf-8")).get("key")
    except (OSError, ValueError):
        return False
    return final_path(ep).exists() and done == build_key(ep)


def make_voice(ep, content):
    asyncio.run(synthesize(ep, [p for s in content["slides"] for c in s["cues"] for p in c["parts"]]))


def build(ep, content, target=TARGET):
    """配音就绪后生成一条语法。"""
    began = time.time()
    build_timeline(ep, content)
    build_subtitles(ep, content)
    render_video(ep, content)
    # 成片完成后才写入 key，中途失败的下次会重新生成
    path = ep / "timeline.json"
    data = {"key": build_key(ep), **json.loads(path.read_text(encoding="utf-8"))}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"完成：{ep.name}，片长 {content['total']:.1f} 秒，生成用时 {time.time() - began:.0f} 秒")
    if not target[0] <= content["total"] <= target[1]:
        print(f"提醒：片长不在 {target[0]}～{target[1]} 秒之间")


def build_all(jobs):
    """依次生成 [(目录, 内容, 期望时长)]；录画面时后台准备后面几条的配音。一条出错不影响其余，返回失败的目录。"""
    failed = []
    with ThreadPoolExecutor(1) as pool:
        voices = [pool.submit(make_voice, ep, content) for ep, content, _ in jobs]
        for (ep, content, target), voice in zip(jobs, voices):
            try:
                voice.result()
                build(ep, content, target)
            except Exception as e:
                print(f"[{ep.name}] 生成失败：{e}")
                failed.append(ep)
    return failed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodes", nargs="*", help="episodes/ 下的目录名；不写则生成所有新增或改过的集")
    ap.add_argument("--check", action="store_true", help="只检查内容")
    ap.add_argument("--force", action="store_true", help="没改过的集也重新生成")
    args = ap.parse_args()
    every = sorted(p.parent for p in (BASE / "episodes").glob("*/content.json"))
    eps = [BASE / "episodes" / n for n in args.episodes] or (every if args.check or args.force else [e for e in every if not up_to_date(e)])

    for w in name_warnings([e.name for e in every]):
        print(f"提醒：{w}")
    ready, failed = check_all(eps)
    if not args.check:
        failed += build_all([(ep, content, TARGET) for ep, content in ready])
    sys.exit(1 if failed else 0)

