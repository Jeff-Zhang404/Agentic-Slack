# Integration Evidence - 2026-11-23

This GitHub bundle contains the four selected Windows v2 integration runs. Teammates can review the files after pulling the branch containing this update; API keys and model calls are not needed for inspection or local API tests.

## Candidate index

| Task | Mode | Run directory | Completion | Development checks |
| --- | --- | --- | --- | --- |
| create_channel | baseline | [20261124T000024Z-8d4e517906e4](20261124T000024Z-8d4e517906e4/) | submitted | 5/9 |
| create_channel | structured | [20261124T000111Z-a4fe8890ebec](20261124T000111Z-a4fe8890ebec/) | dev_passed | 9/9 |
| post_message | baseline | [20261123T235610Z-2f00ee5a6f14](20261123T235610Z-2f00ee5a6f14/) | submitted | 4/16 |
| post_message | structured | [20261124T000211Z-da41bbab15ee](20261124T000211Z-da41bbab15ee/) | dev_passed | 16/16 |

Each workspace implements one task independently; it is not a merged two-feature app. Baseline development counts come from post-hoc diagnostics, without feedback to the Agent. Structured used the development checks during its run. All independent scores are pending.

## What to inspect

| File or directory inside a run | Meaning |
| --- | --- |
| `workspace/main.py`, `workspace/db.py` | Exact generated candidate source for C to evaluate. |
| `workspace/checks/dev/` | Structured development checks, retained as run evidence; these are not C's independent grading suite. |
| `input.md` | Archived task input; also recorded by hash in the run log. |
| `log.json` | Original configuration, completion status, timing, estimated cost, and model-call metrics. |
| `agent-0.json` | Original Agent conversation and tool trajectory. |
| `agent-0.txt` | Worker stdout; the detailed trajectory is in the JSON file. |
| `changes.diff` | Candidate changes relative to the original Starter. |
| `checks-0.txt` | Structured development-check output. |
| `posthoc_dev_diagnostic/` | Baseline development-check report generated after completion in a separate temporary copy. |

The bundle-level [manifest.json](manifest.json) maps run IDs to candidates and records SHA-256 hashes for every exported evidence file. Evidence files are copied byte-for-byte, including diagnostic reports. Git attributes disable line-ending conversion for this bundle. The original log's `input_sha256` hashes the UTF-8 prompt text after normalizing line endings; the manifest's per-file hashes use raw file bytes. Runtime databases, environment files, and caches are omitted. Original absolute paths inside logs describe B's machine and are not portable commands.

## C's next step

1. Agree with A/B on the final requirements, including whether channel names preserve surrounding spaces. Freeze one independent test suite per task, and use the same suite for both modes.
2. Evaluate a temporary copy of each `workspace/` with a fresh SQLite database for every test. Use the app's `create_app(database_path)` factory or set `SLACK_DB_PATH` before importing `main`. Use independent tests outside the archived workspace; leave this evidence unchanged.
3. Return a results CSV keyed by `run_id`, with `task`, `mode`, `passed`, `total`, `failed_test_ids`, and `notes`. Commit the independent tests and results in `evaluation/` once ready. That directory and its scores are not part of this checkpoint yet.
4. Report dependency/setup errors separately from functional failures. Do not repair the generated candidates before scoring.

Install the runtime dependencies from the repository's `starter_app/requirements.txt`, plus pytest/httpx as needed for TestClient. The recorded dependency versions and existing warning are in the [integration details](../../progress_checks/2026-11-23_B_details.md).

No paid rerun is needed for this analysis. Actual Runner failure-feedback-repair demonstration and repeated formal experiments remain separate next steps. This checkpoint compares explicit specifications plus development-test feedback as a combined workflow.

See the [B progress summary](../../progress_checks/2026-11-23_B.md) and [full ten-attempt inventory](../../progress_checks/2026-11-23_B_runs.csv).
