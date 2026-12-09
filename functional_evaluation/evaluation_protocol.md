# Prospective functional evaluation protocol

**Status:** Draft, pending review and freeze. This document specifies an empirical oracle for the [shared requirements](requirements.md). It makes no claim of formal verification.

## Study design

The experimental unit is one independent generation attempt on one task under one workflow. Baseline receives a direct natural-language task. Detailed receives a structured specification with an automated development-check and repair loop. Give both workflows the same approved interaction contract and mandatory requirements. Neither receives held-out fixtures, assertions, or feedback from the functional oracle. Detailed-only guidance belongs in its input and is tracked separately from the shared score.

For each profile, freeze the task and fixture distribution, Starter, agent, model, dependencies, platform, total generation budget, eligible repair count, repeat count, seeds where supported, and run-order schedule. Use fresh workspaces, equal attempt counts, and the same held-out oracle. Counterbalance or randomize order with a recorded seed. Hide condition labels from scoring and from failure adjudication where practical. The oracle must not branch on workflow, Runner status, or conformance to Detailed-only instructions.

## Oracle and observation

For a valid operation, the Hoare-inspired claim is `{P(S, a) ∧ I(S)} a {Q(S, a, S', r) ∧ I(S')}`. For rejection, choose an input with a deliberately false success precondition, expect a relevant rejection, and require `S' = S`. The oracle implements these predicates using the [state definitions and requirement IDs](requirements.md#state-model). It never derives an expected result from the candidate, except to bind a returned identifier after verifying its freshness, identity and persisted row.

1. Start a disposable copy of a trusted candidate with a fresh, known database. Seed through the evaluation harness as needed, independently of the candidate's business APIs. Keep an unrelated channel and message as sentinels. Hold the schema and initial state fixed for a case across workflows.
2. Confirm readiness and read the full shared table projections through a separate SQLite connection. Compare initial state with the fixture. Observe the request and response without following redirects or substituting the evaluator's own mutations.
3. Read committed rows again. Compare the complete maps with the predicted delta and check integrity, stable identities and associations, field fidelity, and unchanged unrelated rows. Interpret the response separately. A pass requires both the response and state predicates.
4. In a sequence, assert every checkpoint before using its verified bindings in the next operation. After an unexpected transition, record that step as failed and dependent checkpoints as blocked. Run independent cases in their own fixtures. Do not infer a later success from final state alone.
5. For restart tests, shut down the application process, start a fresh process against the same file without reseeding, check health, compare the committed maps to the last expected state, then exercise another operation. Startup must neither erase rows nor restore a deleted row. Invariants are observed at fixture, response and restart boundaries only.

## Response semantics

Use a deterministic, public acceptance policy. The freeze manifest must identify the accepted semantic categories, decision rules and representative accepted and rejected examples. No matching by free-text similarity, candidate source inspection or LLM judgment is allowed.

| Expected outcome | Required response evidence | State evidence |
| --- | --- | --- |
| Completed operation | A synchronous HTTP success consistent with the operation, with the information required by the shared contract. A body can include extra fields. An explicit pending or failure result, redirect, unrelated partial response, or absent required identity is insufficient. A permitted empty update/delete acknowledgement is acceptable. | Exactly the specified committed delta. |
| Invalid input | A client rejection attributable to payload or identifier validation. Evidence can include the semantics of a validation response such as a structured framework validation error, or a published machine-readable cause indicating invalid input. | Entire observed state is unchanged. |
| Already used name | A client rejection attributable to a name conflict. A conflict status can supply the cause when the route is established. A generic client rejection needs recognizable conflict evidence under the frozen policy. | Name ownership and all other rows are unchanged. |
| Missing or wrong parent/target | A client rejection attributable to resource absence or association. A resource error can use missing-resource semantics or a published machine-readable cause. A wrong-channel request may conceal the message as missing. | Neither the target nor unrelated resources change. |
| Operational or unrelated error | Timeout, exception, transport error, server error, placeholder, auth error, unsupported method or media type for a supported request, and missing route. These are never business rejections. | Unchanged state cannot compensate. |

Before attributing a rejection, exercise the same method and route template with a valid request in a companion fixture, or establish it via a verified earlier successful step. This route witness is available independently of the negative case result. A generic router response indistinguishable from the unknown-route control is insufficient for a missing-resource assertion, even if another route works. For ambiguous generic responses, the prospective contract must document the accepted machine-readable indication of cause. The proposed minimal fallback is a JSON `error.kind` of `invalid_input`, `conflict`, or `not_found`. This fallback and any alternate recognized signal must be published to both workflows and frozen before generation. The exact status is not graded as long as its semantics are consistent with the outcome. Rejection cases vary one source of invalidity at a time. Compound errors do not establish a required validation order.

## Levels and scenario inventory

Stable case IDs below are scenario families. Before freeze, enumerate each fixture and parameterized member, its checkpoints, and the exact requirement IDs for which it supplies mandatory evidence. A scenario passes only if all its registered checkpoints pass. Keep independent operation evidence even when the integrated sequence is blocked.

| Level | Scenario family | Intended evidence |
| --- | --- | --- |
| Operation | `OP-CC` | Create in seeded state, reject an independently seeded duplicate, reject each published invalid name/body class. Covers CC-01 to CC-03. |
| Operation | `OP-PM` | Post to two fixture channels in independent cases; reject a valid request for an absent channel; reject each invalid content/body class; post identical text twice and check both commits. Covers PM-01 to PM-04. |
| Operation | `OP-RC` | Rename a seeded channel with messages, preserving its ID and existing message associations; reject an absent channel, conflict, or invalid input. Covers RC-01 and RC-02. |
| Operation | `OP-EM` | Edit a seeded message; reject absent/wrong-parent targets and invalid input. Verify sibling messages and channels. Covers EM-01 and EM-02. |
| Operation | `OP-DM` | Delete a seeded message; reject absent/wrong-parent targets; try editing a deleted target in a separate delete-then-edit case. Covers DM-01 and DM-02. |
| Sequence | `SEQ-LIFECYCLE` | From sentinel state, create a channel, post two messages using its returned ID, rename it, post again under the same ID, edit one earlier message using its returned ID, delete a different message, then verify rejection of editing the deleted ID before any further create. Verify response, committed delta and invariants after every step. Covers SEQ-01 and SYS-02. |
| Sequence | `SEQ-REJECT-CONTINUE` | Attempt a rename collision and wrong-channel edit/delete, interleaved with valid mutations. Check unchanged state after each rejection and successful progress afterward. Covers SEQ-01 and SYS-02. |
| System | `SYS-HEALTH`, `SYS-RESTART` | Health before and after mutations; restart on the same database and verify live rows, edits and deletions. Standalone Create persists a channel; standalone Post persists a message in a fixture channel. Integrated restart continues a checked lifecycle with a valid post and verifies the next delta. Covers SYS-01 to SYS-03 and, for Integrated, SEQ-01. |

Example Integrated fixture uses a sentinel channel and message, a fresh channel named `Field notes`, a rename to `Field archive`, and accepted text such as decoded `" café  notes\n"` with its boundary whitespace. Let the oracle bind the returned channel and message IDs. After rename, existing messages still belong to that ID. After edit, only the designated message content differs. After delete, the designated message is absent, the edited one and the sentinels are intact, and restart preserves that state. The frozen manifest will supply literal fixtures, sequencing, and expected deltas and evidence at every checkpoint.

## Protocol validation before use

Build controls from the published contract without consulting archived candidate outcomes. Run the entire suite against two independent correct reference implementations in disposable workspaces: one with conventional status/ID choices and one varying accepted status codes, using decimal-string IDs, choosing a different validation order, and using permitted empty acknowledgements. Both must pass all mandatory cases twice with identical normalized outcomes. Run the unimplemented Starter as a negative control. Its health checks can pass; business functionality must not receive a full pass.

Construct one reproducible mutant per row from a versioned positive-control snapshot and record the mutation, command, fixture seed, expected detector IDs and observed outcomes. The identified checkpoint must fail; unrelated cases should still pass when the fault does not affect them.

| Fault to inject | Required detector |
| --- | --- |
| Report success without committing; alter the returned ID or trim accepted message text | OP-CC or OP-PM success response and state evidence; EM-01 for edit fidelity. |
| Accept duplicate name or mutate a sentinel on rejected input | CC-02 or RC-02 and SYS-02 state checks. |
| Replace channel ID during rename or reparent/remove its messages | RC-01 and SEQ-LIFECYCLE rename checkpoint. |
| Post or edit a message under the wrong channel, or edit it by ID while ignoring the parent | PM-01 or EM-02 association checks and the applicable sequence. |
| Return success but delete the wrong message; resurrect a deleted row on restart | DM-01 and the delete checkpoint; SYS-RESTART for resurrection. |
| Discard committed edits on startup; return a router 404 or a server error in place of a valid rejection | SYS-RESTART; response semantics and the independent route witness, respectively. |
| Collapse repeated valid posts into one row; break health after a mutation | PM-04; SYS-HEALTH, respectively. |
| Corrupt a state transition, then compensate before the sequence ends | The first incorrect intermediate checkpoint, even when the final map looks correct. |

The frozen control manifest must pin each reference snapshot, each minimal
mutation patch and its base hash, the profile, seed, evaluator command and
arguments, and expected failing case/checkpoint IDs. A reviewer should be able
to reconstruct each mutant from its reference, run the same frozen case list
with fresh databases, and compare normalized evidence with the manifest. The
reference applications must implement the public contract independently of the
oracle's response classifier and expected-state calculation.

Use a clean copy for each replay. Save commands, runtime and dependency versions, fixture and source hashes, raw response evidence where safe, normalized results and deterministic failure classifications. Verify the harness errors on a deliberately broken fixture and distinguishes that from the candidate failing to import. These are planned controls. This documentation change does not implement or execute them.

## Snapshots and run eligibility

Capture an immutable source snapshot and hash at initial Agent handoff, before any development-check execution or diagnostic delivery. Capture each post-repair handoff at the same boundary, plus a final snapshot when the workflow stops. Record run ID, attempt index, stage, trigger, budget consumed, feedback exposure and completion or abort status. Baseline has the same initial/final recording convention. Keep no-repair attempts with a single observed handoff and link identical final content by hash. Never synthesize an independent repair observation or copy the final score back to a missing initial snapshot. Runner changes needed to implement these capture points are future work.

Freeze and score these snapshots offline after generation ends. Use fresh database fixtures for each snapshot and mask stage and workflow where possible. Do not expose oracle scores to the Agent or use them to choose which snapshot is final. If budget exhaustion leaves a partial candidate, score the saved state, classify any attributable unusable candidate as a candidate failure, and flag the snapshot as partial. Compare initial to final within each workflow and adjacent stages within repaired runs; label these analyses separately from the primary final-workflow comparison.

A missing or broken route, candidate import/lifespan failure reproduced under a working harness, incorrect state, or mismatch with the public interaction contract is a candidate failure. Confirm infrastructure incidents using independent controls and environment evidence. Do not infer infrastructure failure from a process exit code or timeout alone. Preserve original evidence, record adjudication and linked replacements, and use only a predeclared replacement policy. See [metrics and denominators](metrics.md#outcomes-and-adjudication).

## Freeze and versioning

1. Independently review and approve the shared contract, resolve or explicitly exclude open edge cases, and publish the public interaction and semantic rules to both workflows.
2. Before any confirmatory generation, lock a versioned manifest with requirement IDs, case IDs, requirement-to-evidence mapping, fixture/seed plan, oracle and control hashes, acceptance aliases, fail/blocked rules, metrics, timeouts, snapshot stages, run plan and replacement criteria. Register those hashes without exposing held-out inputs or expected outputs to the Agent. Keep runnable controls and private cases accessible to independent reviewers.
3. Freeze a successful control report and timestamp the manifest before candidate exposure. Changes that can alter scoring require a new version, new control validation, and a declared analysis plan. If a defect is found later, retain the original manifest/results and document the defect and affected scope. Apply any corrected version to all eligible runs symmetrically and label rescoring retrospective.
4. Retain the archived strict-contract benchmark and functional v1 replay as separate historical outputs. Any replay under this protocol is retrospective, including Core scoring. Integrated requirements cannot be projected backward onto candidates developed for the two standalone tasks.

The study compares complete workflows. A paired score change after feedback can describe the observed repair trajectory, but does not establish what would have happened without feedback. Finite state observations cannot prove all executions correct or show transient invariants inside a request.
