#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
prep_demo.py —— 生成演示用的“混乱下载文件夹”。
生成不同扩展名的散文件，并预置一个 Images/photo.jpg，
用于在正式演示时展示“重名文件自动加后缀、不覆盖”的功能。

用法：
    python prep_demo.py --dir demo_downloads
"""

import argparse
from pathlib import Path

# (文件名, 预期归类) —— 预期归类仅作备注，实际由 organizer.py 的规则决定
FILES = [
    ("photo.jpg",      "Images"),
    ("holiday.png",    "Images"),
    ("scan.pdf",       "Documents"),
    ("notes.txt",      "Documents"),
    ("budget.xlsx",    "Documents"),
    ("clip.mp4",       "Videos"),
    ("intro.mov",      "Videos"),
    ("song.mp3",       "Audio"),
    ("data.zip",       "Archives"),
    ("backup.rar",     "Archives"),
    ("app.py",         "Code"),
    ("style.css",      "Code"),
    ("main.js",        "Code"),
    ("installer.exe",  "Installers"),
    ("unknown.xyz",    "Other"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a messy demo folder for recording.")
    parser.add_argument("--dir", default="demo_downloads", help="生成的文件夹路径")
    args = parser.parse_args()

    root = Path(args.dir)
    root.mkdir(parents=True, exist_ok=True)

    # 预置一个同名冲突源：已存在的 Images/photo.jpg
    images_dir = root / "Images"
    images_dir.mkdir(exist_ok=True)
    (images_dir / "photo.jpg").write_bytes(b"seed existing file")

    for name, _category in FILES:
        (root / name).write_bytes(b"dummy content")

    print(f"演示文件夹已生成：{root.resolve()}")
    print(f"散文件 {len(FILES)} 个；预置 Images/photo.jpg 用于演示重名保护。")
    print("下一步：python organizer.py demo_downloads   （dry-run 预览）")


if __name__ == "__main__":
    main()
