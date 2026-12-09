"""Exercise scheduling and candidate snapshots with a synthetic offline Agent."""

from collections import Counter
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from agent import batch


ROOT = Path(__file__).resolve().parents[2]
MANUAL = ROOT / "functional_evaluation/v2/references/manual.py"
LIFECYCLE = Path(__file__).with_name("reference.py")


def args(*extra):
    return batch.parser().parse_args(["--tasks", "lifecycle", "--variants", "baseline", "detailed", *extra])


def test_lifecycle_plan():
    first = batch.make_plan(args("--repeats", "5", "--order-seed", "42"))
    assert first == batch.make_plan(args("--repeats", "5", "--order-seed", "42"))
    assert Counter((item["repeat"], item["mode"]) for item in first["trials"]) == {
        (repeat, mode): 1 for repeat in range(1, 6) for mode in ("baseline", "structured")
    }
    assert Path(first["starter"]).name == "starter_lifecycle"
    assert Path(first["checks"]).name == "integrated"
    assert first["capture_snapshots"]
    with pytest.raises(ValueError, match="separate balanced"):
        batch.make_plan(batch.parser().parse_args(["--tasks", "lifecycle"]))


def test_snapshot_boundaries_with_real_runner(tmp_path, monkeypatch):
    monkeypatch.setenv("AWS_REGION_NAME", "us-east-2")
    monkeypatch.setenv("AWS_BEARER_TOKEN_BEDROCK", "bedrock-" + "api-key-offline-fixture")
    monkeypatch.delenv("SLACK_DB_PATH", raising=False)
    submitted = MANUAL.read_text(encoding="utf-8") + "\n" + LIFECYCLE.read_text(encoding="utf-8")
    prompts = []

    def simulated_agent(task, workspace, trajectory, **options):
        prompts.append(task)
        assert options["protected"]
        assert not (workspace / "functional_evaluation").exists()
        assert not (workspace / "tests").exists()
        detailed = (workspace / "checks/dev/test_lifecycle.py").is_file()
        repair = trajectory.name == "agent-1.json"
        if not detailed or repair:
            (workspace / "main.py").write_text(submitted, encoding="utf-8")
        (workspace / "scratch.sqlite3").touch()
        trajectory.write_text(json.dumps({"info": {
            "exit_status": "Submitted", "model_stats": {"instance_cost": 0.01, "api_calls": 1},
        }}), encoding="utf-8")
        return 0

    monkeypatch.setattr(batch.runner, "run_agent", simulated_agent)
    argv = args("--pilot", "--repeats", "1", "--runs-dir", str(tmp_path))
    code, manifest = batch.execute_batch(argv, batch.make_plan(argv))
    assert code == 0
    assert len(prompts) == 3 and sum("Observed test output" in text for text in prompts) == 1
    repair_prompt = next(text for text in prompts if "Observed test output" in text)
    assert "expected HTTP" in repair_prompt and "got 501" in repair_prompt
    assert "edit-wrong-channel" in repair_prompt and "delete-wrong-channel" in repair_prompt
    state = json.loads(manifest.read_text())
    assert state["batch_kind"] == "pilot" and not state["benchmark_eligible"]
    for trial in state["trials"]:
        log_path = manifest.parent / trial["log_path"]
        record = json.loads(log_path.read_text())
        detailed = trial["mode"] == "structured"
        assert record["run_kind"] == "pilot" and not record["benchmark_eligible"]
        assert record["status"] == ("dev_passed" if detailed else "submitted")
        snapshots = record["snapshots"]
        assert [entry["stage"] for entry in snapshots] == (
            ["initial", "repair-1", "final"] if detailed else ["initial", "final"]
        )
        assert snapshots[-2]["source_sha256"] == snapshots[-1]["source_sha256"]
        for entry in snapshots:
            archive = log_path.parent / entry["path"]
            assert hashlib.sha256(archive.read_bytes()).hexdigest() == entry["archive_sha256"]
            with ZipFile(archive) as source:
                assert not any(name.startswith("checks/") for name in source.namelist())
                assert "scratch.sqlite3" not in source.namelist()
                content = source.read("main.py").decode()
                if detailed and entry["stage"] == "initial":
                    assert "Not implemented" in content
                else:
                    assert content == submitted


def test_integrated_copies_only_public_inputs(tmp_path):
    from agent.protected_env import CHECK_FILES, STARTER_FILES, check_inputs
    import shutil

    for source, allowed in [(ROOT / "starter_lifecycle", STARTER_FILES),
                            (ROOT / "checks/integrated", CHECK_FILES)]:
        copied = tmp_path / source.name
        shutil.copytree(source, copied)
        check_inputs(copied, allowed)
        (copied / "heldout.json").write_text("{}")
        with pytest.raises(ValueError, match="Unexpected file"):
            check_inputs(copied, allowed)
