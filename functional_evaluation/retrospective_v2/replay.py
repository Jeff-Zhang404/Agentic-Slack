"""Replay the original formal archive with the approved V2 scorer."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

from functional_evaluation.v2.score import VERSION, evaluator_hashes, score, summarize


REPO = Path(__file__).resolve().parents[2]
BATCH = "20261128T175509Z-dc1d5b372d2a"
ARCHIVE = REPO / "artifacts" / "formal" / BATCH
EVALUATOR = REPO / "functional_evaluation" / "v2" / "manifest.json"
V1 = REPO / "functional_evaluation" / "posthoc_formal_scores.json"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def aggregate(group):
    reports = [row["v2"] for row in group]
    return {
        **summarize(reports),
        "outcomes": dict(Counter(report["outcome"] for report in reports)),
        "cases": dict(Counter(case["status"] for report in reports for case in report["cases"])),
        "checkpoints": dict(Counter(step["status"] for report in reports for case in report["cases"]
                                    for step in case["checkpoints"])),
        "requirements": {
            rid: dict(Counter(report["requirements"][rid]["status"] for report in reports))
            for rid in sorted(reports[0]["requirements"])
        },
    }


def replay():
    manifest, strict_path = ARCHIVE / "continuation.json", ARCHIVE / "heldout" / "scores.csv"
    baseline = read(Path(__file__).with_name("baseline.json"))
    evaluator = read(EVALUATOR)
    if VERSION != baseline["evaluator_version"] or evaluator_hashes() != evaluator["evaluator_sha256"]:
        raise ValueError("Checked-out evaluator does not match approved V2")
    if hashlib.sha256(EVALUATOR.read_bytes()).hexdigest() != baseline["manifest_sha256"]:
        raise ValueError("V2 manifest does not match the approved baseline")
    batch, v1 = read(manifest), read(V1)
    assert batch["batch_id"] == v1["batch_id"] == BATCH and len(batch["trials"]) == 20
    with strict_path.open(newline="", encoding="utf-8") as stream:
        strict = {row["run_id"]: row for row in csv.DictReader(stream)}
    old = {row["run_id"]: row for row in v1["runs"]}
    assert len(strict) == len(old) == 20
    seen, runs = set(), []
    for trial in batch["trials"]:
        rid, task, workflow = (trial[key] for key in ("run_id", "task", "variant"))
        assert rid not in seen and workflow in {"baseline", "detailed"}
        seen.add(rid)
        log_path = (ARCHIVE / trial["log_path"]).resolve(strict=True)
        assert log_path.is_relative_to(ARCHIVE.resolve()) and log_path.parent.name == rid
        log = read(log_path)
        assert (log["run_id"], log["task"], log["mode"]) == (rid, task, trial["mode"])
        prior = old[rid]
        assert (prior["task"], prior["workflow"], prior["repeat"]) == (task, workflow, trial["repeat"])
        original = strict[rid]
        assert prior["original"] == {
            key: (int(original[key]) if original[key] else None) if key in {"passed", "total"} else original[key]
            for key in ("passed", "total", "status", "evaluation_id")
        }
        candidate = log_path.parent / "workspace"
        report = score(candidate, task)
        runs.append({"run_id": rid, "task": task, "workflow": workflow, "repeat": trial["repeat"],
                     "workspace": candidate.relative_to(REPO.resolve()).as_posix(),
                     "strict": prior["original"], "v1": prior["functional"], "v2": report})
        print(rid, report["outcome"], report["RCR"]["passed"], report["TCPR"]["passed"], flush=True)
    assert seen == set(strict) == set(old)
    groups = {}
    for task in ("create_channel", "post_message"):
        groups[task] = {}
        for workflow in ("baseline", "detailed"):
            rows = [row for row in runs if (row["task"], row["workflow"]) == (task, workflow)]
            assert sorted(row["repeat"] for row in rows) == [1, 2, 3, 4, 5]
            groups[task][workflow] = aggregate(rows)
    return {
        "analysis": "retrospective offline evaluation of saved formal candidates",
        "batch_id": BATCH, "baseline": baseline["id"], "evaluator_commit": baseline["commit"],
        "input_sha256": {path.relative_to(REPO).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                         for path in (manifest, strict_path, V1)},
        "groups": groups, "runs": runs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("--output must be a new file")
    result = replay()
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
