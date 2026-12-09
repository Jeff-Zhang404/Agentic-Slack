# V2 standalone functional evaluation protocol

**Status:** Implemented draft pending independent review and freeze. The
[requirements](requirements.md), [metrics](metrics.md) and
[manifest](v2/manifest.json) form the review package.

## Comparison and independence

Baseline uses direct natural-language prompting. Detailed uses structured
specification, development-test feedback and repair. Before generation, publish
the same shared mandatory contract to both workflows. Keep the held-out
fixtures, reference implementations, mutation definitions, and scoring
assertions outside Agent inputs. Preserve the same Starter, model, agent,
environment, run-order plan and overall budget across conditions. Differences
in prompting and feedback are properties of the compared workflows.

V2 implements only standalone Create Channel and Post Message. It contains no
integrated stateful task or archive-replay command. Neither the oracle nor its
fixtures read workflow labels, existing scores, or Runner completion status.
Any optional Runner metadata is attached after scoring for provenance only.

## Observation and checkpoints

The acceptance condition is Hoare-inspired. Given a valid fixture satisfying
`P(S, a) ∧ I(S)`, require the documented state and response postconditions and
`I(S')`. Rejection scenarios deliberately violate one relevant precondition,
and require a rejection plus equal committed state. This is empirical checking
at selected boundaries.

- [Interaction adapter](v2/adapter.py) starts a new Python process and uses a
  [stdio bridge](v2/worker.py) with an in-process ASGI client in that child.
  No HTTP port, Agent Runner, or model is needed. Candidate imports occur only
  after `SLACK_DB_PATH` has been set. Each case uses a disposable source copy,
  fresh database, and lifespan. The restart checkpoint closes that process and
  opens a different process on the same file, without reseeding or recopying.
- [Observer and oracle](v2/oracle.py) read both complete business projections
  through a separate read-only SQLite connection. The oracle verifies every
  observed post-state and frame and checks response data independently.
  Before a dependent request, current state must still match the prior observed
  state. The evaluator seeds unrelated data to detect accidental writes.
- [Scenarios](v2/scenarios.py) contain the exact fixture IDs, request payloads,
  transition expectations and reasons. Independent operation cases diagnose
  bad input handling. Short sequences check repeated successful operations,
  recovery after rejection, and restart. Failure blocks downstream steps in
  that case. Separate cases still execute against their own fixtures.
- [Scoring](v2/score.py) writes case and step outcomes, the request, response,
  expected/before/after states where available, requirement verdicts, scoring
  version and code hashes. All cases and runtime choices are task-specific but
  identical across workflows. Output is local and can include candidate data.

## Response semantics

| Expected result | Accepted evidence |
| --- | --- |
| Create or Post completed | HTTP 200 or 201 and the required resource representation, cross-checked against the single committed insert. A redirect, queued acknowledgement, empty body or server fault cannot meet this predicate. |
| Ready service | HTTP 200 or 204 with unchanged business rows. |
| Invalid payload | HTTP 400 or 422, unchanged rows, and a successful positive witness using the same method and literal path. |
| Exact duplicate | HTTP 400, 409 or 422, unchanged rows, and the positive route witness. |
| Missing channel | HTTP 400, 404 or 422, unchanged rows, and a successful witness to the identical URI when its target exists. The negative fixture omits that target, and uses otherwise valid input. |

These are sets of semantically relevant outcomes, rather than specified single
status codes. The harness does not follow redirects and ignores rejection body
format or text. It uses matched state and input contrasts to supply the semantic
context. For example, the legitimate app-generated 404 can look identical to a
router's generic 404, so the same literal path must have demonstrably worked
with a valid fixture. A candidate returning errors on every request cannot
earn credit for those rejections. If the reply and state would otherwise qualify
but the route witness is unavailable, the rejection is blocked. A clearly
incorrect response or database mutation still fails even without a witness.
An auth or method error, unsupported media type for the supplied request,
redirect, unrelated error code, or 5xx never qualifies.

The witness rule trades some diagnostic credit for confidence that a rejection
came from an available operation. Evidence is conditional on the test fixture
and cannot establish intent, security properties, or behavior for all inputs.
No grading depends on which validation was performed first.

## Run the evaluator

Use Python 3.13 and the [manifest](v2/manifest.json)'s recorded dependencies
for byte-comparable validation. Install FastAPI from the Starter requirements
and the manifest's httpx and transitive versions in an isolated environment.
The repository regression tests additionally require pytest and
mini-swe-agent 2.4.6. From the repository root:

```sh
python -B -m functional_evaluation.v2.score --candidate starter_app \
  --task create_channel --output /tmp/slack-v2-starter.json
python -B -m functional_evaluation.v2.score --summarize /tmp/slack-v2-starter.json
```

This example scores the unimplemented Starter as a synthetic negative
control. Use a new output filename on each execution. To score a reviewable
candidate, substitute its saved directory and assigned task. Supply
`--run-log` only to annotate the report with selected Runner metadata.

## Validation and freeze

Run the synthetic controls and compare the newly generated evidence summary
and hashes to the [review manifest](v2/manifest.json).

```sh
python -B -m functional_evaluation.v2.validate --check
python -B -m pytest -q tests/starter tests/agent
```

The validation manifest pins both reference implementations and the exact
mutation replacements, predicted detector cases, and observed outcomes. The
controls exercise conventional status codes and an alternate implementation
with model validation, 200 writes, decimal-string IDs and a 204 health
response. Repeated correct-control runs must produce identical evidence.
Faults cover persistence, resource identity, invalid input, duplicates,
association, text fidelity, unrelated mutations, restart loss, bad rejection
responses, unavailable routes and always-error applications. An injected
filesystem fixture failure and unresolved process classification verify the
denominator policy independently of candidate failures.

The approval field remains pending independent review. Before confirmatory
generation, approve the common requirements, resolve or exclude open cases,
freeze the case and requirement mapping, source and fixture hashes, dependency
environment, controls, timeout policy, run-order plan and exclusion policy.
Publish only the approved public contract to both workflows. Tag or otherwise
record the version and keep candidate-facing checks separate. Score-changing
changes need a new version and renewed controls. Keep original evidence and
apply any correction uniformly under a labeled retrospective analysis.

## Future snapshot analysis

Save an immutable initial candidate before executing development checks or
delivering their output, plus versions after each repair and the final
candidate. Record hashes, attempt IDs, whether feedback occurred and whether
the snapshot is partial. Score each offline with a new fixture and no oracle
feedback to the Agent. Reuse identical snapshot hashes for provenance but do
not count them as additional runs. This phase leaves the Runner untouched and
scores saved candidates only. The archived strict evaluator and functional v1
scores remain separate. No archived candidates were inspected or replayed for
V2 criteria or validation.

Finite tests do not prove internal invariants, production reliability or
security. Use only trusted candidate code: a disposable process and reduced
environment are not an OS security sandbox. No latency SLA, concurrency,
authorization, or new task complexity is part of V2.
