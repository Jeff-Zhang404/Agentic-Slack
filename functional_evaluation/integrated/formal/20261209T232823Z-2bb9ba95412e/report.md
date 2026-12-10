# Integrated lifecycle formal experiment — partial batch

Batch `20261209T232823Z-2bb9ba95412e` stopped after five of ten scheduled attempts. Two Baseline attempts submitted, two Detailed attempts passed the Runner's development checks, and Baseline repeat 3 stopped on a Bedrock authorization error. All five attempts preserved initial and final source. All ten snapshots passed the independent evaluator. Five scheduled attempts never started. [Sanitized case-level results and per-call usage](results.json)

## Cause of the stop

Baseline repeat 3 (`20261209T234501Z-3e7346f8166e`) finished its last recorded shell action by passing its self-authored workflow test. It made no submission. At the next model query, the LiteLLM log recorded a read timeout followed by a retry. The terminal Converse API response was **HTTP 403**. Bedrock identified an **explicit AWS Organizations service control policy deny of `bedrock:InvokeModel`** for MiniMax M2.5 in `us-east-2`. The traceback shows LiteLLM translated the Bedrock response into `PermissionDeniedError`, which ended the Agent worker with exit code 1. The Runner recorded `agent_failed`. The batch's existing stop rule then recorded `stopped_run_error`. The logs show the effective deny but do not establish when the policy became applicable or why.

This was a provider authorization failure during generation. The Runner recorded 17 of 45 model calls and an estimated $0.0448617 of the $0.75 per-run limit. It reported 722.563 seconds against the 900-second limit and logged neither `budget_exhausted` nor `timeout`. The run's UTC timestamps span 2,085.957 seconds, longer than its recorded elapsed timer. The report preserves both fields as separate evidence. The traceback establishes the terminal error independently of the clock discrepancy. Sixteen assistant responses had token usage. The one remaining counted model call has no response usage, and the underlying HTTP retry attempts are outside that counter.

The Runner saved byte-identical initial and final snapshots with source SHA-256 `7211fbb3554c9bca702335967b5d1f354fcac2bbd692e713c33d0c107815f77b`. Both imported and ran in the held-out evaluator, passed all eight requirements and 49 cases, and completed the restart sequence. The final workspace is a usable scored candidate with an interrupted generation outcome.

## Design and functional evaluation

The frozen task, workflow inputs, Runner and evaluator came from `60825720384617fec6148344f3149a651e2e9a15`. The formal batch used the pilot's public-input inventory and macOS clipboard and filesystem safeguards. The environment used Python 3.13.5, SQLite 3.45.3, and mini-SWE-agent 2.4.6. The package inventory matched before and after execution. Offline regressions passed 38 tests. Both workflows used MiniMax M2.5 via Bedrock in `us-east-2`, 900 seconds, 45 calls, and a $0.75 estimated cost limit per attempt. Detailed had 11 development checks, a 60-second check timeout, and up to two external repairs within the same limits. Five balanced blocks were scheduled with seed 42 and a $7.50 batch allowance. Pilot results are separate. [Approved review configuration](../../review_config.json)

After generation stopped, the operator verified the ZIP and source hashes and ran `integrated-v2-review.2` separately on each saved snapshot in fresh temporary candidate directories. `Initial` records the workspace after the first Agent session, including any tests or edits it performed. `Final` is the Runner's end-of-attempt capture. Initial and final sources matched for each of the five attempts. No external repairs were triggered, so there are no post-repair snapshots and no live estimate of external repair effectiveness. The Agent received no held-out feedback.

| Workflow | Snapshot | Coverage of scheduled attempts | FTSR among available snapshots | Mean RCR | Mean TCPR |
| --- | --- | ---: | ---: | ---: | ---: |
| Baseline | Initial | 3/5 | 3/3 | 100% | 100% |
| Baseline | Final | 3/5 | 3/3 | 100% | 100% |
| Detailed | Initial | 2/5 | 2/2 | 100% | 100% |
| Detailed | Final | 2/5 | 2/2 | 100% | 100% |

Every snapshot passed LC-01 through LC-08, the 48 independent cases, all nine lifecycle checkpoints, and the five unscored route probes. There were no failed or blocked cases, unresolved scores, or evaluator exclusions among the ten saved snapshots. The Baseline repeat 3 snapshots are included in these functional figures and remain labeled as provider-interrupted. The separate Runner completion figures are two normal completions and one provider interruption among three started Baseline attempts, and two normal completions among two started Detailed attempts. The five pending attempts have no scores.

## Execution and resource use

| Repeat | Workflow | Runner outcome | External repairs | Calls | Elapsed (s) | Input tokens | Output tokens | Estimated USD |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Detailed | `dev_passed` | 0 | 15 | 114.310 | 152,016 | 7,893 | 0.0550764 |
| 1 | Baseline | `submitted` | 0 | 33 | 298.216 | 319,742 | 13,150 | 0.1117026 |
| 2 | Detailed | `dev_passed` | 0 | 13 | 126.846 | 118,796 | 10,143 | 0.0478104 |
| 2 | Baseline | `submitted` | 0 | 29 | 458.492 | 722,351 | 36,941 | 0.2610345 |
| 3 | Baseline | `agent_failed` | 0 | 17 | 722.563 | 114,823 | 8,679 | 0.0448617 |

Total Runner estimate was **$0.5204856**. Usage was recorded for 106 of 107 counted model calls. Baseline used 1,215,686 recorded tokens and Detailed used 288,848. Reasoning tokens were included in output totals. These are Runner and provider-response estimates, with no invoice reconciliation.

Across the first two complete blocks, Detailed took 241.156 seconds, 28 model calls, and an estimated $0.1028868, versus 756.708 seconds, 62 calls, and $0.3727371 for Baseline. The provider-interrupted attempt is excluded from these paired resource totals. Both Detailed attempts passed 11/11 checks at the first Runner check after submission. With only two complete blocks and five pending attempts, the observed resource differences are descriptive.

## Agent testing and implementation

The audit counts one executed shell action per test invocation, even when it contains several HTTP requests. It records the session and call index, distinguishes supplied checks from self-authored tests and exploratory probes, and records the observed shell exit. An HTTP error can occur in a shell action that exits successfully. Runner checks are counted separately. [Trajectory event annotations](results.json)

- **Detailed.** Both Agents ran the supplied checks voluntarily. Each went from 7/11 to 11/11 after revising request parsing or validation, then ran the supplied checks once more before submitting. Both first failures included valid payload rejection; the trajectories also show coroutine warnings. Across both sessions there were six voluntary check invocations and two additional HTTP or database probes. Both final implementations used Pydantic request validation.
- **Baseline.** The three trajectories contained 15 self-authored assertion-test actions, 22 HTTP or database smoke actions, and two import or startup probes. Repeat 1 used curl, observed rejection of valid JSON and then revised its handler. Repeat 2 used its own assertion scripts, including a blank-content case that initially returned 201 and was followed by a validation change. Repeat 3 fixed a startup syntax error, corrected a malformed request in its own test script, and got a passing local workflow test before the provider error.
- **Implementation freedom.** The final sources used both manual parsing and Pydantic request models. On malformed and boolean message payloads, some returned 400 and others 422. Baseline repeat 3 returned 204 for delete while the other four returned 200. The evaluator accepted the response semantics alongside the corresponding SQLite state transitions.

This is a comparison of the complete workflows. The testing observations and resource measurements do not isolate an effect of specification structure or test feedback.

## Proposed completion of the schedule

Keep the original batch manifest, its five started attempts, and their outcomes immutable. Record the provider interruption in the completion data and retain its functional scores as recovered-snapshot evidence. Once the responsible AWS administrator has confirmed the effective permission for the approved model and region, obtain authorization before continuing.

Create a continuation manifest that references the original manifest and its SHA-256 and contains only the five pending slots in their original order (Detailed 3, Detailed 4, Baseline 4, Detailed 5, Baseline 5). The current batch CLI always plans a new batch. Use a separate operator controller to launch those five explicit slots once each through the unchanged Runner, with a fresh workspace and model session per slot, the pinned inputs and dependency inventory, the same per-attempt limits, and the original batch allowance carried forward from the recorded spend. Five per-run reservations total $3.75, below the $6.9795144 remaining on the recorded estimate. Preserve the original stop rules and stop on ambiguous launch state. The continuation must never select a slot that already has a run log or replace the interrupted attempt.

Record the interruption, resumption time, and provider environment in the analysis. Aggregate with one row per original slot, report workflow completion separately from scorable software, and disclose any temporal or provider changes. The resumed runs may differ in time or provider conditions even when the visible model and settings match. No attempts were restarted and no additional paid requests were made during diagnosis or scoring.

The review files contain case verdicts, telemetry, artifact hashes, and test-action metadata. Full source archives, trajectories, logs, and scorer outputs are retained in an owner-only local archive. Reproducing scores from source requires access to that private evidence.
