# Agentic-Slack

Agentic-Slack compares two AI coding workflows on Slack-like FastAPI and SQLite
tasks. **Baseline** receives a direct natural-language prompt. **Detailed**
receives a structured specification and development checks with automated
failure feedback and bounded repair. The main comparison evaluates the
complete workflows. Both used mini-SWE-agent 2.4.6 and MiniMax M2.5 through
Amazon Bedrock in `us-east-2`.

Start with the [research summary](docs/RESEARCH_SUMMARY.md) when preparing the
final team report. The [source and trajectory audit](docs/SOURCE_AND_TRAJECTORY_AUDIT.md)
connects observed behaviors to candidate code, recorded actions, and evaluator evidence.

## Experiments and evidence

| Study | What was evaluated | Authoritative record |
| --- | --- | --- |
| Original standalone formal experiment | 20 Create Channel and Post Message attempts. Strict held-out scoring evaluated 19 candidate workspaces. | [Original results and archive](artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md) |
| Retrospective functional V1 and V2 | Offline re-scoring of the same saved workspaces under two functional rubrics. | [V1](functional_evaluation/README.md) · [V2 and cross-evaluator comparison](functional_evaluation/retrospective_v2/analysis.md) |
| Integrated lifecycle pilot | One Baseline and one Detailed run exercised the five-operation workflow and its scoring pipeline. | [Pilot report](functional_evaluation/integrated/pilots/20261209T225058Z-a25b2eba9f2a/report.md) |
| Integrated formal experiment | Ten original slots with a prospectively shared contract. One Baseline generation was interrupted by AWS but left a scorable candidate. A separate Baseline replacement supplies a complete resource-use observation. | [Interruption record](functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/report.md) · [Combined results](functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md) |
| Controlled repair demonstration | A scripted duplicate-status fault triggered a real development-check failure, one live repair, and nine passing checks. | [Repair evidence](artifacts/repair_demo_2026-11-24/README.md) · [Harness guide](agent/REPAIR_DEMO.md) |

The original formal comparison used Baseline and Detailed. Short was used in
earlier integration work. Message History was an optional item in the proposal.
The integrated task instead covers creating and renaming channels and posting,
editing, and deleting messages.

## Repository guide

| Path | Purpose |
| --- | --- |
| [specs/](specs/), [starter_app/](starter_app/), [starter_lifecycle/](starter_lifecycle/) | Task inputs and shared starting applications. |
| [checks/](checks/), [tests/](tests/) | Development checks and offline regression tests. |
| [agent/](agent/), [batch runbook](agent/BATCH_RUNS.md) | Runner, model adapter, snapshot capture, repair loop, and batch scheduling. |
| [functional_evaluation/](functional_evaluation/README.md) | Historical V1 and V2 scoring, frozen protocol, integrated evaluator, and sanitized results. |
| [artifacts/](artifacts/README.md), [progress_checks/](progress_checks/README.md) | Original published experiment evidence and dated progress notes. |
| [docs/](docs/), [presentation guide](docs/PROJECT_DEMO.md) | Research navigation, project plans, and team materials. |

## Offline verification

Use the isolated environment and dependency versions in the
[V2 manifest](functional_evaluation/v2/manifest.json) and
[integrated setup guide](functional_evaluation/integrated/README.md). These
checks use local fixtures and synthetic controls.

```sh
python -B -m pytest -q -p no:cacheprovider tests
python -B -m functional_evaluation.v2.validate --check
```

The [V2 replay instructions](functional_evaluation/retrospective_v2/analysis.md#validation-and-reproduction)
and [V1 reproduction commands](functional_evaluation/README.md#reproduce-locally)
re-score the archived standalone candidates. Integrated reports share case
verdicts, metrics, and hashes. Their raw snapshots and trajectories are retained
privately. Keep held-out tests, reports, and private artifacts outside Agent
execution workspaces.
