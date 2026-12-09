"""Run the synthetic controls and emit the reviewable V2 manifest."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .adapter import EXIT_SECONDS, MESSAGE_SECONDS, EvaluationIssue
from .controls import MUTATIONS, ROOT, STARTER, build
from .oracle import HEALTH, REJECTIONS, SUCCESS
from .scenarios import CASES, FIXTURES, TASKS, requirement_mapping
from .score import VERSION, evaluator_hashes, score, summarize


def compact(report):
    return {
        **{key: report[key] for key in ("outcome", "full_task_success", "RCR", "TCPR")},
        "nonpassing_cases": {case["id"]: case["status"] for case in report["cases"]
                             if case["status"] != "pass"},
    }


def validate():
    results = {}
    with TemporaryDirectory(prefix="slack-v2-validation-") as directory:
        root = Path(directory)
        for name in ("manual", "models", "starter", *MUTATIONS):
            candidate = build(root / name, name)
            mutation = MUTATIONS.get(name)
            task_results = results[name] = {}
            for task in (mutation["expected"] if mutation else TASKS):
                report = score(candidate, task)
                task_results[task] = compact(report)
                if name in {"manual", "models"}:
                    assert report["full_task_success"], (name, task, compact(report))
                    assert score(candidate, task) == report, (name, task, "Irreproducible evidence")
                elif name == "starter":
                    assert report["TCPR"]["passed"] == 1 and not report["full_task_success"]
                    assert next(c for c in report["cases"] if c["status"] == "pass")["id"].endswith("-health")
                else:
                    cases = {case["id"]: case for case in report["cases"]}
                    assert report["outcome"] == mutation.get("outcome", "scored"), (name, task, compact(report))
                    assert not report["full_task_success"], (name, task)
                    for cid, expected in mutation["expected"][task].items():
                        assert cases[cid]["status"] == expected, (name, task, cid, compact(report))
                    if name == "forget_on_restart":
                        restart = next(c for c in report["cases"] if c["id"].endswith("-restart"))
                        assert [c["status"] for c in restart["checkpoints"]] == ["pass", "fail", "blocked", "blocked"]
                    if name in {"missing_message_route", "always_error"}:
                        for case in cases.values():
                            if case["checkpoints"][0]["step"]["expect"] in REJECTIONS:
                                assert case["status"] != "pass"
        with patch("functional_evaluation.v2.score.seed", side_effect=OSError("synthetic fixture disk error")):
            infrastructure = score(root / "manual", "create_channel")
        with patch("functional_evaluation.v2.score.application",
                   side_effect=EvaluationIssue("unresolved", "synthetic undiagnosed process timeout")):
            unresolved = score(root / "manual", "create_channel")
        for expected, report in (("infrastructure_failure", infrastructure), ("unresolved", unresolved)):
            assert report["outcome"] == expected and report["RCR"]["rate"] is None
            assert report["TCPR"]["rate"] is None and report["full_task_success"] is None
            assert all(case["status"] == "blocked" for case in report["cases"])
            results[expected] = {"create_channel": compact(report)}
        control = score(root / "manual", "create_channel")
        rates = summarize([control, infrastructure, unresolved])
        assert rates["FTSR"] == {"passed": 1, "total": 2, "rate": 0.5, "upper_bound": 1.0}
        assert rates["mean_RCR"] == rates["mean_TCPR"] == 1.0
    return results


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest():
    repo = ROOT.parents[1]
    files = [
        *(ROOT / "references").glob("*.py"), ROOT / "controls.py", ROOT / "validate.py",
        *(ROOT.parent / name for name in ("requirements.md", "evaluation_protocol.md", "metrics.md")),
        *(STARTER / name for name in ("main.py", "db.py", "requirements.txt")),
    ]
    return {
        "version": VERSION,
        "approval": "pending independent review; not frozen",
        "validation_command": "python -B -m functional_evaluation.v2.validate --check",
        "python": sys.version.split()[0], "sqlite": sqlite3.sqlite_version,
        "dependencies": {name: importlib.metadata.version(name)
                         for name in ("fastapi", "starlette", "pydantic", "httpx", "anyio")},
        "evaluator_sha256": evaluator_hashes(),
        "support_sha256": {p.relative_to(repo).as_posix(): digest(p) for p in sorted(files)},
        "requirements": "../requirements.md",
        "response_policy": {"create_or_post": SUCCESS, "health": HEALTH, "rejections": REJECTIONS,
                            "requires_positive_witness": True},
        "timeouts": {"worker_message_seconds": MESSAGE_SECONDS, "process_exit_seconds": EXIT_SECONDS,
                     "unattributed_timeout_outcome": "unresolved"},
        "fixtures": FIXTURES,
        "tasks": {
            task: {"cases": CASES[task], "requirement_to_cases": requirement_mapping(task),
                   "mandatory_case_count": len(CASES[task]),
                   "mandatory_requirement_count": len(requirement_mapping(task))}
            for task in TASKS
        },
        "metrics": "../metrics.md",
        "mutations": MUTATIONS,
        "validation": validate(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Regenerate and compare to manifest.json")
    mode.add_argument("--output", type=Path, help="Write a new manifest after all controls pass")
    args = parser.parse_args()
    result = manifest()
    encoded = json.dumps(result, indent=2, ensure_ascii=True) + "\n"
    if args.check:
        if json.loads((ROOT / "manifest.json").read_text(encoding="utf-8")) != json.loads(encoded):
            parser.exit(1, "Manifest differs in inputs, runtime, or validation outcomes\n")
    else:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(encoded)
    print(f"Validated {len(result['validation'])} control configurations")


if __name__ == "__main__":
    main()
