# -*- coding: utf-8 -*-
"""语法片字幕：英文大号在上，中文翻译在下（比样片字幕明显加大）。
输出 subs/grammar.ass（烧录）与 subs/grammar.srt（备用）。"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
data = json.loads((BASE / "timeline.json").read_text(encoding="utf-8"))
cues = data["cues"]
SUBS = BASE / "subs"
SUBS.mkdir(exist_ok=True)

PLAY_W, PLAY_H = 2544, 1360
STYLE_BLOCK = """[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EnBig,Arial,42,&H00FFFFFF,&H000000FF,&H00202020,&H78000000,1,0,0,0,100,100,0,0,1,2.0,0,2,80,80,72,1
Style: ZhMid,Microsoft YaHei,26,&H00D8E2F4,&H000000FF,&H00202020,&H78000000,0,0,0,0,100,100,0,0,1,1.4,0,2,80,80,128,1
"""


def ass_time(t):
    return f"{int(t // 3600)}:{int((t % 3600) // 60):02d}:{t % 60:05.2f}"


def srt_time(t):
    h, m, s = int(t // 3600), int((t % 3600) // 60), int(t % 60)
    return f"{h:02d}:{m:02d}:{s:02d},{round((t - int(t)) * 1000):03d}"


lines = ["[Script Info]", "Title: grammar-bilingual", "ScriptType: v4.00+",
         f"PlayResX: {PLAY_W}", f"PlayResY: {PLAY_H}", "WrapStyle: 2",
         "ScaledBorderAndShadow: yes", "", STYLE_BLOCK, "", "[Events]",
         "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
blocks = []
for c in cues:
    st, en = ass_time(c["start"]), ass_time(c["end"])
    lines.append(f"Dialogue: 0,{st},{en},EnBig,,0,0,0,,{c['en']}")
    lines.append(f"Dialogue: 0,{st},{en},ZhMid,,0,0,0,,{c['zh']}")
    blocks.append(f"{c['idx']}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['en']}\n{c['zh']}\n")

(SUBS / "grammar.ass").write_text("\n".join(lines) + "\n", encoding="utf-8")
(SUBS / "grammar.srt").write_text("\n".join(blocks), encoding="utf-8")
print(f"cues={len(cues)} total={data['total']}s styles=EnBig42/ZhMid26 -> {SUBS}")
