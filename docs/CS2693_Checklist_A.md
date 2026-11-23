# CS 269-3 · A 的任务清单

需求与评估设计（Specs & Benchmark）

## 第一次对接

- [ ] 和 C 确认创建频道、发送消息的 API 合同，包括空白字符、名称大小写、缺字段、类型错误与多个错误同时出现时的优先级。
- [ ] 给两个必做任务分别写一条自然语言提示（Baseline Prompt）和一份结构化规格（Spec）。Spec 写明请求路径、字段、存储行为、状态码、边界场景、开发测试和完成条件。
- [ ] 用 `specs/intent_sheet.md` 对应原始提示、开发意图和 Spec，完成 `specs/create_channel.md` 与 `specs/post_message.md`。
- [ ] 把普通提示和 Spec 交给 B，把已确认的 Spec 交给 C。消息历史（Message History）纳入范围时再补 `specs/message_history.md`。

## 实验与交付

- [ ] 在 `benchmarks/experiment_plan.md` 写清相同起点、相同预算、计划轮数、统计口径和故障分类，和 B、C 确认数据能按 `run_id` 对上。
- [ ] 用 B 的真实日志与 C 的独立评分生成 `benchmarks/results.csv`。汇总功能正确性、耗时和人工介入次数，首轮后可用 `benchmarks/compare.py` 生成对比图。
- [ ] 展示研究问题、两种实验模式、Benchmark 和结论。说明实验衡量结构化规格与测试反馈的组合效果。
