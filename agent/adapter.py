import argparse
import subprocess
import sys
from pathlib import Path

MODEL = "bedrock/converse/minimax.minimax-m2.5"


def run_agent(task: str, workspace: Path, trajectory: Path) -> int:
    command = [
        sys.executable, "-m", "minisweagent.run.mini",
        "-m", MODEL,
        "-t", task,
        "-o", str(trajectory.resolve()),
    ]
    result = subprocess.run(command, cwd=workspace.resolve(strict=True))
    return result.returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(run_agent(args.task, args.workspace, args.trajectory))