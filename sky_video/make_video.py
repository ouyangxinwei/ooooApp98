"""自动生成科普视频《天空为什么是蓝色的》：文案 → 配图 → 配音 → 字幕 → 合成。

用法见 README.md。默认输出到本脚本旁的 output/ 目录。
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import io
import json
import math
import random
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
RATE = 48000          # 音频采样率
GAP = 0.3             # 每句话后的停顿（秒）
USER_AGENT = "science-video-script/1.0"

# ---------------------------------------------------------------- 文案
# 内置文案已按瑞利散射理论写好。draw 指定本地插图；prompt 非空时可改用 AI 生图。
BUILTIN = {
    "title": "天空为什么是蓝色的？",
    "scenes": [
        {"draw": "day",
         "prompt": "wide bright blue sky with a few white clouds over green hills, photorealistic",
         "lines": ["抬头看看天空，它为什么是蓝色的？",
                   "是因为海水的倒影吗？",
                   "并不是，答案藏在阳光和空气里。"]},
        {"draw": "spectrum", "prompt": "",
         "lines": ["阳光看起来是白色的，",
                   "其实它由许多颜色的光混合而成。",
                   "红光的波长长，蓝光和紫光的波长短。"]},
        {"draw": "scatter", "prompt": "",
         "lines": ["阳光进入大气层，会撞上氮气和氧气分子。",
                   "这些分子比光的波长小得多，",
                   "它们会把光向四面八方散开，这叫瑞利散射。"]},
        {"draw": "chart", "prompt": "",
         "lines": ["散射的强度，和波长的四次方成反比。",
                   "波长越短，散射得越厉害。",
                   "蓝光被散射的强度，大约是红光的六倍。",
                   "所以无论看向哪里，都有蓝光射进你的眼睛。"]},
        {"draw": "violet", "prompt": "",
         "lines": ["紫光波长更短，天空为什么不是紫色的？",
                   "因为阳光里的紫光本来就比蓝光少，",
                   "一部分还在高空被吸收了，",
                   "而且人眼对紫光不如对蓝光敏感。"]},
        {"draw": "sunset",
         "prompt": "orange and red sunset sky over the sea, sun near the horizon, photorealistic",
         "lines": ["到了傍晚，阳光要斜着穿过更厚的大气层。",
                   "蓝光在半路上就被散射掉了，",
                   "剩下的红光和橙光，染出了美丽的晚霞。"]},
    ],
}


def ollama_script(topic: str, model: str) -> dict:
    """用本地 Ollama 写文案。生成内容可能有科学错误，发布前请人工核对。"""
    instruction = (
        f"请为科普视频《{topic}》写中文解说词。只输出 JSON，格式："
        '{"title":"标题","scenes":[{"prompt":"English image prompt, no text in image",'
        '"lines":["一句不超过22个汉字的解说"]}]}。'
        "共 5 个场景，每个场景 3 句。内容必须科学准确。"
    )
    body = json.dumps({"model": model, "prompt": instruction,
                       "format": "json", "stream": False}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(json.loads(resp.read())["response"])


def validate(script: dict) -> dict:
    scenes = script.get("scenes")
    if not script.get("title") or not isinstance(scenes, list) or not scenes:
        raise ValueError("文案缺少 title 或 scenes")
    for i, scene in enumerate(scenes, 1):
        lines = scene.get("lines")
        if not isinstance(lines, list) or not lines or not all(
                isinstance(s, str) and s.strip() for s in lines):
            raise ValueError(f"第 {i} 个场景的 lines 必须是非空字符串列表")
    return script


# ---------------------------------------------------------------- 绘图工具
def font(size: int, path: str | None = None) -> ImageFont.FreeTypeFont:
    candidates = [path] if path else [
        r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf", "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return ImageFont.truetype(c, size)
    raise SystemExit("找不到中文字体，请用 --font 指定一个 .ttf/.ttc 文件")


def gradient(top: tuple, bottom: tuple) -> Image.Image:
    strip = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        strip.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return strip.resize((W, H))


def arrow(d: ImageDraw.ImageDraw, start, end, color, width=10, head=34):
    d.line([start, end], fill=color, width=width)
    a = math.atan2(end[1] - start[1], end[0] - start[0])
    tip = [end] + [(end[0] - head * math.cos(a + s), end[1] - head * math.sin(a + s))
                   for s in (-0.45, 0.45)]
    d.polygon(tip, fill=color)


def label(d, xy, text, size, fontpath, color="white", anchor="mm"):
    d.text(xy, text, font=font(size, fontpath), fill=color, anchor=anchor,
           stroke_width=3, stroke_fill=(10, 20, 40))


# ---------------------------------------------------------------- 本地插图
# 底部约 220px 留给字幕。
def draw_scene(kind: str, fontpath: str | None) -> Image.Image:
    rng = random.Random(7)
    navy = ((8, 18, 45), (25, 55, 105))

    if kind == "day":
        img = gradient((30, 100, 210), (175, 220, 250))
        d = ImageDraw.Draw(img)
        d.ellipse([1500, 110, 1700, 310], fill=(255, 236, 130))
        for cx, cy in [(350, 260), (900, 420), (1350, 520)]:
            for dx, dy, r in [(-90, 20, 70), (0, -10, 105), (100, 25, 75)]:
                d.ellipse([cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r], fill="white")
        d.ellipse([-500, 780, 1200, 1600], fill=(70, 150, 75))
        d.ellipse([700, 830, 2500, 1700], fill=(50, 120, 60))
        return img

    if kind == "sunset":
        img = gradient((55, 40, 100), (255, 140, 60))
        d = ImageDraw.Draw(img)
        d.ellipse([820, 610, 1100, 890], fill=(255, 200, 90))
        d.rectangle([0, 760, W, H], fill=(40, 30, 60))
        for _ in range(90):
            x, y = rng.randint(650, 1270), rng.randint(775, 1060)
            d.line([(x - 40, y), (x + 40, y)], fill=(240, 130, 60), width=5)
        label(d, (960, 130), "傍晚：阳光穿过的大气路程更长", 60, fontpath)
        return img

    img = gradient(*navy)
    d = ImageDraw.Draw(img)

    if kind == "spectrum":
        label(d, (960, 100), "白光 = 多种颜色的光", 72, fontpath)
        arrow(d, (120, 430), (640, 470), "white", 28, 60)
        label(d, (330, 370), "阳光", 52, fontpath)
        d.polygon([(780, 230), (560, 680), (1000, 680)], outline=(200, 230, 255), width=8)
        colors = [("红", (235, 60, 60)), ("橙", (245, 140, 40)), ("黄", (245, 215, 50)),
                  ("绿", (70, 200, 90)), ("蓝", (60, 140, 245)), ("紫", (160, 90, 220))]
        for i, (name, c) in enumerate(colors):
            y = 270 + i * 105
            arrow(d, (890, 470), (1600, y), c, 16, 40)
            label(d, (1670, y), name, 52, fontpath, c)
        label(d, (1810, 270), "波长长", 34, fontpath)
        label(d, (1810, 795), "波长短", 34, fontpath)

    elif kind == "scatter":
        label(d, (960, 90), "瑞利散射", 72, fontpath)
        arrow(d, (60, 480), (770, 480), "white", 24, 55)
        label(d, (330, 420), "阳光", 52, fontpath)
        for _ in range(45):
            x, y = rng.randint(650, 1500), rng.randint(200, 800)
            d.ellipse([x, y, x + 24, y + 24], fill=(150, 175, 210))
        for deg in range(0, 360, 40):
            a = math.radians(deg + 20)
            arrow(d, (800, 480), (800 + 290 * math.cos(a), 480 + 290 * math.sin(a)),
                  (80, 165, 255), 12)
        d.ellipse([760, 440, 840, 520], fill=(235, 240, 255))
        arrow(d, (850, 490), (1840, 490), (240, 80, 70), 14, 45)
        label(d, (1600, 430), "红光大多直接穿过", 42, fontpath, (255, 150, 140))
        label(d, (1250, 230), "蓝光散向四面八方", 46, fontpath, (140, 200, 255))

    elif kind == "chart":
        label(d, (960, 100), "散射强度 ∝ 1 / 波长⁴", 76, fontpath)
        base = 760
        d.line([(360, base), (1560, base)], fill="white", width=5)
        bars = [("红光", 700, (235, 70, 60)), ("绿光", 550, (70, 200, 90)),
                ("蓝光", 450, (60, 140, 245))]
        for i, (name, nm, c) in enumerate(bars):
            ratio = (700 / nm) ** 4
            x, top = 480 + i * 380, base - ratio * 90
            d.rectangle([x, top, x + 200, base], fill=c)
            label(d, (x + 100, top - 45), f"{ratio:.1f} 倍", 52, fontpath)
            label(d, (x + 100, base + 50), f"{name} {nm}nm", 44, fontpath)

    elif kind == "violet":
        label(d, (960, 110), "为什么不是紫色？", 76, fontpath)
        items = [("阳光中的紫光较少", (160, 90, 220)), ("高空吸收了一部分", (110, 120, 230)),
                 ("人眼对蓝光更敏感", (60, 140, 245))]
        for i, (text, c) in enumerate(items):
            y = 260 + i * 190
            d.rounded_rectangle([460, y, 1460, y + 140], radius=40, fill=c)
            label(d, (960, y + 70), f"{i + 1}. {text}", 58, fontpath)

    else:  # 其他主题没有专门插图时的通用背景
        for _ in range(160):
            x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(2, 9)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(120, 170, 230))
    return img


# ---------------------------------------------------------------- 配图
def cover(img: Image.Image) -> Image.Image:
    """等比缩放后居中裁剪为 W×H。"""
    s = max(W / img.width, H / img.height)
    img = img.convert("RGB").resize((math.ceil(img.width * s), math.ceil(img.height * s)),
                                    Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H))


class Pollinations:
    """免费生图接口。匿名访问有频率限制，且服务政策可能变化，失败时回退到本地插图。"""

    def __init__(self, cache: Path):
        self.cache, self.last = cache, 0.0

    def get(self, prompt: str) -> Image.Image | None:
        target = self.cache / f"{hashlib.sha1(prompt.encode()).hexdigest()[:16]}.png"
        if target.exists():
            return Image.open(target)
        url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt, safe="")
               + f"?width={W}&height={H}&seed=42")
        for attempt in range(1, 3):
            time.sleep(max(0.0, self.last + 16 - time.monotonic()))
            self.last = time.monotonic()
            try:
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    img = Image.open(io.BytesIO(resp.read()))
                    img.load()
                img.save(target)
                return img
            except Exception as exc:  # 网络错误、限流、返回的不是图片
                print(f"    AI 生图第 {attempt} 次失败：{exc}")
                if getattr(exc, "code", None) in (401, 402, 403):
                    break  # 需要账号或额度，重试没有意义
        return None


# ---------------------------------------------------------------- 配音
async def _edge(text: str, voice: str, rate: str, out: Path):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def synthesize(text: str, voice: str, rate: str, cache: Path) -> Path:
    key = hashlib.sha1(f"{voice}|{rate}|{text}".encode()).hexdigest()[:16]
    out = cache / f"{key}.mp3"
    if out.exists() and out.stat().st_size:
        return out
    tmp = out.with_suffix(".part")
    for attempt in range(1, 4):
        try:
            asyncio.run(_edge(text, voice, rate, tmp))
            tmp.replace(out)
            return out
        except Exception as exc:
            if attempt == 3:
                raise SystemExit(f"配音失败（edge-tts 需要联网）：{exc}")
            time.sleep(2 * attempt)


# ---------------------------------------------------------------- FFmpeg
def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("找不到 FFmpeg：请安装它，或执行 pip install imageio-ffmpeg")


def run(cmd: list):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit("FFmpeg 执行失败：\n" + r.stderr[-3000:])


def line_audio(ffmpeg: str, mp3: Path, wav: Path) -> tuple[bytes, int]:
    """转成 PCM，并补静音到整数帧，保证画面、声音、字幕不会累积错位。"""
    run([ffmpeg, "-y", "-i", mp3, "-ac", "1", "-ar", RATE, "-c:a", "pcm_s16le", wav])
    with wave.open(str(wav)) as w:
        pcm = w.readframes(w.getnframes())
    seconds = len(pcm) / 2 / RATE + GAP
    frames = math.ceil(seconds * FPS)
    size = frames * (RATE // FPS) * 2
    return pcm + bytes(size - len(pcm)), frames


# ---------------------------------------------------------------- 字幕与合成
def subtitle_png(text: str, fontpath: str | None, out: Path):
    f = font(54, fontpath)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rows, row = [], ""
    for ch in text:
        if row and d.textlength(row + ch, font=f) > W - 260:
            rows.append(row)
            row = ""
        row += ch
    rows.append(row)
    y = H - 70 - 80 * len(rows)
    # 底框宽度固定，避免随每句话长短一胀一缩
    d.rounded_rectangle([94, y - 16, W - 94, y + 80 * len(rows) + 6],
                        radius=24, fill=(0, 0, 0, 165))
    for i, r in enumerate(rows):
        d.text((W / 2, y + 80 * i + 36), r, font=f, fill="white", anchor="mm")
    img.save(out)


def render_scene(ffmpeg: str, bg: Path, subs: list, out: Path):
    """静止画面叠加字幕并编码。subs: [(png, 起始帧, 结束帧)]

    不做镜头推拉：来回缩放看着不舒服。
    """
    base = Image.open(bg).convert("RGB")
    cmd = [ffmpeg, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
           "-preset", "medium", "-tune", "stillimage",
           # 固定画质、不用 B 帧、每个场景只有一个关键帧：
           # 否则换字幕后画质会在几帧内逐步变清晰，看起来像“心跳”
           "-qp", "10", "-bf", "0", "-g", "100000", "-sc_threshold", "0",
           "-x264-params", "ipratio=1.0:psy=0",
           "-pix_fmt", "yuv420p", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for png, start, end in subs:
            overlay = Image.open(png).convert("RGBA")
            frame = base.copy()
            frame.paste(overlay, (0, 0), overlay)
            data = frame.tobytes()
            for _ in range(start, end):
                proc.stdin.write(data)
    except OSError:  # FFmpeg 提前退出，错误信息在下面输出
        pass
    _, err = proc.communicate()
    if proc.returncode:
        raise SystemExit("FFmpeg 执行失败：\n" + err.decode("utf-8", "replace")[-3000:])


def srt_time(frame: int) -> str:
    ms = round(frame * 1000 / FPS)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="自动生成带配音和字幕的科普视频")
    ap.add_argument("--images", choices=["ai", "local"], default="ai",
                    help="ai=风景类场景用免费生图接口（默认）；local=全部本地绘制")
    ap.add_argument("--llm", metavar="MODEL", help="用本地 Ollama 模型写文案")
    ap.add_argument("--topic", default=BUILTIN["title"], help="配合 --llm 使用")
    ap.add_argument("--script", type=Path, help="读取人工修改过的文案 JSON")
    ap.add_argument("--voice", default="zh-CN-XiaoxiaoNeural")
    ap.add_argument("--rate", default="+0%", help="语速，例如 +10%% 或 -10%%")
    ap.add_argument("--font", help="中文字体文件路径")
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "output")
    args = ap.parse_args()
    if args.topic != BUILTIN["title"] and not (args.llm or args.script):
        ap.error("内置文案只有“天空为什么是蓝色的”，换主题请加 --llm 模型名")

    ffmpeg = find_ffmpeg()
    font(20, args.font)  # 尽早检查字体
    out = args.out.resolve()
    cache, work = out / "cache", out / "work"
    for p in (cache, work):
        p.mkdir(parents=True, exist_ok=True)

    print("[1/4] 文案")
    if args.script:
        script = json.loads(args.script.read_text(encoding="utf-8-sig"))
    elif args.llm:
        script = ollama_script(args.topic, args.llm)
    else:
        script = BUILTIN
    validate(script)
    (out / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2),
                                     encoding="utf-8")

    print("[2/4] 配图")
    ai = Pollinations(cache)
    backgrounds = []
    for i, scene in enumerate(script["scenes"]):
        img, source = None, "本地绘制"
        if args.images == "ai" and scene.get("prompt"):
            img = ai.get(scene["prompt"])
            if img:
                source = "AI 生图"
                # 裁掉底部 8%（免费接口的水印在那里），之后 cover() 会放大铺满画面
                img = img.crop((0, 0, img.width, int(img.height * 0.92)))
        if img is None:
            img = draw_scene(scene.get("draw", ""), args.font)
        path = work / f"bg_{i:02}.png"
        cover(img).save(path)
        backgrounds.append(path)
        print(f"    场景 {i + 1}: {source}")

    print("[3/4] 配音与字幕")
    audio, srt, scenes, total = bytearray(), [], [], 0
    for i, scene in enumerate(script["scenes"]):
        subs, local = [], 0
        for j, text in enumerate(scene["lines"]):
            mp3 = synthesize(text, args.voice, args.rate, cache)
            pcm, frames = line_audio(ffmpeg, mp3, work / "line.wav")
            png = work / f"sub_{i:02}_{j:02}.png"
            subtitle_png(text, args.font, png)
            subs.append((png, local, local + frames))
            srt.append(f"{len(srt) + 1}\n{srt_time(total)} --> "
                       f"{srt_time(total + frames)}\n{text}\n")
            audio += pcm
            local += frames
            total += frames
        scenes.append(subs)
    voice_wav = work / "voice.wav"
    with wave.open(str(voice_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(audio))
    (out / "subtitles.srt").write_text("\n".join(srt), encoding="utf-8")

    print("[4/4] 合成视频")
    clips = []
    for i, (bg, subs) in enumerate(zip(backgrounds, scenes)):
        clip = work / f"scene_{i:02}.mp4"
        render_scene(ffmpeg, bg, subs, clip)
        clips.append(clip)
        print(f"    场景 {i + 1}/{len(scenes)} 完成")
    listing = work / "clips.txt"
    listing.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    final = out / "sky_blue.mp4"
    run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", listing, "-i", voice_wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", final])
    print(f"\n完成：{final}（{total / FPS:.1f} 秒）")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main()
