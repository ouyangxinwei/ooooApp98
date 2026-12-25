# -*- coding: utf-8 -*-
"""demo 专用字幕生成：读 pipeline/timeline.json -> pipeline/subs/。画布按 2560x1440 桌面采集。"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / "timeline.json").read_text(encoding="utf-8"))
cues = data["cues"]
SUBS = BASE / "subs"
SUBS.mkdir(exist_ok=True)

PLAY_W, PLAY_H = 2560, 1440
STYLE_BLOCK = """[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Zh,Microsoft YaHei,28,&H00FFFFFF,&H000000FF,&H00202020,&H64000000,0,0,0,0,100,100,0,0,1,1.2,0,2,60,60,56,1
Style: En,Microsoft YaHei,18,&H00D8D8E0,&H000000FF,&H00202020,&H64000000,0,1,0,0,100,100,0,0,1,1.0,0,2,60,60,104,1
Style: EnOnly,Arial,28,&H00FFFFFF,&H000000FF,&H00202020,&H64000000,0,0,0,0,100,100,0,0,1,1.2,0,2,60,60,48,1
"""


def ass_time(t):
    return f"{int(t // 3600)}:{int((t % 3600) // 60):02d}:{t % 60:05.2f}"


def srt_time(t):
    h, m, s = int(t // 3600), int((t % 3600) // 60), int(t % 60)
    return f"{h:02d}:{m:02d}:{s:02d},{round((t - int(t)) * 1000):03d}"


def write_ass(path, mode):
    lines = ["[Script Info]", f"Title: {path.stem}", "ScriptType: v4.00+",
             f"PlayResX: {PLAY_W}", f"PlayResY: {PLAY_H}", "WrapStyle: 2",
             "ScaledBorderAndShadow: yes", "", STYLE_BLOCK, "", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for c in cues:
        st, en = ass_time(c["start"]), ass_time(c["end"])
        if mode == "en-only":
            lines.append(f"Dialogue: 0,{st},{en},EnOnly,,0,0,0,,{c['en']}")
        else:
            lines.append(f"Dialogue: 0,{st},{en},En,,0,0,0,,{c['en']}")
            lines.append(f"Dialogue: 0,{st},{en},Zh,,0,0,0,,{c['zh']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_srt(path):
    blocks = [f"{i}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['zh']}\n{c['en']}\n"
              for i, c in enumerate(cues, 1)]
    path.write_text("\n".join(blocks), encoding="utf-8")


write_ass(SUBS / "bilingual.ass", "bilingual")
write_ass(SUBS / "en.ass", "en-only")
write_srt(SUBS / "bilingual.srt")
print(f"cues={len(cues)} total={data['total']}s -> {SUBS}")
