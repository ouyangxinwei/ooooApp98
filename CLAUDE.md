# 项目约定

## 分支

- 设计、开发、测试都只在 `main` 上进行，改动直接提交到 `main`。
- 不要自行新建分支，除非用户明确提出要做分支。

## 视频文件

- 做好的视频和配音只留在本地，不上传到 GitHub；根目录 `.gitignore` 已忽略，不要用 `git add -f` 强行加入。

## 日语 N1 语法短片

- 做新的一集先读 `demo-n1-60s/README.md`，按它写 `content.json`，不需要读脚本源码。

## 产品功能演示视频

- 做新的演示先读 `common/README.md`，复制现有目录改 `demo.json` 和 `panels.html`；先跑 `--check`，通过后再录制。

## 开销记录

- 每个视频做完都用 `common/usage.py --add` 把时间和 token 开销记到 `common/COSTS.md`。

## 选题偏好

- 用户很在意时间和 token 消耗：优先做以文字排版为主、模板可复用的视频（如 N1 语法短片）。
- 需要逐镜制作画面的视频消耗大（见 `demo-mapo-tofu/README.md`），开工前先说明预计开销并征得同意。
