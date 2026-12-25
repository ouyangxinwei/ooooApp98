# -*- coding: utf-8 -*-
"""
app_demo.py —— 操作真实的「慢慢计划」页面并逐帧录制，加旁白、字幕和轻音乐，输出 <视频目录>/final.mp4。

用法：python app_demo.py 视频目录            # 检查后生成成片；只重新截取变化的画面
      python app_demo.py 视频目录 --check    # 只检查画面，不录制
      python app_demo.py 视频目录 --still 3 17 25   # 只截取这几秒的画面到 --out 目录
视频目录里要有 demo.json（时间、旁白、操作）和 panels.html（应用之外的说明画面）
依赖：仓库根目录 requirements.txt；Chrome 或 Edge；旁边有 daily_weekly_planner 仓库（只读取，不修改）
"""
import argparse, asyncio, json, sys, tempfile, threading, time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
from video import FPS, RATE, Page, load_audio, music, mux, record, synthesize, voice_file, write_wav


def serve(app_dir, demo, base):
    # 应用从加载起就使用固定时间，画面才能每次一致；只改返回给浏览器的内容，不改应用文件
    clock = f"""<script>(()=>{{const R=Date,T=new R('{demo["today"]}T10:00:00+09:00').getTime();
    window.Date=class extends R{{constructor(...a){{a.length?super(...a):super(T)}}static now(){{return T}}}}}})()</script>"""

    inside, outside = (base / "panels.html").read_text(encoding="utf-8").split("<!--OUTSIDE-->")
    stage = (BASE / "app_stage.html").read_text(encoding="utf-8").replace("<!--PANELS-->", inside).replace("<!--PANELS_OUTSIDE-->", outside).encode()

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a):
            super().__init__(*a, directory=str(app_dir))

        def end_headers(self):
            # 只允许访问本机：应用不会连接任何外部服务
            self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; worker-src 'none'")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_GET(self):
            body = {"/__stage__.html": stage,
                    "/index.html": (app_dir / "index.html").read_bytes().replace(b"<head>", b"<head>" + clock.encode(), 1),
                    "/__demo__.json": json.dumps(demo, ensure_ascii=False).encode()}.get(self.path)
            if body is None:
                return super().do_GET()
            self.send_response(200)
            self.send_header("Content-Type", ("text/html" if self.path.endswith("html") else "application/json") + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    ThreadingHTTPServer.request_queue_size = 128  # 默认 5，两个浏览器同时加载会丢连接
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def open_stage(port):
    page = Page(f"http://127.0.0.1:{port}/__stage__.html", ready="typeof prepare === 'function'")
    try:
        page.eval("prepare()")
        return page
    except BaseException:
        page.close()
        raise


def check(port):
    """录制前先快速走一遍全部操作，返回发现的画面问题。"""
    page = open_stage(port)
    try:
        return page.eval("check()")
    finally:
        page.close()


def build_audio(demo, base):
    asyncio.run(synthesize(base, demo["narration"]))
    n = int(demo["total"] * RATE)
    voice = np.zeros(n + RATE * 10, dtype=np.float32)
    before = 0
    for cue in demo["narration"]:
        a = load_audio(voice_file(base, cue)[0])
        planned = cue["at"]
        cue["at"] = round(max(planned, before + 0.12), 3)  # 上一句没说完就顺延
        if cue["at"] - planned > 0.3:
            print(f"  提醒：下一句被顺延了 {cue['at'] - planned:.1f} 秒")
        i = int(cue["at"] * RATE)
        voice[i:i + len(a)] += a
        before = cue["end"] = round(cue["at"] + len(a) / RATE, 3)
        print(f"  {cue['at']:5.2f}～{cue['end']:5.2f}  {cue['zh']}")
    if before > demo["total"] - 0.5:
        raise RuntimeError("旁白超出片长")
    mix = np.clip(voice[:n] + music(demo["total"], voice, **demo.get("music", {})), -0.97, 0.97)
    write_wav(base / "audio.wav", mix)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base", type=Path, metavar="视频目录")
    ap.add_argument("--app", type=Path, default=BASE.parent.parent / "daily_weekly_planner", help="应用仓库位置")
    ap.add_argument("--check", action="store_true", help="只检查画面，不录制")
    ap.add_argument("--still", type=float, nargs="+", help="只截取这些时间点")
    ap.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()), help="--still 的输出目录")
    args = ap.parse_args()
    if not (args.app / "index.html").exists():
        sys.exit(f"找不到应用：{args.app}")
    began, base = time.time(), args.base.resolve()
    demo = json.loads((base / "demo.json").read_text(encoding="utf-8"))
    build_audio(demo, base)
    server = serve(args.app, demo, base)
    port = server.server_port
    problems = check(port)
    print(f"画面检查：{len(problems)} 个问题")
    for p in problems:
        print("  " + p)
    if args.still:
        page = open_stage(port)
        try:
            for t in sorted(args.still):
                page.eval(f"render({t})")
                (args.out / f"still-{t:05.1f}.jpg").write_bytes(page.shot())
        finally:
            page.close()
    if problems:
        sys.exit(1)
    if args.still or args.check:
        return
    shots, wrong = record(lambda: open_stage(port), round(demo["total"] * FPS), base / ".cache", finish="verify()")
    if wrong:
        raise RuntimeError("；".join(wrong))
    print(f"画面：新截图 {shots} 张，其余复用；应用内的操作结果已核对")
    mux(base / ".cache", base / "audio.wav", base / "final.mp4")
    print(f"完成：{demo['total']} 秒，用时 {time.time() - began:.0f} 秒")


if __name__ == "__main__":
    main()
