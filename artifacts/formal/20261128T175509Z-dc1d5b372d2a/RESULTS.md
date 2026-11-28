# Formal results · November 28, 2026

Batch `20261128T175509Z-dc1d5b372d2a` recorded all 20 scheduled attempts. Both conditions used mini-SWE-agent 2.4.6, MiniMax M2.5 via Amazon Bedrock in `us-east-2`, the same starter snapshot, and the same per-run ceilings of 600 seconds, 30 model calls, and $0.50 estimated cost. Each task and condition used five fresh workspaces. The Detailed condition received the detailed single-file specification and used the development-check loop, with up to two automated repairs available.

| Task | Condition | Attempts scored | Full passes / attempts | Mean held-out checks passed on scored attempts | Median runner time across attempts | Mean estimated cost with complete accounting |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Create Channel | Baseline | 5/5 | 0/5 | 34.5% | 69.7 s | $0.0453 |
| Create Channel | Detailed | 5/5 | 5/5 | 100% | 60.8 s | $0.0509 |
| Post Message | Baseline | 4/5 | 0/5 | 26.6% | 72.7 s | $0.0630 |
| Post Message | Detailed | 5/5 | 5/5 | 100% | 81.3 s | $0.0611 |

Full passes count attempts that demonstrated a perfect held-out score. The attempt denominator includes the timeout. The mean held-out score uses only scored attempts and gives each attempt equal weight. Team B supplied the held-out evaluator, with 11 Create Channel cases and 16 Post Message cases.

## Run outcomes

- The third Post Message Baseline attempt reached the 600-second ceiling. Its saved trajectory records 13 observed calls and a partial estimate of $0.0243. The original batch paused at this attempt. The continuation ran the remaining nine scheduled attempts in order.
- Post Message Baseline repeats 4 and 5 reached the 30-call ceiling. Each saved workspace scored 4/16. Both scores are included.
- The 19 runs with complete accounting total $1.0389 in runner-estimated cost. All 20 logs recorded zero human interventions.

## Timeout and rerun decision

Post Message Baseline repeat 3 (`20261128T180542Z-5ca15e4e72ce`) produced a candidate whose `create_app()` was missing `return app`. Its startup checks raised `TypeError: 'NoneType' object is not callable`. The last saved action listed the workspace successfully about 50 seconds into the attempt. The logs do not establish why execution then stalled.

The experiment plan allows replacement runs only after a verified infrastructure or environment failure. With the cause of the stall unresolved, the original attempt remains in the five-attempt denominator and received no replacement. Post Message Baseline therefore has zero full passes across five attempts, with a mean held-out score of 26.6% across the four scored workspaces. The timeout's held-out score and final estimated cost remain blank.

## Interpretation

Detailed reached 10/10 full passes across the two tasks. Every Detailed candidate passed the initial development checks, so the automatic repair loop was available and triggered zero times. The design compares two workflows with different specifications and development feedback. The results show a pass-rate difference on these tasks and leave the individual contribution of feedback unresolved. Use the [controlled repair demo](../../repair_demo_2026-11-24/README.md) to illustrate an actual repair cycle.

One example for the presentation is a Create Channel request with a JSON array as its body. All five Baseline candidates returned HTTP 422. All five Detailed candidates returned the specified HTTP 400 and preserved the database.

## Evidence

- [Run metrics](run_metrics.csv) and [held-out scores](heldout/scores.csv)
- [Original manifest](batch.json) and [final continuation manifest](continuation.json)
- [Evaluator and offline controls](evaluation/README.md)
