"""Verify batching and score joins without contacting a model provider."""

from collections import Counter
import csv
import json
from pathlib import Path
import shutil
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent"))
import batch
import summarize


@pytest.fixture
def project(tmp_path):
    """Create an independent tiny repository for planning and execution tests."""
    root = tmp_path / "project"
    for name in ["agent", "starter_app", "checks/dev", "specs/create_channel", "specs/post_message"]:
        (root / name).mkdir(parents=True, exist_ok=True)
    source = Path(batch.runner.__file__).resolve().parent
    for name in ["run.py", "adapter.py", "windows_env.py"]:
        shutil.copyfile(source / name, root / "agent" / name)
    (root / "starter_app/main.py").write_text("value = 1\n", encoding="utf-8")
    for task, test_file in batch.TEST_FILES.items():
        (root / "checks/dev" / test_file).write_text("# Development check fixture.\n", encoding="utf-8")
        for suffix in batch.INPUT_SUFFIXES.values():
            (root / "specs" / task / f"{task}_{suffix}.md").write_text(f"Implement {task}.\n", encoding="utf-8")
    return root


def arguments(project, *extra):
    """Parse batch arguments against the temporary repository."""
    return batch.parser().parse_args(["--repo-root", str(project), *extra])


def enable_test_credentials(monkeypatch):
    """Set placeholder values only for tests that replace the complete Agent execution."""
    monkeypatch.setenv("AWS_REGION_NAME", "us-east-2")
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "bedrock-" + "api-key-offline-test")


def fake_run_factory(calls, *, complete=True):
    """Return a fake Runner that writes realistic summary fields without executing code."""
    def fake_run(args):
        """Record the supplied fixed budget and create one synthetic test log."""
        calls.append(args)
        run_id = f"offline-{len(calls)}"
        path = args.runs_dir / run_id / "log.json"
        path.parent.mkdir(parents=True)
        log = {
            "run_id": run_id, "task": args.task, "mode": args.mode,
            "status": "submitted" if args.mode == "baseline" else "dev_passed",
            "estimated_cost_usd": 0.4, "cost_accounting_complete": complete,
        }
        path.write_text(json.dumps(log), encoding="utf-8")
        return 0, path
    return fake_run


def test_schedule_is_balanced_and_reproducible(project):
    """Keep one of every condition per repeat and preserve deterministic ordering."""
    args = arguments(project)
    first, second = batch.make_plan(args), batch.make_plan(args)
    assert first["trials"] == second["trials"]
    counts = Counter((row["task"], row["variant"]) for row in first["trials"])
    assert len(counts) == 4 and set(counts.values()) == {3}
    for repeat in range(1, 4):
        assert len([row for row in first["trials"] if row["repeat"] == repeat]) == 4
    assert not (project / "runs").exists()


def test_detailed_is_an_explicit_optional_condition(project):
    """Support Detailed Specs without automatically changing the default comparison."""
    plan = batch.make_plan(arguments(project, "--variants", "baseline", "short", "detailed", "--repeats", "1"))
    assert len(plan["trials"]) == 6
    assert {row["variant"] for row in plan["trials"]} == {"baseline", "short", "detailed"}


def test_frozen_inputs_detect_source_or_spec_edits(project):
    """Reject changed inputs instead of silently mixing conditions in a batch."""
    plan = batch.make_plan(arguments(project))
    trial = plan["trials"][0]
    path = Path(trial["input_path"])
    path.write_text("Updated task.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Task input changed"):
        batch.check_frozen_inputs(plan, trial)


def test_batch_output_cannot_change_the_starter(project):
    """Reject output locations that would add runtime files to the common source."""
    args = arguments(project, "--runs-dir", str(project / "starter_app/output"))
    with pytest.raises(ValueError, match="outside Starter"):
        batch.make_plan(args)


def test_total_budget_stops_without_shrinking_per_run_limits(project, monkeypatch):
    """Stop before another run when the original per-run allowance no longer fits."""
    enable_test_credentials(monkeypatch)
    calls = []
    monkeypatch.setattr(batch.runner, "run", fake_run_factory(calls))
    args = arguments(project, "--tasks", "create_channel", "--repeats", "2", "--total-cost-limit", "0.8")
    code, path = batch.execute_batch(args, batch.make_plan(args))
    state = json.loads(path.read_text(encoding="utf-8"))
    assert code == 1 and state["status"] == "stopped_batch_budget"
    assert len(calls) == state["completed_trials"] == 1
    assert calls[0].cost_limit == 0.5
    assert len(state["trials"]) == 4
    assert (path.parent / state["trials"][0]["log_path"]).is_file()


def test_incomplete_accounting_stops_the_batch(project, monkeypatch):
    """Keep the finished record and stop when trustworthy remaining cost is unknown."""
    enable_test_credentials(monkeypatch)
    calls = []
    monkeypatch.setattr(batch.runner, "run", fake_run_factory(calls, complete=False))
    args = arguments(project)
    code, path = batch.execute_batch(args, batch.make_plan(args))
    state = json.loads(path.read_text(encoding="utf-8"))
    assert code == 1 and state["status"] == "stopped_incomplete_cost_accounting"
    assert len(calls) == 1 and state["trials"][0]["run_id"] == "offline-1"


def test_missing_credentials_prevent_batch_creation(project, monkeypatch):
    """Refuse paid execution before creating any batch when no token is loaded."""
    monkeypatch.delenv("AWS_BEARER_TOKEN_BEDROCK", raising=False)
    args = arguments(project)
    with pytest.raises(ValueError, match="Load a valid Bedrock"):
        batch.execute_batch(args, batch.make_plan(args))
    assert not (project / "runs").exists()


def test_batch_with_real_runner_and_offline_agent(project, monkeypatch):
    """Exercise actual copying, pytest, and logs for both modes without provider access."""
    enable_test_credentials(monkeypatch)
    (project / "checks/dev/test_channels.py").write_text(
        "import main\n\ndef test_value():\n    assert main.value == 2\n", encoding="utf-8"
    )

    def offline_agent(task, workspace, trajectory, *, output=None, **kwargs):
        """Replace only model execution while retaining the real Runner and test process."""
        (workspace / "main.py").write_text("value = 2\n", encoding="utf-8")
        record = {"info": {"exit_status": "Submitted", "model_stats": {"instance_cost": 0.002, "api_calls": 1}}}
        trajectory.write_text(json.dumps(record), encoding="utf-8")
        if output is not None:
            output.write_text("Offline Agent fixture; no provider calls.\n", encoding="utf-8")
        return 0

    monkeypatch.setattr(batch.runner, "run_agent", offline_agent)
    args = arguments(project, "--tasks", "create_channel", "--repeats", "1")
    code, path = batch.execute_batch(args, batch.make_plan(args))
    state = json.loads(path.read_text(encoding="utf-8"))
    assert code == 0 and state["status"] == "completed" and state["completed_trials"] == 2, state
    for trial in state["trials"]:
        log_path = path.parent / trial["log_path"]
        log = json.loads(log_path.read_text(encoding="utf-8"))
        assert log["starter_sha256"] == state["starter_sha256"]
        assert (log_path.parent / "workspace/main.py").read_text(encoding="utf-8").strip() == "value = 2"
        assert (log_path.parent / "workspace/checks/dev").exists() == (trial["mode"] == "structured")
        assert log["status"] == ("submitted" if trial["mode"] == "baseline" else "dev_passed")


def write_log(root, run_id, **extra):
    """Write a minimal run log for export and duplicate-detection tests."""
    path = root / run_id / "log.json"
    path.parent.mkdir(parents=True)
    log = {
        "run_id": run_id, "task": "create_channel", "mode": "baseline",
        "status": "submitted", "model_calls": 4, "estimated_cost_usd": 0.01,
    }
    log.update(extra)
    path.write_text(json.dumps(log), encoding="utf-8")
    return path


def test_summary_excludes_demo_and_keeps_scores_separate(tmp_path):
    """Join only supplied independent scores and leave all other scores pending."""
    logs = tmp_path / "runs"
    write_log(logs, "first")
    write_log(logs, "second", status="budget_exhausted")
    write_log(logs, "demo", benchmark_eligible=False, run_kind="controlled_repair_demo")
    scores = tmp_path / "scores.csv"
    scores.write_text("run_id,passed,total\nfirst,2,3\n", encoding="utf-8")
    output = tmp_path / "metrics.csv"
    args = summarize.parser().parse_args(["--runs-dir", str(logs), "--scores", str(scores), "--output", str(output)])
    assert summarize.summarize(args) == (2, 1)
    with output.open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["run_id"]: row for row in csv.DictReader(stream)}
    assert rows["first"]["independent_passed"] == "2"
    assert rows["second"]["independent_status"] == "pending"
    assert rows["second"]["independent_passed"] == ""
    assert rows["second"]["status"] == "budget_exhausted"


@pytest.mark.parametrize("body", ["first,4,3\n", "first,1,0\n", "first,1,\n", "first,1,2\nfirst,1,2\n"])
def test_invalid_independent_scores_are_rejected(tmp_path, body):
    """Reject impossible, partial, and duplicate scores instead of producing a result table."""
    path = tmp_path / "scores.csv"
    path.write_text("run_id,passed,total\n" + body, encoding="utf-8")
    with pytest.raises(ValueError):
        summarize.load_scores(path)


def test_conflicting_duplicate_logs_are_rejected(tmp_path):
    """Reject different evidence copies sharing one run ID."""
    first = write_log(tmp_path / "one", "same")
    second = write_log(tmp_path / "two", "same", model_calls=99)
    args = summarize.parser().parse_args(["--runs-dir", str(first.parents[1]), str(second.parents[1]), "--output", str(tmp_path / "out.csv")])
    with pytest.raises(ValueError, match="Conflicting log copies"):
        summarize.summarize(args)


def test_batch_summary_preserves_variant_and_repeat(tmp_path):
    """Read portable batch paths and preserve the exact selected Spec condition."""
    root = tmp_path / "batch"
    path = write_log(root / "runs", "generated", mode="structured")
    manifest = root / "batch.json"
    manifest.write_text(json.dumps({"trials": [{"run_id": "generated", "log_path": path.relative_to(root).as_posix(), "variant": "detailed", "repeat": 2}]}), encoding="utf-8")
    output = tmp_path / "out.csv"
    args = summarize.parser().parse_args(["--batch", str(manifest), "--output", str(output)])
    assert summarize.summarize(args) == (1, 0)
    with output.open(encoding="utf-8-sig", newline="") as stream:
        row = next(csv.DictReader(stream))
    assert row["variant"] == "detailed" and row["repeat"] == "2"
