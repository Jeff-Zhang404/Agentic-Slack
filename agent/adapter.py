"""Launch mini-SWE-agent with the project model and save its trajectory."""

import argparse
from contextlib import nullcontext
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

MODEL = "bedrock/converse/minimax.minimax-m2.5"


def run_process(
    command: list[str],
    workspace: Path,
    *,
    output: Path | None = None,
    timeout: float | None = None,
    unattended: bool = False,
    env: dict[str, str] | None = None,
) -> int:
    """Run command inside workspace and return its exit code.

    Optionally save combined output. Stop the process tree before propagating
    a timeout or interruption.
    """
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
    destination = output.open("wb") if output is not None else nullcontext(None)
    with destination as stream:
        process = subprocess.Popen(
            command,
            cwd=workspace.resolve(strict=True),
            stdin=subprocess.DEVNULL if unattended else None,
            stdout=stream,
            stderr=subprocess.STDOUT if stream is not None else None,
            env=env,
            start_new_session=os.name == "posix",
        )
        try:
            return process.wait(timeout=timeout)
        except BaseException:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            if process.poll() is None:
                process.kill()
            process.wait()
            raise


def run_agent(
    task: str,
    workspace: Path,
    trajectory: Path,
    *,
    unattended: bool = False,
    cost_limit: float | None = None,
    max_calls: int | None = None,
    timeout: float | None = None,
    output: Path | None = None,
    region: str | None = None,
) -> int:
    """Launch Mini for task in workspace and return the child process's exit code.

    Save its trajectory to the requested path. Optional limits, region, and
    output settings support unattended Runner sessions.
    """
    command = [
        sys.executable, "-m", "minisweagent.run.mini",
        "-m", MODEL,
        "-t", task,
        "-o", str(trajectory.resolve()),
    ]
    if unattended:
        # The interactive CLI imports prompt_toolkit even with --yolo. On Windows
        # this fails when stdout has no console, so use the core Agent API.
        command = [
            sys.executable, str(Path(__file__).resolve()), "--worker",
            "--workspace", str(workspace.resolve()), "--task", task,
            "--trajectory", str(trajectory.resolve()),
        ]
        if max_calls is not None:
            command.extend(["--max-calls", str(max_calls)])
    elif max_calls is not None:
        command.extend(["-c", "mini.yaml", "-c", f"agent.step_limit={max_calls}"])
    if cost_limit is not None:
        command.extend(["--cost-limit", str(cost_limit)])
    environment = None
    if unattended or region:
        environment = os.environ.copy()
        if region:
            environment["AWS_REGION_NAME"] = region
        if unattended:
            # Use this Python environment for commands executed by the Agent.
            environment["PATH"] = str(Path(sys.executable).parent) + os.pathsep + environment.get("PATH", "")
            environment["PYTHONIOENCODING"] = "utf-8"
    return run_process(
        command, workspace, output=output, timeout=timeout, unattended=unattended,
        env=environment,
    )


def run_worker(task: str, trajectory: Path, cost_limit: float, max_calls: int) -> int:
    """Run Mini's core loop for task and save its trajectory.

    Apply per-session cost and call limits. Return 0 for Submitted and 1 for
    other Agent completion statuses.
    """
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.config import builtin_config_dir, get_config_from_spec
    from minisweagent.environments.local import LocalEnvironment
    from minisweagent.models import get_model

    # Load Mini's bundled prompts and apply the current run's limits.
    config = get_config_from_spec(builtin_config_dir / "mini.yaml")
    model = get_model(MODEL, config=config["model"])
    environment = LocalEnvironment(**config["environment"])
    agent = DefaultAgent(
        model, environment,
        **(config["agent"] | {
            "output_path": trajectory.resolve(), "cost_limit": cost_limit,
            "step_limit": max_calls,
        }),
    )
    result = agent.run(task)
    print(json.dumps(result))
    return 0 if result.get("exit_status") == "Submitted" else 1


if __name__ == "__main__":
    # Read command-line arguments and choose the execution mode.
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--cost-limit", type=float, default=0.50)
    parser.add_argument("--max-calls", type=int, default=30)
    args = parser.parse_args()
    if args.worker:
        os.chdir(args.workspace.resolve(strict=True))
        raise SystemExit(run_worker(args.task, args.trajectory, args.cost_limit, args.max_calls))
    raise SystemExit(run_agent(args.task, args.workspace, args.trajectory))
