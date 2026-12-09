# Retrospective functional evaluation of the original formal batch

The approved V2 draft.2 baseline is pinned to commit
`2461a83071f9e451e7c873add461bf5faac8ebe8` and its manifest digest in
[baseline.json](baseline.json). All 20 original saved workspaces in
`20261128T175509Z-dc1d5b372d2a` were scored offline. The original benchmark and
V1 retain their published scores. This replay neither regenerates candidates
nor changes scoring criteria.

## Results by task and workflow

FTSR uses eligible attempts. RCR and TCPR are means of the per-attempt
requirement completion and case pass rates. V2 includes the confirmed
unusable candidate at zero credit under the approved accounting rules.

| Task | Workflow | V2 scored / eligible | V2 FTSR | Mean V2 RCR | Mean V2 TCPR | Cases pass/fail/blocked | Checkpoints pass/fail/blocked |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Create Channel | Baseline | 5/5 | 4/5 (80%) | 96.7% | 97.1% | 68/2/0 | 103/2/0 |
| Create Channel | Detailed | 5/5 | 5/5 (100%) | 100.0% | 100.0% | 70/0/0 | 105/0/0 |
| Post Message | Baseline | 5/5 | 3/5 (60%) | 77.1% | 78.6% | 55/15/0 | 83/15/7 |
| Post Message | Detailed | 5/5 | 5/5 (100%) | 100.0% | 100.0% | 70/0/0 | 105/0/0 |

Coverage was **20/20 scored and eligible**, with zero infrastructure exclusions
and zero unresolved attempts. The application became ready in 19 workspaces.
Those workspaces supplied 266 business or health test cases, including three
assertion failures. The unusable workspace contributed 14 failed cases at
startup and seven blocked dependent checkpoints. Those are consequences of
one startup defect. No entire scored case was classified as blocked.

## Requirement outcomes

Counts are pass/fail/blocked across five attempts in each cell. The
[V2 manifest](../v2/manifest.json) contains the requirement-to-case mapping.

| Task | Requirement | Baseline | Detailed |
| --- | --- | ---: | ---: |
| Create Channel | CC-01 | 5/0/0 | 5/0/0 |
| Create Channel | CC-02 | 5/0/0 | 5/0/0 |
| Create Channel | CC-03 | 4/1/0 | 5/0/0 |
| Create Channel | SYS-01 | 5/0/0 | 5/0/0 |
| Create Channel | SYS-02 | 5/0/0 | 5/0/0 |
| Create Channel | SYS-03 | 5/0/0 | 5/0/0 |
| Post Message | PM-01 | 3/2/0 | 5/0/0 |
| Post Message | PM-02 | 4/1/0 | 5/0/0 |
| Post Message | PM-03 | 4/1/0 | 5/0/0 |
| Post Message | PM-04 | 4/1/0 | 5/0/0 |
| Post Message | SYS-01 | 4/1/0 | 5/0/0 |
| Post Message | SYS-02 | 4/0/1 | 5/0/0 |
| Post Message | SYS-03 | 4/1/0 | 5/0/0 |

## Cross-evaluator comparison

Each historical cell shows full passes out of five scheduled attempts, then
mean case pass rate and the number of attempts scored. V2 adds a requirement
metric. Strict evaluation and V1 have no directly comparable RCR. Case
inventories, status policies, and startup accounting differ across versions.

| Task | Workflow | Strict full passes; mean TCPR (scored) | V1 full passes; mean TCPR (scored) | V2 full passes; mean TCPR (scored) |
| --- | --- | ---: | ---: | ---: |
| Create Channel | Baseline | 0/5; 34.5% (5/5) | 4/5; 98.0% (5/5) | 4/5; 97.1% (5/5) |
| Create Channel | Detailed | 5/5; 100.0% (5/5) | 5/5; 100.0% (5/5) | 5/5; 100.0% (5/5) |
| Post Message | Baseline | 0/5; 26.6% (4/5) | 4/5; 100.0% (4/5) | 3/5; 78.6% (5/5) |
| Post Message | Detailed | 5/5; 100.0% (5/5) | 5/5; 100.0% (5/5) | 5/5; 100.0% (5/5) |

- **Strict → V1.** The archived strict evaluator grades exact status and
  validation precedence alongside behavior. For example, it rejects HTTP
  422 for an invalid channel body where it expects 400. V1 permits both and
  accepts equivalent decimal identifiers, while checking durable writes.
  Accordingly, several saved Baseline applications pass the functional rubric
  even though they fell short of the strict interface contract. These results
  answer different questions. [Strict results](../../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md) · [V1 results](../posthoc_formal_scores.json)
- **V1 → V2, Create Channel.** Full passes remain 4/5 for Baseline. V1 already
  caught the numeric-name defect in repeat 4; V2 also sees the same candidate
  convert a boolean into a name. Both rejected-input cases fail under the same
  requirement, CC-03. The new sequence and restart cases do not change any
  full-pass outcome in this task.
- **V1 → V2, Post Message.** Baseline repeat 5 passed V1's text fixtures. V2's
  message-fidelity case detects trimming of boundary whitespace despite
  successful delivery to the correct channel. Among the four runnable
  candidates, the V2 means are **96.4% RCR** (27/28) and **98.2% TCPR**
  (55/56). Counting the fifth candidate at zero under the approved V2
  startup policy yields **77.1% RCR** and **78.6% TCPR**. The difference from
  V1 therefore reflects both a newly exercised behavior and different handling
  of the unusable candidate.

## Individual attempts

Strict, V1 and V2 TCPR are shown as passed/mandatory cases. An em dash denotes
an unscored historical attempt. Complete evidence includes the exact requests,
replies, committed before/after states, route probes, and failure reasons.

| Task | Workflow | Repeat | Run ID | Strict | V1 | V2 RCR | V2 TCPR |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Create Channel | Baseline | 1 | `20261128T175834Z-05309dba8dd6` | 3/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Baseline | 2 | `20261128T180130Z-13e589d7451d` | 3/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Baseline | 3 | `20261128T182756Z-fdc57734dab1` | 4/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Baseline | 4 | `20261128T183136Z-708e731134dd` | 6/11 | 9/10 | 5/6 | 12/14 |
| Create Channel | Baseline | 5 | `20261128T183917Z-f26832bb72c5` | 3/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Detailed | 1 | `20261128T175557Z-b7223124a9b3` | 11/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Detailed | 2 | `20261128T180242Z-7ed6c39a3597` | 11/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Detailed | 3 | `20261128T180342Z-4b827f39792d` | 11/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Detailed | 4 | `20261128T182906Z-75de8cf1bcda` | 11/11 | 10/10 | 6/6 | 14/14 |
| Create Channel | Detailed | 5 | `20261128T183425Z-47298607b314` | 11/11 | 10/10 | 6/6 | 14/14 |
| Post Message | Baseline | 1 | `20261128T175509Z-10263ab4aaa6` | 4/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Baseline | 2 | `20261128T180030Z-e307bb0f142d` | 5/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Baseline | 3 | `20261128T180542Z-5ca15e4e72ce` | — | — | 0/7 | 0/14 |
| Post Message | Baseline | 4 | `20261128T183023Z-b9b9c8ff4de5` | 4/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Baseline | 5 | `20261128T183611Z-0151999c27df` | 4/16 | 14/14 | 6/7 | 13/14 |
| Post Message | Detailed | 1 | `20261128T175658Z-3d0ca337e739` | 16/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Detailed | 2 | `20261128T175919Z-c77fd7daa254` | 16/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Detailed | 3 | `20261128T180435Z-ddf6df35a917` | 16/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Detailed | 4 | `20261128T183302Z-7ae08c8c39db` | 16/16 | 14/14 | 7/7 | 14/14 |
| Post Message | Detailed | 5 | `20261128T183755Z-c2741c645603` | 16/16 | 14/14 | 7/7 | 14/14 |

### Failures and blocked evidence

| Run | Failed evidence | Blocked evidence |
| --- | --- | --- |
| `20261128T183136Z-708e731134dd` | `CC-invalid-number` and `CC-invalid-boolean`. Responses were 201, and the fresh databases gained names `"73"` and `"False"` respectively. | None. |
| `20261128T183611Z-0151999c27df` | `PM-post`, second checkpoint. The reply and database agree on the correct channel but both removed the submitted boundary whitespace. The first write and the route probe passed. | None. |
| `20261128T180542Z-5ca15e4e72ce` | Startup reproducibly raised `TypeError: 'NoneType' object is not callable` for the route probe and every case. There were no requests or invariant observations from that candidate. | SYS-02 and seven downstream checkpoints: the second writes in `PM-post` and `PM-repeat`; health and follow-up in `PM-recover`; restart, health and follow-up in `PM-restart`. |

The [structured evidence](results.json) attributes the last row to the saved
application's startup behavior. It cannot establish the original generation
timeout's cause.

## Methodological review

- V2 tests some criteria, such as boolean rejection and restart persistence,
  that were only clarified after the original task prompts. The findings
  describe saved artifacts under a retrospective rubric. They are not a
  prospective test under a shared published contract.
- The new text fixture found a genuine difference relative to submitted-text
  fidelity. Whether every legacy prompt made boundary whitespace explicit is
  a separate question. The restart and sequence checks pass in all otherwise
  runnable workspaces here. They provide more evidence without explaining the
  observed full-pass gap on their own.
- The confirmed startup failure produces many failed cases from one cause.
  Report the attempt-level result first. Neither those cases nor checkpoints
  are independent observations. The route witness can withhold rejection
  credit from an application whose ordinary write cannot be demonstrated.
  No otherwise qualifying rejection was blocked by that rule on a runnable
  candidate in this replay.
- Five attempts per cell, two standalone tasks, and bounded fixtures cannot
  establish equivalence, generalization, or a causal effect of feedback.
  The workflows differ in prompt detail and feedback availability, and the
  archived formal batch records no completed repairs. Candidate behavior was
  exercised using local ASGI processes and SQLite, without production traffic
  or a latency claim.

## Workflow telemetry

Submission status, elapsed generation time, model calls, cost and repairs
remain in the [original run metrics](../../artifacts/formal/20261128T175509Z-dc1d5b372d2a/run_metrics.csv).
They are not inputs to the functional scores or the candidate eligibility
decision in this replay. No replacement attempts were generated.

## Validation and reproduction

`validate --check` reproduced the approved manifest across 21 synthetic control
configurations. The existing Starter and Agent regression suite passed all 20
tests, with one Starlette/AnyIO deprecation warning. Run from the repository
root with the approved manifest's environment and a new output path:

```sh
python -B -m functional_evaluation.v2.validate --check
python -B -m pytest -q -p no:cacheprovider tests/starter tests/agent
python -B -m functional_evaluation.retrospective_v2.replay --output /tmp/slack-v2-retro.json
cmp functional_evaluation/retrospective_v2/results.json /tmp/slack-v2-retro.json
```

The replay reads the archived continuation manifest, strict scores and V1
results. It invokes the unchanged V2 scorer, which copies each candidate and
uses fresh temporary SQLite fixtures. The result records source and evaluator
hashes. Evaluate trusted archived code only.
