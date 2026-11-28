# Held-out API scoring

Team B prepared this set against the behavioral contract on `main` at `2c44c01`. Both comparison groups use the same task-specific cases. The evaluator runs after generation and supplies no repair feedback. Keep it outside `starter_app/` and `checks/dev/`.

| Task | Cases | Behaviors |
| --- | ---: | --- |
| Create Channel | 11 | Health, create and repeat, case-sensitive names, eight body rejections |
| Post Message | 16 | Health, writes across two existing channels, fourteen ID/body precedence cases |

Every HTTP call checks the five-second requirement. A temporary SQLite database contains two channels and one unrelated message. The scorer verifies returned values and persisted rows. The unit of analysis is a generated run. Report full-pass rates separately per task and condition.

## Score a batch

Run these lines at the repository root after the batch stops. Paste the path displayed after `Manifest` when prompted. Use the scoring files from this directory whether you have already copied them into the repository or are invoking them from the staging folder.

```powershell
$batch = (Read-Host 'Full path to batch.json').Trim().Trim('"')
$evidence = Join-Path (Split-Path -Parent $batch) 'heldout'
& .\agent\.venv\Scripts\python.exe .\evaluation\score.py --batch $batch
if ($LASTEXITCODE -eq 0) {
    & .\agent\.venv\Scripts\python.exe .\agent\summarize.py --batch $batch --scores (Join-Path $evidence 'scores.csv') --output (Join-Path $evidence 'run_metrics.csv')
}
```

`scores.csv` gives the numerator, denominator and evaluation fingerprint per run. `run_metrics.csv` joins the scores to the condition, repeat, status, calls, elapsed time and estimated cost. Preserve `batch.json`, `protocol.json`, per-run JUnit XML, test output, and the original run folders. The batch tool creates a new batch on each execution. Review a stopped batch before scheduling any replacement trials.

Trials that exhausted their generation budget can still receive a score for their saved workspace. Unstarted trials appear in the protocol as unrecorded. A missing workspace, setup error, skipped case, or scorer timeout receives a blank score marked `review`. Inspect the evidence and document the decision before reporting results. The scoring process uses temporary workspace copies and requires no model key.

## Offline validation

The contract reference passed 11/11 and 16/16. The unimplemented Starter passed only the health check for each task (1/11 and 1/16). These controls verify scoring before formal runs. They are excluded from experimental results. Describe provenance as a team B held-out evaluator if the team adopts this suite.
