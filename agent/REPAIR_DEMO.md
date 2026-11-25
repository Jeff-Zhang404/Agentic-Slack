# Controlled Runner Repair Demonstration

This harness verifies real pytest failure feedback and a real model repair without changing the production Runner or the archived integration candidates.

## What happens

1. Copy the archived Structured Create Channel candidate into a temporary Starter.
2. Introduce one declared fault: duplicate names return HTTP `400` instead of `409`.
3. Submit this seed programmatically, without a model call. The original Runner executes the frozen development checks archived with that candidate and records a genuine failure. The task input also comes from the same archived run, so later contract changes do not alter this demonstration.
4. With `--live`, the Runner sends its actual failure output and original task to MiniMax through the normal adapter. The model edits the same workspace, submits, and the Runner tests again, with at most two repair sessions.
5. Save a proof record linking the initial failure, feedback message, changed implementation, final passing checks, and model usage.

The initial faulty submission is scripted. It is not evidence that MiniMax generated a faulty first solution. All demo logs have `benchmark_eligible: false`. Do not mix these runs into the Baseline/Structured benchmark or count the seed as a model call.

## Commands

From the repository root, using the existing virtual environment:

```powershell
# Offline preflight: no credentials or model calls are required.
& .\agent\.venv\Scripts\python.exe .\agent\repair_demo.py

# Live repair: load a fresh Bedrock key in this terminal first.
& .\agent\.venv\Scripts\python.exe .\agent\repair_demo.py --live
```

Preflight should print `Status: preflight_verified`. Its internal pytest failure is expected: the current checks report one duplicate-name failure and eight passes. Preflight ends after that failure and never calls a model.

Live repair should print `Status: repair_verified` only when the complete proof succeeds. Defaults are 300 seconds, 20 total model calls, and a USD 0.25 estimated-cost threshold across repair sessions. Framework costs are estimates checked between calls, not an AWS billing cap. `--help` lists overrides.

Both modes create fresh directories under `runs/repair_demo/`. The original Starter, archived candidates, and development checks remain unchanged.

## Evidence

| Output | Meaning |
| --- | --- |
| `log.json` | Existing Runner metrics plus explicit controlled-demo and scripted-seed labels. |
| `seed_fault.diff` | The one intentional change introduced before the run. |
| `agent-0.json` | A clearly labeled scripted-submission record; not a model trajectory. |
| `checks-0.txt` | Genuine pytest output for the declared fault. |
| `agent-1.json`, optionally `agent-2.json` | Actual model repair conversations and tool actions. |
| `checks-1.txt`, optionally `checks-2.txt` | Real checks after each repair. |
| `changes.diff` | Changes from the faulty Starter to the final candidate. |
| `proof.json` | Machine-readable acceptance checks; `repair_verified` must be true for the live demonstration. |

After reviewing a live run, export its evidence to a separately labeled demonstration folder in `artifacts/`. Local `runs/` remains ignored by Git. Reading logs or running pytest does not call Bedrock.

## Functions in repair_demo.py

| Function | Responsibility |
| --- | --- |
| `parser()` | Define offline defaults, `--live`, paths, and execution budgets. |
| `load_runner(repository)` | Load the existing Runner and adapter from the selected repository. |
| `make_seed(source, destination, runner)` | Copy an archived candidate and introduce the single declared status-code fault. |
| `scripted_submission(...)` | Record the initial seed submission with zero model calls and no additional edits. |
| `build_proof(log_path, seed_hash, live)` | Verify the initial failure, diagnostic delivery, code change, final pass, and positive model usage. |
| `run_demo(args)` | Prepare the seed and temporarily route only the first submission through the scripted harness; restore the Runner hooks afterward. |
| `dispatch_agent(...)` inside `run_demo()` | Use the seed once, then use the actual adapter for live repairs. |
| `save_demo_log(...)` inside `run_demo()` | Persist honest demo labels at every Runner checkpoint. |
| `main()` | Select preflight or live execution and print status and evidence paths. |
