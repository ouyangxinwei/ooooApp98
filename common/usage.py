# -*- coding: utf-8 -*-
"""
usage.py —— 从本机 Claude Code 会话日志统计制作开销，可追加到 COSTS.md。只写入数字和你给的说明，不含对话内容。

用法：python usage.py                                  # 统计最近一次提问以来的开销
      python usage.py --since 2026-12-25T08:29:44Z --until 2026-12-25T08:41:00Z
      python usage.py --since ... --add "第 2 集 xxx"  # 同时追加到 COSTS.md
"""
import argparse, json, re
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent


def when(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.astimezone()


def is_prompt(d):
    c = (d.get("message") or {}).get("content")
    if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
        return False
    if isinstance(c, list):
        if any(x.get("type") == "tool_result" for x in c):
            return False
        c = "".join(x.get("text", "") for x in c)
    # 后台任务通知、工具加载提示和图片说明不是用户的提问
    return bool(c) and not re.match(r"\s*(<system-reminder>\s*)?(<task-notification|\[SYSTEM NOTIFICATION|Tool loaded\.|\[Image: )", c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", type=when)
    ap.add_argument("--until", type=when, default=datetime.now(timezone.utc))
    ap.add_argument("--log", type=Path, help="会话日志；默认取本仓库最近的一份")
    ap.add_argument("--add", metavar="说明", help="追加到 COSTS.md")
    args = ap.parse_args()

    log = args.log
    if not log:
        folder = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(BASE.parent))
        log = max(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, default=None)
        if not log:
            raise SystemExit(f"没有找到会话日志：{folder}")
    rows = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("timestamp"):
            rows.append((when(d["timestamp"]), d))
    since = args.since or max(t for t, d in rows if is_prompt(d))

    calls, last = {}, since
    for t, d in rows:
        m = d.get("message") or {}
        if since <= t <= args.until and d.get("type") == "assistant" and m.get("usage"):
            calls[m["id"]] = m["usage"]  # 同一次调用会记多行，取最后一行
            last = max(last, t)
    total = lambda k: sum(u.get(k) or 0 for u in calls.values())
    sec = round((last - since).total_seconds())
    cells = [since.astimezone().strftime("%Y-%m-%d"), args.add or "（未命名）", f"{sec // 60} 分 {sec % 60:02d} 秒", str(len(calls)),
             f"{total('output_tokens'):,}", f"{total('input_tokens') + total('cache_creation_input_tokens'):,}",
             f"{total('cache_read_input_tokens'):,}"]
    row = "| " + " | ".join(cells) + " |"
    print(row)
    if args.add:
        with (BASE / "COSTS.md").open("a", encoding="utf-8", newline="\n") as f:
            f.write(row + "\n")


if __name__ == "__main__":
    main()
