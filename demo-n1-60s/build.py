# -*- coding: utf-8 -*-
"""
build.py —— 由 episodes/<名称>/content.json 生成语法短片，可一次生成多集。

流程：分句配音（中日文各用各的音色）-> 按实际时长排时间轴 -> 字幕 -> 逐帧采集页面并合成 <名称>.mp4
用法：python build.py                    # 生成所有新增或改过的集
      python build.py 名称1 名称2      # 只生成指定的集
      python build.py --check          # 只检查内容，不配音、不生成
      python build.py --force          # 全部重新生成（改过 common/video.py 且想应用到旧集时用）
依赖：仓库根目录 requirements.txt；Chrome 或 Edge；新文案首次配音需联网
"""
import argparse, asyncio, hashlib, json, re, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "common"))
from content import expand
from video import FF, FONTS, FPS, RATE, Page, lang_of, load_audio, stamp, synthesize, voice_file, write_wav

BASE = Path(__file__).resolve().parent
NAME = re.compile(r"(\d{3}[a-z]?)-[a-z0-9]+(-[a-z0-9]+)*")  # 命名规约见 README
TARGET = (40, 120)  # 单条语法的期望时长范围（秒），超出只提醒
WORKERS = 2  # 并行采集画面的浏览器数；截图本身很吃 CPU，再多不会更快
PART_GAP, CUE_GAP, SLIDE_GAP = 0.12, 0.35, 0.6  # 句内切换语言 / 句间 / 翻页的停顿秒数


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
            t += cue.get("pause", CUE_GAP)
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
        ass.append(f"Dialogue: 0,{stamp(c['start'])},{stamp(c['end'] + 0.2)},Main,,0,0,0,,{line}")
        srt.append(f"{n}\n{stamp(c['start'], True)} --> {stamp(c['end'] + 0.2, True)}\n{plain}\n")
    (ep / "subs.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (ep / "subs.srt").write_text("\n".join(srt), encoding="utf-8")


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
    html = (BASE / "template.html").read_text(encoding="utf-8")
    data = json.dumps(content, ensure_ascii=False).replace("</", "<\\/")
    (ep / "index.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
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
    h = hashlib.sha1()
    for f in (ep / "content.json", BASE / "template.html", BASE / "build.py", BASE / "content.py"):
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def up_to_date(ep):
    try:
        done = json.loads((ep / "timeline.json").read_text(encoding="utf-8")).get("key")
    except (OSError, ValueError):
        return False
    return final_path(ep).exists() and done == build_key(ep)


def build(ep, content, target=TARGET):
    began = time.time()
    asyncio.run(synthesize(ep, [p for s in content["slides"] for c in s["cues"] for p in c["parts"]]))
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
    failed, ready = [], []
    for ep in eps:  # 先检查全部内容，有问题就不浪费时间生成
        try:
            content, problems = expand(json.loads((ep / "content.json").read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError) as e:
            content, problems = None, [f"content.json 无法读取：{e!r}"]
        for p in problems:
            print(f"[{ep.name}] {p}")
        (failed if problems else ready).append((ep, content))
    print(f"检查：{len(ready)} 集通过，{len(failed)} 集有问题")
    if not args.check:
        for ep, content in ready:
            try:
                build(ep, content)
            except Exception as e:
                print(f"[{ep.name}] 生成失败：{e}")
                failed.append((ep, content))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
