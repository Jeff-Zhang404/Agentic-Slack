"""Run one task in an isolated copy, with optional development-test feedback."""

import argparse
import difflib
import hashlib
import importlib.metadata
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from uuid import uuid4

if __package__:
    from .adapter import MODEL, run_agent, run_process
    from .protected_env import (
        CHECK_FILES, STARTER_FILES, TOKEN_ENV, candidate_env, check_inputs, check_workspace, redact,
    )
else:
    from adapter import MODEL, run_agent, run_process
    from protected_env import (
        CHECK_FILES, STARTER_FILES, TOKEN_ENV, candidate_env, check_inputs, check_workspace, redact,
    )


# Copy application code; attach development checks separately for Structured.
EXCLUDED = {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "runs",
    "evaluation", "specs", "benchmarks", "checks", ".env",
}


def ignore_files(directory: str, names: list[str]) -> list[str]:
    """Return names to skip when shutil.copytree visits a source directory."""
    return [
        name for name in names
        if name in EXCLUDED or name.startswith(".env.")
    ]


def snapshot(root: Path) -> dict[str, bytes]:
    """Read source files under root into a relative-path-to-bytes dictionary.

    Skip excluded files and symbolic links when collecting comparison data.
    """
    files = {}
    for directory, directories, names in os.walk(root, followlinks=False):
        directories[:] = [name for name in directories if name not in EXCLUDED]
        for name in names:
            path = Path(directory) / name
            if name not in ignore_files(directory, [name]) and not path.is_symlink():
                files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def source_hash(files: dict[str, bytes]) -> str:
    """Return a stable SHA-256 fingerprint of file paths and contents."""
    digest = hashlib.sha256()
    for name, content in sorted(files.items()):
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256(content).digest())
    return digest.hexdigest()


def capture_candidate(run_dir: Path, workspace: Path, stage: str) -> dict:
    """Write a new read-only archive of candidate source outside the workspace."""
    from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

    # Exclude generated SQLite files and bytecode in addition to the Runner exclusions.
    files = {name: data for name, data in snapshot(workspace).items()
             if not name.endswith((".pyc", ".db", ".sqlite", ".sqlite3"))
             and not any(marker in Path(name).name for marker in (".sqlite-", ".sqlite3-", ".db-"))}
    directory = run_dir / "snapshots"
    directory.mkdir(exist_ok=True)
    path = directory / f"{stage}.zip"
    with ZipFile(path, "x", compression=ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    path.chmod(0o444)
    return {"stage": stage, "path": path.relative_to(run_dir).as_posix(),
            "source_sha256": source_hash(files),
            "archive_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def write_diff(before: dict[str, bytes], after: dict[str, bytes], output: Path) -> None:
    """Write before/after text differences to output.

    Record a short notice for changed files that cannot be decoded as UTF-8.
    """
    lines = []
    for name in sorted(before.keys() | after.keys()):
        old, new = before.get(name, b""), after.get(name, b"")
        if old == new:
            continue
        try:
            old_lines = old.decode("utf-8").splitlines(keepends=True)
            new_lines = new.decode("utf-8").splitlines(keepends=True)
        except UnicodeDecodeError:
            lines.append(f"Binary file changed: {name}\n")
            continue
        lines.extend(difflib.unified_diff(
            old_lines, new_lines,
            fromfile=f"before/{name}", tofile=f"after/{name}",
        ))
    output.write_text("".join(lines), encoding="utf-8")


def save_log(path: Path, log: dict) -> None:
    """Write log as JSON to path using a temporary file before replacement."""
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def positive_number(value: str) -> float:
    """Convert a command-line value to a finite positive float or raise an error."""
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("must be a finite positive number")
    return number


def positive_integer(value: str) -> int:
    """Convert a command-line value to a positive integer or raise an error."""
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def parser() -> argparse.ArgumentParser:
    """Return the argument parser for task inputs, modes, paths, and limits."""
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--task", required=True, help="Task label, e.g. create_channel or smoke")
    result.add_argument("--mode", choices=["baseline", "structured"], required=True)
    result.add_argument("--starter", type=Path, required=True, help="Starter source directory")
    result.add_argument("--input", type=Path, required=True, help="One Baseline prompt or Spec file")
    result.add_argument("--checks", type=Path, help="Development-check directory, Structured only")
    result.add_argument("--test-file", help="Test path relative to --checks, e.g. test_channels.py")
    result.add_argument("--runs-dir", type=Path, default=Path("runs"))
    result.add_argument("--timeout", type=positive_number, default=600, help="Total run time in seconds")
    result.add_argument("--test-timeout", type=positive_number, default=60)
    result.add_argument("--cost-limit", type=positive_number, default=0.50, help="Estimated USD across all Agent sessions")
    result.add_argument("--max-calls", type=positive_integer, default=30, help="Total model calls across all sessions")
    result.add_argument("--max-repairs", type=int, choices=[0, 1, 2], default=2)
    result.add_argument("--capture-snapshots", action="store_true",
                        help="Archive initial, repair, and final candidate sources")
    result.add_argument("--pilot", action="store_true", help="Mark this run as ineligible for formal benchmarks")
    return result


def validate(args: argparse.Namespace) -> None:
    """Resolve paths in args and reject invalid paths or mode-specific inputs.

    Structured also requires a development test file and installed pytest.
    """
    args.starter = args.starter.resolve(strict=True)
    args.input = args.input.resolve(strict=True)
    args.runs_dir = args.runs_dir.resolve()
    if not args.starter.is_dir() or not args.input.is_file():
        raise ValueError("--starter must be a directory and --input must be a file")
    if args.task == "lifecycle":
        if os.name != "posix":
            raise ValueError("The protected lifecycle Runner requires macOS or another POSIX host")
        check_inputs(args.starter, STARTER_FILES)
        variant = "baseline" if args.mode == "baseline" else "detailed_single-file"
        if args.input.name != f"lifecycle_{variant}.md":
            raise ValueError("Use the lifecycle prompt for the selected workflow")
    if args.runs_dir == args.starter or args.runs_dir.is_relative_to(args.starter):
        raise ValueError("--runs-dir must be outside --starter")
    # Following a source link could copy scoring material into a run.
    for directory, directories, names in os.walk(args.starter):
        directories[:] = [name for name in directories if name not in ignore_files(directory, directories)]
        for name in directories + [n for n in names if n not in ignore_files(directory, names)]:
            if (Path(directory) / name).is_symlink():
                raise ValueError("Starter must contain regular files and directories")
    if args.mode == "baseline":
        if args.checks is not None or args.test_file is not None:
            raise ValueError("Baseline accepts only its natural-language input")
        return
    if args.checks is None or args.test_file is None:
        raise ValueError("Structured requires --checks and --test-file")
    args.checks = args.checks.resolve(strict=True)
    if args.task == "lifecycle":
        check_inputs(args.checks, CHECK_FILES)
    test = (args.checks / args.test_file).resolve(strict=True)
    if not args.checks.is_dir() or not test.is_file() or not test.is_relative_to(args.checks):
        raise ValueError("--test-file must name a file inside --checks")
    if args.runs_dir == args.checks or args.runs_dir.is_relative_to(args.checks):
        raise ValueError("--runs-dir must be outside --checks")
    if any(path.is_symlink() for path in args.checks.rglob("*")):
        raise ValueError("Development checks must contain regular files and directories")
    args.test_file = test.relative_to(args.checks).as_posix()
    if importlib.util.find_spec("pytest") is None:
        raise ValueError("Install pytest in this Python environment before running Structured")


def run(args: argparse.Namespace) -> tuple[int, Path]:
    """Execute one task in a fresh workspace and return (exit_code, log_path).

    Baseline stops after submission. Structured runs development checks and
    feeds failures back for bounded repairs in the same workspace.
    """
    validate(args)
    prompt = args.input.read_text(encoding="utf-8-sig")
    if not prompt.strip():
        raise ValueError("Input file is empty")
    protected = args.task == "lifecycle"
    secret = os.environ.get(TOKEN_ENV, "") if protected else ""
    if secret and secret in prompt:
        raise ValueError("Credential marker in task input")
    mini_version = importlib.metadata.version("mini-swe-agent")
    # Give each run its own folder for code, trajectories, and test output.
    timestamp = datetime.now(timezone.utc)
    run_id = timestamp.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12]
    run_dir = args.runs_dir / run_id
    run_dir.mkdir(mode=0o700 if protected else 0o777, parents=True, exist_ok=False)
    workspace = run_dir / "workspace"
    log_path = run_dir / "log.json"
    started = time.monotonic()
    before = {}
    log = {
        "run_id": run_id, "task": args.task, "mode": args.mode,
        "started_at": timestamp.isoformat(), "status": "preparing",
        "agent": "mini-swe-agent", "agent_version": mini_version,
        "agent_class": "minisweagent.agents.default.DefaultAgent",
        "configuration": "bundled mini.yaml with run limits; Windows command adaptation when applicable; no sampling overrides",
        "execution_prompt_version": "windows-cmd-v2" if os.name == "nt" else "bundled-mini",
        "execution_environment_version": "windows-python-multiline-v1" if os.name == "nt" else "mini-local",
        "model": MODEL, "region": os.getenv("AWS_REGION_NAME", "us-east-2"),
        "python": sys.version, "platform": platform.platform(),
        "input_path": str(args.input), "input_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "budget": {
            "timeout_sec": args.timeout, "test_timeout_sec": args.test_timeout,
            "estimated_cost_usd": args.cost_limit, "max_calls": args.max_calls,
            "max_repairs": args.max_repairs if args.mode == "structured" else 0,
        },
        "cost_accounting": "mini-SWE-agent estimate, checked between model calls; a final call may exceed the threshold",
        "execution": "local subprocesses with copied files; no filesystem or network sandbox",
        "repair_context": "fresh Agent session, same workspace and original input plus test feedback",
        "human_interventions": 0, "retries": 0, "elapsed_sec": 0,
        "estimated_cost_usd": 0, "model_calls": 0, "attempts": [],
        "cost_accounting_complete": True,
    }
    if protected:
        log["execution"] = "protected local tools with credential-free environment; no OS sandbox"
    if args.pilot:
        log.update(run_kind="pilot", benchmark_eligible=False)
    if args.capture_snapshots:
        log["snapshots"] = []
    save_log(log_path, log)
    try:
        # Preserve the starter and record its contents for the final code diff.
        shutil.copytree(args.starter, workspace, ignore=ignore_files)
        check_workspace(workspace, secret)
        before = snapshot(workspace)
        log["starter_sha256"] = source_hash(before)
        (run_dir / "input.md").write_text(prompt, encoding="utf-8")
        expected_checks = {}
        checks_root = workspace / "checks" / "dev"
        if args.mode == "structured":
            # Remember the original checks so edited tests cannot produce a pass.
            shutil.copytree(args.checks, checks_root, ignore=ignore_files)
            check_workspace(workspace, secret)
            expected_checks = snapshot(checks_root)
            log["checks_sha256"] = source_hash(expected_checks)
        max_attempts = 1 + log["budget"]["max_repairs"]
        task = prompt
        if os.name == "nt":
            task += "\n\nExecution environment: Windows cmd.exe. Use Windows-compatible commands."
        task += "\nWork in the current workspace. Keep development checks unchanged."
        original_task = task
        for index in range(max_attempts):
            # Share time, cost, and model-call budgets across all repair attempts.
            remaining = args.timeout - (time.monotonic() - started)
            calls_left = args.max_calls - log["model_calls"]
            cost_left = args.cost_limit - log["estimated_cost_usd"]
            if remaining <= 0 or calls_left <= 0 or cost_left <= 0:
                log["status"] = "budget_exhausted"
                break
            attempt = {"index": index, "status": "agent_running"}
            log["attempts"].append(attempt)
            log["retries"] = index
            trajectory = run_dir / f"agent-{index}.json"
            agent_output = run_dir / f"agent-{index}.txt"
            attempt["trajectory"] = trajectory.name
            attempt["stdout"] = agent_output.name
            attempt["cost_accounting_complete"] = False
            log["cost_accounting_complete"] = False
            log["status"] = "agent_running"
            save_log(log_path, log)
            attempt["agent_exit_code"] = run_agent(
                task, workspace, trajectory, unattended=True,
                cost_limit=cost_left, max_calls=calls_left,
                timeout=remaining, output=agent_output, region=log["region"],
                **({"protected": True} if protected else {}),
            )
            check_workspace(workspace, secret)
            if args.capture_snapshots:
                stage = "initial" if index == 0 else f"repair-{index}"
                entry = capture_candidate(run_dir, workspace, stage)
                entry.update(attempt=index, agent_exit_code=attempt["agent_exit_code"])
                log["snapshots"].append(entry)
                save_log(log_path, log)
            # Read the Agent's completion status and estimated resource usage.
            info = json.loads(trajectory.read_text(encoding="utf-8"))["info"]
            stats = info["model_stats"]
            cost = stats["instance_cost"]
            calls = stats["api_calls"]
            if not isinstance(cost, (int, float)) or not math.isfinite(cost) or cost < 0:
                raise ValueError("Invalid Agent cost accounting")
            if not isinstance(calls, int) or calls < 0:
                raise ValueError("Invalid Agent call accounting")
            log["estimated_cost_usd"] += cost
            log["model_calls"] += calls
            attempt["cost_accounting_complete"] = True
            log["cost_accounting_complete"] = True
            attempt["agent_exit_status"] = info["exit_status"]
            if info["exit_status"] in {"LimitsExceeded", "TimeExceeded"}:
                log["status"] = attempt["status"] = "budget_exhausted"
                break
            if attempt["agent_exit_code"] != 0 or info["exit_status"] != "Submitted":
                log["status"] = attempt["status"] = "agent_failed"
                break
            if args.mode == "baseline":
                log["status"] = attempt["status"] = "submitted"
                break
            if snapshot(checks_root) != expected_checks:
                log["status"] = attempt["status"] = "checks_modified"
                break
            remaining = args.timeout - (time.monotonic() - started)
            if remaining <= 0:
                log["status"] = attempt["status"] = "budget_exhausted"
                break
            # Structured runs test the generated code after each submission.
            check_output = run_dir / f"checks-{index}.txt"
            command = [sys.executable, "-m", "pytest", f"checks/dev/{args.test_file}", "-q"]
            check_env = candidate_env(run_dir / "tool-home") if protected else os.environ.copy()
            check_env["PYTHONIOENCODING"] = "utf-8"
            check_env["PYTHONDONTWRITEBYTECODE"] = "1"
            attempt["check_command"] = command
            attempt["check_stdout"] = check_output.name
            attempt["status"] = log["status"] = "checking"
            save_log(log_path, log)
            code = run_process(
                command, workspace, output=check_output,
                timeout=min(remaining, args.test_timeout), unattended=True, env=check_env,
                **({"secret": secret} if protected else {}),
            )
            check_workspace(workspace, secret)
            attempt["check_exit_code"] = code
            if code == 0:
                log["status"] = attempt["status"] = "dev_passed"
                break
            if code != 1:
                log["status"] = attempt["status"] = "check_error"
                break
            attempt["status"] = log["status"] = "dev_failed"
            diagnostic = check_output.read_text(encoding="utf-8", errors="replace")
            # Full output remains in checks-N.txt. Bound only the feedback payload.
            if len(diagnostic) > 16000:
                diagnostic = diagnostic[:8000] + "\n[output truncated]\n" + diagnostic[-8000:]
            # Retry in the same workspace with the original task and test failure.
            task = (
                original_task + "\n\nContinue repairing the current code. The previous Agent session submitted, "
                "but the development tests failed. Fix the implementation and leave checks unchanged.\n"
                + f"Command: python -m pytest checks/dev/{args.test_file} -q\n"
                + "Observed test output:\n" + diagnostic
            )
    except subprocess.TimeoutExpired:
        log["status"] = "timeout"
        if log["attempts"]:
            log["attempts"][-1]["status"] = "timeout"
    except KeyboardInterrupt:
        log["status"] = "interrupted"
        log["human_interventions"] += 1
    except Exception as error:
        log["status"] = "error"
        log["error"] = redact(f"{type(error).__name__}: {error}", secret)
    finally:
        # Save final changes and status even after a timeout or execution error.
        try:
            safe_workspace = workspace.exists()
            if safe_workspace and secret:
                try:
                    check_workspace(workspace, secret)
                except (OSError, ValueError) as error:
                    safe_workspace = False
                    log["status"] = "error"
                    log["artifact_guard"] = redact(str(error), secret)
            if safe_workspace:
                if args.capture_snapshots:
                    try:
                        entry = capture_candidate(run_dir, workspace, "final")
                        entry["run_status"] = log["status"]
                        log["snapshots"].append(entry)
                    except (OSError, ValueError) as error:
                        log["snapshot_error"] = f"{type(error).__name__}: {error}"
                        log["status"] = "error"
                write_diff(before, snapshot(workspace), run_dir / "changes.diff")
                log["diff"] = "changes.diff"
        finally:
            log["elapsed_sec"] = round(time.monotonic() - started, 3)
            log["finished_at"] = datetime.now(timezone.utc).isoformat()
            save_log(log_path, log)
    code = 0 if log["status"] in {"submitted", "dev_passed"} else 1
    return code, log_path


def main() -> int:
    """Parse arguments, run one experiment, and print its status and log path.

    Return 0 for success, 1 for an unsuccessful run, or 2 for a setup error.
    """
    arguments = parser().parse_args()
    try:
        code, log_path = run(arguments)
    except (OSError, ValueError, importlib.metadata.PackageNotFoundError) as error:
        print(f"Runner setup failed: {error}", file=sys.stderr)
        return 2
    status = json.loads(log_path.read_text(encoding="utf-8"))["status"]
    print(f"Status: {status}\nLog: {log_path}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
