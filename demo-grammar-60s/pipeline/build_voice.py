# -*- coding: utf-8 -*-
"""60 秒 C1 语法片配音：英文 TTS 自动排班，输出 timeline.json 与 voice-track-en.wav。
中文文案只用于字幕，不合成语音。"""
import asyncio, json, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg

BASE = Path(__file__).resolve().parent
NAR = BASE / "narration"
TOTAL = 60.0
VOICE = "en-US-AriaNeural"
GAP = 0.5

CUES = [
    {"seg": "S1",
     "en": "Welcome to the third conditional, a C1 structure for imaginary situations in the past.",
     "zh": "欢迎学习第三条件句：表达过去假想情况的 C1 结构。"},
    {"seg": "S2",
     "en": "Form: if plus the past perfect; the main clause uses would, could, or might plus have and the past participle.",
     "zh": "结构：if 加过去完成时；主句用 would、could 或 might 加 have 加过去分词。"},
    {"seg": "S3",
     "en": "Use it for an unreal past result. The situation did not happen, so the result is only hypothetical.",
     "zh": "用于与过去事实相反的结果；事情没有发生，结果只是假想。"},
    {"seg": "S4",
     "en": "Examples: She might have passed if she had revised more. They can't have known. We would have helped if you had asked.",
     "zh": "例句：多复习也许就通过；他们不可能知道；你开口我们本会帮忙。"},
    {"seg": "S5",
     "en": "Common mistake: do not say if I would have known. Use if I had known in the if-clause, and would have done in the main clause.",
     "zh": "常见错误：不说 if I would have known；从句用过去完成时，主句用 would have done。"},
    {"seg": "S6",
     "en": "Practice: if she had taken the job, she would have moved to Osaka. Notice this form in real podcasts and articles.",
     "zh": "练习句：她若接受那份工作，就会搬去大阪；在真实语料中留意这个结构。"},
]


async def gen_one(idx, text, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    await edge_tts.Communicate(text, VOICE).save(str(path))


def probe_duration(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run([ff, "-hide_banner", "-i", str(path)],
                        capture_output=True, text=True, encoding="utf-8", errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", p.stderr)
    if not m:
        return 0.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def build_track(schedule):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={TOTAL:.2f}"]
    for i in range(1, len(schedule) + 1):
        args += ["-i", str(NAR / f"c{i}.mp3")]
    parts, labels = [], ["[0:a]"]
    for n, cue in enumerate(schedule, 1):
        ms = int(cue["start"] * 1000)
        parts.append(f"[{n}:a]adelay={ms}:all=1[a{n}]")
        labels.append(f"[a{n}]")
    parts.append("".join(labels) + f"amix=inputs={len(schedule) + 1}:normalize=0[aout]")
    out = NAR / "voice-track-en.wav"
    args += ["-filter_complex", ";".join(parts), "-map", "[aout]", "-t", f"{TOTAL:.2f}",
             "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out)]
    subprocess.run(args, check=True)
    return out


async def main():
    schedule, t = [], 0.0
    for i, cue in enumerate(CUES, 1):
        await gen_one(i, cue["en"], NAR / f"c{i}.mp3")
        dur = probe_duration(NAR / f"c{i}.mp3")
        schedule.append({"idx": i, "seg": cue["seg"], "start": round(t, 2),
                         "end": round(t + dur, 2), "dur": round(dur, 2),
                         "en": cue["en"], "zh": cue["zh"]})
        t += dur + GAP
    (BASE / "timeline.json").write_text(json.dumps(
        {"total": TOTAL, "gap": GAP, "voice": VOICE, "cues": schedule},
        ensure_ascii=False, indent=2), encoding="utf-8")
    out = build_track(schedule)
    print(f"spoken_until={schedule[-1]['end']}s padded_to={TOTAL}s cues={len(schedule)} {out.name}")


if __name__ == "__main__":
    asyncio.run(main())
