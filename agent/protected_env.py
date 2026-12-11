"""Integrated-task safeguards for local Agent tools and candidate tests."""

import json
import os
from pathlib import Path
import platform
import sys


TOKEN_ENV = "AWS_BEARER_TOKEN_BEDROCK"
REDACTED = "[REDACTED BEDROCK KEY]"
STARTER_FILES = {"README.md", "db.py", "main.py", "requirements.txt"}
CHECK_FILES = {"test_lifecycle.py"}
CACHE_DIRS = {"__pycache__", ".pytest_cache"}


def check_inputs(directory, expected):
    """Accept only the integrated task's flat input inventory."""
    files = set()
    for path in directory.iterdir():
        if not path.is_symlink() and path.is_dir() and path.name in CACHE_DIRS:
            continue
        if not path.is_file() or path.is_symlink() or path.name not in expected:
            raise ValueError(f"Unexpected file or directory in integrated input: {directory.name}")
        files.add(path.name)
    if files != expected:
        raise ValueError(f"Missing integrated input in {directory.name}: {sorted(expected - files)}")


def candidate_env(home):
    """Build a child environment without inheriting the operator's credentials or config."""
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = home / "tmp"
    temporary.mkdir(mode=0o700, exist_ok=True)
    return {
        "HOME": str(home), "TMPDIR": str(temporary), "LANG": "en_US.UTF-8",
        "PATH": os.pathsep.join([str(Path(sys.executable).parent), os.defpath,
                                 "/opt/homebrew/bin", "/usr/local/bin"]),
        "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHON_DOTENV_DISABLED": "1", "AWS_EC2_METADATA_DISABLED": "true",
    }


def redact(text, secret):
    return text.replace(secret, REDACTED) if secret else text


def scrub(value, secret):
    """Redact before persisting or reusing structured messages."""
    payload = json.dumps(value)
    escaped = json.dumps(secret)[1:-1]
    return json.loads(redact(payload, escaped))


def check_workspace(workspace, secret):
    """Fail closed before archiving source containing the exact active key."""
    if not secret:
        return
    needle = secret.encode("utf-8")
    for root, dirs, names in os.walk(workspace, followlinks=False):
        if any(needle in name.encode("utf-8") for name in dirs):
            raise ValueError("Credential marker in workspace; keep the local run private for review")
        for name in names:
            path = Path(root) / name
            if needle in name.encode("utf-8") or (
                path.is_file() and not path.is_symlink() and needle in path.read_bytes()
            ):
                raise ValueError("Credential marker in workspace; keep the local run private for review")


def protected_environment(workspace, home, secret, **config):
    """Run Mini's pinned local shell with an explicit child environment."""
    from minisweagent.environments.local import LocalEnvironment, _run

    env = candidate_env(home)
    # Only the bundled Mini display settings may augment the allowlist.
    env.update({key: value for key, value in config.get("env", {}).items()
                if key in {"PAGER", "MANPAGER", "LESS", "PIP_PROGRESS_BAR", "TQDM_DISABLE"}})
    root = workspace.resolve()

    class ProtectedEnvironment(LocalEnvironment):
        def get_template_vars(self, **kwargs):
            return platform.uname()._asdict() | kwargs

        def execute(self, action, cwd="", *, timeout=None):
            path = Path(cwd or root).resolve()
            if not path.is_relative_to(root):
                return {"output": "Tool working directory must be inside the candidate workspace",
                        "returncode": 2, "exception_info": ""}
            command = redact(action.get("command", ""), secret)
            try:
                result = _run(command, str(path), env, timeout or self.config.timeout)
                output = {"output": result.stdout, "returncode": result.returncode, "exception_info": ""}
            except Exception as error:
                captured = getattr(error, "output", "") or ""
                if isinstance(captured, bytes):
                    captured = captured.decode("utf-8", errors="replace")
                output = {"output": captured, "returncode": -1,
                          "exception_info": f"{type(error).__name__}: {error}"}
            output = scrub(output, secret)
            self._check_finished(output)
            return output

    return ProtectedEnvironment(timeout=config.get("timeout", 30))
