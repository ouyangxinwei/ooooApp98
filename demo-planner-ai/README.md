# demo-planner-ai · 慢慢计划「AI 解析助手」功能演示

60 秒，1920×1080。画面由脚本操作**真实的慢慢计划页面**逐帧录制，不使用生图或生视频 AI。成片 `final.mp4` 和配音只留在本地，不上传。

## 生成

```powershell
python common/app_demo.py demo-planner-ai --check    # 只检查，约 5 秒
python common/app_demo.py demo-planner-ai            # 生成成片
```

写法见 [app_demo 说明](../common/README.md)。`demo.json` 里的 `source` 是粘贴进应用的活动信息，`result` 是 AI 返回的 JSON，`fields` 是要高亮的字段，都是虚构样例。

## 哪些是真的，哪些是示意

- **真实**：慢慢计划的全部界面、点击、生成的提示词、预览和导入结果。
- **示意**：邮件画面、外部 AI 画面（标题栏已注明）。JSON 是按应用的提示词格式事先写好的样例，不是录制时由 AI 返回的。
- 登录沿用应用自动化测试的隔离方式，不使用真实账号；录制时禁止页面访问外部网络。
- “今天”固定为 2026-12-25，以后重录结果一致。

开销记录见 [COSTS.md](../common/COSTS.md)。
