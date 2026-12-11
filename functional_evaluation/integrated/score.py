"""Independent V2-style scoring for the integrated lifecycle task."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from ..v2.adapter import EvaluationIssue, application
from ..v2.oracle import SUCCESS, identifier, invariants, observe, probe_transition, seed, transition
from ..v2.scenarios import invalid_cases
from ..v2.score import PRIORITY, ignored, summarize


VERSION = "integrated-v2-review.2"
TASK = "lifecycle"
ROOT = Path(__file__).resolve().parent
FIXTURE = {"channels": [(17, "Intake"), (62, "Sentinel")],
           "messages": [(31, 17, "Original"), (41, 62, "Keep this")]}
MISSING = {"channels": [(62, "Sentinel")], "messages": [(41, 62, "Keep this")]}
NO_MESSAGE = {**FIXTURE, "messages": MISSING["messages"]}
WRONG_PARENT = {**FIXTURE, "messages": [(31, 62, "Other channel"), (41, 62, "Keep this")]}
UPDATE_SUCCESS = {200, 204}
OPERATIONS = ("create", "rename", "post", "edit", "delete")
TEXT = "  Meeting café ☕\nKeep this line\t "


def request(operation, *, channel=17, message=31, value=None, expect=None):
    channel_path = f"/channels/{channel}"
    method, url = {
        "create": ("POST", "/channels"),
        "rename": ("PATCH", channel_path),
        "post": ("POST", f"{channel_path}/messages"),
        "edit": ("PATCH", f"{channel_path}/messages/{message}"),
        "delete": ("DELETE", f"{channel_path}/messages/{message}"),
        "health": ("GET", "/health"),
    }[operation]
    call = {"method": method, "url": url}
    if value is not None:
        call["json"] = {"name" if operation in {"create", "rename"} else "content": value}
    return {"expect": expect or operation, "channel": channel, "message": message, "request": call}


PROBES = {operation: request(operation, value=None if operation == "delete" else "Ordinary value")
          for operation in OPERATIONS}
# Each tuple identifies the independent requirement, fixture and requested transition.
CASES = {
    "create": ("LC-01", FIXTURE, request("create", value="New channel")),
    "create-duplicate": ("LC-01", FIXTURE, request("create", value="Intake", expect="duplicate")),
    "rename": ("LC-02", FIXTURE, request("rename", value="New name")),
    "rename-duplicate": ("LC-02", FIXTURE, request("rename", value="Sentinel", expect="duplicate")),
    "rename-missing": ("LC-02", MISSING, request("rename", value="New name", expect="absent")),
    "post": ("LC-03", FIXTURE, request("post", value=TEXT)),
    "post-missing": ("LC-03", MISSING, request("post", value="Valid text", expect="absent")),
    "edit": ("LC-04", FIXTURE, request("edit", value=TEXT)),
    "edit-missing": ("LC-04", MISSING, request("edit", value="Valid text", expect="absent")),
    "edit-wrong-parent": ("LC-04", WRONG_PARENT, request("edit", value="Valid text", expect="absent")),
    "delete": ("LC-05", FIXTURE, request("delete")),
    "delete-missing": ("LC-05", MISSING, request("delete", expect="absent")),
    "delete-wrong-parent": ("LC-05", WRONG_PARENT, request("delete", expect="absent")),
    "health": ("LC-06", FIXTURE, request("health")),
}


for operation, rid in zip(("create", "rename", "post", "edit"), ("LC-01", "LC-02", "LC-03", "LC-04")):
    invalid = request(operation, expect="invalid")
    field = "name" if operation in {"create", "rename"} else "content"
    for entry in invalid_cases(operation, invalid["request"]["url"], field):
        payload = entry["steps"][0]["request"]
        CASES[entry["id"]] = (rid, FIXTURE, {**invalid, "request": {
            **payload, "method": invalid["request"]["method"],
        }})
    CASES[f"{operation}-invalid-empty"] = (rid, FIXTURE, request(operation, value="", expect="invalid"))
for operation, rid in (("edit", "LC-04"), ("delete", "LC-05")):
    CASES[f"{operation}-missing-message"] = (
        rid, NO_MESSAGE, request(operation, value="Valid text" if operation == "edit" else None,
                                 expect="absent"),
    )


def probe_operation(step, before, response, after):
    operation = step["expect"]
    if operation in {"create", "post"}:
        return probe_transition(step, before, response, after)
    channel, mid = step["channel"], step["message"]
    if operation == "rename":
        row = (channel, step["request"]["json"]["name"])
        effected = row in after["channels"] and row not in before["channels"]
    elif operation == "edit":
        row = (mid, channel, step["request"]["json"]["content"])
        effected = row in after["messages"] and row not in before["messages"]
    else:
        effected = not any(row[0] == mid for row in after["messages"])
    passed = response["status"] in UPDATE_SUCCESS and effected
    return {"status": "pass" if passed else "fail", "integrity": bool(invariants(after)),
            "reasons": [] if passed else ["An ordinary request did not demonstrate the operation"]}


def changed(step, before, response, after, probe):
    outcome, channel, mid = (step[key] for key in ("expect", "channel", "message"))
    if outcome not in {"rename", "edit", "delete"}:
        route = (step["request"]["method"], step["request"]["url"])
        return transition(step, before, response, after, route in probe)
    expected = {key: rows.copy() for key, rows in before.items()}
    if outcome == "rename":
        name = step["request"]["json"]["name"]
        expected["channels"] = [(cid, name if cid == channel else n) for cid, n in before["channels"]]
        representation = {"id": channel, "name": name}
    else:
        text = step["request"].get("json", {}).get("content")
        expected["messages"] = [
            (rid, cid, text if rid == mid else content)
            for rid, cid, content in before["messages"] if outcome != "delete" or rid != mid
        ]
        representation = {"id": mid, "channel_id": channel}
        if outcome == "edit":
            representation["content"] = text
    reasons = []
    if response["status"] not in UPDATE_SUCCESS:
        reasons.append("Expected a completed update or deletion")
    body = response.get("body")
    if isinstance(body, dict):
        for key, value in representation.items():
            actual = body.get(key)
            if key in body and (identifier(actual) if key.endswith("id") else actual) != value:
                reasons.append(f"Returned {key} disagrees with the operation")
    if expected != after:
        reasons.append("Committed state differs from the expected transition or frame")
    intact = bool(invariants(after))
    if not intact:
        reasons.append("Committed state violates integrity")
    return {"status": "fail" if reasons else "pass", "reasons": reasons,
            "integrity": intact, "expected": expected}


def lifecycle(perform, restart):
    channel = identifier(perform(request("create", value="Project room"))["body"]["id"])
    first = identifier(perform(request("post", channel=channel, value="Draft"))["body"]["id"])
    second = identifier(perform(request("post", channel=channel, value="Draft"))["body"]["id"])
    perform(request("rename", channel=channel, value="Release room"))
    perform(request("edit", channel=channel, message=first, value=TEXT))
    perform(request("delete", channel=channel, message=second))
    restart()
    perform(request("health"))
    perform(request("post", channel=channel, value="After restart"))


class StopCase(Exception):
    """A failed transition stops dependent steps in this fixture."""


def run_case(source, fixture, witnesses, *, step=None, lifecycle_case=False, route_probe=False):
    records = []
    outcome = "scored"
    issue = None
    total = 9 if lifecycle_case else 1
    try:
        with TemporaryDirectory(prefix="slack-integrated-") as temporary, ExitStack() as processes:
            root = Path(temporary)
            workspace = root / "candidate"
            shutil.copytree(source, workspace, ignore=ignored)
            database = root / "state.sqlite3"
            call = processes.enter_context(application(workspace, database))
            if observe(database) != {"channels": [], "messages": []}:
                raise EvaluationIssue("candidate_failure", "Expected an empty configured database")
            seed(database, fixture)
            previous = observe(database)
            if previous != fixture:
                raise EvaluationIssue("unresolved", "The evaluator fixture did not persist")

            def perform(operation):
                nonlocal previous
                before = observe(database)
                if before != previous:
                    raise EvaluationIssue("candidate_failure", "State changed between operations")
                response = call(**operation["request"])
                after = observe(database)
                route = (operation["request"]["method"], operation["request"]["url"])
                passed_routes = {key for key, result in witnesses.items() if result["status"] == "pass"}
                verdict = (probe_operation(operation, before, response, after) if route_probe else
                           changed(operation, before, response, after, passed_routes))
                records.append({"step": operation, "before": before, "response": response,
                                "after": after, **verdict})
                if verdict["status"] != "pass":
                    witness = witnesses.get(route, {})
                    if verdict["status"] == "blocked" and witness.get("outcome") in {
                        "infrastructure_failure", "unresolved"
                    }:
                        raise EvaluationIssue(witness["outcome"], "Independent route probe unavailable")
                    raise StopCase()
                previous = after
                return response

            def restart():
                nonlocal call, previous
                processes.close()
                call = processes.enter_context(application(workspace, database))
                after = observe(database)
                intact = bool(invariants(after))
                ok = intact and after == previous
                records.append({"step": {"expect": "restart"}, "before": previous, "after": after,
                                "expected": previous, "status": "pass" if ok else "fail",
                                "integrity": intact,
                                "reasons": [] if ok else ["Committed state changed after restart"]})
                if not ok:
                    raise StopCase()
                previous = after

            if lifecycle_case:
                lifecycle(perform, restart)
            else:
                perform(step)
    except StopCase:
        pass
    except EvaluationIssue as exc:
        outcome, issue = exc.category, str(exc)
    except OSError as exc:
        outcome, issue = "infrastructure_failure", str(exc)

    if issue and len(records) < total:
        records.append({"step": step if not records else None, "status": "fail" if outcome == "candidate_failure"
                        else "blocked", "integrity": None, "reasons": [issue]})
    records.extend({"status": "blocked", "integrity": None, "reasons": ["Earlier transition did not pass"]}
                   for _ in range(total - len(records)))
    statuses = {record["status"] for record in records}
    status = ("pass" if statuses == {"pass"} and issue is None else
              "fail" if "fail" in statuses or outcome == "candidate_failure" else "blocked")
    return {"status": status, "outcome": outcome, "issue": issue, "checkpoints": records}


def evaluator_hashes():
    files = [Path(__file__), *(ROOT.parent / "v2" / name for name in
                             ("adapter.py", "worker.py", "oracle.py", "scenarios.py", "score.py"))]
    return {p.relative_to(ROOT.parent).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files}


def score(source):
    if not source.is_dir() or source.is_symlink():
        raise ValueError("Supply a candidate directory")
    try:
        with TemporaryDirectory(prefix="slack-integrated-source-") as directory:
            snapshot = Path(directory) / "source"
            shutil.copytree(source, snapshot, ignore=ignored)
            hashes = {file.relative_to(snapshot).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest()
                      for file in sorted(snapshot.rglob("*")) if file.is_file()}
            result = score_snapshot(snapshot)
            result["candidate_sha256"] = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    except (OSError, EvaluationIssue) as exc:
        outcome = exc.category if isinstance(exc, EvaluationIssue) else "infrastructure_failure"
        blocked = {"status": "blocked", "integrity": None, "reasons": [str(exc)]}
        cases = {name: {"status": "blocked", "outcome": outcome, "issue": str(exc),
                        "checkpoints": [blocked] * (9 if name == "lifecycle" else 1)}
                 for name in (*CASES, "lifecycle")}
        result = report(cases, {})
        result["candidate_sha256"] = None
    return result


def score_snapshot(source):
    witnesses = {}
    for step in PROBES.values():
        route = (step["request"]["method"], step["request"]["url"])
        witnesses[route] = run_case(source, FIXTURE, {}, step=step, route_probe=True)
    cases = {name: run_case(source, fixture, witnesses, step=step)
             for name, (_, fixture, step) in CASES.items()}
    cases["lifecycle"] = run_case(source, FIXTURE, witnesses, lifecycle_case=True)
    return report(cases, witnesses)


def report(cases, witnesses):
    requirements = {}
    for name, (rid, _, _) in {**CASES, "lifecycle": ("LC-07", None, None)}.items():
        requirements.setdefault(rid, []).append(cases[name]["status"])
    requirements = {rid: ("fail" if "fail" in states else "blocked" if "blocked" in states else "pass")
                    for rid, states in requirements.items()}
    integrity = [step["integrity"] for case in cases.values() for step in case["checkpoints"]]
    requirements["LC-08"] = "fail" if False in integrity else "blocked" if None in integrity else "pass"
    outcome = min((record["outcome"] for record in cases.values()), key=PRIORITY.index)
    scored = outcome in {"scored", "candidate_failure"}
    known_failure = any(case["status"] == "fail" for case in cases.values())
    if not scored and known_failure:
        outcome = "candidate_failure"

    def rate(passed, total):
        return {"passed": passed if scored else None, "total": total,
                "rate": passed / total if scored else None}

    passes = sum(case["status"] == "pass" for case in cases.values())
    complete = sum(status == "pass" for status in requirements.values())
    return {"version": VERSION, "task": TASK, "evaluator_sha256": evaluator_hashes(), "outcome": outcome,
            "full_task_success": (passes == len(cases) and complete == len(requirements))
            if scored else False if known_failure else None,
            "TCPR": rate(passes, len(cases)), "RCR": rate(complete, len(requirements)),
            "requirements": requirements, "cases": cases,
            "route_probes": {f"{method} {path}": row for (method, path), row in witnesses.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--summarize", nargs="+", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.candidate:
        result = score(args.candidate.absolute())
    else:
        result = summarize([json.loads(path.read_text(encoding="utf-8")) for path in args.summarize])
    payload = json.dumps(result, indent=2, ensure_ascii=True) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    else:
        print(payload, end="")


if __name__ == "__main__":
    main()
