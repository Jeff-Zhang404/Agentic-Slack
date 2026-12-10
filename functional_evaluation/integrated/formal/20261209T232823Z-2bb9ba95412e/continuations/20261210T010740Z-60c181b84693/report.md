# Integrated lifecycle formal experiment — completed schedule and efficiency supplement

All five pending slots finished in their original order, followed by the separately approved Baseline replacement. In the **original ten slots**, Baseline had four normal submissions and one provider interruption. Detailed had five normal completions. The independent evaluator scored all ten original candidates. Baseline passed the full task in **5/5** and Detailed in **4/5**. The replacement also passed, and its score is reported separately. [Combined case-level results, telemetry, and timestamps](results.json)

## Functional results for the original ten slots

| Workflow | Snapshot | Scored | FTSR | Mean RCR | Mean TCPR | Failed cases | Blocked cases |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | Initial | 5/5 | 5/5 | 100% | 100% | 0 | 0 |
| Baseline | Final | 5/5 | 5/5 | 100% | 100% | 0 | 0 |
| Detailed | Initial | 5/5 | 4/5 | 87.5% | 98.37% | 4 | 0 |
| Detailed | Final | 5/5 | 4/5 | 87.5% | 98.37% | 4 | 0 |

All 20 original snapshots and both replacement snapshots were scored. Each attempt's initial and final source hashes matched. There were no evaluator exclusions, unresolved outcomes, or blocked cases. Baseline repeat 3's original provider-interrupted candidate passed 8/8 requirements and 49/49 cases at both stages. The independently submitted replacement also passed 8/8 and 49/49 at both stages.

**Detailed repeat 3** passed the 11 development checks and received 3/8 requirements and 45/49 cases at both stages. Its Pydantic validators used `if not v`, which rejects an empty string while accepting nonempty strings made entirely of whitespace. The candidate returned 201 for the blank create and post cases and 200 for the blank rename and edit cases. SQLite observations confirmed that all four operations wrote the invalid values. The missed requirements were LC-01, LC-02, LC-03, LC-04, and the shared integrity requirement LC-08. Detailed passed each of those requirements in the other four attempts, and all five passed LC-05 through LC-07. The visible rejection checks cover duplicates and invalid resource associations. Whitespace-only values were outside that suite, so the Runner accepted the submission without triggering a repair. [Development checks](../../../../../../checks/integrated/test_lifecycle.py)

## Runner outcomes and resources

| Slot | Workflow | Runner outcome | Final RCR | Final TCPR | Calls | Input | Output | Estimated USD |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Detailed 1 | `dev_passed` | 8/8 | 49/49 | 15 | 152,016 | 7,893 | 0.0550764 |
| 2 | Baseline 1 | `submitted` | 8/8 | 49/49 | 33 | 319,742 | 13,150 | 0.1117026 |
| 3 | Detailed 2 | `dev_passed` | 8/8 | 49/49 | 13 | 118,796 | 10,143 | 0.0478104 |
| 4 | Baseline 2 | `submitted` | 8/8 | 49/49 | 29 | 722,351 | 36,941 | 0.2610345 |
| 5 | Baseline 3 | `agent_failed` | 8/8 | 49/49 | 17 | 114,823 | 8,679 | 0.0448617 |
| 6 | Detailed 3 | `dev_passed` | 3/8 | 45/49 | 11 | 90,152 | 6,848 | 0.0352632 |
| 7 | Detailed 4 | `dev_passed` | 8/8 | 49/49 | 20 | 219,495 | 10,395 | 0.0783225 |
| 8 | Baseline 4 | `submitted` | 8/8 | 49/49 | 26 | 559,983 | 23,932 | 0.1967133 |
| 9 | Detailed 5 | `dev_passed` | 8/8 | 49/49 | 13 | 83,889 | 6,417 | 0.0328671 |
| 10 | Baseline 5 | `submitted` | 8/8 | 49/49 | 29 | 569,432 | 28,980 | 0.2056056 |
| 11 | Baseline replacement | `submitted` | 8/8 | 49/49 | 24 | 336,207 | 15,264 | 0.1191789 |

External repair count was zero for every run. Baseline 3's usage comes from 16 responses for 17 counted calls. Usage was present for every counted call in the other ten runs. Generation cost was **$1.1884362** including the interruption and replacement. The six continuation attempts accounted for **$0.6679506** of their $4.50 estimated allowance. The separate HTTP 200 access probe used 42 input and 16 output tokens, with no cost estimate recorded.

### Supplemented efficiency comparison

The comparison uses the five normal completions in each workflow. Baseline includes its four original submissions plus the replacement. Detailed includes all five original runs, including the held-out failure. The interrupted Baseline 3 is retained in the original results and omitted from this complete-run resource comparison.

| Metric | Baseline mean | Detailed mean | Baseline total | Detailed total |
| --- | ---: | ---: | ---: | ---: |
| Runner elapsed (s) | 317.596 | 135.956 | 1,587.980 | 679.779 |
| Model calls | 28.2 | 14.4 | 141 | 72 |
| Input tokens | 501,543.0 | 132,869.6 | 2,507,715 | 664,348 |
| Output tokens | 23,653.4 | 8,339.2 | 118,267 | 41,696 |
| Estimated cost (USD) | 0.178847 | 0.049868 | 0.8942349 | 0.2493396 |

Median Runner elapsed was 338.373 seconds for Baseline and 129.756 for Detailed. Detailed used fewer resources on these observed runs. With five runs per workflow and the replacement scheduled at the end, the comparison is descriptive and cannot isolate the effects of specification structure, testing, or feedback.

## Timing audit and AWS interruption

The timing audit compared the Runner's elapsed value with finish minus start for every attempt. The combined record retains all start and finish timestamps in UTC and the continuation controller's independent wall and monotonic measurements. [Per-attempt timing data](results.json)

| Slot | Runner elapsed (s) | Timestamp interval (s) | Interval minus Runner (s) |
| ---: | ---: | ---: | ---: |
| 1 | 114.310 | 114.309 | -0.001 |
| 2 | 298.216 | 298.214 | -0.002 |
| 3 | 126.846 | 126.845 | -0.001 |
| 4 | 458.492 | 458.518 | +0.026 |
| 5 | 722.563 | 2,085.957 | +1,363.394 |
| 6 | 159.138 | 159.140 | +0.002 |
| 7 | 149.729 | 149.730 | +0.001 |
| 8 | 350.477 | 350.480 | +0.003 |
| 9 | 129.756 | 129.758 | +0.002 |
| 10 | 338.373 | 338.376 | +0.003 |
| 11 | 142.422 | 142.423 | +0.001 |

Slot 5 was the only material difference. The macOS power log shows sleep from 15:47:05 to 16:02:23 and from 16:02:54 to 16:10:23 Pacific on December 9, 2026. Those intervals total 1,367 seconds, within 3.606 seconds of the observed difference. The continuation launcher held a temporary idle-sleep assertion. Its six Runner and timestamp intervals agreed within 0.003 seconds at the precision shown. Runner limits remained unchanged.

The terminal error in slot 5 was Bedrock HTTP 403, with an explicit AWS Organizations service control policy deny for `bedrock:InvokeModel`. The stop-to-resumption interval was **47 minutes 53.377 seconds**. Following the user's reported increase to the monthly spend limit, the minimal Ohio probe returned HTTP 200. That verifies access at resumption. Attribution of the restored access to the spend-limit change remains unconfirmed. The replacement restores a complete Baseline resource observation while retaining the interrupted original and its functional evidence. [Original incident report](../../report.md)

## Internal testing and external repair

All five Detailed Agents voluntarily ran the supplied checks. Each first collected run passed 7/11, and each reached 11/11 before submission. Trajectories show valid requests rejected during early request parsing, followed by changes to the implementation. There were 16 voluntary pytest invocations, including one that collected no tests because the check path was missing from the chosen working directory. A separate shell action failed before pytest began. The Runner independently ran its post-submission check once per Detailed attempt, and all five passed on that first run.

Across the five original Baseline trajectories, the Agents made 52 HTTP or SQLite smoke-test actions, 15 self-authored assertion-test actions, and three import or startup probes. Baseline repeat 4's smoke testing exposed unawaited request parsing before an implementation edit. The replacement ran six self-authored assertion-test actions, four smoke probes, and one startup probe. It rewrote request parsing after a failing workflow test and continued until its own checks passed. Counts are shell actions, so an action can contain multiple requests. Tool failures and test assertions are retained separately from Runner completion and held-out functionality. No run produced a post-repair snapshot, and this experiment provides no live estimate of external repair effectiveness.

## Scope and provenance

The benchmark remained pinned to commit `60825720384617fec6148344f3149a651e2e9a15` and evaluator `integrated-v2-review.2`. Each run used mini-SWE-agent 2.4.6, MiniMax M2.5 via Bedrock in `us-east-2`, the same Starter and specs, 900 seconds, 45 calls, and a $0.75 estimated cost limit. Detailed had the same 11 development checks and up to two external repairs. Seed 42 scheduled the original blocks. The continuation controller verified the prior manifest hash, ran only its pending slots in order, then attempted the approved Baseline efficiency replacement in a fresh workspace. The continuation used the same dependencies and credential and held-out isolation rules. [Frozen configuration](../../../../review_config.json) · [Original partial report](../../report.md)

The original Baseline 3 row keeps its provider interruption and both passing functional snapshots. The replacement is indexed separately and is eligible for the supplemented resource comparison only under the same normal-completion rule as the other runs. Its independently evaluated snapshots are reported separately from the original ten. The replacement started after the original ten, so the supplemented comparison has a timing and order difference. The design compares complete workflows and does not isolate specification format, voluntary test use, or feedback.

The operator scored the archived sources after generation ended, in fresh temporary candidate directories. The scorer rechecked archive and source hashes and used the same 49 cases and eight requirements. The initial snapshot captures the first completed Agent session, including its internal tests and edits. A post-repair snapshot would capture an external Runner-started repair session. Final snapshots supply the primary functional comparison. No held-out feedback was sent to an Agent.

The internal test audit counts executed shell actions. One action can perform several HTTP requests. The audit separates voluntary invocations of the provided checks, self-authored assertion tests, HTTP and SQLite smoke probes, and startup diagnostics. Test setup failures are distinct from case failures and from external Runner repairs. Per-call input and output tokens come from recorded provider responses. Reasoning tokens, where available, are included in output tokens. Costs are Runner estimates and exclude the separately authorized access probe.

Raw source archives, trajectories, Runner checks, scorer outputs, and the power-event extract are retained in owner-only local archives. The repository files contain verified hashes and sanitized projections. Reproducing scores directly from source requires access to the private archives.
