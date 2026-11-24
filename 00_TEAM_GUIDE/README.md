# 队友速读｜11 月 23 日联调成果

今天跑通了 **创建频道、发送消息** 两项任务，各完成一次 Baseline / Structured 运行。模型统一为 **AWS Bedrock MiniMax M2.5**，由 mini-SWE-agent 执行开发。

- **Baseline**：普通自然语言需求。
- **Structured**：Short Single-file Spec ＋开发测试反馈。

我们比较的是这套输入与反馈流程的效果。

## 文件分别做什么

| 路径 | 用途 |
| --- | --- |
| `starter_app/` | 每次实验共同使用的初始后端；生成代码保存在副本中。 |
| `specs/` | A 编写的普通需求与结构化规格。 |
| `agent/adapter.py` | 连接模型与 Agent，启动执行过程。 |
| `agent/run.py` | 创建独立工作目录、控制预算、运行测试、提供修复反馈并保存记录。 |
| `agent/windows_env.py` | 修复 Windows 多行 Python 命令执行问题，两组统一使用。 |
| `checks/dev/` | 开发阶段使用的功能检查。 |
| `runs/integration/` | 每次生成的代码与运行证据；此目录不会随 Git 推送，需要 B 另行分享。 |

## 当前结果

| 任务 | Baseline | Structured |
| --- | ---: | ---: |
| 创建频道 | 5/9 | 9/9 |
| 发送消息 | 4/16 | 16/16 |

以上是开发检查结果。Baseline 在运行结束后才接受检查，未获得这些测试反馈；C 的独立评分与重复实验仍待完成。目前不能据此得出普遍结论。

本次选用的四次运行合计估算 **$0.165**；连同此前调试的十次运行约 **$0.577**，均为框架估算费用。

## 如何查看成果

先读[详细联调记录](../docs/INTEGRATION_2026-11-23.md)，运行编号与费用见[运行清单](../docs/INTEGRATION_RUNS_2026-11-23.csv)。

每次运行目录中：`workspace/` 是生成代码，`changes.diff` 是修改内容，`log.json` 是状态与指标，`agent-0.txt` 是执行过程；Structured 的 `checks-0.txt` 是测试输出。

`submitted` 表示 Agent 已提交；`dev_passed` 表示开发检查通过。两个任务目前在各自实验副本中，还不是合并后的完整应用。

## 下一步对接

- **A**：与 B/C 确认边界规则，补齐 Intent Sheet 和实验计划。
- **B**：提交执行修复与记录，分享生成代码及日志，补做真实测试失败后的 Runner 修复演示。
- **C**：使用统一、固定的独立测试评分，按运行编号返回结果。

之后再开展正式重复实验与比较分析。
