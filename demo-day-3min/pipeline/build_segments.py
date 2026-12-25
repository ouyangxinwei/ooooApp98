# -*- coding: utf-8 -*-
"""Ken Burns 分段渲染：images/sceneXX.png 按 timeline.json 的解说排班切成 segments/segXX.mp4。
每段 30fps，缓慢推拉（zoompan，单图输入 d=总帧数，避免循环输入导致超长）+ 首尾 0.45s 淡入淡出。
前置：先跑 build_voice.py 生成 timeline.json，images/ 下 16 张插画就位。"""
import json, subprocess
from pathlib import Path
import imageio_ffmpeg

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE.parent / "images"
SEG_DIR = BASE / "segments"
SEG_DIR.mkdir(exist_ok=True)

data = json.loads((BASE / "timeline.json").read_text(encoding="utf-8"))
cues, TOTAL = data["cues"], data["total"]
ff = imageio_ffmpeg.get_ffmpeg_exe()

starts = [c["start"] for c in cues]
ends = starts[1:] + [TOTAL]
concat_lines = []

for i, (cue, st, en) in enumerate(zip(cues, starts, ends), 1):
    dur = en - st
    img = IMG_DIR / f"scene{i:02d}.png"
    out = SEG_DIR / f"seg{i:02d}.mp4"
    concat_lines.append(f"file '{out.as_posix()}'")
    if out.exists():
        out.unlink()  # 旧版长帧错误文件一律重建
    if not img.exists():
        raise FileNotFoundError(f"缺少插画: {img}")
    frames = max(1, int(round(dur * 30)))
    vf = (
        "scale=2400:1350:force_original_aspect_ratio=increase,crop=2400:1350,"
        f"zoompan=z='min(1.0+0.00032*on,1.12)':d={frames}:"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,"
        f"fade=t=in:st=0:d=0.45,fade=t=out:st={max(0.0, dur - 0.45):.3f}:d=0.45,"
        "format=yuv420p"
    )
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error",
           "-i", str(img),
           "-vf", vf, "-frames:v", str(frames),
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-r", "30", "-an", str(out)]
    subprocess.run(cmd, check=True)
    print(f"seg{i:02d} dur={dur:.2f}s frames={frames}")

(SEG_DIR / "list.txt").write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
print(f"segments={len(cues)} list={SEG_DIR / 'list.txt'}")
