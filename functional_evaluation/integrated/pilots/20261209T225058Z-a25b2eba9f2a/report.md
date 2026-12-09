# Integrated lifecycle pilot

Both workflows completed the pilot and passed all eight requirements and all 49 held-out cases. Detailed finished with `dev_passed` and Baseline with `submitted`. Neither used an external repair round. The pilot verifies that both workflows can run within the approved limits and produce candidates the independent evaluator can score. The batch and both attempts are excluded from formal benchmark aggregation.

## Setup and evidence

- Batch `20261209T225058Z-a25b2eba9f2a` used review commit `60825720384617fec6148344f3149a651e2e9a15` and evaluator `integrated-v2-review.2`. Seed 42 scheduled Detailed before Baseline. Both attempts used the same Starter, mini-SWE-agent 2.4.6, and MiniMax M2.5 via Bedrock in `us-east-2`. [Review configuration](../../review_config.json)
- Each attempt had 900 seconds, 45 model calls, and a $0.75 estimated cost limit. Detailed had a 60-second development-check timeout and up to two external repair rounds within the shared limits.
- Offline scoring verified the recorded archive and candidate source hashes before evaluating each snapshot in a fresh temporary directory with the approved scorer. The scoring environment used Python 3.13.5, SQLite 3.45.3, FastAPI 0.115.12, Uvicorn 0.34.2, Pydantic 2.14.4, and HTTPX 0.28.1. The Agent received no held-out feedback.
- The sanitized record includes artifact hashes, per-call usage, and each case's checkpoint verdicts, HTTP statuses, and integrity outcomes. Full trajectories, source archives, and raw logs remain in the private operator artifacts. Reproducing the candidate scores requires access to those archives. [Sanitized results](results.json)

## Independent functional evaluation

| Workflow | Snapshot | Full success | RCR | TCPR | Failed cases | Blocked cases |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline | Initial | Yes | 8/8 | 49/49 | 0 | 0 |
| Baseline | Final | Yes | 8/8 | 49/49 | 0 | 0 |
| Detailed | Initial | Yes | 8/8 | 49/49 | 0 | 0 |
| Detailed | Final | Yes | 8/8 | 49/49 | 0 | 0 |

Final FTSR was **1/1 per workflow**, with no evaluation exclusions. Each snapshot passed the 48 independent cases and all nine checkpoints of the lifecycle case, including the restart and the subsequent post using the original channel ID. All five unscored route probes passed.

The initial snapshot captures the first completed Agent session. Each workflow's initial and final snapshots have identical source and archive hashes. All four snapshots were scored independently. No post-repair snapshots exist because the Runner triggered no repairs.

| Requirement | Evidence | All four snapshots |
| --- | --- | --- |
| LC-01 | Channel creation, duplicate rejection, and invalid input | Pass |
| LC-02 | In-place rename, duplicate and missing-target rejection, and invalid input | Pass |
| LC-03 | Exact message content, correct channel association, and missing-channel and invalid-input rejection | Pass |
| LC-04 | Scoped edit, exact content, and wrong-parent, absent-target, and invalid-input rejection | Pass |
| LC-05 | Scoped delete and wrong-parent and absent-target rejection | Pass |
| LC-06 | Read-only health endpoint | Pass |
| LC-07 | Lifecycle, stable identities, and persistence through restart | Pass |
| LC-08 | Database integrity and invariants at scored state checkpoints | Pass |

## Runner completion and resource use

| Workflow | Runner outcome | Runner development checks | External repairs | Model calls | Elapsed | Input tokens | Output tokens | Total tokens | Estimated cost |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | `submitted` | — | 0 | 24 | 400.128 s | 484,699 | 29,382 | 514,081 | $0.1806681 |
| Detailed | `dev_passed` | 11/11 | 0 | 15 | 114.285 s | 157,269 | 10,831 | 168,100 | $0.0601779 |

Elapsed times come from the Runner and exclude offline evaluation. Usage is summed across all recorded model calls, with usage present for 24/24 Baseline and 15/15 Detailed calls. Reported reasoning tokens were included in the output totals (3,391 for Baseline and 2,163 for Detailed). Neither attempt required an operator intervention. The two attempts cost an estimated **$0.240846** total. The separate preflight probe used 42 input and 16 output tokens. Its cost is unavailable and excluded from the total. Cost figures are Runner estimates. No provider or infrastructure failure was recorded for either attempt.

Both attempts stayed within the shared budgets. Baseline used 285.843 seconds, nine model calls, and 345,981 total tokens more than Detailed in this pilot. With one attempt per workflow, the observed margins support operational feasibility but do not establish budget sufficiency across repetitions or repair rounds.

## What the source and trajectories show

- **Detailed** changed `main.py` and kept the Starter's `db.py`. It used an explicit text-field validator and operation functions, awaited JSON parsing, and scoped message edits and deletes by both message ID and channel ID. It returned 201 for create and post and 204 for rename, edit, and delete. During its first Agent session, the visible checks gave results of 7/11, 3/11, 11/11, and 11/11. The first two runs exposed JSON handling defects, including valid object bodies being rejected and an unawaited JSON parse. The Runner's own check after submission passed 11/11 on its first run.
- **Baseline** changed both `main.py` and `db.py`. It used Pydantic request models and SQLite helpers. The handlers checked message ownership before calling edit and delete helpers keyed by message ID. Its 422 validation responses and 200 update and delete responses met the same independent acceptance criteria as Detailed's responses. The trajectory shows several iterations of self-authored workflow, JSON, and edge checks. Some early failures came from expectations that the evaluator does not enforce, including a 400 expectation for invalid input when the application returned 422. Its final workflow and edge checks passed, and the Agent removed the temporary test scripts before submitting.

Detailed used the provided checks before submission, while Baseline spent part of its session creating and debugging its own checks. These are observed differences between two complete workflows. The pilot cannot attribute the differences in time and cost to specification structure or automated feedback. External repair behavior was never exercised live. The evaluator covers bounded sequential HTTP and SQLite behavior, including persistence through a restart. It does not establish concurrency safety, security, or production reliability. No formal experiment was started.
