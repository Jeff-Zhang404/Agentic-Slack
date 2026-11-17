# CS 269-3 · Agentic-Slack 项目总览

UCLA · Fall 2026

## 研究问题

把开发者意图写成结构化规格（Structured Specifications），再提供自动测试反馈，能否让同一个 Coding Agent 比只接收自然语言提示时更可靠地完成小型后端任务？

两种模式都使用 **mini-SWE-agent v2.4.6** 和通过 **Amazon Bedrock** 调用的 **MiniMax M2.5**，从相同的起始代码出发实现简化 Slack 后端。结构化模式由 Runner 运行 pytest，并在失败时通过 Agent 把诊断交给同一个模型提出修复。最后，两种模式生成的代码用同一套独立测试评分。

## 任务范围

技术栈为 Python、FastAPI、SQLite 和 pytest。项目范围是 Slack 频道消息 API，覆盖以下任务。

| 任务 | API | 预期行为与测试场景 |
| --- | --- | --- |
| 创建频道（Create Channel，必做） | `POST /channels` | 保存频道名，返回 `201`、频道 ID 和名称。空名称返回 `400`，重复名称返回 `409`。 |
| 发送消息（Post Message，必做） | `POST /channels/{id}/messages` | 将消息保存到指定频道，返回 `201`。空消息返回 `400`，频道不存在返回 `404`。 |
| 消息历史（Message History，可选） | `GET /channels/{id}/messages` | 返回 `200` 和指定频道的消息，按 ID 升序。已有频道无消息时返回空列表，频道不存在返回 `404`。 |

## Agent、模型和运行进度

| 组件 | 配置或职责 |
| --- | --- |
| Coding Agent | mini-SWE-agent，已用 v2.4.6 验证。负责调用模型，并在工作目录内执行模型提出的操作。 |
| 模型（Model） | MiniMax M2.5。根据任务、代码上下文和可见反馈提出下一步操作。 |
| 服务（Provider） | Amazon Bedrock，区域 `us-east-2`。模型 ID 为 `minimax.minimax-m2.5`，Adapter 的模型配置为 `bedrock/converse/minimax.minimax-m2.5`。 |
| Adapter | `agent/adapter.py` 已通过 smoke test。它接收任务、工作目录和轨迹输出路径，启动交互式 mini-SWE-agent，验证时修改了 `toy.py` 的返回值并保存 JSON 轨迹。 |
| Runner | `agent/run.py` 待实现，负责准备实验目录、运行两种模式、将开发测试诊断送回 Agent 并记录实验结果。 |

## 开发者意图与反馈闭环

以创建频道为例，原始请求是「让用户创建一个有名字的频道，并在成功时返回频道 ID」。意图表（Intent Sheet）记录名称必填、非空且不可重复，以及保存到数据库的要求。规格（Spec）将这些要求写成 `POST /channels` 的请求字段、状态码和存储行为，开发测试（Development Checks）用 pytest 检查这些行为。成员 A 用模板人工整理并保留原始请求和规格的对应关系。

- **自动内环（Inner Loop）**：结构化模式下，Agent 调用 MiniMax M2.5 生成或修改业务代码，Runner 运行 pytest。若重名时实际返回 `201`、规格要求 `409`，Runner 把失败诊断交给 Agent，Agent 将它提交给同一模型提出修复，执行后由 Runner 重测。
- **人工外环（Outer Loop）**：开发者检查代码行为是否符合原意。如果意图或规格写错，修正 Intent Sheet 或 Spec 后重新运行。

| 课程概念 | 项目中的对应 |
| --- | --- |
| 状态与动作（State / Action） | 代码库及执行上下文是状态，编辑文件与执行命令是动作。 |
| 观测与可观测性（Observation / Observability） | 用工具输出、退出码、pytest 诊断和代码 diff 观测可记录的行为。 |
| 可控性（Controllability） | 用明确规格与运行反馈引导 Agent 生成符合要求的代码。 |
| 闭环控制（Closed-loop Control） | 测试诊断回到 Agent，并影响下一次代码修改。 |
| 验证与成本（Verification / Cost） | pytest 检查约定的行为场景，实验记录耗时、人工介入和可取得的 token 成本。 |

## 实验设计

| 模式 | 输入 | 运行方式 |
| --- | --- | --- |
| 基线（Baseline / Direct Prompt） | 普通自然语言任务 | Agent 保留原有工具反馈。Runner 只提供原始任务，开发测试与显式修复反馈用于结构化模式。 |
| 结构化（Structured / Spec + Explicit Feedback） | 结构化规格和开发测试 | Runner 自动运行 pytest，失败后把诊断交回同一 Agent，每项任务最多追加两次修复。 |

- 两种模式使用相同的任务、Starter 版本、Agent、模型和事先约定的运行预算，每轮复制一份新的工作目录。
- 开发测试在 `checks/dev/`，独立评分测试在 `evaluation/`。最终评分资料放在 Agent 无法访问的位置，两个模式结束后使用同一版本独立测试计算通过数。
- 记录 `run_id`、任务、模式、Agent 和模型版本、seed（若可取得）、通过数与总数、耗时、重试次数与人工介入次数。优先用 Docker 等沙箱限制文件、网络和运行时间，展示时说明实际隔离方式。
- 结构化规格和显式反馈一起变化，因此实验估计的是两者组合的效果。

## 交付物

| 负责人 | 目录与交付 |
| --- | --- |
| A · 需求与评估设计 | `specs/` 和 `benchmarks/`，包括 Intent Sheet、两种输入、实验计划和结果图表。 |
| B · Agent 与集成 | `agent/` 和 `runs/`，包括 Adapter、Runner、反馈流程、独立工作目录和真实日志。 |
| C · 起点与测试 | `starter_app/`、`checks/dev/` 和 `evaluation/`，包括起始后端、开发测试和独立评分。 |

最终展示包括架构设计、API Demo、真实的失败与修复重测轨迹，以及比较功能正确性、耗时和人工介入次数的 Benchmark。提交附上运行方法与实测输出。

参考 UCLA Project Proposals 第 5 页、Lecture 2 第 11–14 页、Lecture 7 第 2–3、11、17 页、Lecture 8 第 9–16 页，以及 Columbia 的 `course_milestone_1`。当前模型和 Adapter 状态对照 Agentic-Slack 的 README 与 PR #1。
