# -*- coding: utf-8 -*-
"""
build_voice_v2.py —— 长片自动排班配音（升级替代 build_voice.py 的固定秒数写法）。

流程：
1. 按 CUES 用 edge-tts 生成中/英分句 mp3（已有文件自动复用）；
2. 探测每条 mp3 实际时长，自动计算 start/end（句间留 GAP 秒停顿）；
3. 输出 timeline.json 供 gen_subtitles.py 使用；
4. 用 adelay + amix 混成 narration/voice-track-zh.wav 与 voice-track-en.wav。

长片使用方法：只改下方 CUES（seg / zh / en 文案），其余逻辑不动。
依赖：pip install edge-tts imageio imageio-ffmpeg
"""
import asyncio
import json
import re
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

BASE = Path(__file__).resolve().parent
NAR = BASE / "narration"

VOICES = {
    "zh": "zh-CN-XiaoxiaoNeural",
    "en": "en-US-AriaNeural",
}
GAP = 0.8  # 句间停顿秒数

# 样例文案（沿用待办清单 5 句；新样片整段替换此列表即可）
CUES = [
    {"seg": "S1",
     "zh": "这是复刻前端微需求的本地待办清单，纯前端、离线可用。",
     "en": "This demo shows a local to-do list built from a common frontend micro-requirement."},
    {"seg": "S2",
     "zh": "第一步，输入任务按回车添加，底部自动统计条数。",
     "en": "First, type a task and press Enter; the count updates automatically."},
    {"seg": "S3",
     "zh": "继续添加任务，现在共有三条待办。",
     "en": "Add more tasks; the list now shows three items."},
    {"seg": "S4",
     "zh": "第三步，删除中间一条，计数同步变成二项。",
     "en": "Third, remove one item; the count drops to two."},
    {"seg": "S5",
     "zh": "最后一键清空列表，回到待办零项。",
     "en": "Finally, clear all and return to zero items."},
]


async def gen_one(lang: str, idx: int, text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    communicate = edge_tts.Communicate(text, VOICES[lang])
    await communicate.save(str(path))


def probe_duration(path: Path) -> float:
    """用 ffmpeg 解析音频秒数，避免依赖 ffprobe。"""
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.run(
        [ff, "-hide_banner", "-i", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", proc.stderr)
    if not m:
        return 0.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def build_track(lang: str, schedule: list, total: float) -> Path:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total:.2f}"]
    for i in range(1, len(schedule) + 1):
        args += ["-i", str(NAR / lang / f"c{i}.mp3")]

    parts, labels = [], ["[0:a]"]
    for n, cue in enumerate(schedule, start=1):
        ms = int(cue["start"] * 1000)
        parts.append(f"[{n}:a]adelay={ms}:all=1[a{n}]")
        labels.append(f"[a{n}]")
    parts.append("".join(labels) + f"amix=inputs={len(schedule) + 1}:normalize=0[aout]")

    out = NAR / f"voice-track-{lang}.wav"
    args += ["-filter_complex", ";".join(parts),
             "-map", "[aout]", "-t", f"{total:.2f}",
             "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out)]
    subprocess.run(args, check=True)
    return out


async def main():
    schedule = []
    t = 0.0
    for i, cue in enumerate(CUES, start=1):
        for lang in VOICES:
            await gen_one(lang, i, cue[lang], NAR / lang / f"c{i}.mp3")
        dur = probe_duration(NAR / "zh" / f"c{i}.mp3")
        schedule.append({
            "idx": i, "seg": cue["seg"],
            "start": round(t, 2), "end": round(t + dur, 2), "dur": round(dur, 2),
            "zh": cue["zh"], "en": cue["en"],
        })
        t += dur + GAP

    total = max(0.0, t - GAP)
    timeline = {"total": round(total, 2), "gap": GAP, "voices": VOICES, "cues": schedule}
    (BASE / "timeline.json").write_text(
        json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")

    for lang in VOICES:
        out = build_track(lang, schedule, total)
        print(f"{lang}: {out} ({out.stat().st_size // 1024} KB)")

    print(f"total={total:.2f}s cues={len(schedule)} timeline=timeline.json")


if __name__ == "__main__":
    asyncio.run(main())
