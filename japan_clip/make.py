# -*- coding: utf-8 -*-
"""约 10 秒的日本介绍片段：page.html 逐帧截图 + edge-tts 配音。

用法（仓库根目录）：python japan_clip/make.py   需要 Chrome 或 Edge；首次配音需联网。
"""
import asyncio, json, subprocess, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "common"))
from video import FF, FPS, RATE, Page, load_audio, synthesize, voice_file, write_wav

LINES = ["日本，一个传统与现代并存的岛国。", "富士山、樱花、新干线、寿司，都是它的名片。"]
work = HERE / ".work"
work.mkdir(exist_ok=True)

parts = [{"zh": s} for s in LINES]
asyncio.run(synthesize(HERE, parts))
t, cues, clips = 0.5, [], []
for part in parts:
    audio = load_audio(voice_file(HERE, part)[0])
    cues.append({"start": round(t, 3), "text": part["zh"]})
    clips.append((t, audio))
    t += len(audio) / RATE + 0.3
total = t + 0.7
track = np.zeros(int(total * RATE), dtype=np.float32)
for start, audio in clips:
    i = int(start * RATE)
    audio = audio[:len(track) - i]
    track[i:i + len(audio)] += audio
write_wav(work / "voice.wav", track)

icons = {p.stem: p.read_text(encoding="utf-8") for p in (HERE / "icons").glob("*.svg")}
html = work / "page.html"
html.write_text((HERE / "page.html").read_text(encoding="utf-8")
                .replace("__ICONS__", json.dumps(icons)).replace("__CUES__", json.dumps(cues, ensure_ascii=False)),
                encoding="utf-8")
out = HERE / "japan.mp4"
enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                        "-i", str(work / "voice.wav"), "-vf", "scale=out_range=tv,format=yuv420p",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
page = Page(html.as_uri())
try:
    for i in range(round(total * FPS)):
        page.eval(f"render({i / FPS})")
        enc.stdin.write(page.shot())
finally:
    page.close()
    enc.stdin.close()
if enc.wait():
    raise SystemExit("视频编码失败")
subprocess.run([FF, "-y", "-loglevel", "error", "-sseof", "-0.2", "-i", str(out), "-frames:v", "1", str(work / "last.png")], check=True)
print(f"完成：{out}（{total:.1f} 秒）")
