# -*- coding: utf-8 -*-
"""
record_headless.py —— 用 Chrome DevTools Protocol screencast 无头采集页面，
不依赖桌面前台窗口，绕开 gdigrab 抓不到被遮挡窗口的限制。

输出：无音频画面 mp4（随后由 mux.ps1 叠加配音与字幕）。
依赖：pip install websocket-client imageio imageio-ffmpeg pillow
用法：python record_headless.py --seconds 300 --out recordings/headless-full.mp4
"""
import argparse, base64, io, json, os, subprocess, time, urllib.request, urllib.parse
from pathlib import Path

import websocket
import imageio
import numpy as np
from PIL import Image

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_chrome():
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    raise RuntimeError("未找到 Chrome / Edge")


def http_json(path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:9222{path}", method=method, data=b"")
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=float, default=300.0)
    ap.add_argument("--out", default="recordings/headless-full.mp4")
    ap.add_argument("--url", default="file:///C:/Users/shiniouyou/Dola/chats/2026-12-25/new-chat/demo-5min-dashboard/index.html")
    args = ap.parse_args()

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    profile = Path(os.environ["TEMP"]) / "cdp-demo-profile"

    chrome = subprocess.Popen([
        find_chrome(), "--headless=new", "--disable-gpu",
        "--remote-debugging-port=9222", "--window-size=2560,1440",
        "--hide-scrollbars", "--no-first-run", "--user-data-dir=" + str(profile),
        args.url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        time.sleep(4)
        pages = http_json("/json/list")
        page = next((p for p in pages if p.get("type") == "page" and "index.html" in p.get("url", "")), None)
        if page is None:
            page = http_json("/json/new?" + urllib.parse.quote(args.url, ":/?=&"), method="PUT")

        ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=10)
        mid = 0

        def send(method, params=None):
            nonlocal mid
            mid += 1
            ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            return mid

        send("Page.enable")
        send("Page.reload", {"ignoreCache": True})
        time.sleep(3)
        send("Page.startScreencast", {"format": "jpeg", "quality": 82,
                                      "maxWidth": 2560, "maxHeight": 1440})
        frames = []
        start = time.time()
        while time.time() - start < args.seconds:
            ws.settimeout(1.0)
            try:
                msg = json.loads(ws.recv())
            except websocket.WebSocketTimeoutException:
                continue
            if msg.get("method") == "Page.screencastFrame":
                params = msg["params"]
                frames.append((params["metadata"].get("timestamp", time.time()),
                               base64.b64decode(params["data"])))
                send("Page.screencastFrameAck", {"sessionId": params["sessionId"]})
        send("Page.stopScreencast")
        ws.close()

        frames.sort(key=lambda x: x[0])
        fps_real = len(frames) / args.seconds if frames else 10.0
        print(f"frames={len(frames)} fps={fps_real:.2f} writing {out}")
        writer = imageio.get_writer(str(out), fps=fps_real, codec="libx264",
                                     pixelformat="yuv420p",
                                     output_params=["-crf", "26", "-preset", "veryfast"])
        for _, b in frames:
            im = Image.open(io.BytesIO(b)).convert("RGB")
            writer.append_data(np.array(im))
        writer.close()
        print("OK", out, f"{out.stat().st_size // 1024} KB")
    finally:
        chrome.terminate()


if __name__ == "__main__":
    main()
