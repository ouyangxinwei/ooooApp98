# -*- coding: utf-8 -*-
"""
make.py —— 操作真实的「慢慢计划」页面并逐帧录制，加旁白、字幕和轻音乐，输出 final.mp4。

用法：python make.py                    # 生成成片
      python make.py --still 3 17 25   # 只截取这几秒的画面到指定目录，供检查
依赖：仓库根目录 requirements.txt；Chrome 或 Edge；旁边有 daily_weekly_planner 仓库（只读取，不修改）
"""
import argparse, asyncio, json, subprocess, sys, tempfile, threading, time, wave
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent / "demo-n1-60s"))
from build import FF, FPS, RATE, Page, load_audio, synthesize, voice_file  # noqa: E402

WORKERS = 2


def serve(app_dir, demo):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a):
            super().__init__(*a, directory=str(app_dir))

        def end_headers(self):
            # 只允许访问本机：应用不会连接任何外部服务
            self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; worker-src 'none'")
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def do_GET(self):
            body = {"/__stage__.html": (BASE / "stage.html").read_bytes(),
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
    stub = Path(tempfile.gettempdir()) / "planner-demo-stub.html"
    stub.write_text("<script>function render(){}</script>", encoding="utf-8")
    page = Page(stub.as_uri())
    try:
        page.call("Page.navigate", url=f"http://127.0.0.1:{port}/__stage__.html")
        deadline = time.time() + 20
        while not page.eval("document.readyState === 'complete' && typeof prepare === 'function'"):
            if time.time() > deadline:
                raise RuntimeError("舞台页加载失败")
            time.sleep(0.1)
        page.eval("prepare()")
        return page
    except BaseException:
        page.close()
        raise


def capture(port, indexes):
    page = open_stage(port)
    try:
        frames, last, shots = [], None, 0
        for i in indexes:
            sig = page.eval(f"render({i / FPS})")
            if sig != last:
                last, frame, shots = sig, page.shot(), shots + 1
            frames.append(frame)
        return frames, shots, page.eval("state()")
    finally:
        page.close()


def music(total, voice):
    """柔和的和弦铺底加轻拨音；旁白出现时自动压低。"""
    n = int(total * RATE)
    out = np.zeros(n + RATE * 4, dtype=np.float32)
    chords = [(57, 60, 64, 67), (53, 57, 60, 64), (48, 55, 60, 64), (55, 59, 62, 67)]  # Am7 F C G
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 4.0
    for b in range(int(total / bar) + 1):
        notes = chords[b % 4]
        t = np.arange(int((bar + 1.5) * RATE)) / RATE
        env = np.minimum(1, t / 1.2) * np.minimum(1, (bar + 1.5 - t) / 1.5)
        i = int(b * bar * RATE)
        pad = sum(np.sin(2 * np.pi * hz(m) * d * t) for m in notes for d in (0.998, 1.002)) * env * 0.05
        end = min(len(out), i + len(pad))
        out[i:end] += pad[:end - i]
        for k in range(8):
            t2 = np.arange(int(1.2 * RATE)) / RATE
            f = hz(notes[(k * 3) % 4] + 12)
            pluck = (np.sin(2 * np.pi * f * t2) + 0.25 * np.sin(4 * np.pi * f * t2)) * np.exp(-t2 * 5) * np.minimum(1, t2 / 0.005) * 0.10
            j = i + int(k * bar / 8 * RATE)
            end = min(len(out), j + len(pluck))
            if j < end:
                out[j:end] += pluck[:end - j]
    out = out[:n]
    win = int(0.3 * RATE)
    c = np.cumsum(np.concatenate([np.zeros(win), (np.abs(voice[:n]) > 0.004).astype(np.float64), np.zeros(win)]))
    talk = np.clip((c[2 * win:] - c[:-2 * win]) / win * 2, 0, 1)[:n]
    out *= 1 - 0.55 * talk
    t = np.arange(n) / RATE
    out *= np.minimum(1, t / 1.0) * np.minimum(1, (total - t) / 2.5)
    return out * 0.03 / np.sqrt(np.mean(out ** 2))


def build_audio(demo):
    asyncio.run(synthesize(BASE, demo["narration"]))
    n = int(demo["total"] * RATE)
    voice = np.zeros(n + RATE * 10, dtype=np.float32)
    before = 0
    for cue in demo["narration"]:
        a = load_audio(voice_file(BASE, cue)[0])
        cue["at"] = round(max(cue["at"], before + 0.12), 3)  # 上一句没说完就顺延
        i = int(cue["at"] * RATE)
        voice[i:i + len(a)] += a
        before = cue["end"] = round(cue["at"] + len(a) / RATE, 3)
        print(f"  {cue['at']:5.2f}～{cue['end']:5.2f}  {cue['zh']}")
    if before > demo["total"] - 0.5:
        raise RuntimeError("旁白超出片长")
    mix = np.clip(voice[:n] + music(demo["total"], voice), -0.97, 0.97)
    with wave.open(str(BASE / "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((mix * 32767).astype("<i2").tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", type=Path, default=BASE.parent.parent / "daily_weekly_planner", help="应用仓库位置")
    ap.add_argument("--still", type=float, nargs="+", help="只截取这些时间点")
    ap.add_argument("--out", type=Path, default=Path(tempfile.gettempdir()), help="--still 的输出目录")
    args = ap.parse_args()
    if not (args.app / "index.html").exists():
        sys.exit(f"找不到应用：{args.app}")
    began = time.time()
    demo = json.loads((BASE / "demo.json").read_text(encoding="utf-8"))
    build_audio(demo)
    server = serve(args.app, demo)
    port = server.server_port
    if args.still:
        page = open_stage(port)
        try:
            for t in sorted(args.still):
                page.eval(f"render({t})")
                (args.out / f"still-{t:05.1f}.jpg").write_bytes(page.shot())
        finally:
            page.close()
        return
    chunks = np.array_split(range(round(demo["total"] * FPS)), WORKERS)
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda c: capture(port, c.tolist()), chunks))
    got = [m["title"] for m in results[-1][2]["meetings"]]
    if got != [m["title"] for m in demo["result"]]:
        raise RuntimeError(f"应用里实际导入的会议不对：{got}")
    print(f"画面：采集 {sum(r[1] for r in results)} 张；应用内实际导入 {len(got)} 条会议")
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                    "-i", "audio.wav", "-vf", "scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "final.tmp.mp4"],
                   cwd=BASE, input=b"".join(f for r in results for f in r[0]), check=True)
    (BASE / "final.tmp.mp4").replace(BASE / "final.mp4")
    print(f"完成：{demo['total']} 秒，用时 {time.time() - began:.0f} 秒")


if __name__ == "__main__":
    main()
