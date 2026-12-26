# -*- coding: utf-8 -*-
"""第 3 场的网页版样片：scene3.html 逐帧截图，配上现有成片里同一段配音。

用法（仓库根目录）：python mcp_cli_video/web/scene3.py   需要 Chrome 或 Edge，以及已生成的插图版成片。
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output"
sys.path.insert(0, str(HERE.parent.parent / "common"))
from video import FF, FPS, Page

START, END = 25.167, 38.133  # 第 3 场在现有成片里的起止秒数
CUES = [{"start": 0, "text": "MCP 是一套开放协议，全名叫模型上下文协议。"},
        {"start": 5.566, "text": "它像一个统一的插口，"},
        {"start": 8.2, "text": "工具按同一种格式接进来，AI 就能调用。"}]

icons = {p.stem: p.read_text(encoding="utf-8") for p in (HERE / "icons").glob("*.svg")}
page_file = OUT / "work" / "scene3.html"
page_file.parent.mkdir(parents=True, exist_ok=True)
page_file.write_text((HERE / "scene3.html").read_text(encoding="utf-8")
                     .replace("__ICONS__", json.dumps(icons)).replace("__CUES__", json.dumps(CUES, ensure_ascii=False)),
                     encoding="utf-8")

source = OUT / "mcp_cli_local_cover.mp4"
new, old = OUT / "scene3_web.mp4", OUT / "scene3_old.mp4"
# 编码参数与 make_video.py 相同，避免画质忽清忽糊
codec = ["-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-qp", "10", "-bf", "0", "-g", "100000",
         "-sc_threshold", "0", "-x264-params", "ipratio=1.0:psy=0", "-pix_fmt", "yuv420p"]
cut = ["-ss", str(START), "-t", str(END - START)]
enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS),
                        "-i", "-", *cut, "-i", str(source), "-map", "0:v", "-map", "1:a", "-vf", "scale=out_range=tv",
                        *codec, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(new)], stdin=subprocess.PIPE)
page = Page(page_file.as_uri())
try:
    last, frame = None, b""
    for i in range(round((END - START) * FPS)):
        key = page.eval(f"render({i / FPS})")
        if key != last:
            last, frame = key, page.shot()
        enc.stdin.write(frame)
finally:
    page.close()
    enc.stdin.close()
if enc.wait():
    raise SystemExit("视频编码失败")
subprocess.run([FF, "-y", "-loglevel", "error", *cut, "-i", str(source), *codec, "-c:a", "aac", str(old)], check=True)
subprocess.run([FF, "-y", "-loglevel", "error", "-sseof", "-0.3", "-i", str(new), "-sseof", "-0.3", "-i", str(old),
                "-filter_complex", "[1:v]scale=960:540[a];[0:v]scale=960:540[b];[a][b]hstack", "-frames:v", "1",
                str(OUT / "work" / "compare.png")], check=True)
print(f"完成：{new}")
