"""Score a saved candidate or the Baseline/Detailed trials in a formal archive."""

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
TASKS = {"create_channel": ("TestCreateChannel", 10), "post_message": ("TestPostMessage", 14)}
PROTOCOL = "post-hoc functional evaluation v1"


def ignored(directory, names):
    excluded = shutil.ignore_patterns(
        ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "runs", "checks",
        "evaluation", "functional_evaluation", ".env", ".env.*", "*.sqlite3", "*.sqlite3-*",
    )(directory, names)
    if any((Path(directory) / name).is_symlink() for name in set(names) - set(excluded)):
        raise ValueError("Candidate contains a symbolic link")
    return excluded


def review(reason):
    return {"status": "review", "passed": None, "total": None, "reason": reason}


def score_candidate(workspace, task):
    """Grade trusted saved Python code in a disposable copy, with no Agent calls."""
    if not (workspace / "main.py").is_file():
        return review("Missing candidate main.py")
    test_class, expected_count = TASKS[task]
    with TemporaryDirectory(prefix="slack-functional-") as temporary:
        root = Path(temporary)
        candidate = root / "candidate"
        report = root / "report.xml"
        shutil.copytree(workspace, candidate, ignore=ignored)
        env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL")
               if key in os.environ}
        env.update(FUNCTIONAL_CANDIDATE=str(candidate), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                   HOME=str(root), USERPROFILE=str(root))
        command = [sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short",
                   "-p", "no:cacheprovider", "--confcutdir", str(SUITE), "--rootdir", str(SUITE),
                   "-o", "addopts=", "--basetemp", str(root / "databases"),
                   "--junitxml", str(report), f"{SUITE / 'test_behavior.py'}::{test_class}"]
        try:
            result = subprocess.run(command, cwd=root, env=env, capture_output=True,
                                    encoding="utf-8", errors="replace", timeout=60)
        except subprocess.TimeoutExpired:
            return review("Evaluator exceeded its 60-second process timeout")
        if result.returncode not in (0, 1) or not report.is_file():
            return review(f"pytest exited {result.returncode}: {(result.stderr or result.stdout)[-2000:]}")
        cases = ET.parse(report).findall(".//testcase")
        for case in cases:
            for outcome in ("error", "skipped"):
                detail = case.find(outcome)
                if detail is not None:
                    return review(f"{case.attrib['name']}: {detail.get('message', outcome)}")
        if len(cases) != expected_count:
            return review(f"Expected {expected_count} cases, collected {len(cases)}")
        failed = {case.attrib["name"]: failure.get("message", "assertion failed")
                  for case in cases if (failure := case.find("failure")) is not None}
        return {"status": "scored", "passed": len(cases) - len(failed), "total": len(cases),
                "failed_cases": failed}


def replay(manifest, originals):
    """Read saved workspaces from archive-relative paths and pair scores by run ID."""
    batch = json.loads(manifest.read_text(encoding="utf-8"))
    with originals.open(newline="", encoding="utf-8") as stream:
        heldout = {row["run_id"]: row for row in csv.DictReader(stream)}
    results, seen = [], set()
    for trial in batch["trials"]:
        if trial["variant"] not in {"baseline", "detailed"}:
            continue
        run_id = trial.get("run_id")
        if not run_id or "log_path" not in trial:
            raise ValueError("Manifest contains an unrecorded Baseline/Detailed trial")
        log_path = (manifest.parent / trial["log_path"]).resolve(strict=True)
        if run_id in seen or not log_path.is_relative_to(manifest.parent) or log_path.parent.name != run_id:
            raise ValueError(f"Invalid or duplicate archived trial: {run_id}")
        log = json.loads(log_path.read_text(encoding="utf-8"))
        if any(log[key] != trial[key] for key in ("run_id", "task", "mode", "status")):
            raise ValueError(f"Archived trial does not match its log: {run_id}")
        seen.add(run_id)
        original = heldout[run_id]
        results.append({
            "run_id": run_id, "task": trial["task"], "workflow": trial["variant"],
            "repeat": trial["repeat"], "runner_status": log["status"],
            "original": {"status": original["status"], "evaluation_id": original["evaluation_id"],
                         **{key: int(original[key]) if original[key] else None
                            for key in ("passed", "total")}},
            "functional": score_candidate(log_path.parent / "workspace", trial["task"]),
        })
    if not results:
        raise ValueError("No Baseline/Detailed trials in manifest")
    return {"batch_id": batch["batch_id"], "runs": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidate", type=Path)
    source.add_argument("--archive", type=Path, help="Final archive manifest, e.g. continuation.json")
    parser.add_argument("--task", choices=TASKS)
    parser.add_argument("--original-scores", type=Path)
    parser.add_argument("--output", type=Path, help="New JSON file. Existing files are protected.")
    args = parser.parse_args()
    if args.candidate and (not args.task or args.original_scores):
        parser.error("--candidate requires --task and does not use --original-scores")
    if args.archive and (not args.original_scores or args.task or not args.output):
        parser.error("--archive requires --original-scores and --output")
    try:
        if args.output and args.output.exists():
            raise FileExistsError(args.output)
        if args.candidate:
            payload = {"task": args.task, "functional": score_candidate(args.candidate.resolve(), args.task)}
        else:
            payload = replay(args.archive.resolve(strict=True), args.original_scores)
        output = json.dumps({
            "protocol": PROTOCOL,
            "suite_sha256": hashlib.sha256(
                (SUITE / "test_behavior.py").read_bytes() + (SUITE / "score.py").read_bytes()
            ).hexdigest(),
            **payload,
        }, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(output)
        else:
            print(output, end="")
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        parser.exit(2, f"Evaluation stopped: {error}\n")


if __name__ == "__main__":
    main()
