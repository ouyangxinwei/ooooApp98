# -*- coding: utf-8 -*-
"""
gen_subtitles.py —— 读取 build_voice_v2.py 生成的 timeline.json，自动产出字幕：
- subs/bilingual.ass  烧录用双语字幕（En 小字在上、Zh 大字在下）
- subs/bilingual.srt  纯文本双语字幕（软字幕轨备用）
- subs/en.ass        单行英文单语字幕

样式参数（字号、MarginV、字体）集中在 STYLE_BLOCK，长片直接调整。
"""
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
TIMELINE = BASE / "timeline.json"
SUBS = BASE / "subs"

PLAY_W, PLAY_H = 1382, 1244

STYLE_BLOCK = """[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Zh,Microsoft YaHei,24,&H00FFFFFF,&H000000FF,&H00202020,&H64000000,0,0,0,0,100,100,0,0,1,1.2,0,2,40,40,36,1
Style: En,Microsoft YaHei,15,&H00D8D8E0,&H000000FF,&H00202020,&H64000000,0,1,0,0,100,100,0,0,1,1.0,0,2,40,40,68,1
Style: EnOnly,Arial,24,&H00FFFFFF,&H000000FF,&H00202020,&H64000000,0,0,0,0,100,100,0,0,1,1.2,0,2,40,40,32,1
"""


def ass_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def srt_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = round((t - int(t)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_ass(path: Path, mode: str) -> None:
    lines = [
        "[Script Info]",
        f"Title: {path.stem}",
        "ScriptType: v4.00+",
        f"PlayResX: {PLAY_W}",
        f"PlayResY: {PLAY_H}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        STYLE_BLOCK,
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for cue in cues:
        start, end = ass_time(cue["start"]), ass_time(cue["end"])
        if mode == "en-only":
            lines.append(f"Dialogue: 0,{start},{end},EnOnly,,0,0,0,,{cue['en']}")
        else:
            lines.append(f"Dialogue: 0,{start},{end},En,,0,0,0,,{cue['en']}")
            lines.append(f"Dialogue: 0,{start},{end},Zh,,0,0,0,,{cue['zh']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_srt(path: Path) -> None:
    blocks = []
    for i, cue in enumerate(cues, start=1):
        blocks.append(
            f"{i}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['zh']}\n{cue['en']}\n"
        )
    path.write_text("\n".join(blocks), encoding="utf-8")


if __name__ == "__main__":
    data = json.loads(TIMELINE.read_text(encoding="utf-8"))
    cues = data["cues"]
    SUBS.mkdir(exist_ok=True)
    write_ass(SUBS / "bilingual.ass", "bilingual")
    write_ass(SUBS / "en.ass", "en-only")
    write_srt(SUBS / "bilingual.srt")
    print(f"cues={len(cues)} total={data['total']}s -> {SUBS}")
