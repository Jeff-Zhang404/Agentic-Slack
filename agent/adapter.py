"""Launch mini-SWE-agent with the project model and save its trajectory."""

import argparse
from contextlib import nullcontext
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

if __package__:
    from .protected_env import TOKEN_ENV, candidate_env, protected_environment, scrub
else:
    from protected_env import TOKEN_ENV, candidate_env, protected_environment, scrub

MODEL = "bedrock/converse/minimax.minimax-m2.5"

WINDOWS_SYSTEM_GUIDANCE = """
The tool named bash runs Windows cmd.exe on this machine. Use cmd.exe syntax.
Do not use Bash heredocs, ls, cat, or sed. Prefer one-line Python commands.
A standalone python -c command can contain multiline Python code; the adapter
passes that code directly to Python. Other multiline shell commands are rejected.
Keep source files in place while preparing edits, then verify the written file.
"""

WINDOWS_COMMAND_EXAMPLES = r"""

## Windows command examples

The tool is named bash, but its command is executed by Windows cmd.exe.

### List and read files

```text
dir
type main.py
```

### Write a Python file

This one-line example uses \n sequences as Python string escapes.

```text
python -c "from pathlib import Path; Path('example.py').write_text('def greet():\n    return 1\n', encoding='utf-8')"
```

A standalone Python command can also contain actual newlines inside its script.
The adapter passes the script directly to Python. Do not append shell commands
to a multiline Python command. Run any following command as a separate action.

### Edit existing text

```text
python -c "from pathlib import Path; p=Path('example.py'); s=p.read_text(encoding='utf-8'); p.write_text(s.replace('old_value', 'new_value'), encoding='utf-8')"
```

### Check Python syntax and submit

```text
python -m py_compile example.py
```

When the task is complete, issue only this command:

```text
echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT
```
"""


def run_process(
    command: list[str],
    workspace: Path,
    *,
    output: Path | None = None,
    timeout: float | None = None,
    unattended: bool = False,
    env: dict[str, str] | None = None,
    secret: str = "",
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
            stdout=subprocess.PIPE if secret else stream,
            stderr=subprocess.STDOUT if stream is not None or secret else None,
            env=env,
            start_new_session=os.name == "posix",
        )
        captured = b""
        try:
            if secret:
                captured, _ = process.communicate(timeout=timeout)
                return process.returncode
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
            if secret:
                captured, _ = process.communicate()
            else:
                process.wait()
            raise
        finally:
            if secret and captured:
                from_token = (secret.encode("utf-8"), json.dumps(secret)[1:-1].encode("utf-8"))
                cleaned = captured
                for marker in from_token:
                    cleaned = cleaned.replace(marker, b"[REDACTED BEDROCK KEY]")
                if stream is None:
                    sys.stdout.buffer.write(cleaned)
                else:
                    stream.write(cleaned)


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
    protected: bool = False,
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
    secret = ""
    if protected:
        if not unattended or os.name != "posix":
            raise ValueError("Protected execution requires an unattended POSIX worker")
        secret = os.environ.get(TOKEN_ENV, "")
        if secret and secret in task:
            raise ValueError("Credential marker in task input")
        environment = candidate_env(trajectory.parent / "provider-home")
        environment.update({TOKEN_ENV: secret, "AWS_REGION_NAME": region or "us-east-2",
                            "MSWEA_GLOBAL_CONFIG_DIR": str(trajectory.parent / "provider-home" / "mini")})
        command.append("--protected")
    elif unattended or region:
        environment = os.environ.copy()
        if region:
            environment["AWS_REGION_NAME"] = region
        if unattended:
            # Use this Python environment for commands executed by the Agent.
            environment["PATH"] = str(Path(sys.executable).parent) + os.pathsep + environment.get("PATH", "")
            environment["PYTHONIOENCODING"] = "utf-8"
    return run_process(
        command, workspace, output=output, timeout=timeout, unattended=unattended,
        env=environment, secret=secret,
    )


def run_worker(task: str, trajectory: Path, cost_limit: float, max_calls: int, *,
               protected: bool = False) -> int:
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
    if os.name == "nt":
        # Apply the same execution guidance to Baseline and Structured sessions.
        config["agent"]["system_template"] += WINDOWS_SYSTEM_GUIDANCE
        template = config["agent"]["instance_template"]
        template = template.replace(
            "You can execute bash commands and edit files to implement the necessary changes.",
            "The bash tool executes Windows cmd.exe commands. Edit files using Windows-compatible commands.",
        ).replace(
            "MY_ENV_VAR=MY_VALUE cd /path/to/working/dir && ...",
            r"cd /d C:\path\to\workspace && ...",
        )
        config["agent"]["instance_template"] = (
            template.split("\n## Useful command examples", 1)[0] + WINDOWS_COMMAND_EXAMPLES
        )
    model = get_model(MODEL, config=config["model"])
    agent_type = DefaultAgent
    if protected:
        secret = os.environ.get(TOKEN_ENV, "")
        environment = protected_environment(Path.cwd(), trajectory.parent / "tool-home", secret,
                                            **config["environment"])

        class ProtectedAgent(DefaultAgent):
            def add_messages(self, *messages):
                return super().add_messages(*scrub(messages, secret))

            def serialize(self, *extra_dicts):
                return scrub(super().serialize(*extra_dicts), secret)

        agent_type = ProtectedAgent
    elif os.name == "nt":
        if __package__:
            from .windows_env import WindowsEnvironment
        else:
            from windows_env import WindowsEnvironment
        environment = WindowsEnvironment(**config["environment"])
    else:
        environment = LocalEnvironment(**config["environment"])
    agent = agent_type(
        model, environment,
        **(config["agent"] | {
            "output_path": trajectory.resolve(), "cost_limit": cost_limit,
            "step_limit": max_calls,
        }),
    )
    result = agent.run(task)
    print(json.dumps(scrub(result, secret) if protected else result))
    return 0 if result.get("exit_status") == "Submitted" else 1


if __name__ == "__main__":
    # Read command-line arguments and choose the execution mode.
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    parser.add_argument("--protected", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--cost-limit", type=float, default=0.50)
    parser.add_argument("--max-calls", type=int, default=30)
    args = parser.parse_args()
    if args.worker:
        os.chdir(args.workspace.resolve(strict=True))
        raise SystemExit(run_worker(args.task, args.trajectory, args.cost_limit, args.max_calls,
                                   protected=args.protected))
    raise SystemExit(run_agent(args.task, args.workspace, args.trajectory))
