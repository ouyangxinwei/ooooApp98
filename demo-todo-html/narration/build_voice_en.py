# -*- coding: utf-8 -*-
"""
build_voice_en.py —— 英文版解说音轨：edge-tts (en-US-AriaNeural) 分句生成，
按与中文版相同的时间轴对齐，输出 narration/voice-track-en.wav。
复用 build_voice.py 的 adelay + amix 框架，只换语言与文案。
"""
import asyncio
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

BASE = Path(r"C:\Users\shiniouyou\Dola\chats\2026-12-25\new-chat\demo-todo-html")
NAR = BASE / "narration"
CUE_DIR = NAR / "cues-en"
CUE_DIR.mkdir(parents=True, exist_ok=True)
OUT_WAV = NAR / "voice-track-en.wav"

VOICE = "en-US-AriaNeural"
DURATION_SEC = 30

# (start seconds, English narration) —— 与 bilingual-en.ass 时间轴一致
CUES = [
    (0.0,  "This demo shows a local to-do list built from a common frontend micro-requirement."),
    (4.0,  "First, type a task and press Enter; the count updates automatically."),
    (10.0, "Add more tasks; the list now shows three items."),
    (27.0, "Third, remove one item; the count drops to two."),
    (29.0, "Finally, clear all and return to zero items."),
]


async def gen_cue(idx: int, text: str) -> Path:
    path = CUE_DIR / f"c{idx}.mp3"
    if not path.exists():
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(str(path))
    return path


async def main():
    cue_paths = []
    for i, (_, text) in enumerate(CUES, start=1):
        p = await gen_cue(i, text)
        cue_paths.append(p)
        print(f"en-cue{i}: {p.stat().st_size // 1024} KB")

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error"]
    args += ["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={DURATION_SEC}"]
    for p in cue_paths:
        args += ["-i", str(p)]

    filter_parts = []
    mix_labels = ["[0:a]"]
    for i, (start, _) in enumerate(CUES, start=1):
        delay_ms = int(start * 1000)
        filter_parts.append(f"[{i}:a]adelay={delay_ms}:all=1[a{i}]")
        mix_labels.append(f"[a{i}]")
    filter_parts.append("".join(mix_labels) + f"amix=inputs={len(CUES) + 1}:normalize=0[aout]")
    args += ["-filter_complex", ";".join(filter_parts)]
    args += ["-map", "[aout]", "-t", str(DURATION_SEC), "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(OUT_WAV)]

    subprocess.run(args, check=True)
    print("EN voice track:", OUT_WAV, f"{OUT_WAV.stat().st_size // 1024} KB")


if __name__ == "__main__":
    asyncio.run(main())
