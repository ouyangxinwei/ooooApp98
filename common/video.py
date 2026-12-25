# -*- coding: utf-8 -*-
"""
video.py —— 各个视频共用的部分：配音、音频处理、轻音乐、无头浏览器、按画面缓存的逐帧录制。

依赖：仓库根目录 requirements.txt；Chrome 或 Edge；新文案首次配音需联网
"""
import asyncio, base64, hashlib, json, os, shutil, subprocess, tempfile, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
import websocket

FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICES = {"zh": "zh-CN-XiaoxiaoNeural", "ja": "ja-JP-NanamiNeural", "en": "en-US-AriaNeural"}
FONTS = {"zh": "Microsoft YaHei", "ja": "Yu Gothic", "en": "Segoe UI"}
RATE = 48000
FPS = 30
CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def lang_of(part):
    return next((k for k in VOICES if k != "zh" and k in part), "zh")


def voice_file(ep, part):
    """文件名取自音色和文案：改了文案会自动重新配音，没改则复用。"""
    lang = lang_of(part)
    text = part.get("read", part[lang])  # read 可指定读法，不影响字幕
    key = hashlib.sha1(f"{VOICES[lang]}|{text}".encode("utf-8")).hexdigest()[:12]
    return ep / "narration" / f"{lang}-{key}.mp3", text, VOICES[lang]


async def synthesize(ep, parts):
    limit = asyncio.Semaphore(4)

    async def one(path, text, voice):
        async with limit:
            tmp = path.with_suffix(".part")
            await edge_tts.Communicate(text, voice).save(str(tmp))
            tmp.replace(path)

    (ep / "narration").mkdir(exist_ok=True)
    jobs = {f[0]: f for f in (voice_file(ep, p) for p in parts) if not f[0].exists()}
    await asyncio.gather(*(one(*j) for j in jobs.values()))
    print(f"配音：新生成 {len(jobs)} 条")


def load_audio(path):
    """解码、去掉首尾静音，并统一音量。"""
    raw = subprocess.run([FF, "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    loud = np.flatnonzero(np.abs(a) > 0.01)
    if not len(loud):
        raise RuntimeError(f"配音没有声音: {path}")
    pad = int(0.04 * RATE)
    a = a[max(0, loud[0] - pad):loud[-1] + pad]
    return a * min(0.1 / np.sqrt(np.mean(a ** 2)), 0.95 / np.abs(a).max())


def write_wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((samples * 32767).astype("<i2").tobytes())


def music(total, voice, bar=4.0, mood="calm"):
    """和弦铺底加轻拨音；旁白出现时自动压低。bar 是每小节秒数，越小越轻快；mood 可选 calm / bright。"""
    n = int(total * RATE)
    out = np.zeros(n + RATE * 4, dtype=np.float32)
    chords = {"calm": [(57, 60, 64, 67), (53, 57, 60, 64), (48, 55, 60, 64), (55, 59, 62, 67)],  # Am7 F C G
              "bright": [(60, 64, 67, 71), (55, 59, 62, 67), (57, 60, 64, 67), (53, 57, 60, 65)]}[mood]  # Cmaj7 G Am7 F
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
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


def stamp(t, srt=False):
    n = round(t * (1000 if srt else 100))
    unit = 1000 if srt else 100
    s, frac = divmod(n, unit)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h:02d}:{m:02d}:{s:02d},{frac:03d}" if srt else f"{h}:{m:02d}:{s:02d}.{frac:02d}"


class Page:
    """用 DevTools 协议控制一个独立的无头浏览器。"""

    def __init__(self, url, ready="typeof render === 'function'"):
        exe = next((p for p in CHROME if os.path.exists(p)), None)
        if not exe:
            raise RuntimeError("未找到 Chrome / Edge")
        self.profile = tempfile.mkdtemp(prefix="video-page-")
        self.proc = subprocess.Popen(
            [exe, "--headless=new", "--disable-gpu", "--remote-debugging-port=0", "--hide-scrollbars", "--no-first-run",
             f"--user-data-dir={self.profile}", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.ws, self.n = None, 0
        try:
            port_file = Path(self.profile) / "DevToolsActivePort"
            deadline = time.time() + 20
            target = None
            while not target:
                if time.time() > deadline:
                    raise RuntimeError("浏览器启动超时")
                time.sleep(0.2)
                try:
                    port = port_file.read_text().split()[0]
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=5) as r:
                        target = next((p for p in json.load(r) if p["type"] == "page" and p["url"].startswith(url.split(":")[0] + ":")), None)
                except (OSError, IndexError):
                    pass
            self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=30, suppress_origin=True)
            self.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
            while not self.eval(f"document.readyState === 'complete' && {ready}"):
                if time.time() > deadline:
                    raise RuntimeError("页面加载失败，请在浏览器中打开该页面查看报错")
                time.sleep(0.1)
            self.eval("document.fonts.ready.then(() => true)")
        except BaseException:
            self.close()
            raise

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg["result"]

    def eval(self, js):
        r = self.call("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(f"页面脚本出错: {r['exceptionDetails']}")
        return r["result"].get("value")

    def shot(self):
        return base64.b64decode(self.call("Page.captureScreenshot", format="jpeg", quality=95)["data"])

    def close(self):
        if self.ws:
            self.ws.close()
        self.proc.terminate()
        self.proc.wait(10)
        shutil.rmtree(self.profile, ignore_errors=True)


def record(open_page, count, cache, workers=2, finish=None):
    """
    逐帧录制成无声视频 cache/video.mp4，返回 (新截图数, finish 在最后一帧的结果)。
    页面的 render(t) 要返回“画面指纹”：指纹相同就代表画面相同，直接复用以前的截图；整段都没变则连编码也跳过。
    """
    cache.mkdir(exist_ok=True)

    def work(indexes):
        page, keys, shots = open_page(), [], 0
        try:
            for i in indexes:
                key = hashlib.sha1(page.eval(f"render({i / FPS})").encode()).hexdigest()
                if key not in keys[-1:]:
                    path = cache / f"{key}.jpg"
                    if not path.exists():
                        tmp = path.with_suffix(f".{indexes[0]}.part")
                        tmp.write_bytes(page.shot())
                        tmp.replace(path)
                        shots += 1
                keys.append(key)
            return keys, shots, page.eval(finish) if finish else None
        finally:
            page.close()

    chunks = [c.tolist() for c in np.array_split(range(count), workers)]
    with ThreadPoolExecutor(workers) as pool:
        results = list(pool.map(work, chunks))
    keys = [k for r in results for k in r[0]]
    video, listing = cache / "video.mp4", cache / "frames.txt"
    text = "\n".join(keys)
    if not (video.exists() and listing.exists() and listing.read_text() == text):
        tmp = cache / "video.tmp.mp4"
        enc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                                "-vf", "scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(tmp)],
                               stdin=subprocess.PIPE)
        for k in keys:
            enc.stdin.write((cache / f"{k}.jpg").read_bytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("视频编码失败")
        tmp.replace(video)
        listing.write_text(text)
        used = set(keys)
        for f in cache.glob("*.jpg"):  # 只保留这一版用到的截图
            if f.stem not in used:
                f.unlink()
    return sum(r[1] for r in results), results[-1][2]


def mux(cache, audio, out):
    """给 record 的画面配上声音，画面不重新编码。"""
    tmp = out.with_suffix(".tmp.mp4")
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(cache / "video.mp4"), "-i", str(audio), "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)], check=True)
    try:
        tmp.replace(out)
    except PermissionError:  # 成片正在被播放器打开
        out = out.with_name(out.stem + "-new.mp4")
        tmp.replace(out)
        print(f"提醒：原成片正被其他程序占用，新版另存为 {out.name}")
    return out
