"""Score the completed candidate workspaces listed in a single formal batch."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET


SUITE = Path(__file__).resolve().parent
CASE_COUNTS = {"create_channel": 11, "post_message": 16}
FILES = ("conftest.py", "test_create_channel.py", "test_post_message.py", "score.py")


def suite_id():
    """Fingerprint the scorer and tests using portable UTF-8 and LF newlines."""
    digest = hashlib.sha256()
    for name in FILES:
        digest.update(name.encode() + b"\0" + (SUITE / name).read_text(encoding="utf-8").encode() + b"\0")
    return digest.hexdigest()


def score_candidate(workspace, task, evidence):
    """Evaluate a disposable copy and keep the pytest output and JUnit report."""
    evidence.mkdir()
    report = evidence / "pytest.xml"
    with TemporaryDirectory(dir=evidence) as temporary:
        temp = Path(temporary)
        candidate = temp / "candidate"
        shutil.copytree(workspace, candidate, ignore=shutil.ignore_patterns(
            ".git", ".venv", "__pycache__", ".pytest_cache", "checks", "evaluation",
            "*.sqlite3", "*.sqlite3-*", ".env", ".env.*",
        ))
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("AWS_", "PYTEST_"))}
        env.update(EVAL_CANDIDATE=str(candidate), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                   PYTHONIOENCODING="utf-8")
        command = [sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short",
                   "-o", "addopts=", "-p", "no:cacheprovider", "--rootdir", str(SUITE),
                   "--confcutdir", str(SUITE), "--basetemp", str(temp / "pytest"),
                   "--junitxml", str(report), str(SUITE / f"test_{task}.py")]
        with (evidence / "pytest-output.txt").open("wb") as output:
            try:
                run = subprocess.run(command, cwd=temp, env=env, stdout=output,
                                     stderr=subprocess.STDOUT, timeout=120, check=False)
            except subprocess.TimeoutExpired:
                return "", "", "review", "Scoring process exceeded 120 seconds"
    if run.returncode not in (0, 1) or not report.is_file():
        return "", "", "review", f"pytest exit {run.returncode}; inspect evidence"
    cases = ET.parse(report).findall(".//testcase")
    if len(cases) != CASE_COUNTS[task] or any(c.find("skipped") is not None or
                                              c.find("error") is not None for c in cases):
        return "", "", "review", "Unexpected collection, setup error or skipped test; inspect evidence"
    passed = sum(case.find("failure") is None for case in cases)
    return passed, len(cases), "scored", ""


def score_batch(manifest, output):
    """Join each submitted workspace to its trial and save evidence by run ID."""
    batch = json.loads(manifest.read_text(encoding="utf-8"))
    trials = batch["trials"]
    if batch.get("status") == "running":
        raise ValueError("Wait for the batch to finish or stop before scoring it")
    # Validate the manifest before creating output, including IDs used as folder names.
    entries, seen = [], set()
    for trial in trials:
        if "log_path" not in trial:
            continue
        log_path = (manifest.parent / trial["log_path"]).resolve(strict=True)
        if not log_path.is_relative_to(manifest.parent):
            raise ValueError("A trial log points outside this batch")
        log = json.loads(log_path.read_text(encoding="utf-8"))
        run_id = trial["run_id"]
        if (run_id in seen or log_path.parent.name != run_id or log["run_id"] != run_id
                or log["task"] != trial["task"] or log["mode"] != trial["mode"]
                or log["status"] != trial["status"] or trial["task"] not in CASE_COUNTS
                or log.get("benchmark_eligible") is False):
            raise ValueError(f"Invalid or duplicate trial record: {run_id}")
        seen.add(run_id)
        entries.append((trial, log_path.parent / "workspace"))
    if not entries:
        raise ValueError("No finished trial records in this batch")
    output.mkdir(parents=True, exist_ok=False)
    version = suite_id()
    (output / "protocol.json").write_text(json.dumps({
        "evaluation_id": version, "batch_id": batch["batch_id"], "batch_status": batch["status"],
        "planned": len(trials), "recorded": len(entries), "case_counts": CASE_COUNTS,
        "unrecorded_trials": [t for t in trials if "log_path" not in t],
        "source": "Team B fallback, held out from the agent",
    }, indent=2), encoding="utf-8")
    with (output / "scores.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["run_id", "passed", "total", "status", "notes", "evaluation_id"])
        for trial, workspace in entries:
            run_id = trial["run_id"]
            if trial["status"] not in {"submitted", "dev_passed", "dev_failed", "budget_exhausted"}:
                result = "", "", "review", f"Inspect runner status {trial['status']}"
            elif not workspace.is_dir():
                result = "", "", "review", "Missing candidate workspace"
            else:
                result = score_candidate(workspace, trial["task"], output / run_id)
            writer.writerow([run_id, *result, version])
            stream.flush()
            print(run_id, *result, flush=True)


def main():
    """Read a stopped or finished batch and write a new scoring directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--output", type=Path, help="New directory; defaults to heldout beside batch.json")
    args = parser.parse_args()
    manifest = args.batch.resolve(strict=True)
    output = args.output.resolve() if args.output else manifest.parent / "heldout"
    try:
        score_batch(manifest, output)
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        parser.exit(2, f"Scoring stopped: {error}\n")
    print(f"Scores: {output / 'scores.csv'}")


if __name__ == "__main__":
    main()
