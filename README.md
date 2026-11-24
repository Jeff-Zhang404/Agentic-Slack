# Agentic-Slack
Exploring intent-guided AI coding agents for automated software development and benchmarking using Slack-like tasks.

Proposal:
*Intent-Guided Agentic Development for Slack Channel Messaging (some parts refer to Columbia)*

For this project, we plan to build a lightweight agentic system that can capture developer intent and help a coding agent complete software development tasks. We will focus on three specific tasks from a Slack Clone: creating channels, posting messages, and retrieving message history. For each task, we will provide specifications and test cases. We will include situations such as duplicate channel names, invalid channel IDs, and empty messages. We aim to build a “press-play” workflow that allows an existing coding agent to implement these tasks, run automated tests, then record results. To evaluate our system, we will compare two approaches: giving the agent natural-language instructions directly and providing structured specifications with feedback from automated tests. Then we will evaluate their performance by multiple metrics, such as time and passed cases.

## Model and Agent

We use mini-SWE-agent (tested with v2.4.6) and MiniMax M2.5 through Amazon Bedrock in `us-east-2`. Both the natural-language baseline and the structured-specification workflow will use the same agent and model.

## Current Progress

| Component | Current implementation |
| --- | --- |
| A's [specs](specs/) | Natural-language baselines and short/detailed single-file specifications for Create Channel and Post Message, including API behavior and error cases. |
| B's [adapter.py](agent/adapter.py) | Starts mini-SWE-agent in interactive or unattended mode. A shared [Windows adapter](agent/windows_env.py) supports multiline Python commands. |
| B's [run.py](agent/run.py) | Creates a workspace per run, supports Baseline/Structured modes, runs Structured development checks, feeds failures back for up to two repairs, and saves logs, trajectories, and code diffs. |
| C's [starter_app](starter_app/) | FastAPI + SQLite starter with database schemas, a health endpoint, and placeholder APIs for Create Channel and Post Message. |
| C's [development checks](checks/dev/) | 25 automated tests covering API behavior, input validation, database persistence, and error handling. Validated against reference implementations. |

A real Bedrock smoke test updated `toy.py` correctly and passed pytest on the first attempt. Function documentation is in [agent/SPECIFICATION.md](agent/SPECIFICATION.md).

## Integration Checkpoint

Both required tasks completed one Baseline and one Structured integration run using the same Windows execution configuration. Structured passed 9 channel checks and 16 message checks. Run IDs, timing, estimated costs, post-hoc development-check diagnostics, and remaining work are recorded in [the integration checkpoint](progress_checks/2026-11-23_B_details.md). Independent evaluation is pending.

## Repository Guide

| Directory | Purpose |
| --- | --- |
| `agent/`, `starter_app/`, `specs/`, `checks/`, `tests/` | Runner code, Starter, task inputs, development checks, and infrastructure tests. |
| [docs/](docs/) | Project overview, team roles, and checklists. |
| [progress_checks/](progress_checks/README.md) | Dated team progress, integration details, and run inventories. Start with [B's 2026-11-23 summary (Chinese)](progress_checks/2026-11-23_B.md). |
| [artifacts/](artifacts/README.md) | Selected generated candidates and original run evidence shared through GitHub. |
| `runs/` | Ignored local working copies and temporary run output. |

## Next Steps

C can independently evaluate the four candidates in the [shared integration evidence](artifacts/integration_2026-11-23/README.md). B will validate Runner repair after a real failed submission. A/B/C will finalize boundary rules and the experiment plan before repeated benchmark runs.
