"""Run the held-out evaluator and visible smoke check on disposable controls."""

import importlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from functional_evaluation.integrated.score import CASES, score
from functional_evaluation.v2.adapter import EvaluationIssue


ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "functional_evaluation/v2/references/manual.py"
REFERENCE = Path(__file__).with_name("reference.py")
STARTER = ROOT / "starter_lifecycle"


def candidate(tmp_path, *changes):
    workspace = tmp_path / "candidate"
    shutil.copytree(STARTER, workspace)
    main = MANUAL.read_text(encoding="utf-8") + "\n" + REFERENCE.read_text(encoding="utf-8")
    for old, new in changes:
        assert old in main
        main = main.replace(old, new)
    (workspace / "main.py").write_text(main, encoding="utf-8")
    return workspace


@pytest.mark.parametrize("alternate", [False, True])
def test_references_pass_and_smoke_uses_only_shared_contract(tmp_path, alternate):
    edits = [
        ("status_code=201", "status_code=200"),
        ('raise HTTPException(404)', 'raise HTTPException(410)'),
        ('raise HTTPException(400)', 'raise HTTPException(422)'),
        ('"id": rid', '"id": str(rid)'),
        ('return {"id": id, "name": name}', 'return Response(status_code=204)'),
        ('return {"id": message_id, "channel_id": id, "content": content}',
         'return Response(status_code=204)'),
    ] if alternate else []
    workspace = candidate(tmp_path, *edits)
    result = score(workspace)
    assert result["full_task_success"], [
        (name, case["status"]) for name, case in result["cases"].items() if case["status"] != "pass"
    ]
    assert result["RCR"]["passed"] == 8 and result["TCPR"]["passed"] == 49
    dev = workspace / "checks/dev"
    dev.mkdir(parents=True)
    shutil.copyfile(ROOT / "checks/integrated/test_lifecycle.py", dev / "test_lifecycle.py")
    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    for key in ("PYTHONPATH", "PYTEST_ADDOPTS", "SLACK_DB_PATH"):
        env.pop(key, None)
    subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                    "checks/dev/test_lifecycle.py"], cwd=workspace, env=env, check=True, timeout=30)


def test_starter_only_passes_health():
    result = score(STARTER)
    assert [name for name, case in result["cases"].items() if case["status"] == "pass"] == ["health"]


@pytest.mark.parametrize("old,new,failed,lifecycle_index", [
    ('db.execute("UPDATE channels SET name=? WHERE id=?", (name, id))',
     'pass', "rename", 3),
    ('(content, message_id, id)', '(content.strip(), message_id, id)', "edit", 4),
    ('(message_id, id))', '(41, 62))', "delete-wrong-parent", 5),
    ('    init_db(path)\n    yield', '    init_db(path)\n    with closing(connect(path)) as db, db:\n'
                                   '        db.execute("DELETE FROM messages")\n    yield', None, 6),
])
def test_mutations_detect_first_wrong_transition(tmp_path, old, new, failed, lifecycle_index):
    result = score(candidate(tmp_path, (old, new)))
    assert not result["full_task_success"]
    if failed:
        assert result["cases"][failed]["status"] == "fail"
    checks = result["cases"]["lifecycle"]["checkpoints"]
    assert [check["status"] for check in checks] == (
        ["pass"] * lifecycle_index + ["fail"] + ["blocked"] * (8 - lifecycle_index)
    )


def test_all_declared_invalid_equivalence_classes():
    kinds = {"missing", "null", "number", "boolean", "empty", "blank", "non-object", "malformed"}
    for op, expected_method in (("create", "POST"), ("rename", "PATCH"),
                                ("post", "POST"), ("edit", "PATCH")):
        prefix = f"{op}-invalid-"
        matching = {name.removeprefix(prefix): step for name, (_, _, step) in CASES.items()
                    if name.startswith(prefix)}
        assert matching.keys() == kinds
        assert {step["request"]["method"] for step in matching.values()} == {expected_method}


@pytest.mark.parametrize("category", ["infrastructure_failure", "unresolved", "candidate_failure"])
def test_setup_failure_accounting(monkeypatch, category):
    module = importlib.import_module("functional_evaluation.integrated.score")

    def fail(*args, **kwargs):
        if category == "infrastructure_failure":
            raise OSError("synthetic snapshot I/O failure")
        raise EvaluationIssue(category, "synthetic startup failure")

    monkeypatch.setattr(module.shutil if category == "infrastructure_failure" else module,
                        "copytree" if category == "infrastructure_failure" else "application", fail)
    result = score(STARTER)
    assert result["outcome"] == category
    assert result["TCPR"]["total"] == 49 and result["RCR"]["total"] == 8
    if category == "candidate_failure":
        assert result["full_task_success"] is False and result["TCPR"]["passed"] == 0
    else:
        assert result["full_task_success"] is None and result["TCPR"]["passed"] is None
        assert all(case["status"] == "blocked" for case in result["cases"].values())
