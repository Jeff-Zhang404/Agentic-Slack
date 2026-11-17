# CS 269-3 · Agentic-Slack 三人分工与对接

## 共同约定

基线模式（Baseline）和结构化模式（Structured）共用 mini-SWE-agent v2.4.6 与 MiniMax M2.5，通过 Amazon Bedrock 调用。表中的 A、B、C 为组员代号。

| 负责人 | 主要交付 | 对接 |
| --- | --- | --- |
| A · 需求与评估设计 | 自然语言任务、结构化规格、实验计划、结果汇总和图表 | 规格给 B/C，结果给全组 |
| B · Agent 与集成 | Adapter、Runner、两种模式的实测运行及日志 | 运行配置给全组，生成的代码给 C，日志给 A |
| C · 起点与测试 | 可启动的 Starter、开发测试、独立评分测试和实测分数 | Starter 和开发测试给 B，独立分数给 A |

## API 合同

| 任务 | 请求 | 成功响应与边界 |
| --- | --- | --- |
| 创建频道 | `POST /channels`，请求体 `{"name":"general"}` | `201`，保存并返回 `{"id":1,"name":"general"}`。空名称 `400`，重复名称 `409`。 |
| 发送消息 | `POST /channels/{id}/messages`，请求体 `{"content":"hello"}` | `201`，保存并返回 `{"id":1,"channel_id":1,"content":"hello"}`。空消息 `400`，频道不存在 `404`。 |
| 消息历史（可选） | `GET /channels/{id}/messages` | `200`，返回 `{"messages":[...]}`，只含该频道的消息，按消息 ID 升序。已有频道无消息时返回空列表，频道不存在 `404`。 |

ID 由数据库生成。A 与 C 共同确认空白字符、名称大小写、缺字段、类型错误及多个错误的优先顺序，再写入冻结的 Spec。B 据此核对输入和执行配置，正式评分覆盖已约定的行为。

## A · 需求与评估设计

为每个必做任务准备一条自然语言提示和一份结构化规格。以创建频道为例，Baseline 输入是「让用户在这个 Slack 后端创建一个有名字的频道，并在成功时返回频道 ID」。Structured 的 Spec 写清 `POST /channels` 的字段、存储、状态码、开发测试和完成条件。

| 文件 | 内容与交接 |
| --- | --- |
| `specs/intent_sheet.md` | 对应原始 Prompt、业务意图和 Spec。B 据此选择输入，C 据此编写测试。 |
| `specs/create_channel.md`、`specs/post_message.md` | 记录接口、前置条件、边界行为和验收。可选任务纳入后增加 `specs/message_history.md`。 |
| `benchmarks/experiment_plan.md` | 写明同起点、同预算、计划轮数、统计口径和故障分类，与 B/C 对齐数据。 |
| `benchmarks/results.csv`、`benchmarks/compare.py` | 按 `run_id` 合并 B 的真实日志和 C 的独立评分；汇总代码可在首轮结束后再写。 |

验收时，B 能确定两种模式各加载哪些文件，C 能按规格测试，且结果表能追溯到每轮原始记录。结果解释以「规格＋反馈」的组合效果为单位。

## B · Agent 与集成

| 配置 | 已核实内容 |
| --- | --- |
| Coding Agent | mini-SWE-agent v2.4.6 |
| 模型与服务 | MiniMax M2.5，经 Amazon Bedrock 调用 |
| 区域 | `us-east-2` |
| Bedrock 模型 ID | `minimax.minimax-m2.5` |
| Adapter 配置值 | `bedrock/converse/minimax.minimax-m2.5` |
| 已完成 | PR #1 已合并 `agent/adapter.py` 与 README。Adapter 可用任务、工作目录和输出路径启动交互式运行，smoke test 验证了修改 `toy.py` 并保存 JSON 轨迹。 |

配置交给全组时，补记实际的推理设置、执行环境、共用预算和调用方式。认证使用环境变量 `AWS_REGION_NAME` 和 `AWS_BEARER_TOKEN_BEDROCK`，凭据留在本地会话。

| 文件或目录 | 下一步及验收 |
| --- | --- |
| `agent/adapter.py` | 在已验证的交互式启动基础上，确认 Runner 可用的非交互式调用和同轮修复方式。 |
| `agent/run.py` | 按 task/mode 载入输入，复制 Starter，执行两个必做任务。结构化模式中自动运行 pytest，每项最多追加两次修复。 |
| `runs/<run_id>/workspace/` | 每轮新目录。Baseline 接收自然语言任务，Structured 接收 Spec 及开发测试。两种模式的工作目录均与最终评分资料隔离。 |
| `runs/<run_id>/log.json` | 记录 `run_id`、模式、任务、Agent/模型版本、状态、耗时、重试及人工介入，并保留可取得的动作、退出码、诊断和 diff。 |

实际演示应追踪一条真实的 pytest 失败记录，展示 Runner 将诊断交给 Agent、MiniMax M2.5 提出修改、Agent 应用修改以及 Runner 重测的结果。两种模式应从同一 Starter 开始，并使用一致的时间和费用边界。

## C · 起始代码与测试

`requirements.txt`、`starter_app/main.py` 和 `starter_app/db.py` 组成可启动的 Starter。`GET /health` 返回 `200`，业务路由接受合同中的请求字段并在占位实现中对有效请求返回 `501`。SQLite 起始表为 `channels(id,name)` 和 `messages(id,channel_id,content)`，数据库路径可配置，测试使用临时数据库。业务路由由 Agent 实现。

| 文件 | 测试内容 |
| --- | --- |
| `checks/dev/test_channels.py` | 创建频道成功 `201`、空名称 `400`、重复名称 `409`。 |
| `checks/dev/test_messages.py` | 独立准备已有频道，检查发送成功 `201`、空消息 `400`、频道不存在 `404`。 |
| `checks/dev/test_history.py` | 纳入可选任务时检查顺序、频道隔离和 `404`。 |
| `evaluation/test_*.py` | 正式评分端用同一版本测试两种模式的生成代码，使用不同测试输入覆盖约定边界，独立准备已有频道。 |

交 B 前确认 Starter 的健康检查通过，业务开发测试能执行到断言并因 `501` 失败。交接内容包括 Starter 位置、启动方式、测试命令、工作目录和数据库配置。评分时确认测试导入了该轮生成的代码，按 `run_id` 把通过数、总数、分任务结果与运行状态交给 A，并注明启动或环境错误。

## 对接、Benchmark 与展示

| 阶段 | 对接情况 |
| --- | --- |
| 开工 | 全组确认 API、边界和预算。A/C 对齐测试语义，B 确认可用模型配置及调用方式。 |
| 第一次对接 | A 交普通 Prompt 和 Spec，C 交 Starter 和开发测试，B 验证输入可加载、Starter 可启动、开发测试可运行。 |
| 真实运行 | B 为两种模式分别产出独立工作目录和日志。C 按 `run_id` 找到生成的代码，A 取得开发耗时和人工介入记录。 |
| 评分与展示 | C 用同一套独立测试评分，A 汇总 Benchmark，B 展示系统设计和真实反馈轨迹，C 演示 API 并解释两套测试。 |

B 记录开发耗时、追加修复次数和人工纠偏次数。人工纠偏包括补提示、改代码和手动重启。A 在能取得时另记准备规格、测试或实验的人力；C 另记独立评分及状态。预算耗尽、代码失败、基础设施错误和重跑按预先约定记录，人工调试和演示样例标注用途。提交附运行方法和实测输出。

原组内里程碑为 11/16–11/22 完成模块与集成、11/20 检查真实闭环、11/23–11/25 完成 Benchmark、Demo 和展示材料。闭环仍在调试时优先跑完两个必做任务，正式展示时间以课程公告为准。
