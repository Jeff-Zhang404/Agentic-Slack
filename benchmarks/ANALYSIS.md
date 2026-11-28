# Agentic-Slack benchmark analysis

The Detailed workflow fully passed the held-out suite on **10 of 10 attempts** across Create Channel and Post Message. The direct-prompt Baseline reached **0 full passes in 10 attempts**, and every scored Baseline attempt passed some checks. The mean held-out pass rates for Baseline were **34.5%** on Create Channel and **26.6%** on Post Message. Detailed averaged **100%** on both tasks.

## Study design

We asked whether a coding agent given a detailed API contract and access to development-test feedback performs better than the same agent working from a natural-language prompt. The formal matrix used two tasks, two workflows, and five fresh workspaces per cell. Both workflows used mini-SWE-agent 2.4.6 and MiniMax M2.5 through Amazon Bedrock in `us-east-2`, the same Starter snapshot and Windows runner, and the same aggregate limits per attempt of 600 seconds, 30 model calls, and $0.50 estimated model cost.

Baseline received a task prompt and could run its own tools. Detailed received a structured specification with explicit response codes, validation order, persistence rules, and implementation guidance. The runner checked Detailed submissions against development tests and could initiate up to two repair attempts within the same budget. B built and ran the held-out evaluator against both conditions after generation. It used 11 Create Channel cases and 16 Post Message cases, including response and database-state assertions.

## Functional correctness

![Held-out pass rates by attempt and condition](heldout_comparison.png)

| Task | Condition | Scored / attempted | Full passes / attempted | Held-out scores in repeat order | Mean / median scored pass rate |
| --- | --- | ---: | ---: | --- | ---: |
| Create Channel | Baseline | 5/5 | 0/5 | 3/11, 3/11, 4/11, 6/11, 3/11 | 34.5% / 27.3% |
| Create Channel | Detailed | 5/5 | 5/5 | 11/11, 11/11, 11/11, 11/11, 11/11 | 100% / 100% |
| Post Message | Baseline | 4/5 | 0/5 | 4/16, 5/16, timeout, 4/16, 4/16 | 26.6% / 25.0% |
| Post Message | Detailed | 5/5 | 5/5 | 16/16, 16/16, 16/16, 16/16, 16/16 | 100% / 100% |

The full-pass denominator is all five scheduled attempts in each cell. An attempt earns a full pass when it demonstrates a perfect held-out score. Mean and median pass rates use the scored attempts, with equal weight per attempt. The mean improvements were **65.5 percentage points** for Create Channel and **73.4 percentage points** for Post Message.

The 19 scored attempts produced 254 test outcomes across 27 distinct cases. Baseline passed 36/119 scored checks, and Detailed passed 135/135. These pooled counts describe test volume. The comparison above uses the five runs per cell as the unit of replication.

### Which behaviors passed?

These counts show how many scored candidates passed the named case. The full list is in [case_results.csv](case_results.csv).

| Task | Held-out behavior | Baseline | Detailed |
| --- | --- | ---: | ---: |
| Create Channel | Preserve the health route | 5/5 | 5/5 |
| Create Channel | Reject empty and whitespace-only names | 5/5 each | 5/5 each |
| Create Channel | Create a named channel and reject the duplicate | 0/5 | 5/5 |
| Create Channel | Treat names with different casing as distinct | 2/5 | 5/5 |
| Create Channel | Return 400 for a JSON array and leave the database unchanged | 0/5 | 5/5 |
| Post Message | Return 404 for a missing channel with a valid request body | 4/4 | 5/5 |
| Post Message | Reject empty and whitespace-only message content | 4/4 each | 5/5 each |
| Post Message | Return 201, persist messages, and keep them in their channels | 0/4 | 5/5 |
| Post Message | Return 404 when the channel is missing and the body is malformed | 0/4 | 5/5 |
| Post Message | Return 400 for ID zero and leave the database unchanged | 0/4 | 5/5 |

Two examples explain the gap. All five Create Channel Baseline candidates returned FastAPI's HTTP 422 for an array body. Detailed candidates returned the contract's HTTP 400 and preserved the database. All four scored Post Message Baseline candidates returned HTTP 200 where the successful-write case expected HTTP 201. That first assertion stopped the combined success case, so the failure identifies the status-code mismatch. The missing-channel results separately show why the specification's lookup-before-body-validation rule mattered.

## Runtime, cost, and run status

| Task | Condition | Mean / median elapsed time | Mean model calls | Mean estimated cost | Cost records |
| --- | --- | ---: | ---: | ---: | ---: |
| Create Channel | Baseline | 66.8 s / 69.7 s | 19.6 | $0.0453 | 5/5 |
| Create Channel | Detailed | 71.1 s / 60.8 s | 16.4 | $0.0509 | 5/5 |
| Post Message | Baseline | 176.9 s / 72.7 s | 23.3 | $0.0630 | 4/5 |
| Post Message | Detailed | 79.9 s / 81.3 s | 17.6 | $0.0611 | 5/5 |

Elapsed time is end-to-end runner time across recorded attempts, including the timeout. The Post Message Baseline mean is pulled up by the 600.223-second attempt. Its remaining four attempts averaged 71.0 seconds. Calls and cost use complete runner records, and cost is an estimate. The 19 complete estimates total **$1.0389** across 361 recorded model calls. Speed and estimated cost comparisons vary by task and summary statistic.

- **Timeout:** Post Message Baseline repeat 3 timed out after a candidate startup error. The candidate's `create_app()` omitted `return app`. The logs establish the error and the timeout, and leave the exact cause of the stall unresolved. The predefined replacement rule requires a verified infrastructure failure, so the original attempt was retained with no replacement. Its held-out score, final call count, and final cost are blank.
- **Call limit:** Post Message Baseline repeats 4 and 5 used all 30 calls. Both saved candidates were graded and passed 4/16 checks.
- **Repairs and interventions:** All ten Detailed runs passed the first development-test round. The formal batch recorded zero automatic repair rounds and zero manual interventions. A separate controlled run demonstrated an actual repair and retest, with a deliberately introduced fault.

## Conclusion

On these two API tasks, the Detailed workflow consistently produced candidates that met the held-out contract. The direct-prompt workflow usually captured simple validation or lookup behavior and fell short on exact response codes, validation precedence, or compound success cases. The comparison supports a descriptive result for this model and these tasks. It changes the specification and the availability of development feedback together. Since all Detailed candidates passed the first development checks, the experiment gives zero observations of the effect of a completed repair cycle. A separate factorial experiment would be needed to isolate specification detail from feedback.

The result covers two endpoints, one model and runner, and five attempts per condition. Each case is part of a common suite, so the 254 outcomes should be reported as test coverage across attempts. Additional endpoints, models, and repeats would test whether the same pattern holds.

## Evidence and reproduction

- [Run-level results](results.csv) join 20 attempts to the saved logs, trajectories, and held-out evaluation version.
- [Case-level results](case_results.csv) count passes for each of the 27 test cases from the archived JUnit XML.
- [Original benchmark plan](experiment_plan.md), [formal archive and timeout record](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md), and [controlled repair evidence](../artifacts/repair_demo_2026-11-24/README.md).
- [A's slide copy and speaker notes](PRESENTATION.md).

Run from the repository root. The CSVs regenerate with the standard library. The PNG requires Matplotlib and is included for use in slides.

```powershell
& .\agent\.venv\Scripts\python.exe -B .\benchmarks\compare.py --tables-only
```
