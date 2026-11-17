# CS 269-3 · B 的任务清单

Agent 与集成（Adapter & Runner）

## 先复核昨天的 Adapter

- [ ] 在 Agentic-Slack 仓库根目录，使用昨天的 Python 虚拟环境，运行 `python -m pip show mini-swe-agent` 和 `python .\agent\adapter.py --help`，核对环境与 `--task`、`--workspace`、`--trajectory` 三个参数。
- [ ] 核对 Adapter 的模型配置为 `bedrock/converse/minimax.minimax-m2.5`，确认当前会话的 Bedrock 区域为 `us-east-2`，并检查凭据是否已载入。
- [ ] 用独立目录中的 `toy.py` 重跑一次冒烟测试（Smoke Test）。给 Adapter 一个明确的修改任务，检查目标文件确实发生了预期变化、退出状态符合预期，且指定路径生成了可读的 JSON 轨迹。
- [ ] 确认 Runner 如何从脚本启动 Agent，以及如何在同一轮工作目录中交回失败诊断并继续修复。记录 Agent 版本、模型 ID、推理设置、执行环境和两种模式的共用预算。

## 接入与验收

- [ ] 取 A 的普通提示和 Spec、C 的 Starter 和开发测试。为每轮创建独立工作目录，并隔离最终评分资料。
- [ ] 在 `agent/run.py` 跑通两种模式。Baseline 给普通提示。Structured 给 Spec 和开发测试，由 Runner 运行 pytest，失败后自动反馈，每项最多追加两次修复并重测。
- [ ] 按 `run_id` 保存工作目录和 `log.json`。记录状态、耗时、重试、人工介入、退出码、失败诊断与可取得的代码 diff。
- [ ] 把生成的代码和 `run_id` 交给 C、实验日志交给 A。准备一条真实的「失败 → 反馈 → 修改 → 重测」演示轨迹。
