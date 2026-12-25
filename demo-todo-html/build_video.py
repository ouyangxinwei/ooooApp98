# -*- coding: utf-8 -*-
"""
build_video.py —— 把浏览器真实操作截图按顺序合成带中文字幕条的 MP4 演示片。
说明：本环境没有实时屏幕录制器，本片由“真实运行页面的连续状态帧”合成，
每一帧都是 todo.html 在浏览器里真实操作后的截图，不是 AI 生成画面。
"""
import os
import shutil
from pathlib import Path

import imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(r"C:\Users\shiniouyou\Dola\chats\2026-12-25\new-chat\demo-todo-html")
FRAME_DIR = BASE / "frames"
FRAME_DIR.mkdir(exist_ok=True)
TEMP = Path(os.environ["TEMP"])
OUT = BASE / "todo-demo.mp4"

FPS = 10
W = 900
H = 808  # 与浏览器截图等比缩放后的高度保持一致
BAR_H = 96

# (截图文件名, 字幕, 停留秒数)
FRAMES = [
    ("gcu-7f5cbd6c-a4a3-4fc2-ac58-249d573f842e.png",
     "客户需求：输入添加 · 自动计数 · 单条删除 · 一键清空", 2.8),
    ("gcu-a00c4c56-2638-481a-a45f-4e2617be804e.png",
     "① 输入任务回车添加，计数变为 1 项", 1.8),
    ("gcu-b5f8f89c-05f3-4384-a54e-baab0028eb03.png",
     "② 继续添加任务，底部实时统计待办条数", 1.8),
    ("gcu-fd522a83-1032-4ac7-995c-f5ec14a5f081.png",
     "② 共 3 项，三条任务完整列出", 1.8),
    ("gcu-e5a65358-624d-40ed-985d-f5929446305c.png",
     "③ 点击单条删除，计数同步更新为 2 项", 1.8),
    ("gcu-25dfa76c-8365-4541-a9d0-4ee14202b7ea.png",
     "④ 一键清空，列表回到空状态", 1.8),
]

FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def add_caption(path, caption, seconds):
    src = TEMP / path
    shutil.copy(src, FRAME_DIR / path)
    img = Image.open(src).convert("RGB")
    ratio = W / img.width
    img = img.resize((W, int(img.height * ratio)), Image.LANCZOS)
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, img.height - BAR_H, W, img.height], fill=(18, 24, 40, 215))
    f = font(30)
    bbox = draw.textbbox((0, 0), caption, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (W - tw) // 2
    y = img.height - BAR_H + (BAR_H - th) // 2 - 4
    draw.text((x, y), caption, font=f, fill=(255, 255, 255, 255))
    n = max(1, round(seconds * FPS))
    return [np.asarray(img)] * n


def end_card(seconds):
    img = Image.new("RGB", (W, H), (244, 246, 251))
    draw = ImageDraw.Draw(img)
    f1 = font(40, bold=True)
    f2 = font(26)
    t1 = "演示结束"
    t2 = "本片仅为售前演示 · 真实代码可另行交付"
    b1 = draw.textbbox((0, 0), t1, font=f1)
    b2 = draw.textbbox((0, 0), t2, font=f2)
    draw.text(((W - (b1[2] - b1[0])) // 2, 320), t1, font=f1, fill=(43, 55, 84))
    draw.text(((W - (b2[2] - b2[0])) // 2, 400), t2, font=f2, fill=(110, 118, 140))
    n = max(1, round(seconds * FPS))
    return [np.asarray(img)] * n


def main():
    arrays = []
    for name, caption, secs in FRAMES:
        arrays.extend(add_caption(name, caption, secs))
    arrays.extend(end_card(2.2))

    writer = imageio.get_writer(OUT, fps=FPS, codec="libx264",
                                quality=7, pixelformat="yuv420p", macro_block_size=1)
    for arr in arrays:
        writer.append_data(arr)
    writer.close()

    meta = imageio.v2.get_reader(OUT).get_meta_data()
    print(f"输出: {OUT}")
    print(f"总帧数: {len(arrays)}  时长约: {len(arrays)/FPS:.1f} 秒")
    print(f"文件大小: {OUT.stat().st_size/1024:.0f} KB")


if __name__ == "__main__":
    main()
