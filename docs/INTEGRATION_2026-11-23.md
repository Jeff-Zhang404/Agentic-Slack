# Integration Checkpoint — 2026-11-23

Both required tasks completed one Baseline and one Structured integration run using the same Windows configuration. This is an integration checkpoint; independent evaluation and repeated benchmark runs are pending. The date is Pacific time; run IDs use UTC.

## Results

Structured used the Short Single-file Specs. Detailed Specs were not tested here.

| Task | Mode | Completion | Dev checks | Seconds | Calls | Estimated USD |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Create Channel | Baseline | `submitted` | 5/9 | 46.816 | 15 | 0.0258375 |
| Create Channel | Structured | `dev_passed` | 9/9 | 59.368 | 16 | 0.0349149 |
| Post Message | Baseline | `submitted` | 4/16 | 78.694 | 25 | 0.0579837 |
| Post Message | Structured | `dev_passed` | 16/16 | 63.790 | 19 | 0.0458841 |

Selected-set estimated cost: **USD 0.1646202**. Costs are framework estimates, not an AWS invoice.

Baseline counts are **post-hoc development-check diagnostics**, executed in temporary copies after the Agent stopped. Results were not fed back to it. Structured could use these checks during coding. These counts do not replace C's independent scores or establish a general performance conclusion.

Baseline differences include success/error status codes, whitespace handling, and error precedence. The current channel checks require preserving leading/trailing whitespace; A/C should explicitly confirm this rule in the Spec before formal scoring.

## Evidence

| Task | Mode | Run ID |
| --- | --- | --- |
| Create Channel | Baseline | `20261124T000024Z-8d4e517906e4` |
| Create Channel | Structured | `20261124T000111Z-a4fe8890ebec` |
| Post Message | Baseline | `20261123T235610Z-2f00ee5a6f14` |
| Post Message | Structured | `20261124T000211Z-da41bbab15ee` |

Each original directory is `runs/integration/<run_id>/`, containing `log.json`, `input.md`, `agent-0.json`, `agent-0.txt`, `changes.diff`, and `workspace/`. Structured also has `checks-0.txt`. Runs are ignored by Git; B must separately share the relevant artifacts for teammates to inspect code or reproduce scores.

The [run inventory](INTEGRATION_RUNS_2026-11-23.csv) includes all ten attempts. `selected_v2_set` identifies the four above; independent evaluation is marked pending.

## Configuration and verification

- mini-SWE-agent `2.4.6`; model `bedrock/converse/minimax.minimax-m2.5`; Bedrock region `us-east-2`; no sampling overrides.
- Shared execution: `windows-cmd-v2` prompts and `windows-python-multiline-v1` environment.
- Per-run budget: 600 seconds, 30 model calls, USD 0.50 estimated-cost threshold. Cost is checked between calls. Structured allows up to two additional Runner repair sessions within the same total budget; Baseline allows none.
- All four runs started from fresh copies with Starter SHA-256 `0cea92992305981971f3de2e44cb987d79c84ca1a76ea44ecba52da48c4c7cab`.
- Verified: original Starter unchanged; input hashes match archived inputs; Structured checks unchanged; Baseline workspaces contain no project Specs, development checks, or evaluation directory at completion.
- Every selected run recorded zero Runner repairs and zero in-run human interventions. Agent revisions inside the initial session are separate from Runner repair sessions. A real Runner failure-feedback-repair-retest demonstration remains pending.
- Execution uses local subprocesses and copied files, without an OS filesystem or network sandbox.

## Windows fix and older attempts

Earlier Baseline runs `20261123T231833Z-a56f096aee19` and `20261123T234156Z-21efc8b9147f` exhausted 30 calls while Windows file-writing commands failed to execute as intended.

The adapter now passes standalone multiline `python -c` scripts directly to Python and rejects unsupported multiline shell commands before partial execution. Both modes use this adaptation. The two archived failed edits were replayed successfully offline; nine Windows execution checks and thirteen Runner regression checks passed.

Older configurations and their results remain as debugging evidence, separate from the selected v2 set. All ten listed integration attempts total approximately USD 0.577 in framework estimates.

## Inspect local results

From the repository root:

```powershell
Get-Content .\runs\integration\20261124T000111Z-a4fe8890ebec\checks-0.txt
Get-Content .\runs\integration\20261124T000211Z-da41bbab15ee\checks-0.txt
code .\runs\integration\20261124T000211Z-da41bbab15ee\workspace\main.py
```

The user manually reran Structured checks and reported **9 passed** and **16 passed**. For example, reproduce the channel check with:

```powershell
$python = (Resolve-Path .\agent\.venv\Scripts\python.exe).Path
Push-Location .\runs\integration\20261124T000111Z-a4fe8890ebec\workspace
& $python -m pytest checks/dev/test_channels.py -q
Pop-Location
```

For messages, use its Structured workspace and `checks/dev/test_messages.py`. Local pytest runs do not call Bedrock.

Passing tests emit a dependency `DeprecationWarning`: Starlette uses the deprecated `anyio.abc.BlockingPortal` alias. Keep versions stable for this checkpoint. Installed versions: Python `3.13.17`, LiteLLM `1.109.1`, FastAPI `0.115.12`, Starlette `0.46.2`, AnyIO `4.16.0`, HTTPX `0.28.1`, pytest `9.2.0`, uvicorn `0.34.2`.

## Next handoff

- **B:** commit the shared Windows fix and notes, share selected workspaces/logs, and demonstrate a real Runner repair cycle.
- **C:** independently score candidates using the same frozen tests and fresh database fixtures; return scores and evaluation status keyed by `run_id`.
- **A:** finalize the Intent Sheet and experiment plan with B/C, then join real logs with C's independent scores before repeated experiments and conclusions.

The planned comparison measures the combined effect of more explicit specifications and development-test feedback; it does not separate those effects.
