# File Organizer —— Python 自动化演示样片（公开作品集 · 样片 1）

## 这是什么

复刻 Upwork / Fiverr 上长期有量的一类需求（`file organizer`、`automate file management`、`clean downloads folder`、`python automation script`）：**真实可运行的 Python 脚本 + 约 4 分钟演示录屏**。

定位：录屏仅作售前能力展示（作品集 / 提案附件），**不随视频交付源码**；客户认可能力后进入正式开发，再按合同交付代码。

## 需求对照表（发布时贴在视频描述区）

| 平台常见需求点 | 实现方式 | 视频时间戳 |
|---|---|---|
| 1. 按类型自动归类到子文件夹 | 扩展名 → 分类映射（Images / Documents / Videos / Archives / Code / Other 等） | 1:05 |
| 2. 分类规则可自定义 | 顶部 `CATEGORY_RULES` 字典，改几行即可增删类别 | 1:50 |
| 3. 移动前可预览、不盲动 | `--dry-run` 默认预览模式，只打印计划不落盘，`--apply` 才执行 | 2:30 |
| 4. 重名文件不覆盖、操作可追溯 | 同名自动加 `(1)` 后缀；每次运行写入 `organizer_log.csv` | 3:05 |
| 5. 可定时自动运行 | 附 Windows 任务计划程序 / Linux cron 配置说明（见下） | 3:35 |

## 运行环境

- Python 3.8+，仅标准库，无需 `pip install` 任何依赖。

## 快速开始（录制彩排顺序）

```powershell
# 1. 生成演示用混乱文件夹
python prep_demo.py --dir demo_downloads

# 2. dry-run 预览：只打印“将如何移动”，不动文件
python organizer.py demo_downloads

# 3. 确认无误后实际整理
python organizer.py demo_downloads --apply

# 4. 查看操作日志（Excel 可直接打开）
#    demo_downloads/organizer_log.csv
```

## 功能与代码结构

- `organizer.py`：主脚本。`category_for()` 负责扩展名归类；`unique_destination()` 负责重名保护；`--apply` 控制预览/执行。
- `prep_demo.py`：样片素材生成器，每次录制前重置现场。
- 自定义规则：编辑 `organizer.py` 顶部 `CATEGORY_RULES`，新增类别只需加一行。

## 定时运行

**Windows（任务计划程序）**

1. 新建基本任务 → 触发器设为每天指定时间；
2. 操作选“启动程序”：程序 `python`，参数 `"C:\路径\organizer.py" "C:\路径\目标文件夹" --apply`。

**Linux / macOS（cron）**

```cron
0 9 * * * /usr/bin/python3 /path/organizer.py /path/folder --apply
```

## 发布包装建议

- 标题示例：`Python File Organizer Automation — Requirement Replicas Ep.1`
- 描述区：上方五行对照表（带时间戳）+ 一句话说明“源码与同类定制可联系”。
- 代码：传公开 GitHub 仓库，README 复用同一张对照表；视频链接放入 Upwork 提案与个人主页。
- 录制分镜见 `录制分镜脚本.md`。
