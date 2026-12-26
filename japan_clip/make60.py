# -*- coding: utf-8 -*-
"""约 60 秒的日本介绍，面向日语学习者：page60.html 逐帧截图 + 中日双音色配音。

用法（仓库根目录）：python japan_clip/make60.py   需要 Chrome 或 Edge；首次配音需联网。
"""
import asyncio, json, re, subprocess, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from video import FF, FPS, RATE, Page, load_audio, synthesize, voice_file, write_wav


def z(text):
    return {"zh": text}


def j(text, read=None):
    return {"ja": text, "read": read} if read else {"ja": text}


# (场景序号, [配音片段])。画面上的第 n 张词卡在本场景第 n 个日语片段开始时出现
CUES = [
    (0, [z("一分钟认识"), j("日本", "にほん"), z("，顺便学几个日语词。")]),
    (1, [z("日本是一个"), j("島国"), z("，人口大约一亿两千万。")]),
    (1, [z("四个大岛是："), j("北海道"), j("本州"), j("四国"), j("九州")]),
    (2, [z("这里四季分明。春天去"), j("花見"), z("，")]),
    (2, [z("夏天看"), j("花火"), z("，")]),
    (2, [z("秋天赏"), j("紅葉", "こうよう"), z("，冬天泡"), j("温泉"), z("。")]),
    (3, [z("京都和奈良，有很多"), j("神社"), z("和"), j("お寺"), z("。")]),
    (3, [z("传统文化里，有"), j("着物"), z("和"), j("茶道", "さどう"), z("。")]),
    (4, [z("首都"), j("東京"), z("，夜晚灯火通明。")]),
    (4, [z("1964 年起开通的"), j("新幹線"), z("，连起了许多城市。")]),
    (5, [z("吃的方面，有"), j("寿司"), z("和"), j("ラーメン"), z("。")]),
    (5, [z("开动之前，记得说一句："), j("いただきます"), z("。")]),
    (6, [j("日本へようこそ。", "にほんへようこそ。")]),
    (6, [z("欢迎你来日本。")]),
]

work = HERE / ".work"
work.mkdir(exist_ok=True)


def spoken(part):  # 只有标点的片段不配音，仅显示在字幕里
    return re.search(r"\w", part.get("ja") or part["zh"])


asyncio.run(synthesize(HERE, [p for _, parts in CUES for p in parts if spoken(p)]))

t, cues, clips, last_scene = 0.4, [], [], 0
for scene, parts in CUES:
    if scene != last_scene:
        t += 0.45  # 换场时多停一下
        last_scene = scene
    cue = {"scene": scene, "start": round(t, 3), "parts": parts, "words": []}
    for i, part in enumerate(parts):
        if not spoken(part):
            continue
        t += 0.1 if i else 0  # 片段之间
        audio = load_audio(voice_file(HERE, part)[0])
        if "ja" in part:
            cue["words"].append(round(t, 3))
        clips.append((t, audio))
        t += len(audio) / RATE
        if "ja" in part:
            t += 0.3  # 日语词读完后停一下，给学习者反应时间
    cues.append(cue)
    t += 0.55
total = t + 0.9
track = np.zeros(int(total * RATE), dtype=np.float32)
for start, audio in clips:
    i = int(start * RATE)
    audio = audio[:len(track) - i]
    track[i:i + len(audio)] += audio
write_wav(work / "voice60.wav", track)

icons = {p.stem: p.read_text(encoding="utf-8") for p in (HERE / "icons").glob("*.svg")}
html = work / "page60.html"
html.write_text((HERE / "page60.html").read_text(encoding="utf-8")
                .replace("__ICONS__", json.dumps(icons)).replace("__CUES__", json.dumps(cues, ensure_ascii=False))
                .replace("__TOTAL__", str(total)), encoding="utf-8")
out = HERE / "japan_60s.mp4"
enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-i", str(work / "voice60.wav"), "-vf", "scale=out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
page = Page(html.as_uri())
try:
    last, frame = None, b""
    for i in range(round(total * FPS)):
        key = page.eval(f"render({i / FPS})")
        if key != last:  # 画面没变就复用上一张截图
            last, frame = key, page.shot()
        enc.stdin.write(frame)
finally:
    page.close()
    enc.stdin.close()
if enc.wait():
    raise SystemExit("视频编码失败")
# 每个场景结束前截一帧，拼成一张检查图
ends = [max(c["start"] for c in cues if c["scene"] == s) for s in range(7)]
ends = [(cues[[c["start"] for c in cues].index(e) + 1]["start"] - 0.6 if e != cues[-1]["start"] else total - 0.3) for e in ends]
args = [FF, "-y", "-loglevel", "error"]
for e in ends:
    args += ["-ss", str(e), "-i", str(out)]
graph = "".join(f"[{i}:v]trim=end_frame=1,setpts=PTS-STARTPTS,scale=960:540[v{i}];" for i in range(7))
graph += "color=black:s=960x540,trim=end_frame=1[v7];" + "".join(f"[v{i}]" for i in range(8))
graph += "xstack=inputs=8:layout=0_0|960_0|0_540|960_540|0_1080|960_1080|0_1620|960_1620"
subprocess.run(args + ["-filter_complex", graph, "-frames:v", "1", str(work / "sheet60.png")], check=True)
print(f"完成：{out}（{total:.1f} 秒）")
