"""自动生成科普视频《MCP 和 CLI 有什么区别》：文案 → 配图 → 配音 → 字幕 → 合成。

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
# 内置文案。draw 指定本地插图；prompt 非空时可改用 AI 生图。
BUILTIN = {
    "title": "MCP 和 CLI 有什么区别？",
    "scenes": [
        {"draw": "intro", "heading": "MCP 和 CLI 有什么区别？",
         "prompt": "cute friendly robot at a workbench surrounded by many tools, flat vector "
                   "illustration, dark blue background, no text, no letters",
         "lines": ["现在的 AI，不只会聊天，还会动手做事。",
                   "查数据、改文件、发消息，都要用到外部工具。",
                   "常见的接法有两种：CLI 和 MCP。"]},
        {"draw": "cli", "prompt": "",
         "lines": ["CLI 就是命令行。",
                   "AI 像程序员一样，在终端里敲命令，",
                   "再读返回的文字，决定下一步。"]},
        {"draw": "mcp", "prompt": "",
         "lines": ["MCP 是一套开放协议，全名叫模型上下文协议。",
                   "它像一个统一的插口，",
                   "工具按同一种格式接进来，AI 就能调用。"]},
        {"draw": "issues", "prompt": "",
         "lines": ["比如查 GitHub 上的问题单。",
                   "用 CLI，是执行一条 gh 命令。",
                   "用 MCP，是调用一个参数固定的工具。"]},
        {"draw": "compare", "prompt": "",
         "lines": ["用 CLI，AI 要靠经验或帮助信息摸索用法。",
                   "MCP 会直接给出工具清单和参数说明。",
                   "但 MCP 工具装得太多，会占掉不少上下文。",
                   "而且 CLI 需要终端，很多聊天应用没有。"]},
        {"draw": "choose", "prompt": "",
         "lines": ["有现成的命令行工具，又能用终端，优先用 CLI。",
                   "没有终端，或要接内部系统、控制权限，用 MCP。",
                   "两者并不冲突，可以搭配着用。"]},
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
BLUE, GREEN, GOLD, CARD = (80, 165, 255), (70, 200, 130), (245, 195, 70), (30, 48, 88)


def box(d, xy, fill=CARD, outline=(70, 100, 160), radius=30):
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=5)


def robot(d, cx, cy, fontpath):
    d.line([(cx, cy - 150), (cx, cy - 105)], fill="white", width=8)
    d.ellipse([cx - 18, cy - 180, cx + 18, cy - 144], fill=GOLD)
    d.rounded_rectangle([cx - 125, cy - 105, cx + 125, cy + 95], radius=55, fill=(225, 235, 250))
    for x in (-52, 52):
        d.ellipse([cx + x - 27, cy - 45, cx + x + 27, cy + 9], fill=(30, 70, 140))
    d.rounded_rectangle([cx - 45, cy + 40, cx + 45, cy + 58], radius=9, fill=(30, 70, 140))
    label(d, (cx, cy + 150), "AI", 56, fontpath)


def terminal(d, xy, rows, fontpath, size=40):
    x0, y0, x1, y1 = xy
    box(d, xy, fill=(8, 12, 22))
    for i, c in enumerate([(240, 90, 80), GOLD, GREEN]):
        d.ellipse([x0 + 28 + i * 42, y0 + 24, x0 + 54 + i * 42, y0 + 50], fill=c)
    for i, (text, color) in enumerate(rows):
        label(d, (x0 + 40, y0 + 110 + i * 70), text, size, fontpath, color, "lm")


def draw_scene(kind: str, fontpath: str | None) -> Image.Image:
    img = gradient((8, 18, 45), (25, 55, 105))
    d = ImageDraw.Draw(img)

    if kind == "intro":
        robot(d, 960, 500, fontpath)
        for x, y, text, c in [(400, 340, "查数据", BLUE), (400, 660, "改文件", GREEN),
                              (1520, 340, "发消息", GOLD), (1520, 660, "查问题单", (170, 120, 230))]:
            d.line([(960 + (-160 if x < 960 else 160), 500), (x, y)], fill=(120, 150, 200), width=6)
            d.rounded_rectangle([x - 170, y - 70, x + 170, y + 70], radius=40, fill=c)
            label(d, (x, y), text, 56, fontpath)

    elif kind == "cli":
        label(d, (960, 100), "CLI：命令行", 76, fontpath)
        robot(d, 300, 500, fontpath)
        terminal(d, (760, 240, 1780, 760), [("$ gh issue list", GREEN), ("#12  登录按钮没反应", "white"),
                                            ("#15  导出的日期不对", "white"), ("#18  深色模式看不清", "white")],
                 fontpath, 44)
        arrow(d, (480, 420), (720, 420), GREEN, 16, 44)
        label(d, (600, 370), "敲命令", 44, fontpath, GREEN)
        arrow(d, (720, 600), (480, 600), "white", 16, 44)
        label(d, (600, 655), "读文字", 44, fontpath)

    elif kind == "mcp":
        label(d, (960, 100), "MCP：模型上下文协议", 76, fontpath)
        robot(d, 300, 500, fontpath)
        arrow(d, (480, 500), (720, 500), BLUE, 18, 46)
        box(d, (740, 260, 980, 740), fill=(45, 105, 190), outline=(150, 200, 255))
        label(d, (860, 450), "统一", 58, fontpath)
        label(d, (860, 540), "接口", 58, fontpath)
        for i, (text, c) in enumerate([("代码仓库", BLUE), ("数据库", GREEN),
                                       ("聊天工具", GOLD), ("内部系统", (170, 120, 230))]):
            y = 290 + i * 140
            d.line([(980, y), (1300, y)], fill=c, width=12)
            d.ellipse([965, y - 18, 1001, y + 18], fill="white")
            d.rounded_rectangle([1300, y - 55, 1720, y + 55], radius=30, fill=c)
            label(d, (1510, y), text, 52, fontpath)

    elif kind == "issues":
        label(d, (960, 100), "同一件事：查问题单（示意）", 70, fontpath)
        label(d, (520, 230), "CLI", 70, fontpath, GREEN)
        label(d, (1400, 230), "MCP", 70, fontpath, BLUE)
        terminal(d, (100, 290, 940, 620), [("$ gh issue list \\", GREEN),
                                           ("      --state open", GREEN)], fontpath, 46)
        box(d, (980, 290, 1820, 620))
        label(d, (1030, 360), "工具：list_issues", 46, fontpath, (150, 205, 255), "lm")
        for i, (name, value) in enumerate([("仓库", "my-app"), ("状态", "open")]):
            y = 450 + i * 90
            label(d, (1030, y), name, 42, fontpath, "white", "lm")
            box(d, (1180, y - 35, 1760, y + 35), fill=(12, 24, 52), radius=16)
            label(d, (1210, y), value, 40, fontpath, "white", "lm")
        arrow(d, (520, 640), (860, 750), GREEN, 14, 40)
        arrow(d, (1400, 640), (1060, 750), BLUE, 14, 40)
        label(d, (960, 815), "同样的结果", 52, fontpath, GOLD)

    elif kind == "compare":
        label(d, (960, 90), "主要区别", 72, fontpath)
        label(d, (800, 210), "CLI", 60, fontpath, GREEN)
        label(d, (1440, 210), "MCP", 60, fontpath, BLUE)
        rows = [("怎么知道用法", "靠经验或 --help", "自带工具清单"),
                ("占用上下文", "通常较少", "工具多时较多"),
                ("运行条件", "要有终端", "要有支持的客户端")]
        for i, (name, a, b) in enumerate(rows):
            y = 280 + i * 185
            label(d, (270, y + 75), name, 46, fontpath, GOLD)
            for x, text in ((500, a), (1140, b)):
                box(d, (x, y, x + 600, y + 150))
                label(d, (x + 300, y + 75), text, 46, fontpath)

    elif kind == "choose":
        label(d, (960, 100), "怎么选？", 80, fontpath)
        d.rectangle([940, 340, 980, 800], fill=(150, 120, 90))
        d.polygon([(960, 270), (260, 270), (180, 350), (260, 430), (960, 430)], fill=(45, 140, 90))
        label(d, (580, 350), "优先 CLI", 62, fontpath)
        d.polygon([(960, 470), (1660, 470), (1740, 550), (1660, 630), (960, 630)], fill=(45, 105, 190))
        label(d, (1340, 550), "考虑 MCP", 62, fontpath)
        label(d, (550, 500), "有现成命令，也能用终端", 40, fontpath, (170, 235, 200))
        label(d, (1350, 700), "没有终端、接内部系统、管权限", 40, fontpath, (170, 210, 255))

    else:  # 其他主题没有专门插图时的通用背景
        rng = random.Random(7)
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
        ap.error("内置文案只有“MCP 和 CLI 有什么区别”，换主题请加 --llm 模型名")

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
        img = cover(img)
        if scene.get("heading"):  # 标题由本地写上去，AI 画不好文字
            label(ImageDraw.Draw(img), (W // 2, 110), scene["heading"], 80, args.font)
        img.save(path)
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
    final = out / "mcp_cli.mp4"
    run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", listing, "-i", voice_wav,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", final])
    print(f"\n完成：{final}（{total / FPS:.1f} 秒）")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    main()
