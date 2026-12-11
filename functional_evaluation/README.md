# Functional evaluation and historical V1 replay

This page documents **retrospective V1**, the first offline re-scoring of the
saved standalone applications. The [archived strict results](../artifacts/formal/20261128T175509Z-dc1d5b372d2a/RESULTS.md)
remain the original formal record. The [retrospective V2 analysis](retrospective_v2/analysis.md)
re-scores the same workspaces under its separately pinned protocol. The
[integrated lifecycle study](integrated/README.md) used a prospectively shared
contract and separate candidates. See the [research summary](../docs/RESEARCH_SUMMARY.md)
for the relationship among these records.

## Rubric

- **Shared compatibility.** The candidate exposes ASGI `main.app`, preserves
  `GET /health`, accepts the existing JSON fields on `POST /channels` and
  `POST /channels/{id}/messages`, and honors the Starter's `SLACK_DB_PATH` and
  SQLite tables. Success returns the existing public fields. Integer identifiers
  and canonical decimal strings both identify the same SQLite row. Boolean IDs
  and IDs that disagree with the persisted record fail.
- **Create Channel (10 cases).** Preserve health, create two distinct channels
  consecutively, reject a duplicate of a pre-existing channel, and reject
  missing, null, non-string, empty, blank, non-object, and malformed inputs.
- **Post Message (14 cases).** Preserve health, post to two existing channels,
  persist two submissions of the same text as separate messages, reject a
  missing channel and invalid IDs, and reject the same seven input classes.
  Requests keep the other channel and prior messages intact.
- **HTTP outcomes.** A completed write with a response body can return 200 or
  201. Health accepts 200 or 204. Invalid payloads accept 400 or 422, duplicates
  also accept 409, and invalid targets also accept 404. A missing channel may
  also return 410. Redirects, method errors, auth errors, generic server errors,
  and 501 placeholders cannot substitute for a valid rejection. Every rejection
  must leave both tables unchanged. Successful writes must append exactly the
  reported record and preserve existing rows, as observed through a separate
  SQLite connection.
- **Structured requirements outside this score.** Exact status codes, validation
  precedence, case distinctions in names, preservation of leading and trailing
  whitespace on valid inputs, and the five-second per-request clause remain
  part of the original protocol where applicable. The named helpers and their
  internal call sequence are additional Detailed-only requirements.
  Some behavioral details, including rejection of blank strings and malformed
  JSON, appear explicitly in the structured specs only. This rubric treats them
  as ordinary input validity for the shared text/JSON API. This interpretation
  is a post-hoc judgment. It does not establish that Baseline saw an equally
  explicit contract.

Each case starts the candidate lifespan against a fresh database containing two
channels and an unrelated message. The evaluator loads only the candidate's
entry point. It does not call its DB helpers. Candidate-local modules are cleared
between cases so import-time configuration can pick up the next path.

## Reproduce locally

Run from the repository root in a Python environment containing the Starter
dependencies, pytest and httpx. The replay used Python 3.13.5, the versions in
`starter_app/requirements.txt`, pytest 8.3.5, and httpx 0.28.1.

```sh
python -B functional_evaluation/score.py --candidate starter_app --task create_channel

archive=artifacts/formal/20261128T175509Z-dc1d5b372d2a
python -B functional_evaluation/score.py \
  --archive "$archive/continuation.json" \
  --original-scores "$archive/heldout/scores.csv" \
  --output /tmp/agentic-slack-functional-replay.json
```

The grader runs pytest in a subprocess against a disposable copy and sets a
60-second process timeout. Collection, startup, skip, and timeout problems get
a blank score marked `review`. This does not distinguish infrastructure errors
from a broken candidate automatically. The subprocess uses a reduced
environment. It is not a sandbox, so only evaluate trusted candidates.

## Validation and replay

Two temporary controls passed 10/10 and 14/14 each. The first used the strict
success and error codes and checked the target before the body. The second used
alternate codes, decimal-string identifiers and body-first validation. The
unimplemented Starter passed only health (1/10 and 1/14). Seven independently
injected defects were detected in temporary controls: a response without a
committed insert, duplicate success, wrong message association, mutations on
rejected input, a 500 response substituted for rejection, deduplication of
legitimate repeated messages, and a boolean ID in a successful response.

[Post-hoc formal scores](posthoc_formal_scores.json) pair each of the 20 formal
attempts with its archived score by run ID. The full-pass denominator includes
all five attempts per cell. Means include scored attempts only.

| Task | Workflow | Original full passes | Functional full passes | Original mean | Functional mean |
| --- | --- | ---: | ---: | ---: | ---: |
| Create Channel | Baseline | 0/5 | 4/5 | 34.5% | 98.0% |
| Create Channel | Detailed | 5/5 | 5/5 | 100% | 100% |
| Post Message | Baseline | 0/5 | 4/5 | 26.6% | 100% |
| Post Message | Detailed | 5/5 | 5/5 | 100% | 100% |

Create Channel Baseline repeat 4 accepted numeric input as a channel name
(9/10). Post Message Baseline repeat 3 remained unscored because the archived
app could not start. The other four Post Message Baseline candidates passed.
One of those would fail two cases if the rubric required integer JSON
identifiers, because it returns the correct channel ID as a decimal string.

The two scores use different rubrics and denominators. This replay describes
sensitivity to the scoring contract on saved candidates. It does not replace the
formal comparison, establish equivalence between workflows, or isolate feedback
from spec detail. There are five attempts per cell, and this suite does not
measure concurrency, load, or production deployment behavior.
