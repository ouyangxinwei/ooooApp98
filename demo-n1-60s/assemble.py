# -*- coding: utf-8 -*-
"""
assemble.py —— 按 catalog.json 把 5 条语法拼成一个视频，并自动加片头。

用法：python assemble.py 1            # 生成视频 01；其中没做好或改过的语法会先生成
      python assemble.py 1 --check    # 只检查文案
产物：videos/n1-01/n1-01.mp4、chapters.txt（每条语法的开始时间，可贴到视频简介）
"""
import argparse, json, subprocess, sys, wave
from pathlib import Path

import build as b
from content import expand

MAX_TOTAL = 360  # 整个视频的期望上限（秒），超出只提醒


def load(ep):
    content, problems = expand(json.loads((ep / "content.json").read_text(encoding="utf-8")))
    return content, [f"[{ep.name}] {p}" for p in problems]


def write_intro(ep, video, titles):
    """片头：主题 + 本期语法列表。"""
    ep.mkdir(parents=True, exist_ok=True)
    n = len(titles)
    raw = {"title": "{日本語|にほんご} N1 {文法|ぶんぽう}", "tag": f"第 {video['no']} 期", "slides": [
        {"heading": video["theme"], "lines": [
            {"show": "list", "items": titles, "say": f"N1语法第{video['no']}期：{video['theme']}。"},
            {"say": f"一共{n}条，从简单到难，我们开始吧。", "pause": 0.8}]}]}
    text = json.dumps(raw, ensure_ascii=False, indent=2) + "\n"
    (ep / "content.json").write_text(text, encoding="utf-8")


def join(out, eps):
    """画面直接拼接不重新编码；音轨按每段的帧数对齐后重新拼接，避免越拼越偏。返回各段开始时间。"""
    starts, t = [], 0.0
    track = out.with_name("voice.wav")
    with wave.open(str(track), "wb") as w:
        for i, ep in enumerate(eps):
            total = json.loads((ep / "timeline.json").read_text(encoding="utf-8"))["total"]
            frames = round(total * b.FPS)
            with wave.open(str(ep / "voice.wav"), "rb") as r:
                if not i:
                    w.setparams(r.getparams())
                size = r.getsampwidth() * r.getnchannels()
                need = round(frames / b.FPS * r.getframerate()) * size
                w.writeframes(r.readframes(r.getnframes())[:need].ljust(need, b"\0"))
            starts.append(t)
            t += frames / b.FPS
    parts = out.with_name("parts.txt")
    parts.write_text("".join(f"file '{b.final_path(ep).as_posix()}'\n" for ep in eps), encoding="utf-8")
    tmp = out.with_suffix(".tmp.mp4")
    subprocess.run([b.FF, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(parts),
                    "-i", str(track), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(out)
    parts.unlink()
    track.unlink()
    return starts, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("no", type=int, help="catalog.json 里的视频编号")
    ap.add_argument("--check", action="store_true", help="只检查文案")
    args = ap.parse_args()
    video = next((v for v in json.loads((b.BASE / "catalog.json").read_text(encoding="utf-8")) if v["no"] == args.no), None)
    if not video:
        sys.exit(f"catalog.json 里没有视频 {args.no}")
    eps = [b.BASE / "episodes" / i["name"] for i in video["items"]]
    missing = [ep.name for ep in eps if not (ep / "content.json").exists()]
    if missing:
        sys.exit("还没写文案：" + "、".join(missing))

    name = f"n1-{args.no:02}"
    intro = b.BASE / "videos" / name / "intro"
    loaded = [load(ep) for ep in eps]
    write_intro(intro, video, [c["title"] for c, _ in loaded])
    eps, loaded = [intro] + eps, [load(intro)] + loaded
    problems = [p for _, ps in loaded for p in ps]
    print("\n".join(problems) or "检查：文案全部通过")
    if problems or args.check:
        sys.exit(1 if problems else 0)

    failed = False
    for ep, (content, _) in zip(eps, loaded):
        if not b.up_to_date(ep):
            try:
                b.build(ep, content, (0, 30) if ep == intro else b.TARGET)
            except Exception as e:  # 先做完其余的，问题一次报全
                print(f"[{ep.name}] 生成失败：{e}")
                failed = True
    if failed:
        sys.exit(1)
    out = intro.parent / f"{name}.mp4"
    starts, total = join(out, eps)
    labels = [f"片头：{video['theme']}"] + [i["ja"] for i in video["items"]]
    chapters = "\n".join(f"{int(s) // 60}:{int(s) % 60:02} {l}" for s, l in zip(starts, labels))
    out.with_name("chapters.txt").write_text(chapters + "\n", encoding="utf-8")
    print(f"{chapters}\n完成：{out.relative_to(b.BASE)}，片长 {int(total) // 60} 分 {int(total) % 60:02} 秒")
    if total > MAX_TOTAL:
        print(f"提醒：超过 {MAX_TOTAL // 60} 分钟")


if __name__ == "__main__":
    main()
