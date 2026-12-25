# -*- coding: utf-8 -*-
"""三分钟“我的一天”动画配音：英文 TTS 自动排班，输出 timeline.json 与 voice-track-en.wav。
中文文案只用于字幕，不合成语音。"""
import asyncio, json, re, subprocess
from pathlib import Path
import edge_tts, imageio_ffmpeg

BASE = Path(__file__).resolve().parent
NAR = BASE / "narration"
TOTAL = 180.0
VOICE = "en-US-AriaNeural"
GAP = 0.6

CUES = [
    {"seg": "S1",
     "en": "It's six forty in the morning. My day begins in a small Tokyo apartment, soft light through the window, and the city still quiet outside the shutters.",
     "zh": "清晨六点四十，一天从东京小公寓开始，晨光透进窗板，街上还很安静。"},
    {"seg": "S2",
     "en": "After stretches and a quick wash, I make the bed, fold the blanket, and prepare for the small routine that keeps the whole day steady.",
     "zh": "舒展洗漱后整理床铺、叠好毯子，用固定的小仪式稳住一整天。"},
    {"seg": "S3",
     "en": "Breakfast is simple but steady: toast, hot coffee, and a few handwritten notes for the day, while morning light reaches the small table.",
     "zh": "早餐简单而固定：吐司、热咖啡，在小桌边手写当天几条笔记。"},
    {"seg": "S4",
     "en": "On the train, I use spare minutes for language cards. Today's focus: Japanese phrases I can reuse in shops, stations, and casual small talk.",
     "zh": "通勤列车上用碎片时间刷语言卡片，重点是商店、车站和闲聊里能直接用的日语。"},
    {"seg": "S5",
     "en": "By nine I am at the desk, two monitors open, code editor on one side and notes on the other, with a plant and a mug keeping the corner calm.",
     "zh": "九点前坐到工位：双屏打开，代码与笔记并排，一盆绿植和马克杯让角落安静下来。"},
    {"seg": "S6",
     "en": "The morning deep-work block is for focused coding: one task at a time, phone silent, sticky notes tracking progress and marking the next step.",
     "zh": "上午深度工作时间专注编码：一次一件事，手机静音，便签记录进度并标出下一步。"},
    {"seg": "S7",
     "en": "A short study break keeps Japanese alive: hiragana notes, example sentences read aloud, and a short self-recording to check my pronunciation.",
     "zh": "短暂学习间隙巩固日语：假名笔记、大声朗读例句，再录一小段核对发音。"},
    {"seg": "S8",
     "en": "Lunch is a bento at the park under the cherry tree. Between bites I review English flashcards, look up new words, and let the walk reset my eyes.",
     "zh": "在公园樱花树下吃便当，间隙复习英语卡片、查新词，走几步让眼睛休息。"},
    {"seg": "S9",
     "en": "The afternoon design session uses a whiteboard of sketches and flow diagrams; the calendar protects the next block from meeting overload.",
     "zh": "下午是设计时段：白板上的草图与流程图；日历为下一个深度时段挡住过多会议。"},
    {"seg": "S10",
     "en": "English listening practice follows: a twenty-minute podcast with headphones on, key sentences written down, new phrasal verbs saved in a notebook.",
     "zh": "接着是英语听力：戴耳机听二十分钟播客，记下关键句，把新短语动词收进笔记。"},
    {"seg": "S11",
     "en": "Then I rotate to German and Russian: short textbook units, colored sticky tabs on hard pages, and small daily streaks that never break.",
     "zh": "然后轮换德语和俄语：短小课文单元、难点页贴彩色标签，保持每天不断的小连续记录。"},
    {"seg": "S12",
     "en": "At sunset I take a short neighborhood walk. Vending machines glow, lanterns flicker, and the ordinary streets of Tokyo feel unusually calm.",
     "zh": "日落时分在街区散步：自动售货机亮着光，灯笼轻轻晃动，平常的东京街道格外安静。"},
    {"seg": "S13",
     "en": "Dinner at home is light: rice, miso soup, and seasonal vegetables. Cooking with my hands gives the mind a real break from screens.",
     "zh": "在家晚餐清淡：米饭、味噌汤与时令蔬菜；动手做饭让大脑真正离开屏幕。"},
    {"seg": "S14",
     "en": "Evening review closes the loop: one journal page, tomorrow's three priorities, and four notebooks for Japanese, English, German, and Russian.",
     "zh": "晚间复盘收尾：一页日记、明天三件要事，日英德俄四个笔记本排成一排。"},
    {"seg": "S15",
     "en": "Before sleep, a few pages of reading in warm lamplight. No notifications, no scrolling, just a book, a quiet room, and slow rest.",
     "zh": "睡前在暖灯下读几页书：不看通知、不刷手机，只有一本书、一间安静的屋子。"},
    {"seg": "S16",
     "en": "The lights go out over the Tokyo skyline. It was a small, steady day: some code, some language practice, enough rest, worth recording.",
     "zh": "东京天际线的灯一盏盏暗下。平凡稳定的一天：写代码、练语言、休息足，值得记录。"},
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
