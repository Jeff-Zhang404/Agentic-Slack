# Batch Runs and Metrics Export

`batch.py` schedules independent runs through the existing Runner. `summarize.py` exports raw metrics and can join C's independent scores. Neither tool changes the Agent's implementation or the development checks.

## Preview first

```powershell
& .\agent\.venv\Scripts\python.exe .\agent\batch.py --repeats 1
```

The default comparison has two tasks and two inputs: Baseline and Short Structured. Preview mode makes no model calls and creates no run directories. `--repeats` counts trials per condition. The default is three repeats, or twelve runs for this comparison.

Detailed is supported as an optional input condition:

```powershell
& .\agent\.venv\Scripts\python.exe .\agent\batch.py --variants baseline short detailed --repeats 1
```

A/B/C still need to finalize the experiment plan and Spec versions. These CLI defaults do not establish the final protocol. If Detailed is included in reported comparisons, run it with the finalized inputs and the same independent scoring suite.

## Execute when inputs are ready

Add `--execute` only when you intend to start paid model runs:

```powershell
& .\agent\.venv\Scripts\python.exe .\agent\batch.py --repeats 3 --total-cost-limit 3 --execute
```

Load a valid Bedrock key and set `AWS_REGION_NAME=us-east-2` in the same terminal first. Defaults match the integration checkpoint: 600 seconds, 30 calls, and USD 0.50 estimated-cost threshold per run; Structured allows two repairs, while Baseline has none. The total batch allowance defaults to USD 3.00. The batch stops before a new run if that run's original budget no longer fits; it does not shrink the last condition's budget. Costs are framework estimates, checked between calls, and are not an AWS billing cap.

Each repeat contains every selected condition once, shuffled using `--order-seed`. This controls execution order, not model sampling. Each trial gets a fresh workspace. Input, Starter, development-check, and Runner fingerprints are recorded and rechecked between trials.

Output is `runs/batches/<batch_id>/batch.json`, plus `runs/<run_id>/` inside that batch directory. The manifest maps each trial's variant and repeat to its `run_id` and relative log path. Functional failures and exhausted budgets remain recorded. Infrastructure errors or incomplete cost accounting stop the batch for inspection. Unstarted trials remain pending; rerunning the CLI creates a new batch rather than silently resuming or replacing evidence.

## Export results

Raw integration metrics, without scoring or model calls:

```powershell
& .\agent\.venv\Scripts\python.exe .\agent\summarize.py --runs-dir .\runs\integration --output .\runs\summaries\integration_metrics.csv
```

For a planned batch, use `--batch <path-to-batch.json>` instead of `--runs-dir`. This preserves the exact condition and repeat number.

When C returns scores, add `--scores <path-to-scores.csv>`. Required score columns are `run_id,passed,total`; optional columns are `status,notes`. Unknown scores remain blank/pending rather than becoming zero. Invalid or duplicate scores and conflicting log copies are rejected.

Demo/preflight runs marked `benchmark_eligible: false` are excluded by default. `--include-demos` is only for inspecting labeled demo rows. The exported table contains raw run metrics, configuration fingerprints, and separate independent-score fields. It does not convert development-test results into final scores or choose which debugging attempts belong in A's formal dataset.

## Verification

```powershell
& .\agent\.venv\Scripts\python.exe -m pytest .\tests\agent\test_batch_tools.py -q
```

The suite checks balanced schedules, optional Detailed inputs, frozen inputs, fixed per-run limits, batch stopping, real Runner/pytest integration with an offline Agent substitute, demo exclusion, and independent-score joins. It makes no provider calls.

## Function guide

| Function | Purpose |
| --- | --- |
| `batch.parser()` | Define task variants, repeat count, ordering, budgets, and explicit execution. |
| `batch.text_hash(path)` | Hash task text using the same normalization as the Runner. |
| `batch.make_plan(args)` | Validate selected files and build balanced repeat blocks. |
| `batch.check_frozen_inputs(plan, trial)` | Detect input, source, test, or Runner changes between runs. |
| `batch.execute_batch(args, plan)` | Execute fresh runs, preserve budgets, and save every outcome. |
| `batch.main()` | Preview by default or start explicitly requested execution. |
| `summarize.parser()` | Select raw logs or a batch manifest, optional scores, and CSV output. |
| `summarize.load_scores(path)` | Validate C's independent results. |
| `summarize.find_logs(args)` | Locate original logs and recover batch condition metadata. |
| `summarize.infer_variant(log)` | Infer known Spec variants only when no batch metadata is available. |
| `summarize.summarize(args)` | Export metrics, exclude demos, and join independent scores by run ID. |
| `summarize.main()` | Run the local export and report counts or input errors. |
