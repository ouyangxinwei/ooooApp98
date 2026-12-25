# -*- coding: utf-8 -*-
"""
render.py —— 用本机 Chrome / Edge 的显卡渲染一个三维镜头，把每一帧存成 jpg。

用法：python render.py shot08.html 输出目录 --frames 0-255 --width 1920
      python render.py shot08.html 输出目录 --frames 30,120,200 --width 960   # 只看几帧
已存在的帧会跳过，中断后可接着渲染；改过画面后请换目录或加 --force。
"""
import argparse, json, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "demo-n1-60s"))
from build import CHROME


def parse_frames(s):
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def render(page, out, frames, width=1920, samples=1, force=False, idle=60, angle="gl"):
    out.mkdir(parents=True, exist_ok=True)
    todo = [f for f in frames if force or not (out / f"{f:04d}.jpg").exists()]
    if not todo:
        return
    state = {"last": time.time(), "error": None}
    done = threading.Event()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, body=b"", kind="text/plain"):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/job":
                self.reply(json.dumps(todo).encode(), "application/json")
            else:
                self.reply((BASE / page).read_bytes(), "text/html; charset=utf-8")

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"] or 0))
            state["last"] = time.time()
            if self.path.startswith("/frame/"):
                (out / f"{int(self.path[7:]):04d}.jpg").write_bytes(body)
            elif self.path == "/info":
                print("显卡：", body.decode("utf-8", "replace"))
            else:
                if self.path == "/error":
                    state["error"] = body.decode("utf-8", "replace")
                done.set()
            self.reply()

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    exe = next((p for p in CHROME if Path(p).exists()), None)
    if not exe:
        raise RuntimeError("未找到 Chrome / Edge")
    profile = tempfile.mkdtemp(prefix="shot-")
    began = time.time()
    proc = subprocess.Popen(
        [exe, "--headless=new", "--no-first-run", "--ignore-gpu-blocklist", f"--use-angle={angle}", f"--user-data-dir={profile}",
         f"http://127.0.0.1:{server.server_port}/?job=1&w={width}&s={samples}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        while not done.wait(0.5):
            if time.time() - state["last"] > idle:
                raise RuntimeError(f"{idle} 秒没有新的画面")
        if state["error"]:
            raise RuntimeError(state["error"])
        print(f"渲染 {len(todo)} 帧，用时 {time.time() - began:.0f} 秒")
    finally:
        proc.terminate()
        proc.wait(10)
        server.shutdown()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("page"); ap.add_argument("out", type=Path)
    ap.add_argument("--frames", default="0"); ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--samples", type=int, default=1); ap.add_argument("--force", action="store_true")
    ap.add_argument("--angle", default="gl", help="显卡后端：gl / d3d11；d3d11 编译着色器可能很慢")
    a = ap.parse_args()
    render(a.page, a.out, parse_frames(a.frames), a.width, a.samples, a.force, angle=a.angle)
