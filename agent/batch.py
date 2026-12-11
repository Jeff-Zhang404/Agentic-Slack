"""Preview or execute a balanced sequence of independent task runs."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import re
import sys
from uuid import uuid4

if __package__:
    from . import run as runner
    from .protected_env import CHECK_FILES, STARTER_FILES, check_inputs, redact, TOKEN_ENV
else:
    import run as runner
    from protected_env import CHECK_FILES, STARTER_FILES, check_inputs, redact, TOKEN_ENV


TEST_FILES = {"create_channel": "test_channels.py", "post_message": "test_messages.py"}
INTEGRATED_TASK = "lifecycle"
INTEGRATED_TEST = "test_lifecycle.py"
INPUT_SUFFIXES = {"baseline": "baseline", "short": "short_single-file", "detailed": "detailed_single-file"}
STOP_STATUSES = {"error", "agent_failed", "check_error", "checks_modified", "timeout", "interrupted"}


def parser() -> argparse.ArgumentParser:
    """Define task conditions, repeat counts, fixed per-run limits, and opt-in execution."""
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    result.add_argument("--tasks", nargs="+", choices=[*TEST_FILES, INTEGRATED_TASK], default=list(TEST_FILES))
    result.add_argument("--variants", nargs="+", choices=list(INPUT_SUFFIXES), default=["baseline", "short"])
    result.add_argument("--repeats", type=runner.positive_integer, default=3)
    result.add_argument("--order-seed", type=int, default=42, help="Shuffle run order, not model sampling")
    result.add_argument("--runs-dir", type=Path, help="Batch output root; defaults to runs/batches")
    result.add_argument("--timeout", type=runner.positive_number, default=600)
    result.add_argument("--test-timeout", type=runner.positive_number, default=60)
    result.add_argument("--cost-limit", type=runner.positive_number, default=0.50)
    result.add_argument("--total-cost-limit", type=runner.positive_number, default=3.0)
    result.add_argument("--max-calls", type=runner.positive_integer, default=30)
    result.add_argument("--max-repairs", type=int, choices=[0, 1, 2], default=2)
    result.add_argument("--execute", action="store_true", help="Start paid runs; default only previews the schedule")
    result.add_argument("--pilot", action="store_true", help="Separate two-run lifecycle pilot")
    return result


def text_hash(path: Path) -> str:
    """Hash normalized UTF-8 input text using the existing Runner's convention."""
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip():
        raise ValueError(f"Empty task input: {path}")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_plan(args: argparse.Namespace) -> dict:
    """Validate input paths and create equal condition counts within shuffled repeat blocks."""
    repository = args.repo_root.resolve(strict=True)
    if len(args.tasks) != len(set(args.tasks)) or len(args.variants) != len(set(args.variants)):
        raise ValueError("Tasks and variants must not contain duplicates")
    integrated = INTEGRATED_TASK in args.tasks
    if integrated and (args.tasks != [INTEGRATED_TASK] or set(args.variants) != {"baseline", "detailed"}):
        raise ValueError("Use --tasks lifecycle --variants baseline detailed as a separate balanced batch")
    if args.pilot and (not integrated or args.repeats != 1):
        raise ValueError("--pilot requires the lifecycle task with exactly one repeat")
    starter = repository / ("starter_lifecycle" if integrated else "starter_app")
    checks = repository / ("checks/integrated" if integrated else "checks/dev")
    test_files = {INTEGRATED_TASK: INTEGRATED_TEST} if integrated else TEST_FILES
    if not starter.is_dir():
        raise ValueError(f"Missing Starter directory: {starter.name}")
    if integrated:
        check_inputs(starter, STARTER_FILES)
        check_inputs(checks, CHECK_FILES)
    conditions = []
    for task in args.tasks:
        for variant in args.variants:
            path = repository / "specs" / task / f"{task}_{INPUT_SUFFIXES[variant]}.md"
            fingerprint = text_hash(path)
            if variant != "baseline" and not (checks / test_files[task]).is_file():
                raise ValueError(f"Missing development test for {task}")
            conditions.append({
                "task": task, "variant": variant,
                "mode": "baseline" if variant == "baseline" else "structured",
                "input_path": str(path), "input_sha256": fingerprint,
            })
    schedule = []
    generator = random.Random(args.order_seed)
    for repeat in range(1, args.repeats + 1):
        block = [dict(condition, repeat=repeat, status="pending") for condition in conditions]
        generator.shuffle(block)
        schedule.extend(block)
    default_output = repository / ("runs/lifecycle-pilot" if args.pilot else "runs/batches")
    output_root = (args.runs_dir or default_output).resolve()
    for protected in [starter.resolve(), checks.resolve(), (repository / "specs").resolve()]:
        if output_root == protected or output_root.is_relative_to(protected):
            raise ValueError("Batch output must be outside Starter, Specs, and development checks")
    return {
        "repository": str(repository), "starter": str(starter), "checks": str(checks),
        "output_root": str(output_root), "model": runner.MODEL,
        "region": os.getenv("AWS_REGION_NAME", "us-east-2"),
        "starter_sha256": runner.source_hash(runner.snapshot(starter)),
        "checks_sha256": runner.source_hash(runner.snapshot(checks)) if any(c["mode"] == "structured" for c in conditions) else None,
        "runner_files_sha256": {
            name: hashlib.sha256((repository / "agent" / name).read_bytes()).hexdigest()
            for name in ["run.py", "adapter.py", "windows_env.py"] + (["protected_env.py"] if integrated else [])
        },
        "order_seed": args.order_seed, "repeats": args.repeats,
        "conditions": len(conditions), "trials": schedule,
        "per_run_budget": {
            "timeout_sec": args.timeout, "test_timeout_sec": args.test_timeout,
            "estimated_cost_usd": args.cost_limit, "max_calls": args.max_calls,
            "structured_max_repairs": args.max_repairs, "baseline_max_repairs": 0,
        },
        "total_estimated_cost_limit_usd": args.total_cost_limit,
        **({"capture_snapshots": True, "test_files": test_files, "protected_tools": True} if integrated else {}),
        **({"batch_kind": "pilot", "benchmark_eligible": False} if args.pilot else {}),
    }


def check_frozen_inputs(plan: dict, trial: dict) -> None:
    """Stop execution if the selected input, common source, tests, or Runner changed."""
    if plan.get("protected_tools"):
        check_inputs(Path(plan["starter"]), STARTER_FILES)
        check_inputs(Path(plan["checks"]), CHECK_FILES)
    if text_hash(Path(trial["input_path"])) != trial["input_sha256"]:
        raise ValueError("Task input changed after the batch was planned")
    if runner.source_hash(runner.snapshot(Path(plan["starter"]))) != plan["starter_sha256"]:
        raise ValueError("Starter changed after the batch was planned")
    if plan["checks_sha256"] is not None:
        if runner.source_hash(runner.snapshot(Path(plan["checks"]))) != plan["checks_sha256"]:
            raise ValueError("Development checks changed after the batch was planned")
    for name, expected in plan["runner_files_sha256"].items():
        actual = hashlib.sha256((Path(plan["repository"]) / "agent" / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Runner implementation changed during the batch: {name}")


def execute_batch(args: argparse.Namespace, plan: dict) -> tuple[int, Path]:
    """Execute fresh runs while preserving per-run budgets and recording all outcomes."""
    token = os.getenv("AWS_BEARER_TOKEN_BEDROCK", "")
    if re.fullmatch(r"bedrock-api-key-[\x21-\x7e]+", token) is None:
        raise ValueError("Load a valid Bedrock API key before --execute")
    if plan["region"] != "us-east-2":
        raise ValueError("Set AWS_REGION_NAME to us-east-2 before --execute")
    batch_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12]
    directory = Path(plan["output_root"]) / batch_id
    directory.mkdir(parents=True, exist_ok=False)
    manifest = directory / "batch.json"
    state = dict(plan, batch_id=batch_id, status="running", estimated_cost_usd=0.0, completed_trials=0)
    runner.save_log(manifest, state)
    try:
        for trial in state["trials"]:
            # Stop before a run if its unchanged budget does not fit the remaining batch allowance.
            if state["estimated_cost_usd"] + args.cost_limit > args.total_cost_limit + 1e-9:
                state["status"] = "stopped_batch_budget"
                break
            check_frozen_inputs(state, trial)
            command = [
                "--task", trial["task"], "--mode", trial["mode"],
                "--starter", state["starter"], "--input", trial["input_path"],
                "--runs-dir", str(directory / "runs"), "--timeout", str(args.timeout),
                "--test-timeout", str(args.test_timeout), "--cost-limit", str(args.cost_limit),
                "--max-calls", str(args.max_calls), "--max-repairs", str(args.max_repairs),
            ]
            if state.get("batch_kind") == "pilot":
                command.append("--pilot")
            if state.get("capture_snapshots"):
                command.append("--capture-snapshots")
            if trial["mode"] == "structured":
                test_files = state.get("test_files", TEST_FILES)
                command.extend(["--checks", state["checks"], "--test-file", test_files[trial["task"]]])
            trial["status"] = "running"
            runner.save_log(manifest, state)
            exit_code, log_path = runner.run(runner.parser().parse_args(command))
            log = json.loads(log_path.read_text(encoding="utf-8"))
            trial.update({
                "run_id": log["run_id"], "log_path": log_path.relative_to(directory).as_posix(),
                "status": log["status"], "exit_code": exit_code,
                "estimated_cost_usd": log["estimated_cost_usd"],
            })
            state["completed_trials"] += 1
            state["estimated_cost_usd"] += log["estimated_cost_usd"]
            runner.save_log(manifest, state)
            print(f"{state['completed_trials']}/{len(state['trials'])}: {trial['task']} {trial['variant']} repeat={trial['repeat']} status={trial['status']}", flush=True)
            if not log.get("cost_accounting_complete", False):
                state["status"] = "stopped_incomplete_cost_accounting"
                break
            if log["status"] in STOP_STATUSES:
                state["status"] = "stopped_run_error"
                break
        else:
            state["status"] = "completed"
    except KeyboardInterrupt:
        state["status"] = "interrupted"
    except (OSError, ValueError, KeyError, TypeError) as error:
        state["status"] = "error"
        state["error"] = redact(f"{type(error).__name__}: {error}", token)
    finally:
        state["finished_at"] = datetime.now(timezone.utc).isoformat()
        runner.save_log(manifest, state)
    return (0 if state["status"] == "completed" else 1), manifest


def main() -> int:
    """Preview the schedule by default; require --execute before making model calls."""
    args = parser().parse_args()
    try:
        plan = make_plan(args)
        print(f"Plan: {plan['conditions']} conditions x {args.repeats} repeats = {len(plan['trials'])} runs")
        print(f"Per-run estimated-cost threshold: USD {args.cost_limit:.2f}; batch allowance: USD {args.total_cost_limit:.2f}")
        if not args.execute:
            print("Preview only: no model calls and no run directories created. Confirm final inputs and protocol with A/C before formal execution.")
            for trial in plan["trials"]:
                print(f"repeat={trial['repeat']} task={trial['task']} variant={trial['variant']} mode={trial['mode']}")
            return 0
        code, manifest = execute_batch(args, plan)
        state = json.loads(manifest.read_text(encoding="utf-8"))
        print(f"Batch status: {state['status']}\nManifest: {manifest}")
        return code
    except (OSError, ValueError, KeyError) as error:
        print(redact(f"Batch setup failed: {error}", os.getenv(TOKEN_ENV, "")), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
