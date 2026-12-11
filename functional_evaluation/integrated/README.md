# Integrated lifecycle experiment

The shared contract and evaluator were approved before the integrated runs.
The [pilot](pilots/20261209T225058Z-a25b2eba9f2a/report.md),
[formal interruption record](formal/20261209T232823Z-2bb9ba95412e/report.md), and
[combined formal results](formal/20261209T232823Z-2bb9ba95412e/continuations/20261210T010740Z-60c181b84693/report.md)
document the completed experiment. The status label in the frozen
[review configuration](review_config.json) records its preparation phase.

One Runner invocation supplies all five operations to one candidate workspace.
Baseline and Detailed use the same Starter, public goals, dependencies, model
and overall per-run limits. Detailed alone receives explicit transition and frame conditions, decomposition
guidance, and visible development checks, with up to two repair sessions against the
same workspace. The [Baseline prompt](../../specs/lifecycle/lifecycle_baseline.md)
and [Detailed spec](../../specs/lifecycle/lifecycle_detailed_single-file.md)
contain identical shared contract text. The standalone V2 baseline and its
archived scores retain their original meaning.

## Public requirements and independent cases

| ID | Observable requirement and justification | Independent evidence |
| --- | --- | --- |
| LC-01 | Create a distinct channel and identify its committed row. Reject an exact duplicate or invalid body without side effects so callers can rely on a stable name-to-resource association. | Create, duplicate, and all eight invalid-payload classes. |
| LC-02 | Rename in place, preserving the channel ID and all message associations. Reject a collision, missing channel, or invalid name. | Rename, collision, missing channel, and all eight invalid-payload classes. |
| LC-03 | Commit posted text exactly under an existing channel and identify the persisted record. Separate intentional posts produce separate rows. | Post with boundary whitespace and Unicode, missing channel, and all eight invalid-payload classes. Repeated posting is exercised in the lifecycle. |
| LC-04 | Edit only the identified message in its original channel. Preserve IDs, exact text, and all other data. Reject invalid content and absent or wrong-parent resources. | Edit, absent channel, absent message, wrong channel, and all eight invalid-payload classes. |
| LC-05 | Remove only the addressed message. Reject absent or wrong-parent resources without writes. | Delete, absent channel, absent message, wrong channel. |
| LC-06 | Existing service remains available, allowing callers and the harness to verify readiness. | Read-only health. |
| LC-07 | Previously returned identities compose across operations and committed state survives an actual process restart. | One checked lifecycle, described below. |
| LC-08 | Channel and message IDs are unique, messages reference existing channels, and names and content remain nonblank. | Every scored committed-state checkpoint. The frame is separately compared at each transition. |

There are **49 scored cases and 8 requirements**. Cases use known fixture
state, record the response and independent SQLite before/after state, and
require the exact permitted delta and unchanged unrelated rows. Missing and
wrong-parent cases vary the fixture while holding the URI fixed. The unscored
positive probe for each method and path uses a separate fresh database and an
ordinary valid input. A confirmed operation with unacceptable output still
fails the scored case even when availability was witnessed.

The held-out lifecycle creates a channel, posts identical text twice and
uses both returned message IDs, renames the channel, edits one message with
exact whitespace and Unicode, deletes the other, restarts the application
against the same database without reseeding, checks health, and posts again
using the original channel ID. The evaluator checks every transition. The
visible Detailed-only check is a shorter smoke sequence using different
values. It checks individual success and persistence for all five operations,
duplicate create and rename, a missing post channel, wrong-channel edit and
delete, and health. Failed checks identify the method, path, expected and
actual status or the violated state assertion. The Runner feeds the saved
diagnostics to the next Detailed repair when the test process exits 1.
The visible check has no held-out restart sequence or full invalid-body matrix.
Each of Create, Rename, Post, and Edit gets the same V2 payload partitions
plus an explicit empty string: missing, null, number, boolean, empty, blank,
non-object, and malformed JSON.

Create and Post accept 200 or 201 with correct resource information. Rename,
Edit and Delete accept 200 or 204 with committed state as the proof of
completion. When their responses include resource fields, those fields must
agree with the operation. Rejections use the same status families and
route-witness policy as standalone V2: 400/422 for invalid input, 400/409/422
for duplicate names, and 400/404/410/422 for missing or wrong-parent targets.
Unrelated protocol errors, redirects and server failures do not qualify.
No validation order, helper structure or error-body format is required.
Case folding, no-op rename, repeated DELETE, ID reuse, concurrent writes,
and authorization remain outside the scored contract.

A run receives full success when all mandatory cases and requirements pass.
Use the V2 reporting policy: FTSR over eligible attempts, RCR over the eight
requirements, TCPR over the 49 cases. Dependent checkpoints block after the
first failure; independent cases still execute. Score only trusted candidate
code in this local harness. It provides process and fixture isolation
without an operating system security sandbox. A source-copy I/O failure
is infrastructure, unsupported source entries or ambiguous observer/
transport failures are unresolved, and confirmed candidate startup failures
remain eligible non-successes. As in standalone V2, an unrelated unresolved
case leaves partial measures blank without erasing a confirmed non-success.

## macOS setup and offline validation

Run from the repository root in a Python 3.13 environment. The validation
environment used Python 3.13.5. Both workflow conditions should use one
environment and one recorded dependency inventory.

```zsh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r starter_lifecycle/requirements.txt \
  'mini-swe-agent==2.4.6' 'pytest==8.3.5' 'httpx==0.28.1'
python -m pip check
python -m pip freeze > /tmp/agentic-slack-lifecycle-dependencies.txt

python -B -m pytest -q -p no:cacheprovider tests/starter tests/agent tests/integrated
python -B -m functional_evaluation.v2.validate --check
python -B -m agent.batch --tasks lifecycle --variants baseline detailed \
  --repeats 5 --order-seed 42 --timeout 900 --test-timeout 60 \
  --cost-limit 0.75 --max-calls 45 --max-repairs 2 --total-cost-limit 7.50
```

The standalone V2 manifest check compares actual environment versions with
its recorded baseline. For an exact match, use its specified SQLite and
transitive package versions, including fastapi, starlette, pydantic, httpx,
and anyio. A default batch preview performs no provider calls and creates no
run outputs. Offline tests use synthetic app implementations. One batch
test replaces Agent execution with a synthetic submit/repair sequence to
verify snapshots and orchestration; no such fault is injected into the
experimental Starter.

The formal schedule assigned five attempts per workflow, shuffled within
five balanced repeat blocks with seed 42. The seed controls run order. Each
attempt used limits of 900 seconds, 45 model calls, and USD 0.75 estimated cost
across all sessions. The original batch allowance was USD 7.50. The approved
continuation retained the original pending order and treated the Baseline
efficiency replacement separately. The limits use model cost estimates,
which are distinct from billed charges.

## Historical pilot setup

Use mini-SWE-agent **2.4.6**, **MiniMax M2.5** through Amazon Bedrock
(`bedrock/converse/minimax.minimax-m2.5`), and **us-east-2**. The pilot scheduled
one Baseline and one Detailed run with the same per-attempt limits. This
historical preview reproduces the plan with no credentials or provider calls.

```zsh
python -B -m agent.batch --tasks lifecycle --variants baseline detailed \
  --pilot --repeats 1 --order-seed 42 \
  --timeout 900 --test-timeout 60 --cost-limit 0.75 --max-calls 45 \
  --max-repairs 2 --total-cost-limit 1.50
```

The approved live launch used `--execute`, a separate temporary output root,
and a private clipboard-based credential launcher. [Recorded pilot results](pilots/20261209T225058Z-a25b2eba9f2a/report.md)

The pilot manifest and every run are marked ineligible for formal benchmark
aggregation. The batch may stop before the second run on a Runner error,
incomplete accounting, or its existing budget guard. Keep the original
record and review the cause. This pilot is an operational check of the two
complete workflows. A pair cannot identify the effect of feedback or support
an effectiveness conclusion, and a repair occurs only following a natural
development-check failure.

Integrated launches allow only the specified Starter files and, for Detailed,
the one public check. Candidate shells and development pytest use an
allowlisted environment and a scratch home. The provider worker alone
receives the Bedrock bearer token and model region. Its default config home
is separate, with dotenv loading disabled. Shell observations and provider
or test output are scrubbed for the literal active token, and serialized
trajectories are scrubbed before writing. A literal credential marker in the
candidate workspace stops scoring handoff and suppresses subsequent snapshots
and diffs. Keep that failed local workspace private for incident review.

This is accidental-disclosure protection on a trusted POSIX host. Commands
still run with the same OS identity. They can deliberately traverse the
filesystem, reach the network, or inspect accessible processes, and literal
redaction does not cover transformed secrets. Keep personal credentials
and held-out data out of the execution account's accessible files. For a
strict holdout, use a separate execution checkout or VM with only the public
Runner, Starter, inputs and Detailed checks. The completed pilot and formal
reports document live access and accounting for their runs.

## Snapshot and review workflow

Integrated batches automatically pass `--capture-snapshots`; standalone
batches retain their previous behavior. A return from the Agent process
creates `snapshots/initial.zip` or `snapshots/repair-N.zip` before evaluation
or feedback. The final snapshot captures the workspace after the workflow
stops. If no initial or repair handoff returned, the final copy may be the
only snapshot and represents partial work. Inspect the logged statuses.
Snapshot archives are write-once in the Runner, read-only on disk, and carry
both source and archive SHA-256 values in `log.json`. They omit standard
development-test, cache, environment and database artifacts. Those measures
support reproducibility and accidental-write protection on a trusted host;
the Agent and Runner still share underlying user permissions.

To assess a trusted snapshot, check its archive SHA-256 against the run log
and extract into a fresh temporary directory. On macOS, with
`run_dir` pointing to an existing run:

```zsh
shasum -a 256 "$run_dir/snapshots/final.zip"
candidate_dir=$(mktemp -d)
ditto -x -k "$run_dir/snapshots/final.zip" "$candidate_dir"
python -B -m functional_evaluation.integrated.score \
  --candidate "$candidate_dir" --output /tmp/lifecycle-final-score.json
```

Score initial and repair snapshots separately with fresh fixtures. Feed no
part of the independent evidence back to the Agent. To aggregate final
candidates, give `--summarize` the score files for one workflow and report
the eligible denominator and any exclusions separately from Runner
submission, time, calls, cost and repair counts. A repair-stage comparison
is paired descriptive evidence, since repair depends on observed failures
and remaining budget.

The [review configuration](review_config.json) preserves the source hashes,
case mappings, and validation commands pinned for generation. The tests
exercise bounded SQLite and HTTP behavior.
