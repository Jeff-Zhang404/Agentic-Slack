"""Demonstrate real pytest feedback and model repair using a declared seed fault."""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


SEED_RUN = "20261124T000111Z-a4fe8890ebec"
CORRECT = 'raise HTTPException(status_code=409, detail="Duplicate name")'
FAULTY = 'raise HTTPException(status_code=400, detail="Duplicate name")'
FAILING_TEST = "test_duplicate_name_is_rejected_without_writes"


def parser() -> argparse.ArgumentParser:
    """Define safe preflight defaults and an explicit option for paid model repair."""
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    result.add_argument("--runs-dir", type=Path)
    result.add_argument("--live", action="store_true", help="Call MiniMax to repair the seed after pytest fails")
    result.add_argument("--timeout", type=float, default=300)
    result.add_argument("--cost-limit", type=float, default=0.25, help="Estimated USD threshold, shared across repair sessions")
    result.add_argument("--max-calls", type=int, default=20)
    return result


def load_runner(repository: Path):
    """Load the repository's existing Runner without changing its source code."""
    agent_directory = repository / "agent"
    sys.path.insert(0, str(agent_directory))
    spec = importlib.util.spec_from_file_location("controlled_demo_runner", agent_directory / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_seed(source: Path, destination: Path, runner) -> str:
    """Copy an archived candidate and change only its duplicate-name status code."""
    shutil.copytree(source, destination, ignore=runner.ignore_files)
    path = destination / "main.py"
    text = path.read_text(encoding="utf-8")
    if text.count(CORRECT) != 1:
        raise ValueError("The archived seed no longer contains the expected duplicate-name handler")
    path.write_text(text.replace(CORRECT, FAULTY, 1), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scripted_submission(task, workspace, trajectory, *, output=None, **kwargs) -> int:
    """Submit the declared seed without a model call or any additional code edits."""
    record = {
        "trajectory_format": "controlled-seed-submission-not-a-model-trajectory",
        "info": {
            "exit_status": "Submitted",
            "model_stats": {"instance_cost": 0.0, "api_calls": 0},
            "submission_kind": "scripted_seed",
        },
        "messages": [],
        "note": "Controlled faulty candidate submitted by the demo harness; no model generated this initial failure.",
    }
    trajectory.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    if output is not None:
        output.write_text(record["note"] + "\n", encoding="utf-8")
    return 0


def build_proof(log_path: Path, seed_hash: str, live: bool) -> dict:
    """Verify initial failure, feedback delivery, code changes, and final test success."""
    log = json.loads(log_path.read_text(encoding="utf-8"))
    attempts = log.get("attempts", [])
    first = attempts[0] if attempts else {}
    first_output = log_path.parent / first.get("check_stdout", "missing-check-output")
    diagnostic = first_output.read_text(encoding="utf-8", errors="replace") if first_output.is_file() else ""
    initial_failure = first.get("check_exit_code") == 1 and FAILING_TEST in diagnostic
    feedback_verified = False
    for attempt in attempts[1:]:
        path = log_path.parent / attempt["trajectory"]
        if not path.is_file():
            continue
        trajectory = json.loads(path.read_text(encoding="utf-8"))
        messages = json.dumps(trajectory.get("messages", []), ensure_ascii=False)
        if "Observed test output:" in messages and FAILING_TEST in messages:
            feedback_verified = True
    final_source = log_path.parent / "workspace/main.py"
    changed = final_source.is_file() and hashlib.sha256(final_source.read_bytes()).hexdigest() != seed_hash
    final_pass = len(attempts) > 1 and attempts[-1].get("check_exit_code") == 0 and log["status"] == "dev_passed"
    calls = log.get("model_calls", 0)
    return {
        "run_id": log["run_id"],
        "purpose": "controlled repair demonstration; excluded from benchmark comparisons",
        "initial_submission": "scripted faulty seed, not a model-generated failure",
        "live_requested": live,
        "initial_pytest_failure_verified": initial_failure,
        "failure_feedback_in_model_trajectory": feedback_verified,
        "implementation_changed": changed,
        "final_pytest_passed": final_pass,
        "model_calls": calls,
        "estimated_cost_usd": log.get("estimated_cost_usd", 0),
        "repair_verified": bool(live and initial_failure and feedback_verified and changed and final_pass and calls > 0),
    }


def run_demo(args: argparse.Namespace) -> tuple[int, Path, dict]:
    """Exercise the actual Runner; replace only its initial Agent submission with a seed."""
    repository = args.repo_root.resolve(strict=True)
    source = repository / "artifacts/integration_2026-11-23" / SEED_RUN / "workspace"
    if not (source / "main.py").is_file():
        raise ValueError("Pull the shared integration artifacts before starting this demo")
    if args.live:
        token = os.getenv("AWS_BEARER_TOKEN_BEDROCK", "").strip()
        if not token.startswith("bedrock-api-key-") or any(ord(char) < 33 or ord(char) > 126 for char in token):
            raise ValueError("Load a valid Bedrock API key in this terminal before using --live")
        if os.getenv("AWS_REGION_NAME") != "us-east-2":
            raise ValueError("Set AWS_REGION_NAME to us-east-2 before using --live")
    runner = load_runner(repository)
    runs_dir = args.runs_dir or repository / "runs/repair_demo"
    original_agent = runner.run_agent
    original_save = runner.save_log
    invocation = 0

    def dispatch_agent(*positional, **keyword):
        """Use the scripted seed once, then call the unchanged live Agent adapter."""
        nonlocal invocation
        invocation += 1
        if invocation == 1:
            return scripted_submission(*positional, **keyword)
        if not args.live:
            raise RuntimeError("Offline preflight must never request a model call")
        return original_agent(*positional, **keyword)

    def save_demo_log(path, log):
        """Mark every saved state as a controlled demonstration rather than a benchmark."""
        log["run_kind"] = "controlled_repair_demo" if args.live else "repair_demo_preflight"
        log["benchmark_eligible"] = False
        log["initial_submission_kind"] = "scripted_seed"
        log["demo_source_run_id"] = SEED_RUN
        log["demo_input_and_checks"] = "frozen archived snapshot"
        log["demo_fault"] = "Duplicate channel names return 400 instead of 409"
        for index, attempt in enumerate(log.get("attempts", [])):
            attempt["agent_kind"] = "scripted_seed" if index == 0 else "live_model"
        original_save(path, log)

    with TemporaryDirectory(prefix="agentic-slack-repair-seed-") as temporary:
        seed = Path(temporary) / "starter"
        seed_hash = make_seed(source, seed, runner)
        arguments = runner.parser().parse_args([
            "--task", "repair_demo_create_channel", "--mode", "structured",
            "--starter", str(seed),
            "--input", str(source.parent / "input.md"),
            "--checks", str(source / "checks/dev"), "--test-file", "test_channels.py",
            "--runs-dir", str(runs_dir), "--timeout", str(args.timeout),
            "--cost-limit", str(args.cost_limit), "--max-calls", str(args.max_calls),
            "--max-repairs", "2" if args.live else "0",
        ])
        runner.run_agent, runner.save_log = dispatch_agent, save_demo_log
        try:
            _, log_path = runner.run(arguments)
        finally:
            runner.run_agent, runner.save_log = original_agent, original_save
        runner.write_diff(runner.snapshot(source), runner.snapshot(seed), log_path.parent / "seed_fault.diff")
    proof = build_proof(log_path, seed_hash, args.live)
    (log_path.parent / "proof.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    if args.live:
        return (0 if proof["repair_verified"] else 1), log_path, proof
    expected = proof["initial_pytest_failure_verified"] and proof["model_calls"] == 0
    return (0 if expected else 1), log_path, proof


def main() -> int:
    """Run an offline preflight by default, or an explicitly requested live repair."""
    args = parser().parse_args()
    try:
        code, log_path, proof = run_demo(args)
    except (OSError, ValueError, ImportError) as error:
        print(f"Demo setup failed: {error}", file=sys.stderr)
        return 2
    if args.live:
        print("Status: repair_verified" if code == 0 else "Status: repair_not_verified")
    else:
        print("Status: preflight_verified" if code == 0 else "Status: preflight_failed")
        print("Initial pytest failure is expected. No model calls were made.")
    print(f"Log: {log_path}\nProof: {log_path.parent / 'proof.json'}")
    print(f"Model calls: {proof['model_calls']}; estimated USD: {proof['estimated_cost_usd']:.6f}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
