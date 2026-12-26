# English C1 Grammar — 60s Learning Series

## 项目定位

本项目建立英语 C1 高阶语法短视频内容库，覆盖复杂句法、正式写作、论证表达和高阶口语中的重要结构。Core/Supplementary 是项目制作优先级，不是官方 CEFR 语法清单或语料频率排名。

## 当前状态（v1.1.0）

**Core 22 条全部完成 AI 编辑终校（Reviewed）。选题范围保持冻结。写脚本、做视频不设卡片状态门槛，由用户下命令决定做哪几条、什么时候做。**

- 22 个 Core 内容卡：C1-001–C1-022，位于 content/core/。
- 8 个 Supplementary 内容卡：C1-023–C1-025、C1-027–C1-031，位于 content/supplementary/，已完成 AI 编辑审校（Reviewed）。
- 2 个附属模块，不单独做视频：C1-026（现在推断，附在 C1-001）、C1-032（悬垂分词，附在 C1-014）。
- 可单独做视频的共 30 条。每张卡开头的“视频必讲”是写脚本时要讲的 3–5 点，其余内容供核对。
- C1-001–C1-022：已按终校清单完成 AI 编辑审校，状态为 Reviewed；独立人工审校、语料验证（如需）和脚本时长检查仍未完成。
- 本阶段重点：语法准确性、意义与使用边界、自然例句、视频讲解质量。
- 全库独立母语者终校、全部视频脚本、配音/视频制作或发布均尚未宣称完成。

## 项目导航

- [第二轮语法选题库](./grammar-catalog.md)
- [机器可读目录](./catalog.json)
- [第二轮逐项审核记录](./second-review.md)
- [Core 01–22 内容卡](./content/core/README.md)
- [Supplementary 23–32 内容卡](./content/supplementary/README.md)
- [选题审核规则与后续工作](./review-policy.md)
- [C1 内容质量终校计划](./production/editorial-review-plan.md)
- [第一批终校记录 C1-001–C1-005](./production/editorial-review-batch-02.md)
- [第二批终校记录 C1-006–C1-010](./production/editorial-review-batch-03.md)
- [第三批终校记录 C1-011–C1-015](./production/editorial-review-batch-04.md)
- [第四批终校记录 C1-016–C1-020](./production/editorial-review-batch-05.md)
- [第五批终校记录 C1-021–C1-022](./production/editorial-review-batch-06.md)
- [60 秒视频脚本模板](./production/60-second-script-template.md)
- [编辑质量检查清单](./production/editorial-quality-checklist.md)
- [来源与事实声明规范](./production/source-and-claims-policy.md)

## 生成短片

视频和条目的对应关系写在 [videos.json](./videos.json)，条目在 `episodes/` 下。文案写法和 [N1 的 content.json](../demo-n1-60s/README.md#contentjson-写法) 相同，区别如下：

- 写日语的位置改写英语，不用注音；`[...]` 里用英语音色，画面上的 `（）` 空格自动变成下划线。
- 可以加 `ending`：`[页标题, 行……]`，放在小练习后面，用 `list` 列出两三点总结。
- 小练习的译文和完整句子在公布答案后才出现，所以题目本身要有足够的语境，不看译文也只有一个答案。
- 讲解和例句写在同一行：`["p", 英语, 译文, "讲解：[]"]`，卡片一开口就出现，关键例句都要读出英语。
- 每条至少有一两句较长的真实语境句（工作、论文、新闻），读音和讲解合计不超过 32 个全角字（英文字母算半个）。
- `["w", ...]`（✗）只用于语法错误；啰嗦、不自然的说法用 `["p", "△ 英语", "不推荐：理由", 旁白]`。
- 只讲内容卡“视频必讲”列出的几点，其余内容不必放进视频。
- 目录名是 `三位序号-英文短名`，序号对应内容卡编号。

```powershell
python demo-eng-c1/build.py --check
python demo-eng-c1/build.py 001-past-modals
python demo-eng-c1/assemble.py 1
python demo-eng-c1/assemble_all.py   # 把全部视频拼成合集 videos/c1-all/
```

成片只留在本地。共用代码在 `common/lesson.py`。

## 单条内容卡标准

0. 视频必讲：3–5 点，写脚本只讲这些；整张卡不必都放进 60 秒。
1. Learning objective：具体学习结果。
2. Form：结构与必要变体。
3. Meaning and use：语义、语用条件和语域。
4. Contrast：易混淆结构对比。
5. Examples：自然、现代、可迁移的例句。
6. Common errors：典型错误及修正。
7. Quick check：检验关键区别的练习及答案。
8. Source note：可复核的教学参考；不得把教材覆盖度冒充使用频率。

## 质量原则

- 不为凑数量保留低价值条目，不把普通 B2 基础知识仅因形式复杂就标成 C1。
- 区分语法形式、语义功能、语篇组织和固定表达。
- 正式、书面、文学或地区差异必须标明。
- 练习题必须有明确语境，避免多个答案都成立却只给一个答案。
- 没有可复核数据时，不声称真实考试频率、语料频率或百分比。
- 写脚本、做视频不设卡片状态门槛，由用户下命令决定做哪几条、什么时候做。

## 版本记录

- **0.1.0**：建立 48 条第一轮候选目录。
- **0.2.0**：完成 48 条逐项二审，整合为 32 个制作条目。
- **0.3.0**：建立 Core 01–10 内容卡初稿。
- **0.4.0**：补齐 Core 11–22、Supplementary 23–31 和附属纠错模块；建立视频制作规范；修订 C1-002、C1-008、C1-010。
- **0.5.0**：冻结 Core 22 条选题范围，建立逐条质量终校计划和批次顺序。
- **0.6.0**：完成第一批 C1-001–C1-005 的 AI 编辑终校。
- **0.7.0**：完成第二批 C1-006–C1-010 的 AI 编辑终校。
- **0.8.0**：完成第三批 C1-011–C1-015 的 AI 编辑终校；更新索引、审校记录与状态目录。
- **0.9.0**：完成第四批 C1-016–C1-020 的 AI 编辑终校；更新索引、审校记录与状态目录。
- **1.0.0**：完成第五批 C1-021–C1-022 的 AI 编辑终校，Core 22 条全部 Reviewed；进入 Script-ready 评估阶段。
- **1.1.0**：取消 Script-ready 门槛，由用户下命令决定制作；补充卡查重并审校，C1-026 改为 C1-001 的附属模块；32 张卡都标出“视频必讲”。
