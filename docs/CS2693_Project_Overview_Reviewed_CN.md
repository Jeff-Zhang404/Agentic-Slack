# CS 269-3 · 项目总体框架

UCLA · Fall 2026

## 01 · Project Overview

### Slack Agent Project

项目目标与范围 · 给全组的统一背景说明 · 术语说明版

**研究问题**　结构化开发意图（Structured Specifications）加测试反馈，能否让同一个 Coding Agent 更可靠地完成 Slack 的小型开发任务？

### 流程摘要（可直接给 AI 助手）

CS 269-3 项目用同一个 Coding Agent 框架（候选为 mini-SWE-agent）、同一个通过 Amazon Bedrock 调用的 MiniMax M2.5 模型和相同的起始代码，比较两种开发简化 Slack 后端的方式：直接给自然语言任务，或给结构化规格并提供自动测试反馈。两种方式都由模型提出修改、Agent 执行改动，其中第二种由 Runner 自动运行 pytest，把失败诊断经 Agent 交回同一个模型来提出修复，最后两组用同一套独立测试评分。

### 项目依据（已确定与待实现）

- **UCLA 教授**　Proposal 可继续推进。课程 Project Slides 要求 Show the Design 和 Benchmark，最终要讲清课程概念。
- **Columbia 参考**　学生设计可检查的 Spec 与 Checks，让 Coding Agent 编码，再比较运行策略。课程仓库有 mini-SWE-agent 相关代码。
- **本组范围**　只做 Slack Channel Messaging 的三个任务和两种方法。API 与实验由本组简化设计，Columbia 的完整实验与成绩仅作参考。

### Agent 要实现的三个任务（按优先级）

| 任务 | 正确行为 | 最低测试场景 |
| --- | --- | --- |
| Create Channel · 必做 | 保存频道名称，返回 ID。 | 正常 `201`，空名称 `400`，重复 `409`。 |
| Post Message · 必做 | 把消息保存到指定频道。 | 正常 `201`，空消息 `400`，频道不存在 `404`。 |
| Message History · 可删减 | 返回该频道的消息记录。 | 顺序、频道隔离、频道不存在 `404`。 |

| 最终交付 | 项目范围外 |
| --- | --- |
| 可运行的 Agent Runner | 完整 Slack、React UI、认证 |
| Intent Sheet / Specs / Checks | 实时通信、文件上传 |
| 独立评估、真实日志与对比图 | 训练模型或重写 Agent 框架 |
| 架构设计与 Demo | 形式化数学证明 |

### 技术路线与名称

优先验证 Columbia 的 mini-SWE-agent 配置是否能非交互运行并编辑隔离目录。实现用 Python、FastAPI（写后端 API）、SQLite（存频道和消息）和 pytest（跑测试）。

- **mini-SWE-agent** 是候选 Coding Agent 框架，负责调用模型、读写代码和执行命令。
- **MiniMax M2.5** 是本项目统一使用的 AI 模型，通过 **Amazon Bedrock** 的 `us-east-2` 区域调用。它根据 Agent 提供的任务与代码提出修改。
- 模型与框架的交互见下方 **Theory & Intent**。

参考 UCLA Project Proposals p.5，以及 Columbia `course_milestone_1` 的 README / GUIDE.md。

## 02 · Theory & Intent

### 把开发过程看作一个控制问题

先理解课程术语，再通过代码和运行记录说明它们在项目里的对应位置。

### 系统如何运作 · Lecture 7 的 Two Nested Loops

| 环节 | 职责 |
| --- | --- |
| Developer Intent | 人提出任务。 |
| Intent Sheet / Spec | 将任务写成可检查的要求。 |
| Coding Agent | mini-SWE-agent 接收任务，将任务和代码上下文交给模型，并执行模型返回的操作。 |
| MiniMax M2.5 | 通过 Amazon Bedrock 调用，返回代码或下一步动作。 |
| Checker | 用 pytest 运行测试。 |

- **Inner Loop（自动内环）**　Structured 中，测试失败后 Runner 把诊断传给 Agent。Agent 把诊断交给同一个 MiniMax M2.5，再按返回结果改代码并重测。
- **Outer Loop（人工外环）**　开发者观察结果是否符合原意。若需求定义有误，修正 Intent Sheet / Spec，再重新运行。

### “Capture Developer Intent” 具体怎么做？

| 步骤 | 以 Create Channel 为例 |
| --- | --- |
| ① Raw Request（原始任务） | “Allow users to create Slack channels.” |
| ② Intent Sheet（开发意图表） | 输入 `name`，非空且名称不可重复，写入数据库。 |
| ③ Spec / Checks（规格 / 自动测试） | `POST /channels` → `201` / `400` / `409`。Spec 写清预期行为，Checks 用 pytest 检查这些行为。 |

最低版本由 A 用固定模板人工提取、记录意图，保留原始请求与 Spec 的对应关系。

### 课堂术语在本项目中的对应位置

| Course Concept | 项目里的解释 |
| --- | --- |
| State / Action | 代码库及执行上下文的当前状态。Agent 的动作包括编辑文件、运行命令。 |
| Observation | 工具输出、pytest 失败信息、退出码、代码变化。 |
| Controllability | 用 Spec 和运行中反馈引导 Agent 走向符合要求的代码。 |
| Observability | 保存可见动作、代码 diff 和测试结果，观测范围限于记录到的行为。 |
| Closed-loop Control | 测试诊断送回 Agent，并影响下一次编码。 |
| Verification / Cost | 自动测试检验已列场景，同时记录耗时、人工介入和可取得的 token 成本。 |

本项目用行为规格与自动化测试验证已列场景。Lecture 7 中的 Hoare Formal Contract / Formal Proof 采用形式化证明。Baseline 保留 Agent 原有的工具反馈，可据此调整代码。

依据 Lecture 2 pp.11–14、Lecture 7 pp.2–3、11、17 和 Lecture 8 pp.9–16。

## 03 · Experiment & Implementation

### 两种方法怎么比较？

沿用 Proposal。采用 Columbia 启发的简化方案，范围控制在两周多的有效时间内。

| 方法 | 给 Agent 什么 | 怎样运行 |
| --- | --- | --- |
| A · Baseline / Direct Prompt | 普通自然语言任务，例如「让用户创建 Slack 频道」。 | Agent 保留原有工具。Runner 只提供原始任务，项目另写的 Spec、开发测试和自动反馈用于 Structured。 |
| B · Proposed / Spec + Explicit Feedback | 结构化规格和开发 Checks，例如 `POST /channels` 应返回 `201` / `400` / `409`。 | Runner（实验脚本）运行 pytest。失败诊断发回同一个 Agent，最多追加两次修复。 |

表中的 A/B 是实验方法的代号。组员 B 先验证框架能调用 MiniMax M2.5、改代码和跑测试，再让两种方法使用同一套框架、模型和评分规则。共用模型是为了把模型能力固定下来，专门比较任务说明和反馈流程。

Spec 详细程度与显式反馈同时改变，因此实验比较的是两项改动的组合效果。

### 实验必须控制的条件

| 控制项 | 团队统一规则 |
| --- | --- |
| 相同起点 | 同一任务、Agent、模型和未完成的 Starter（同一版本的起始代码）。每次复制全新工作目录。 |
| 相同预算 | 事先设定统一的最长执行时间、token 或调用预算。两种模式均遵守预算上限。 |
| 独立评估 | 开发期间的 `checks/dev/` 与最终 `evaluation/` 分开。同一套独立测试用于两种方法的评分。 |
| 运行记录 | `task`、`mode`、`model`、seed/版本（若可得）、`passed/total`、`elapsed_sec`、`retries`、`human_interventions`、`run_id`。 |

### Agent 的运行环境（Lecture 8）

Agent 只处理复制的项目目录。优先用 Docker 等沙箱限制文件、网络和运行时间。API Key 走环境变量，最终评估文件放在 Agent 无法访问的位置。展示时说明实际隔离方式及其限制。

### Repository 结构

| 目录 | 负责人及用途 |
| --- | --- |
| `specs/` · `benchmarks/` | A 负责原始意图、规格、实验计划与结果。 |
| `agent/` · `runs/` | B 负责 Adapter、Runner、反馈、运行副本与日志。 |
| `starter_app/` · `checks/dev/` · `evaluation/` | C 负责起始后端、Agent 可见的开发测试和独立评分测试。 |

参考 Columbia `course_milestone_1`、mini-SWE-agent、Amazon Bedrock 和 MiniMax M2.5 模型文档。
