# Offline source and trajectory audit

This review joined the original continuation manifest to the 20 saved
standalone workspaces and trajectories by run ID, then compared relevant code
and tool observations against the archived scores. For the lifecycle study, it
reviewed 13 trajectory sessions across the pilot, original slots, and efficiency
replacement and verified both hashes for each of 26 source snapshots. It also checked the two
session records in the controlled repair demonstration. The lifecycle evidence
below links to the sanitized per-call and per-case records. The underlying raw
archives stayed private.

## Source-backed cases

| Evidence | Observed code and behavior | Interpretation |
| --- | --- | --- |
| [Original Create Baseline 4 source](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/continuation-runs/20261128T183136Z-708e731134dd/workspace/main.py#L35) · [V2 failed cases](../functional_evaluation/retrospective_v2/analysis.md#failures-and-blocked-evidence) | The handler converts non-string names with `str(name)` before validating them. V2 observed HTTP 201 and committed names `"73"` and `"False"` in separate fixtures. | The returned status and database writes establish an input-validation defect under V2. |
| [Original Post Baseline 5 source](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/continuation-runs/20261128T183611Z-0151999c27df/workspace/main.py#L50) · [V2 failed cases](../functional_evaluation/retrospective_v2/analysis.md#failures-and-blocked-evidence) | The handler applies `.strip()` both before inserting message content and when returning it. The V2 fidelity checkpoint observed a successful response and the correct channel, with boundary whitespace missing in the reply and the database. | Delivery and text fidelity are separate requirements. The V1 fixtures passed for this candidate. |
| [Original Post Baseline 3 source](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/runs/20261128T180542Z-5ca15e4e72ce/workspace/main.py) · [Timeout record](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md#timeout-and-rerun-decision) | The factory falls through without returning the application. Tool observations 10 and 11 report an application-call error, and V2 reproduced the startup failure. The last saved tool action, 13, completed successfully. | The source establishes why the saved app is unusable. The cause of the later generation stall remains unresolved. |
| [Integrated Detailed 3 case records](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md#functional-results-for-the-original-ten-slots) · [Visible suite](../checks/integrated/test_lifecycle.py#L101) | Both validators check truthiness with `if not v`. The app rejects empty strings, accepts whitespace-only strings, and commits the invalid names or content on four operations. The runner's 11 visible checks passed. | The visible rejection coverage centers on duplicate names and unavailable or wrong-parent resources. It missed this invalid-input class and therefore provided no repair trigger. |
| [Integrated Baseline 3 incident](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/report.md#cause-of-the-stop) · [Timing audit](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md#timing-audit-and-aws-interruption) | The Agent's workflow script passed at call 16. The next counted query ended with Bedrock HTTP 403 and an explicit policy deny. The saved source passed every independent case at both stages. | Provider authorization accounts for the interrupted submission. The OS sleep intervals account for most of the timestamp discrepancy, a separate observation from the authorization error. |

## Where feedback was actually used

- **Standalone Detailed.** All ten trajectories contain an Agent-initiated
  invocation of the provided development checks with a recorded test result
  before submission. In Create repeat 1, voluntary checks went from 12/15 at
  call 9 to 15/15 at call 11. In Post repeat 1, the first observed run passed
  1/32 at call 10 and a later run passed 32/32 at call 16. The denominator is
  the contemporaneous development suite, separate from the historical
  11/16-case held-out evaluator. The Runner accepted all ten Detailed
  submissions at its first external check and started zero repair sessions.
  [Original run log index](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/README.md)
- **Integrated lifecycle.** In all five Detailed formal attempts, a voluntary
  development run reached 7/11 before a change to request parsing and later
  reached 11/11 in the same session. The five original Baseline trajectories
  contain 52 HTTP or SQLite smoke-test actions, 15 self-authored assertion-test
  actions, and three startup/import probes. The replacement is counted
  separately. In Detailed 3, fixing request parsing made the visible checks
  pass while leaving the blank-input defect for held-out evaluation.
  No pilot or formal lifecycle run triggered an external repair.
  [Pilot trajectories summarized](../functional_evaluation/integrated/pilots/20261209T225058Z-a25b2eba9f2a/report.md#what-the-source-and-trajectories-show) ·
  [Formal sanitized per-call evidence](../functional_evaluation/integrated/formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/results.json)
- **Controlled repair.** A scripted duplicate-status change generated the
  initial 1-failure/8-pass result with zero model calls. The repair session
  received that actual test failure, changed the implementation, and passed
  9/9 after six calls. This is the observed live external repair cycle.
  [Seed fault, proof, and checks](../artifacts/repair_demo_2026-11-24/README.md)

Within-session testing and subsequent edits are observed behaviors. The traces
do not establish that prompt structure or test feedback alone caused the
resource differences. Likewise, a local check failure can arise from the
candidate, a self-authored assertion, or test setup. Keep those diagnoses
separate from held-out failures and Runner repair counts.
