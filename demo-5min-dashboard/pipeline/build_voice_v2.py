# -*- coding: utf-8 -*-
"""demo-5min-dashboard 专用：300 秒自动排班配音（基于 toolchain/build_voice_v2.py 改造）。
改动点：固定音轨长度 TOTAL=300；CUES 为 20 条（每个主模块两条解说）；排班/混音逻辑不变。"""
import asyncio
import json
import re
import subprocess
from pathlib import Path

import edge_tts
import imageio_ffmpeg

BASE = Path(__file__).resolve().parent
NAR = BASE / "narration"
TOTAL = 300.0

VOICES = {"zh": "zh-CN-XiaoxiaoNeural", "en": "en-US-AriaNeural"}
GAP = 0.6

CUES = [
    {"seg": "S1a",
     "zh": "这套五分钟演示面板把常见前端微需求集中在一个离线单文件里，全程自动演示、无需人工操作；接下来依次展示待办清单、计数器、便签、计算器、测验、图表、设置、导出与总结十个模块。",
     "en": "This five-minute offline dashboard bundles common frontend micro-requirements in one single file; an autopilot walks through ten modules: todo, counter, notes, calculator, quiz, bars, settings, export and summary."},
    {"seg": "S1b",
     "zh": "画面顶部是进度条和当前阶段名，左侧是十个模块导航；每个阶段停留三十秒后自动切换，录制时无需点击，适合批量产出样片。",
     "en": "The top bar shows a progress indicator and current stage; the sidebar lists ten modules; each stage auto-advances after thirty seconds, enabling batch production without manual clicks."},
    {"seg": "S2a",
     "zh": "第一个模块待办清单：输入任务按回车即可添加，右侧实时统计条数；自动演示会连续加入多条任务，再逐条删除最后一项，最后可一键清空，适合承接小型表单和列表类需求。",
     "en": "The todo module adds items on Enter and keeps a live count; the demo adds several items, removes the last one, and supports one-click clear, ideal for small list-form gigs."},
    {"seg": "S2b",
     "zh": "删除按钮直接操作数组索引再重渲染，状态始终是单一数据源；正式项目里可以再接本地存储，刷新后任务不丢失。",
     "en": "Delete handlers splice the array index and re-render from a single source of truth; a real build can add local storage persistence across refreshes."},
    {"seg": "S3a",
     "zh": "第二个计数器模块演示加减与重置三个事件处理函数，数值通过状态对象集中管理，界面随数据即时刷新；这类控件常出现在点赞、库存、步数统计等外包需求里。",
     "en": "The counter module demonstrates increment, decrement and reset handlers with centralized state and instant UI refresh; this pattern appears in likes, stock and step counters in freelance listings."},
    {"seg": "S3b",
     "zh": "增减按钮先把新数值限制在零以上，再写入状态对象并更新界面，避免出现负数和界面闪烁。",
     "en": "The buttons clamp the value above zero before state update and DOM refresh, preventing negatives and UI flicker."},
    {"seg": "S4a",
     "zh": "第三个便签笔记模块支持多行文本输入和保存列表，每条笔记带序号，便于演示文本持久化的前端结构；后续可直接替换为本地存储或云端接口。",
     "en": "The notes module supports multi-line input and a saved list with index numbers; it demonstrates the frontend structure for text persistence and can be swapped to local storage or an API later."},
    {"seg": "S4b",
     "zh": "便签区先读取输入框内容，为空时自动取预置示例，保证演示过程列表持续增长；保存动作只更新列表与计数徽标。",
     "en": "The notes area reads the textarea and falls back to preset samples so the list keeps growing; saving updates only the list and count badge."},
    {"seg": "S5a",
     "zh": "第四个简易计算器覆盖加减乘除四则运算，解析表达式后返回结果并累计做题记录；代码只做安全的运算符映射，不使用任意求值，适合演示对输入安全有要求的小工具。",
     "en": "The calculator supports four arithmetic operations with a safe operator mapping instead of arbitrary evaluation, and keeps a problem history; it suits small tools requiring safe input handling."},
    {"seg": "S5b",
     "zh": "表达式用正则拆出两个数字和一个运算符，加减乘除分别映射到函数返回，结果保留两位小数，历史记录只计数不执行外部代码。",
     "en": "Expressions are parsed by regex into two numbers and an operator; results keep two decimals and the history counts problems without executing external code."},
    {"seg": "S6a",
     "zh": "第五个知识小测验逐题展示选项，选中正确答案后自动判分并累计得分，三题结束给出总分；可扩展为培训答题、客服话术考核等常见外包场景。",
     "en": "The quiz presents questions one by one, scores correct answers automatically, and shows the total after three items; it can be extended to training quizzes and script-assessment gigs."},
    {"seg": "S6b",
     "zh": "点击选项后正确项高亮绿色，答错不扣分，三题答完面板自动停在总分位置；接入后端时只需把判分函数换成接口返回值。",
     "en": "Correct options turn green, wrong answers incur no penalty, and the panel stops on the total; swapping the scorer for an API call needs only a small change."},
    {"seg": "S7a",
     "zh": "第六个柱状图模块用纯 DOM 高度变化模拟六类需求热度，每次刷新重新分配数值并显示合计；没有图表库依赖，适合轻量数据看板的演示需求。",
     "en": "The bar module simulates six demand-heat values with pure DOM heights, reshuffling numbers and showing totals on refresh; it needs no chart library and suits lightweight dashboard demos."},
    {"seg": "S7b",
     "zh": "六根柱子高度每次在百分之二十到一百之间随机重排，柱顶标签同步更新；如果接入真实接口，把随机数换成请求结果即可。",
     "en": "Six bars reshuffle between twenty and one hundred percent each tick with labels synced; real data replaces the random values through the same function."},
    {"seg": "S8a",
     "zh": "第七个偏好设置演示深浅主题切换和通知、自动保存两个开关项，状态变化写入日志文本；主题切换通过根元素属性切换 CSS 变量实现，是前端接单里高频的小改造。",
     "en": "The settings module demonstrates light-dark theme switching and two toggles with a change log; theming swaps CSS variables on the root element, a frequent small customization request."},
    {"seg": "S8b",
     "zh": "主题开关切换根元素的主题属性，整套颜色变量随之换色；通知与自动保存开关只切换状态样式，日志行记录每次变化。",
     "en": "The theme switch toggles the root theme attribute and swaps all color variables; the two toggles flip state styles and log every change."},
    {"seg": "S9a",
     "zh": "第八个导出模块把前面各模块的状态汇总成逗号分隔的 CSV 文本，可直接复制；字段清单和字符数实时显示，对应客户常要的数据报表导出功能。",
     "en": "The export module collects state from previous modules into comma-separated CSV text ready to copy, with row and character counts; this maps to common report-export requests."},
    {"seg": "S9b",
     "zh": "导出字段包括待办数、计数、便签数、测验得分和已答题数，每行带表头便于直接用表格软件打开；复制按钮优先调用剪贴板接口。",
     "en": "Export rows cover todo count, counter, notes, quiz score and answered count with a header row for spreadsheet import; copy uses the clipboard API when available."},
    {"seg": "S10a",
     "zh": "最后总结面板汇总待办、计数、便签、测验等关键指标并显示运行时长；十个模块全部跑通即代表演示结束。正式合作时，这套面板会按真实需求替换为客户的业务界面，演示通过后再交付合同约定的源代码。",
     "en": "The summary panel aggregates key metrics and runtime; completion of all ten modules ends the demo. On a real engagement this shell is replaced with the client's actual business UI, and source code is delivered only after the demo wins the contract."},
    {"seg": "S10b",
     "zh": "最后提醒边界：演示视频只展示能力与交互效果，不附带源码；客户认可需求方案、签订合同并付款后，再交付可维护的正式代码与说明文档。",
     "en": "Closing note: the demo video shows capability and interaction only, without source code; maintainable production code and documentation are delivered after contract and payment."},
]


async def gen_one(lang, idx, text, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    await edge_tts.Communicate(text, VOICES[lang]).save(str(path))


def probe_duration(path):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.run([ff, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", p.stderr)
    if not m:
        return 0.0
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def build_track(lang, schedule):
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ff, "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={TOTAL:.2f}"]
    for i in range(1, len(schedule) + 1):
        args += ["-i", str(NAR / lang / f"c{i}.mp3")]
    parts, labels = [], ["[0:a]"]
    for n, cue in enumerate(schedule, 1):
        ms = int(cue["start"] * 1000)
        parts.append(f"[{n}:a]adelay={ms}:all=1[a{n}]")
        labels.append(f"[a{n}]")
    parts.append("".join(labels) + f"amix=inputs={len(schedule) + 1}:normalize=0[aout]")
    out = NAR / f"voice-track-{lang}.wav"
    args += ["-filter_complex", ";".join(parts), "-map", "[aout]", "-t", f"{TOTAL:.2f}",
             "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out)]
    subprocess.run(args, check=True)
    return out


async def main():
    schedule, t = [], 0.0
    for i, cue in enumerate(CUES, 1):
        for lang in VOICES:
            await gen_one(lang, i, cue[lang], NAR / lang / f"c{i}.mp3")
        dur = probe_duration(NAR / "zh" / f"c{i}.mp3")
        schedule.append({"idx": i, "seg": cue["seg"], "start": round(t, 2),
                         "end": round(t + dur, 2), "dur": round(dur, 2),
                         "zh": cue["zh"], "en": cue["en"]})
        t += dur + GAP
    (BASE / "timeline.json").write_text(json.dumps(
        {"total": TOTAL, "gap": GAP, "voices": VOICES, "cues": schedule},
        ensure_ascii=False, indent=2), encoding="utf-8")
    for lang in VOICES:
        out = build_track(lang, schedule)
        print(f"{lang}: {out.name} {out.stat().st_size // 1024} KB")
    print(f"spoken_until={schedule[-1]['end']}s padded_to={TOTAL}s cues={len(schedule)}")


if __name__ == "__main__":
    asyncio.run(main())
