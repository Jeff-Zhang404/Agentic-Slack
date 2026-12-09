# Functional evaluation metrics

**Status:** Draft. Use these definitions with the frozen [protocol](evaluation_protocol.md)
and the mandatory sets in [requirements](requirements.md). Report Core Create
Channel, Core Post Message, and Integrated separately. Use the same frozen sets
and denominator policy for Baseline and Detailed within each task/profile.

## Score units

- **Checkpoint.** One response/state assertion at a defined boundary. For
  reporting, record `pass`, `fail`, or `blocked` with a reason. The oracle may
  record multiple assertions at a single checkpoint without creating extra cases.
- **Test case.** One registered operation fixture, sequence, or system scenario.
  A case passes only if all required checkpoints pass. A sequence is one case,
  regardless of step count. Report checkpoint outcomes separately so early
  failures do not hide where a sequence broke.
- **Requirement.** One mandatory ID for the task/profile. It is complete only
  when all evidence assigned to that ID in the frozen mapping passes. Partial
  satisfaction is diagnostic. One case can supply evidence for multiple distinct
  requirements, but each requirement appears once in the denominator. Only
  applicable requirements enter the task's frozen mapping.
- **Run and snapshot.** One independent workflow attempt is the replication
  unit. Initial, repaired, and final snapshots belong to that run. Repeated
  requests, cases, and repair stages do not add experimental replicates.

## Primary and secondary rates

| Metric | Definition | Reporting |
| --- | --- | --- |
| **Full Task Success Rate (FTSR)** | Final full-pass attempts divided by all eligible attempts. A full pass requires every mandatory requirement and every registered mandatory case to pass, including the applicable sequence and system gates. | Primary workflow comparison. Show numerator/denominator by task/profile and workflow. An eligible run with no usable final candidate is not a full pass. |
| **Requirement Completion Rate (RCR)** | For a scored snapshot, completed mandatory requirement IDs divided by the fixed number of applicable mandatory IDs. | Report per run, then mean and median across eligible scored final attempts. Give an operation, sequence, or system breakdown where useful. |
| **Test Case Pass Rate (TCPR)** | For a scored snapshot, passing mandatory cases divided by the fixed number of scheduled mandatory cases. | Report per run and summarize by workflow and level. Identify cases and checkpoint failures separately. Parameterized inputs contribute individual cases only if individually registered before freeze. |

For RCR and TCPR, a blocked checkpoint caused by candidate behavior supplies no
pass evidence. A dependent blocked case stays in the denominator and earns zero
credit; report it as blocked and do not describe it as directly observed to
fail. If a confirmed candidate defect makes the entire snapshot unusable, record
zero credit on both rates, the original fixed denominators, and zero cases
executed. For unscored outcomes due to infrastructure or unresolved cause, use
null values and report coverage. Conditional means can differ from scheduled-run
performance; always display the number and reasons for missing scores.

## Outcomes and adjudication

| Classification | Typical evidence | Accounting |
| --- | --- | --- |
| Scored candidate | Successful harness setup; candidate satisfies or violates the observable contract. | Include in FTSR, RCR and TCPR. |
| Confirmed unusable candidate | Candidate-specific import failure, missing entry point, failure to start, or no usable output within the ordinary generation budget. Working control in the same environment supports attribution. | Include as a non-success in FTSR and zero-credit attempt in RCR/TCPR. Preserve blocked cases and record the cause and availability of source. |
| Verified infrastructure failure | Provider/host failure or broken evaluator dependency, fixture, or test harness independent of the candidate, corroborated with independent evidence. | Exclude from eligible denominators under the frozen rules. Preserve the scheduled slot, raw attempt, and reason. A permitted replacement uses the same condition and a linked new run ID; count the slot once in the primary analysis. |
| Unresolved failure | Available evidence cannot distinguish a candidate problem from infrastructure. | Retain in the eligible FTSR denominator, without a demonstrated success; keep RCR/TCPR blank. Report an FTSR sensitivity upper bound treating every unresolved eligible attempt as a success. |
| Off-protocol intervention | Material prompt, code, configuration, or manual change outside the approved workflow. | Report explicitly. Exclude from the primary no-intervention comparison only under predeclared rules; no silent reruns. |

Record both scheduled slots and actual attempts, all exclusions/replacements,
attempt coverage, and a review trail. A timeout or budget limit is a recorded
event, not a sufficient failure attribution. If the candidate can be scored
after budget exhaustion, report its actual results and the budget event.

## Stage and evidence reporting

Record one row per run and saved snapshot with at least `run_id`, task/profile,
workflow, repeat/seed, snapshot hash, stage/index, observed feedback, repair
trigger, Runner status, failure classification, metrics counts and
denominators, evaluator/manifest version, and evidence pointers. Save
requirement- and case-level outcomes and checkpoint failure reasons separately.
Track elapsed generation time, total cost/calls and repair count as secondary
workflow measures. Keep them separate from API response observations.

- Compare final snapshots as the primary analysis. Report initial snapshots and
  within-run initial-to-final changes in RCR and TCPR as secondary outcomes.
- For runs that actually repaired, report paired adjacent-snapshot changes,
  counts of requirements gained and regressed, and full-fail to full-pass
  transitions with the number of evaluable pairs. Report repair eligibility,
  take-up, missing snapshot pairs and budget stops. An eligible attempt that
  never repairs does not create a repair pair.
- Present per-run values and raw counts first. With small samples, use descriptive
  differences and, if predeclared, uncertainty at the run level. Never treat
  cases, requests or snapshots as independent samples for significance tests.
  Repaired runs are selected by failure and budget, so their gains do not
  identify a causal repair effect.
- Keep strict-contract, functional v1, and prospective protocol results
  versioned and separate. A historical replay is a retrospective sensitivity
  analysis. Rates across different requirement sets or case inventories are
  not interchangeable.
