"""Score one trusted saved candidate without calling the Agent or a provider."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from .adapter import EvaluationIssue, application
from .oracle import invariants, observe, probe_transition, seed, transition
from .scenarios import CASES, FIXTURES, ROUTE_PROBES, TASKS, requirement_mapping


VERSION = "functional-v2-draft.2"
ROOT = Path(__file__).resolve().parent
PRIORITY = ("infrastructure_failure", "unresolved", "candidate_failure", "scored")


def evaluator_hashes():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(ROOT.glob("*.py")) if p.name not in {"validate.py", "test_v2.py"}}


def ignored(directory, names):
    skipped = shutil.ignore_patterns(
        ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".env", ".env.*",
        "runs", "checks", "evaluation", "functional_evaluation", "*.sqlite*", "*.db", "*.db-*",
    )(directory, names)
    for name in set(names) - set(skipped):
        path = Path(directory) / name
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise EvaluationIssue("unresolved", "Candidate contains an unsupported filesystem entry")
    return skipped


def checkpoint(step, status, reason):
    return {"step": step, "status": status, "reasons": [reason], "integrity": None}


def run_case(source, case, witnesses=None):
    steps = case["steps"]
    category = "scored"
    fixture = FIXTURES[case["fixture"]]
    records = []
    failure = None
    try:
        with TemporaryDirectory(prefix="slack-v2-") as directory, ExitStack() as stack:
            root = Path(directory)
            candidate = root / "candidate"
            shutil.copytree(source, candidate, ignore=ignored)
            database = root / "state.sqlite3"
            call = stack.enter_context(application(candidate, database))
            if observe(database) != {"channels": [], "messages": []}:
                raise EvaluationIssue("candidate_failure", "Candidate did not start with empty business tables")
            seed(database, fixture)
            previous = observe(database)
            if previous != fixture:
                raise EvaluationIssue("unresolved", "Committed state differs from the evaluator fixture")
            for step in steps:
                before = observe(database)
                if before != previous:
                    records.append({**checkpoint(step, "fail", "State changed between checkpoints"),
                                    "before": before, "expected": previous,
                                    "integrity": bool(invariants(before))})
                    break
                if step["expect"] == "restart":
                    stack.close()
                    call = stack.enter_context(application(candidate, database))
                    after = observe(database)
                    intact = bool(invariants(after))
                    verdict = {"status": "pass" if before == after and intact else "fail",
                               "reasons": [] if before == after and intact else
                               ["State or invariants changed during a fresh process restart"],
                               "expected": before, "integrity": intact}
                    response = None
                else:
                    request = step["request"]
                    route = (request["method"], request["url"])
                    response = call(**request)
                    after = observe(database)
                    if witnesses is None:
                        verdict = probe_transition(step, before, response, after)
                    else:
                        probe = witnesses.get(route)
                        verdict = transition(step, before, response, after,
                                             probe is not None and probe["status"] == "pass")
                        if (verdict["status"] == "blocked" and probe
                                and probe["category"] in {"infrastructure_failure", "unresolved"}):
                            category = probe["category"]
                            failure = f"Route probe unavailable: {probe['issue']}"
                records.append({"step": step, "before": before, "response": response,
                                "after": after, **verdict})
                if verdict["status"] != "pass":
                    break
                previous = after
    except EvaluationIssue as exc:
        category, failure = exc.category, str(exc)
    except OSError as exc:
        category, failure = "infrastructure_failure", str(exc)
    if failure and len(records) < len(steps):
        records.append(checkpoint(steps[len(records)],
                                  "fail" if category == "candidate_failure" else "blocked", failure))
    records.extend(checkpoint(step, "blocked", "An earlier checkpoint did not pass")
                   for step in steps[len(records):])
    statuses = {record["status"] for record in records}
    status = ("pass" if statuses == {"pass"} and failure is None else
              "fail" if "fail" in statuses or category == "candidate_failure" else "blocked")
    return {"id": case["id"], "fixture": case["fixture"], "status": status,
            "category": category, "issue": failure, "checkpoints": records}


def score(candidate, task):
    if not candidate.is_dir():
        raise ValueError("Candidate directory does not exist")
    if candidate.is_symlink():
        raise ValueError("Candidate directory must not be a symbolic link")
    probes = []
    source_hash = None
    try:
        with TemporaryDirectory(prefix="slack-v2-snapshot-") as temporary:
            snapshot = Path(temporary) / "source"
            shutil.copytree(candidate, snapshot, ignore=ignored)
            inventory = {
                path.relative_to(snapshot).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in sorted(snapshot.rglob("*")) if path.is_file()
            }
            source_hash = hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()
            probe = ROUTE_PROBES[task]
            request = probe["steps"][0]["request"]
            evidence = run_case(snapshot, probe)
            probes.append(evidence)
            witnesses = {(request["method"], request["url"]): evidence}
            cases = [run_case(snapshot, case, witnesses) for case in CASES[task]]
    except (OSError, EvaluationIssue) as exc:
        category = exc.category if isinstance(exc, EvaluationIssue) else "infrastructure_failure"
        cases = [{"id": case["id"], "fixture": case["fixture"], "status": "blocked",
                  "category": category, "issue": str(exc),
                  "checkpoints": [checkpoint(step, "blocked", "Could not snapshot candidate")
                                  for step in case["steps"]]}
                 for case in CASES[task]]
    category = min((case["category"] for case in cases), key=PRIORITY.index)
    known_failure = any(case["status"] == "fail" for case in cases)
    partial_available = category in {"scored", "candidate_failure"}
    if known_failure and not partial_available:
        # A separate evaluation problem cannot erase a confirmed candidate failure.
        category = "candidate_failure"
    by_id = {case["id"]: case for case in cases}
    requirements = {}
    for rid, ids in requirement_mapping(task).items():
        if rid == "SYS-02":
            evidence = [step["integrity"] for cid in ids for step in by_id[cid]["checkpoints"]]
            status = "fail" if False in evidence else "blocked" if None in evidence else "pass"
        else:
            statuses = {by_id[cid]["status"] for cid in ids}
            status = "fail" if "fail" in statuses else "blocked" if "blocked" in statuses else "pass"
        requirements[rid] = {"status": status, "cases": ids}
    cases_pass = sum(case["status"] == "pass" for case in cases)
    req_pass = sum(req["status"] == "pass" for req in requirements.values())

    def rate(passed, total):
        return {"passed": passed if partial_available else None, "total": total,
                "rate": passed / total if partial_available else None}

    full = (cases_pass == len(cases) and req_pass == len(requirements)
            if partial_available else False if known_failure else None)
    return {"version": VERSION, "evaluator_sha256": evaluator_hashes(), "task": task,
            "candidate_sha256": source_hash, "outcome": category, "full_task_success": full,
            "RCR": rate(req_pass, len(requirements)), "TCPR": rate(cases_pass, len(cases)),
            "requirements": requirements, "route_probes": probes, "cases": cases}


def summarize(runs):
    keys = ("version", "task", "evaluator_sha256")
    if not runs or any(any(run[key] != runs[0][key] for key in keys) for run in runs):
        raise ValueError("Supply one or more results from the same task and evaluator")
    eligible = [run for run in runs if run["outcome"] != "infrastructure_failure"]
    scored = [run for run in eligible if run["RCR"]["rate"] is not None]
    full = sum(run["full_task_success"] is True for run in eligible)
    unresolved = sum(run["full_task_success"] is None for run in eligible)
    return {
        "attempts": len(runs), "eligible": len(eligible), "scored": len(scored),
        "infrastructure_exclusions": len(runs) - len(eligible), "unresolved": unresolved,
        "FTSR": {"passed": full, "total": len(eligible),
                 "rate": full / len(eligible) if eligible else None,
                 "upper_bound": (full + unresolved) / len(eligible) if eligible else None},
        **{f"mean_{key}": (sum(run[key]["rate"] for run in scored) / len(scored) if scored else None)
           for key in ("RCR", "TCPR")},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--candidate", type=Path)
    source.add_argument("--summarize", type=Path, nargs="+")
    parser.add_argument("--task", choices=TASKS)
    parser.add_argument("--run-log", type=Path, help="Optional Runner metadata for provenance only")
    parser.add_argument("--output", type=Path, help="Write a new JSON file instead of stdout")
    args = parser.parse_args()
    if bool(args.candidate) != bool(args.task) or (args.run_log and not args.candidate):
        parser.error("--candidate requires --task; --task and --run-log apply only to candidates")
    try:
        if args.output and args.output.exists():
            raise FileExistsError(args.output)
        if args.candidate:
            report = score(args.candidate.absolute(), args.task)
            if args.run_log:
                log = json.loads(args.run_log.read_text(encoding="utf-8"))
                report["runner_metadata"] = {
                    key: log[key] for key in ("run_id", "task", "mode", "status", "elapsed_sec",
                                              "model_calls", "estimated_cost_usd", "retries")
                    if key in log
                }
        else:
            report = summarize([json.loads(path.read_text(encoding="utf-8")) for path in args.summarize])
        payload = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(payload)
        else:
            print(payload, end="")
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Evaluation failed to produce a report: {exc}\n")


if __name__ == "__main__":
    main()
