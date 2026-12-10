# Research summary and reading guide

**Research question.** How do a direct natural-language Baseline and a Detailed
workflow with structured instructions and development-test feedback compare on
Slack-like coding tasks? The unit of comparison is the complete workflow.
Specification detail and feedback availability vary together. Both workflows
used the same Agent and model within each experiment, fresh workspaces, and
matched per-attempt limits.

## How the study evolved

1. **Original standalone experiment.** Five runs per workflow on each of Create
   Channel and Post Message, for 20 attempts. The historical held-out suite
   checked the strict API contract and persistence. It scored 19 workspaces.
   [Original results](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md)
2. **Retrospective V1 and V2.** The same saved candidates were evaluated
   offline. V1 recognizes more HTTP status and identifier equivalents and
   observes database writes. V2 explicitly scores requirements and state
   transitions, including repeated operations, restart, and input fidelity.
   V2 scored 20/20, giving zero credit to the confirmed startup defect.
   [V1 scores](../functional_evaluation/posthoc_formal_scores.json) ·
   [V2 analysis](../functional_evaluation/retrospective_v2/analysis.md) ·
   [Pinned V2 baseline](../functional_evaluation/retrospective_v2/baseline.json)
3. **Prospective integrated lifecycle.** The five-operation task used a shared
   contract, 11 Detailed development checks, and 49 independent cases across
   eight requirements. The pilot tested execution first (one run per workflow).
   The formal study scheduled five per workflow. Its committed record includes
   the AWS stop, the continuation, and a separately labeled Baseline replacement.
   [Design and frozen configuration](../functional_evaluation/integrated/README.md) ·
   [Pilot](../functional_evaluation/integrated/pilots/20261209T225058Z-a25b2eba9f2a/report.md) ·
   [Integrated formal results](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md)
4. **Controlled repair demonstration.** A predeclared duplicate-status fault
   made the first check exit 1. The Runner forwarded the diagnostic and one live
   repair restored 9/9 checks. The scripted initial submission used zero calls.
   The repair used six. This is evidence about Runner operation outside the
   benchmark samples. [Proof and logs](../artifacts/repair_demo_2026-11-24/README.md)

## Key results

Each original cell below gives full passes out of five scheduled attempts,
then the mean case pass rate among scored workspaces. The inventories and
startup accounting differ across scoring versions.

| Task | Workflow | Strict | Retrospective V1 | Retrospective V2 |
| --- | --- | ---: | ---: | ---: |
| Create Channel | Baseline | 0/5 · 34.5% | 4/5 · 98.0% | 4/5 · 97.1% |
| Create Channel | Detailed | 5/5 · 100% | 5/5 · 100% | 5/5 · 100% |
| Post Message | Baseline | 0/5 · 26.6% | 4/5 · 100% | 3/5 · 78.6% |
| Post Message | Detailed | 5/5 · 100% | 5/5 · 100% | 5/5 · 100% |

Baseline's original Post Message means use four scored runs under strict and
V1, and five under V2. Its V2 mean requirement completion was 96.7% for Create
Channel and 77.1% for Post Message. Detailed achieved 100% in both.
The [cross-evaluator breakdown](../functional_evaluation/retrospective_v2/analysis.md#cross-evaluator-comparison)
explains status-code sensitivity, stronger fixtures, and denominator changes.

| Integrated original slots | Normal Runner completions | Full task success | Mean requirement completion | Mean case pass rate |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 4/5 | 5/5 | 100% | 100% |
| Detailed | 5/5 | 4/5 | 87.5% | 98.37% |

The integrated initial and final scores matched. No external repairs occurred
in either formal experiment. The two pilot candidates passed all 49 integrated
cases. The AWS-interrupted Baseline 3 preserved passing initial and final
snapshots and remains in the original functional denominator. The supplemental
Baseline was run after the pending slots and passed all 49 cases in both
snapshots. Its scores are reported separately from the original ten.
[Integrated case and run records](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/results.json)

## Efficiency and failure cases

For the standalone tasks, median Runner time and mean estimated cost were
69.7 s / $0.0453 for Create Baseline, 60.8 s / $0.0509 for Create Detailed,
72.7 s / $0.0630 for Post Baseline, and 81.3 s / $0.0611 for Post Detailed.
The cost mean uses runs with complete accounting. The
[original run metrics](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/run_metrics.csv)
keep elapsed time, status, calls, and accounting coverage separate from score.

The integrated **supplemented efficiency** comparison uses five normal
completions per workflow. Baseline contributes four original submissions and
the replacement. Detailed contributes all five original completions, including
Detailed 3's held-out failure.

| Mean per complete integrated run | Baseline | Detailed |
| --- | ---: | ---: |
| Runner elapsed | 317.596 s | 135.956 s |
| Model calls | 28.2 | 14.4 |
| Input tokens | 501,543 | 132,870 |
| Output tokens | 23,653 | 8,339 |
| Estimated cost | $0.178847 | $0.049868 |

- **Strict contract disagreement.** HTTP 422 for a channel request with a JSON array body
  disagreed with the historical expectation of 400. Functional evaluations
  accept both when verified rejection leaves committed state unchanged.
- **Standalone implementation defects.** Create Baseline 4 coerced numeric and
  Boolean names; Post Baseline 5 trimmed message whitespace; and Post Baseline
  3's missing factory return made its saved application unusable. The original
  generation timeout's cause remains unresolved.
- **Integrated implementation defect.** Detailed 3 accepted whitespace-only
  values in four held-out cases. Its validators rejected empty strings, and the
  visible checks did not cover that whitespace-only case class.
- **Integrated execution interruption.** AWS returned an explicit policy deny
  for Baseline 3. The Runner's 722.563 s elapsed value and 2,085.957 s timestamp
  interval differ by 1,363.394 s. Recorded macOS sleep intervals total 1,367 s.
  The authorized continuation began about 48 minutes later. Keep completion,
  candidate correctness, and complete-run resources distinct.
  [Timing audit](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md#timing-audit-and-aws-interruption)

## Interpretation and provenance

- Five runs per cell, sequential SQLite fixtures, and two task settings limit
  generalization. The results describe observed workflows and provide no
  separate estimate for prompt structure, voluntary testing, or automatic
  feedback. Only the controlled demonstration exercised a live external repair.
- Retrospective criteria were applied after generation. Original test counts,
  denominators, and request expectations remain the historical result. Treat
  the integrated benchmark as a separate cohort with a prospectively specified
  contract, different task scope, and higher per-run budgets.
- The late replacement adds a complete Baseline resource observation and
  introduces a time/order difference. Estimated costs are Runner estimates.
  Neither this study nor the held-out checks establish production latency,
  concurrent behavior, or provider billing.
- The [original experiment plan](../benchmarks/experiment_plan.md), project
  checklists, and [dated progress notes](../progress_checks/README.md) reflect
  their authoring phases. Pending labels in the frozen V2 protocol/manifest
  and integrated review configuration record their pre-approval state. Approval
  and execution are documented in the [V2 replay baseline](../functional_evaluation/retrospective_v2/baseline.json)
  and [integrated formal report](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md).
- Use the [offline audit](SOURCE_AND_TRAJECTORY_AUDIT.md) for source-backed
  examples and [setup and snapshot instructions](../functional_evaluation/integrated/README.md#snapshot-and-review-workflow)
  for reproduction. The original archive retains its existing evidence and
  some historical machine paths. Integrated raw trajectories and snapshots
  remain private, with scores, timing records, and hashes shared here.

## Offline integration checks

The pinned environment passed all 38 Starter, Runner, and integrated
regression tests. Standalone V2 validated 21 synthetic configurations and
reproduced the frozen manifest. The legacy V1 and V2 replays reproduced each
published result file byte for byte. The integrated schedule previews
reproduced the two pilot slots and ten formal slots without execution.
[Offline commands](../README.md#offline-verification)
