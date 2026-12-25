# -*- coding: utf-8 -*-
"""
make_shot08.py —— 第 8 镜「咕嘟焖煮」试做：渲染画面 + 配音 + 冒泡声 + 字幕 -> shot08.mp4

用法：python make_shot08.py          # 已渲染的帧会直接复用（在 frames/shot08）
      python make_shot08.py --force  # 改过 shot08.html 后重新渲染
"""
import argparse, asyncio, subprocess, wave

import numpy as np

from render import BASE, render  # 同时把 demo-n1-60s 加入搜索路径
from build import FF, FONTS, RATE, load_audio, stamp, synthesize, voice_file

FPS, DUR = 30, 8.5
LINES = ["记住不要用锅铲翻搅，用铲背轻轻推动，", "中小火焖煮五分钟，让豆腐吸满麻辣汤汁。"]
START, GAP = 0.35, 0.15


def bubbling(n):
    """用随机的短促气泡音合成咕嘟声，再垫一层很轻的蒸汽声。"""
    rng = np.random.default_rng(8)
    out = np.zeros(n + RATE, dtype=np.float32)
    for at in np.cumsum(rng.exponential(1 / 16, int(DUR * 24))):
        i = int(at * RATE)
        if i >= n:
            break
        d = rng.uniform(0.04, 0.11)
        t = np.arange(int(d * RATE)) / RATE
        f = rng.uniform(170, 520)
        out[i:i + len(t)] += rng.uniform(0.2, 1) * np.sin(2 * np.pi * (f * t + f * 1.6 * t * t / d / 2)) * np.sin(np.pi * t / d) ** 2
    hiss = np.convolve(rng.normal(0, 1, n), np.ones(24) / 24, "same").astype(np.float32)
    fade = np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.4 * RATE))
    return (out[:n] * 0.045 + hiss * 0.012) * fade


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    frames = BASE / "frames" / "shot08"
    render("shot08.html", frames, range(round(FPS * DUR)), samples=2, force=ap.parse_args().force)

    parts = [{"zh": s} for s in LINES]
    asyncio.run(synthesize(BASE, parts))
    n = round(DUR * RATE)
    track, t, events = bubbling(n), START, []
    for part in parts:
        a = load_audio(voice_file(BASE, part)[0])
        i, end = int(t * RATE), t + len(a) / RATE
        if end > DUR:
            raise RuntimeError(f"配音超出镜头时长：{end:.1f} 秒")
        track[i:i + len(a)] += a
        events.append(f"Dialogue: 0,{stamp(t)},{stamp(end + 0.1)},Main,,0,0,0,,{part['zh'].rstrip('，。')}")
        t = end + GAP
    with wave.open(str(BASE / "shot08.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())
    (BASE / "shot08.ass").write_text("\n".join([
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Main,{FONTS['zh']},62,&H00FFFFFF,&H00101828,&H80000000,1,1,4,2,2,90,90,64,1", "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text", *events]) + "\n", encoding="utf-8")
    subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", "frames/shot08/%04d.jpg", "-i", "shot08.wav",
                    "-vf", "ass=shot08.ass,scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                    "-c:a", "aac", "-b:a", "160k", "-t", str(DUR), "-movflags", "+faststart", "shot08.mp4"], cwd=BASE, check=True)
    print(f"完成：{BASE / 'shot08.mp4'}")


if __name__ == "__main__":
    main()
