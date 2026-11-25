# Agentic-Slack
Exploring intent-guided AI coding agents for automated software development and benchmarking using Slack-like tasks.

Proposal:
*Intent-Guided Agentic Development for Slack Channel Messaging (some parts refer to Columbia)*

For this project, we plan to build a lightweight agentic system that can capture developer intent and help a coding agent complete software development tasks. We will focus on three specific tasks from a Slack Clone: creating channels, posting messages, and retrieving message history. For each task, we will provide specifications and test cases. We will include situations such as duplicate channel names, invalid channel IDs, and empty messages. We aim to build a “press-play” workflow that allows an existing coding agent to implement these tasks, run automated tests, then record results. To evaluate our system, we will compare two approaches: giving the agent natural-language instructions directly and providing structured specifications with feedback from automated tests. Then we will evaluate their performance by multiple metrics, such as time and passed cases.

## Model and Agent

We use mini-SWE-agent (tested with v2.4.6) and MiniMax M2.5 through Amazon Bedrock in `us-east-2`. Both the natural-language baseline and the structured-specification workflow will use the same agent and model.

## Current Progress

| Owner | Completed work and next step |
| --- | --- |
| A - [Specifications](specs/) | Prepared Baseline and Short/Detailed inputs, an Intent Sheet, and an experiment plan. Final experiment conditions, repetition count, and independent evaluation remain to be finalized. |
| B - [Agent and Runner](agent/SPECIFICATION.md) | Built the Bedrock adapter and Windows-compatible Runner for isolated runs, budgets, test feedback, and evidence capture. Verified both task workflows and a controlled model repair, then added batch execution and independent-score export tools. |
| C - [Starter](starter_app/) and [development checks](checks/dev/) | Provided the FastAPI/SQLite Starter; development checks now cover 47 cases after aligning them with the documented contract. Independent grading tests and scores remain pending. |

## Verified Milestones

- **Integration:** Short Structured passed 9 channel checks and 16 message checks under the initial check version. Baseline diagnostics, costs, and run IDs are in the [integration record](progress_checks/2026-11-23_B_details.md).
- **Repair:** A scripted fault triggered a real pytest failure and a live MiniMax repair, ending with 9 passing checks. This [controlled demonstration](artifacts/repair_demo_2026-11-24/README.md) is excluded from benchmark comparisons.
- **Batch tools:** Fifteen offline checks passed for scheduling and score export. [Preview mode](agent/BATCH_RUNS.md) is the default; paid batch experiments have not started.

## Repository Guide

| Directory | Purpose |
| --- | --- |
| [agent/](agent/SPECIFICATION.md) | Model adapter, Runner, repair demo, batch execution, and metrics export. |
| `starter_app/`, `specs/`, `checks/`, `tests/` | Starting app, task inputs, development checks, and engineering tests. |
| [docs/](docs/) | Project overview, team roles, and checklists. |
| [progress_checks/](progress_checks/README.md) | Dated progress and metrics; latest: [B, 2026-11-25 (Chinese)](progress_checks/2026-11-25_B.md). |
| [artifacts/](artifacts/README.md) | Selected candidate code and original evidence shared through GitHub. |
| `runs/` | Ignored local working copies and temporary outputs. |

## Next Steps

A/C finalize boundary rules, selected Spec versions, and the evaluation protocol. B then runs repeated trials, C grades candidates independently, and A summarizes the results.
