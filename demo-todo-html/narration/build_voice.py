# -*- coding: utf-8 -*-
"""
build_voice.py —— 用 edge-tts 生成中文解说，并按时间轴混成 30 秒音轨。
输出：narration/voice-track.wav（与 todo-demo-continuous.mp4 等长）
"""
import asyncio
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

BASE = Path(r"C:\Users\shiniouyou\Dola\chats\2026-12-25\new-chat\demo-todo-html")
NAR = BASE / "narration"
CUE_DIR = NAR / "cues"
CUE_DIR.mkdir(parents=True, exist_ok=True)
OUT_WAV = NAR / "voice-track.wav"

VOICE = "zh-CN-XiaoxiaoNeural"
DURATION_SEC = 30

# (起始秒, 解说词) —— 与 bilingual.ass 五条字幕时间轴对齐
CUES = [
    (0.0,  "这是复刻前端微需求的本地待办清单，纯前端、离线可用。"),
    (4.0,  "第一步，输入任务按回车添加，底部自动统计条数。"),
    (10.0, "继续添加任务，现在共有三条待办。"),
    (27.0, "第三步，删除中间一条，计数同步变成二项。"),
    (29.0, "最后一键清空列表，回到待办零项。"),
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
        print(f"cue{i}: {p.stat().st_size // 1024} KB")

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error"]
    # 0: 30 秒静音底轨
    args += ["-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={DURATION_SEC}"]
    # 1..N: 各句配音
    for p in cue_paths:
        args += ["-i", str(p)]

    filter_parts = []
    mix_labels = ["[0:a]"]
    for i, (start, _) in enumerate(CUES, start=1):
        delay_ms = int(start * 1000)
        filter_parts.append(f"[{i}:a]adelay={delay_ms}:all=1[a{i}]")
        mix_labels.append(f"[a{i}]")
    filter_parts.append(
        "".join(mix_labels) + f"amix=inputs={len(CUES) + 1}:normalize=0[aout]"
    )
    args += ["-filter_complex", ";".join(filter_parts)]
    args += ["-map", "[aout]", "-t", str(DURATION_SEC), "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(OUT_WAV)]

    subprocess.run(args, check=True)
    print("voice track:", OUT_WAV, f"{OUT_WAV.stat().st_size // 1024} KB")


if __name__ == "__main__":
    asyncio.run(main())
