# V2 metrics and failure accounting

Report Create Channel and Post Message separately, with the same fixed
denominators within each task across workflows. The generation attempt, not
the individual request, is the independent experimental unit.

| Task | Mandatory requirements | Mandatory cases |
| --- | ---: | ---: |
| Create Channel | 6 | 14 |
| Post Message | 7 | 14 |

The [manifest](v2/manifest.json) contains the exact requirement-to-case mapping.
Independent route probes supply evidence for rejection eligibility and do not
enter either denominator.
A normal requirement is complete only when all mapped cases pass. SYS-02 uses
the invariant observations at every planned checkpoint, separately from
response success and state delta. A case with a bad response can still supply
an observed passing invariant. A missing observation cannot. A case passes
only when all its checkpoints pass. A sequence is one case and still exposes
individual checkpoints for diagnosis. Multiple cases mapped to one requirement
never increase that requirement's weight.

## Reported rates

- **Full Task Success Rate (FTSR)** is the primary outcome. Divide attempts
  whose final candidate passes every mandatory requirement and case by all
  eligible attempts. Include unresolved eligible attempts in the denominator
  without credit and show the sensitivity upper bound if they all succeeded.
- **Requirement Completion Rate (RCR)** is the primary partial-success
  diagnostic. Divide complete mandatory requirement IDs by the task's fixed
  number of mandatory IDs for each scored attempt. Aggregate with equal weight
  per scored attempt, and report the number scored.
- **Test Case Pass Rate (TCPR)** supports diagnosis. Divide passed cases by the
  task's fixed case count for each scored attempt. The score records passed,
  failed and blocked outcomes explicitly. Blocked cases and unresolved
  requirements earn no credit in a scored attempt.

`score.py --summarize` aggregates one supplied group from the same task and
evaluator version. Group by workflow outside the scorer; provide one final
report per eligible experimental attempt or predeclared replacement slot.
Do not pool initial or repair-stage snapshots with final attempts, or
compare rates from different case inventories as though they shared a rubric.

## Outcomes and adjudication

| Classification | Evidence | Accounting |
| --- | --- | --- |
| Scored | Candidate responses and persisted state observable, with pass, fail or blocked case evidence. | Compute FTSR, RCR and TCPR. |
| Candidate-specific failure | A working harness followed by a candidate import/startup error or missing Starter projections. Repeat ambiguous attribution on the same snapshot with a fresh fixture and a working reference. | Include in the eligible denominator. Score observed cases. A wholly unusable candidate gets zero credit. |
| Infrastructure or evaluator failure | Confirmed setup failure independent of the candidate, such as failure to create a disposable copy, faulty fixture tooling, or unavailable required harness dependency. | Save the diagnostic. Exclude from eligible aggregation and leave report numerators blank. |
| Unresolved | Unattributed worker timeout/exit, ambiguous transport failure, SQLite I/O or fixture failure. | Preserve partial evidence. Include in eligible FTSR, with blank RCR/TCPR until independently adjudicated. |

Before importing a candidate, the worker checks that the pinned shared
dependencies load and that a minimal ASGI app completes the harness lifespan.
A missing shared dependency or failing harness control is infrastructure.
After that preflight passes, a candidate import failure, including a missing
candidate helper or dependency outside the shared environment, or an
application lifespan exception is attributable to the candidate in that
environment. A server-error response from the candidate is a failed checkpoint.
A transport exception, timeout or unexplained process exit needs reproduction
and attribution before it can be called infrastructure. For an ambiguous case,
retain the evidence and compare the same snapshot and a known reference under
the same pinned environment and fresh fixtures. No archive or experimental
status changes these rules.

The 10-second worker-response watchdog and 3-second process exit watchdog govern
the harness. An unresolved or infrastructure case leaves run-level partial rates
blank. If a separate completed case already demonstrates a candidate failure,
it remains an eligible FTSR non-success and does not contribute to the upper
bound, even when partial metrics are unavailable. Otherwise a verified
infrastructure failure may exclude the run, and unresolved eligible runs
remain in the denominator with the documented sensitivity bound.

For new formal runs preserve all scheduled slots and classify independently of
condition. Predeclare any replacement rule, link replacement run IDs, and
record all exclusions. Do not rerun poor outcomes to improve aggregate results.

## Provenance and repair reporting

A scored report records the task, evaluator version, copied candidate hash and relevant code hashes,
per-case and per-requirement evidence, and optional selected Runner metadata.
A normal submission, budget exhaustion, model calls, cost and elapsed
generation time are workflow outcomes. They do not alter oracle judgments.
An absent generation artifact must be tracked in the study's run ledger.
A confirmed candidate failure without an artifact is an eligible non-success,
with zero credit under the fixed denominators; a missing archive alone is
insufficient for attributing failure.

For future experiments, compare final states as the primary outcome and
report initial and post-repair snapshots using the same fixed counts. Report
within-run gains and regressions with the number of usable pairs. Missing
initial snapshots remain missing, and runs without repair are not repair
pairs. Paired differences describe observed trajectories. Repair is selected
by earlier failure and remaining budget, so these differences cannot isolate
the causal effect of feedback.

Keep V2 results separate from the original strict-contract benchmark and
functional v1. Any historical scoring with V2 is retrospective. Small sample
sizes and different inventories limit conclusions across protocols.
