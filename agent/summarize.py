"""Export run metrics and optionally join C's independent scores by run_id."""

import argparse
import csv
import hashlib
import json
from pathlib import Path, PureWindowsPath
import sys


FIELDS = [
    "run_id", "task", "mode", "variant", "repeat", "status", "run_kind",
    "elapsed_sec", "model_calls", "estimated_cost_usd", "retries", "human_interventions",
    "cost_accounting_complete", "input_sha256", "starter_sha256",
    "execution_prompt_version", "execution_environment_version",
    "independent_passed", "independent_total", "independent_status", "independent_notes", "log_path",
]


def parser() -> argparse.ArgumentParser:
    """Define raw-log or batch input, optional independent scores, and the output CSV."""
    result = argparse.ArgumentParser(description=__doc__)
    group = result.add_mutually_exclusive_group(required=True)
    group.add_argument("--runs-dir", type=Path, nargs="+")
    group.add_argument("--batch", type=Path, help="Use only runs listed by one batch.json")
    result.add_argument("--scores", type=Path, help="C's CSV with run_id, passed, total; status and notes are optional")
    result.add_argument("--output", type=Path, required=True)
    result.add_argument("--include-demos", action="store_true", help="Include clearly labeled demo rows for inspection")
    return result


def load_scores(path: Path | None) -> dict[str, dict]:
    """Validate independent scores while retaining blank results for unscored cases."""
    if path is None:
        return {}
    scores = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"run_id", "passed", "total"}.issubset(reader.fieldnames or []):
            raise ValueError("Independent scores require run_id, passed, and total columns")
        for row in reader:
            run_id = (row["run_id"] or "").strip()
            if not run_id or run_id in scores:
                raise ValueError("Independent score run IDs must be nonempty and unique")
            passed, total = (row["passed"] or "").strip(), (row["total"] or "").strip()
            if bool(passed) != bool(total):
                raise ValueError(f"Both passed and total must be provided for {run_id}")
            if passed:
                passed, total = int(passed), int(total)
                if total <= 0 or passed < 0 or passed > total:
                    raise ValueError(f"Invalid independent score for {run_id}")
            scores[run_id] = {
                "independent_passed": passed,
                "independent_total": total,
                "independent_status": (row.get("status") or "").strip() or ("scored" if total else "pending"),
                "independent_notes": row.get("notes") or "",
            }
    return scores


def find_logs(args: argparse.Namespace) -> list[tuple[Path, dict]]:
    """Find completed run records, preserving batch variant and repeat metadata."""
    if args.batch is not None:
        manifest = args.batch.resolve(strict=True)
        batch = json.loads(manifest.read_text(encoding="utf-8"))
        records = []
        for trial in batch["trials"]:
            if "log_path" not in trial:
                continue
            path = (manifest.parent / trial["log_path"]).resolve(strict=True)
            if not path.is_relative_to(manifest.parent):
                raise ValueError("Batch log paths must remain inside the batch directory")
            records.append((path, trial))
        return records
    records = []
    for root in args.runs_dir:
        root = root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("--runs-dir must name directories")
        records.extend((path, {}) for path in root.rglob("log.json") if "workspace" not in path.relative_to(root).parts)
    return records


def infer_variant(log: dict) -> str:
    """Identify familiar input filenames without treating unknown Specs as Short."""
    if log["mode"] == "baseline":
        return "baseline"
    name = PureWindowsPath(log.get("input_path", "")).name
    if name.endswith("_short_single-file.md"):
        return "short"
    if name.endswith("_detailed_single-file.md"):
        return "detailed"
    return "structured_other"


def summarize(args: argparse.Namespace) -> tuple[int, int]:
    """Write one raw metrics row per run; keep independent scores separate from dev checks."""
    scores = load_scores(args.scores)
    records = find_logs(args)
    rows, seen, skipped = [], {}, 0
    for path, trial in records:
        data = path.read_bytes()
        log = json.loads(data)
        if not {"run_id", "task", "mode", "status"}.issubset(log):
            continue
        run_id = log["run_id"]
        if trial.get("run_id", run_id) != run_id:
            raise ValueError(f"Batch/run ID mismatch at {path}")
        digest = hashlib.sha256(data).hexdigest()
        if run_id in seen:
            if seen[run_id] != digest:
                raise ValueError(f"Conflicting log copies for {run_id}")
            continue
        seen[run_id] = digest
        demo = log.get("benchmark_eligible") is False or log.get("run_kind", "") in {"controlled_repair_demo", "repair_demo_preflight"}
        if demo and not args.include_demos:
            skipped += 1
            continue
        row = {field: log.get(field, "") for field in FIELDS}
        row.update({
            "variant": trial.get("variant") or infer_variant(log),
            "repeat": trial.get("repeat", ""),
            "run_kind": log.get("run_kind", "unspecified"),
            "independent_passed": "", "independent_total": "",
            "independent_status": "pending", "independent_notes": "",
            "log_path": str(path),
        })
        if run_id in scores:
            row.update(scores[run_id])
        rows.append(row)
    output = args.output.resolve()
    inputs = {path.resolve() for path, _ in records}
    inputs.update(path.resolve() for path in [args.scores, args.batch] if path is not None)
    if output.suffix.lower() != ".csv":
        raise ValueError("The summary output must have a .csv extension")
    if output in inputs:
        raise ValueError("The output must not overwrite an input log or score file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["run_id"]))
    return len(rows), skipped


def main() -> int:
    """Print export counts and keep all analysis local, without any model calls."""
    args = parser().parse_args()
    try:
        rows, skipped = summarize(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Summary failed: {error}", file=sys.stderr)
        return 2
    print(f"Exported {rows} runs; excluded {skipped} demo runs.\nCSV: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
