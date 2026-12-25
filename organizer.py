#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
File Organizer —— Python 自动化演示样片
========================================
把混乱文件夹按扩展名自动归类到子文件夹。
功能：一键整理 / 规则可配置 / dry-run 预览 / 重名保护 / CSV 操作日志。
仅使用 Python 标准库，无需安装任何第三方依赖。

用法：
    python organizer.py demo_downloads              # dry-run：只预览，不移动
    python organizer.py demo_downloads --apply      # 实际执行整理
    python organizer.py demo_downloads --apply --log my_log.csv
"""

import argparse
import csv
import shutil
from datetime import datetime
from pathlib import Path

# ============ 分类规则（可自定义：直接在下面增删类别和扩展名） ============
# 类别名 -> 扩展名列表（小写、含点号）。未命中的扩展名归入 DEFAULT_CATEGORY。
CATEGORY_RULES = {
    "Images":    [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".psd"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".md", ".xls", ".xlsx", ".csv", ".ppt", ".pptx"],
    "Videos":    [".mp4", ".mov", ".avi", ".mkv", ".webm"],
    "Audio":     [".mp3", ".wav", ".flac", ".aac"],
    "Archives":  [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code":      [".py", ".js", ".html", ".css", ".json", ".sql", ".java", ".cpp"],
    "Installers": [".exe", ".msi", ".dmg", ".apk"],
}
DEFAULT_CATEGORY = "Other"


def category_for(path: Path) -> str:
    """按扩展名返回所属类别；未命中则归入 Other。"""
    ext = path.suffix.lower()
    for category, extensions in CATEGORY_RULES.items():
        if ext in extensions:
            return category
    return DEFAULT_CATEGORY


def unique_destination(dest_dir: Path, filename: str) -> Path:
    """目标位置已有同名文件时，自动加 (1)(2) 后缀，绝不覆盖。"""
    target = dest_dir / filename
    if not target.exists():
        return target
    stem, suffix = Path(filename).stem, Path(filename).suffix
    i = 1
    while True:
        candidate = dest_dir / f"{stem} ({i}){suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Tidy a folder into categorized subfolders (demo script).")
    parser.add_argument("target", help="要整理的文件夹路径，例如 demo_downloads")
    parser.add_argument("--apply", action="store_true",
                        help="真正执行移动；不带此参数时为 dry-run 预览（不移动任何文件）")
    parser.add_argument("--log", default="organizer_log.csv", help="操作日志 CSV 文件名（默认 organizer_log.csv）")
    args = parser.parse_args()

    root = Path(args.target).expanduser().resolve()
    if not root.is_dir():
        raise SystemExit(f"[ERROR] 文件夹不存在：{root}")

    # 扫描顶层文件（不递归子文件夹，避免打乱已分类目录）
    plan = []
    for item in sorted(root.iterdir()):
        if item.is_dir():
            continue
        if item.name in (Path(__file__).name, args.log):
            continue
        if item.name.startswith("."):
            continue
        plan.append((item, category_for(item)))

    mode_label = "APPLY 实际移动" if args.apply else "DRY-RUN 预览（不移动任何文件）"
    print("=" * 56)
    print(f" File Organizer | {mode_label}")
    print("=" * 56)
    print(f"目标文件夹：{root}")
    print(f"待处理文件：{len(plan)} 个\n")

    records = []
    for item, category in plan:
        dest_dir = root / category
        dest = unique_destination(dest_dir, item.name)
        renamed = dest.name != item.name

        if args.apply:
            dest_dir.mkdir(exist_ok=True)
            shutil.move(str(item), str(dest))

        if not args.apply:
            status = "dry_run_conflict" if renamed else "dry_run"
        else:
            status = "conflict_renamed" if renamed else "moved"

        arrow = "->" if args.apply else "=>（预览）"
        print(f"[{category:10s}] {item.name:30s} {arrow} {dest.relative_to(root)}")
        records.append([
            datetime.now().isoformat(timespec="seconds"),
            category, str(item), str(dest), status,
        ])

    # 写 CSV 日志（utf-8-sig 便于 Excel 直接打开不乱码）
    log_path = root / args.log
    with log_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["time", "category", "source", "destination", "status"])
        writer.writerows(records)

    applied = sum(1 for r in records if r[4] in ("moved", "conflict_renamed"))
    print(f"\n完成：共 {len(records)} 条记录，日志已写入 {log_path.name}")
    if args.apply:
        print(f"实际移动文件：{applied} 个。")
    else:
        print("提示：以上仅为预览。确认计划无误后加 --apply 参数执行实际移动。")


if __name__ == "__main__":
    main()
