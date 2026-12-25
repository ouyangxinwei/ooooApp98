# -*- coding: utf-8 -*-
"""
build.py —— 由 episodes/<名称>/content.json 生成语法短片，可一次生成多集。

流程：分句配音（中日文各用各的音色）-> 按实际时长排时间轴 -> 字幕 -> 逐帧采集页面并合成 final.mp4
用法：python build.py                    # 生成所有新增或改过的集
      python build.py 名称1 名称2      # 只生成指定的集
      python build.py --check          # 只检查内容，不配音、不生成
依赖：仓库根目录 requirements.txt；Chrome 或 Edge；新文案首次配音需联网
"""
import argparse, asyncio, base64, hashlib, json, os, shutil, subprocess, sys, tempfile, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
import websocket

from content import expand

BASE = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
VOICES = {"zh": "zh-CN-XiaoxiaoNeural", "ja": "ja-JP-NanamiNeural"}
FONTS = {"zh": "Microsoft YaHei", "ja": "Yu Gothic"}
RATE = 48000
FPS = 30
TARGET = (45, 75)  # 期望时长范围（秒），超出只提醒
WORKERS = 2  # 并行采集画面的浏览器数；截图本身很吃 CPU，再多不会更快
PART_GAP, CUE_GAP, SLIDE_GAP = 0.12, 0.35, 0.6  # 句内切换语言 / 句间 / 翻页的停顿秒数
CHROME = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def lang_of(part):
    return "ja" if "ja" in part else "zh"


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


def build_timeline(ep, content):
    """给每页、每句写入 start/end，同时输出音轨。"""
    t, clips = 0.3, []
    for slide in content["slides"]:
        slide["start"] = round(t, 3)
        for cue in slide["cues"]:
            cue["start"] = round(t, 3)
            for i, part in enumerate(cue["parts"]):
                t += PART_GAP if i else 0
                audio = load_audio(voice_file(ep, part)[0])
                clips.append((t, audio))
                t += len(audio) / RATE
            cue["end"] = round(t, 3)
            t += cue.get("pause", CUE_GAP)
        t += SLIDE_GAP - CUE_GAP
    content["slides"][0]["start"] = 0
    content["total"] = round(t, 3)

    track = np.zeros(int(t * RATE) + RATE, dtype=np.float32)
    for start, audio in clips:
        i = int(start * RATE)
        track[i:i + len(audio)] += audio
    with wave.open(str(ep / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes((track[:int(t * RATE)] * 32767).astype("<i2").tobytes())
    (ep / "timeline.json").write_text(json.dumps(
        {"total": content["total"], "cues": [
            {"start": c["start"], "end": c["end"], "text": "".join(p[lang_of(p)] for p in c["parts"])}
            for s in content["slides"] for c in s["cues"]]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stamp(t, srt=False):
    n = round(t * (1000 if srt else 100))
    unit = 1000 if srt else 100
    s, frac = divmod(n, unit)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h:02d}:{m:02d}:{s:02d},{frac:03d}" if srt else f"{h}:{m:02d}:{s:02d}.{frac:02d}"


def build_subtitles(ep, content):
    ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1920", "PlayResY: 1080", "WrapStyle: 0", "",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
           "MarginL, MarginR, MarginV, Encoding",
           f"Style: Main,{FONTS['zh']},54,&H00FFFFFF,&H000000FF,&H00202020,&H78000000,1,0,0,0,100,100,0,0,1,3,0,8,90,90,890,1",
           "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    srt = []
    cues = [c for s in content["slides"] for c in s["cues"]]
    for n, c in enumerate(cues, 1):
        line = "".join(f"{{\\fn{FONTS[lang_of(p)]}}}{p[lang_of(p)]}" for p in c["parts"])
        plain = "".join(p[lang_of(p)] for p in c["parts"])
        if c.get("tr"):
            line += f"\\N{{\\fn{FONTS['zh']}\\fs40\\b0\\c&HD8E2F4&}}{c['tr']}"
            plain += "\n" + c["tr"]
        ass.append(f"Dialogue: 0,{stamp(c['start'])},{stamp(c['end'] + 0.2)},Main,,0,0,0,,{line}")
        srt.append(f"{n}\n{stamp(c['start'], True)} --> {stamp(c['end'] + 0.2, True)}\n{plain}\n")
    (ep / "subs.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    (ep / "subs.srt").write_text("\n".join(srt), encoding="utf-8")


class Page:
    """用 DevTools 协议控制一个独立的无头浏览器。"""

    def __init__(self, url):
        exe = next((p for p in CHROME if os.path.exists(p)), None)
        if not exe:
            raise RuntimeError("未找到 Chrome / Edge")
        self.profile = tempfile.mkdtemp(prefix="n1-video-")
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
                        target = next((p for p in json.load(r) if p["type"] == "page" and p["url"].startswith("file:")), None)
                except (OSError, IndexError):
                    pass
            self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=30, suppress_origin=True)
            self.call("Emulation.setDeviceMetricsOverride", width=1920, height=1080, deviceScaleFactor=1, mobile=False)
            while not self.eval("document.readyState === 'complete' && typeof render === 'function'"):
                if time.time() > deadline:
                    raise RuntimeError("页面加载失败，请在浏览器中打开 index.html 查看报错")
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


def capture(url, indexes):
    """采集一段连续的帧；画面没变就复用上一张。"""
    page = Page(url)
    try:
        overflow = page.eval("check()")
        if overflow:
            raise RuntimeError("画面放不下：" + "；".join(overflow))
        frames, last, shots = [], None, 0
        for i in indexes:
            sig = page.eval(f"render({i / FPS})")
            if sig != last:
                last, frame, shots = sig, page.shot(), shots + 1
            frames.append(frame)
        return frames, shots
    finally:
        page.close()


def render_video(ep, content):
    html = (BASE / "template.html").read_text(encoding="utf-8")
    data = json.dumps(content, ensure_ascii=False).replace("</", "<\\/")
    (ep / "index.html").write_text(html.replace("__DATA__", data), encoding="utf-8")
    url = (ep / "index.html").as_uri() + "#capture"
    chunks = np.array_split(range(round(content["total"] * FPS)), WORKERS)
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda c: capture(url, c.tolist()), chunks))
    print(f"画面：采集 {sum(shots for _, shots in results)} 张")
    subprocess.run(
        [FF, "-y", "-hide_banner", "-loglevel", "error",
         "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-", "-i", "voice.wav",
         "-vf", "ass=subs.ass,scale=out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", "final.tmp.mp4"],
        cwd=ep, input=b"".join(f for frames, _ in results for f in frames), check=True)
    (ep / "final.tmp.mp4").replace(ep / "final.mp4")


def build_key(ep):
    h = hashlib.sha1()
    for f in (ep / "content.json", BASE / "template.html", BASE / "build.py", BASE / "content.py"):
        h.update(f.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def up_to_date(ep):
    try:
        done = json.loads((ep / "timeline.json").read_text(encoding="utf-8")).get("key")
    except (OSError, ValueError):
        return False
    return (ep / "final.mp4").exists() and done == build_key(ep)


def build(ep, content):
    began = time.time()
    asyncio.run(synthesize(ep, [p for s in content["slides"] for c in s["cues"] for p in c["parts"]]))
    build_timeline(ep, content)
    build_subtitles(ep, content)
    render_video(ep, content)
    # 成片完成后才写入 key，中途失败的下次会重新生成
    path = ep / "timeline.json"
    data = {"key": build_key(ep), **json.loads(path.read_text(encoding="utf-8"))}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"完成：{ep.name}，片长 {content['total']:.1f} 秒，生成用时 {time.time() - began:.0f} 秒")
    if not TARGET[0] <= content["total"] <= TARGET[1]:
        print(f"提醒：片长不在 {TARGET[0]}～{TARGET[1]} 秒之间")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodes", nargs="*", help="episodes/ 下的目录名；不写则生成所有新增或改过的集")
    ap.add_argument("--check", action="store_true", help="只检查内容")
    args = ap.parse_args()
    every = sorted(p.parent for p in (BASE / "episodes").glob("*/content.json"))
    eps = [BASE / "episodes" / n for n in args.episodes] or (every if args.check else [e for e in every if not up_to_date(e)])

    failed, ready = [], []
    for ep in eps:  # 先检查全部内容，有问题就不浪费时间生成
        try:
            content, problems = expand(json.loads((ep / "content.json").read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError) as e:
            content, problems = None, [f"content.json 无法读取：{e!r}"]
        for p in problems:
            print(f"[{ep.name}] {p}")
        (failed if problems else ready).append((ep, content))
    print(f"检查：{len(ready)} 集通过，{len(failed)} 集有问题")
    if not args.check:
        for ep, content in ready:
            try:
                build(ep, content)
            except Exception as e:
                print(f"[{ep.name}] 生成失败：{e}")
                failed.append((ep, content))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
