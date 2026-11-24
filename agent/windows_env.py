"""Preserve multiline Python commands when Mini runs on Windows."""

import ctypes
import os
from pathlib import Path
import subprocess
import sys

from minisweagent.environments.local import LocalEnvironment


def python_command(command: str) -> list[str] | None:
    """Parse one standalone Windows python -c command into executable arguments."""
    if os.name != "nt" or "\0" in command:
        return None
    split = ctypes.windll.shell32.CommandLineToArgvW
    split.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    split.restype = ctypes.POINTER(ctypes.c_wchar_p)
    count = ctypes.c_int()
    pointer = split(command.strip(), ctypes.byref(count))
    if not pointer:
        raise ctypes.WinError()
    try:
        arguments = [pointer[index] for index in range(count.value)]
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free.restype = ctypes.c_void_p
        free(ctypes.cast(pointer, ctypes.c_void_p))
    if len(arguments) != 3 or arguments[1] != "-c":
        return None
    executable = arguments[0]
    if executable.lower() not in {"python", "python.exe"}:
        if Path(executable).resolve() != Path(sys.executable).resolve():
            return None
    return [sys.executable, "-c", arguments[2]]


def run_python(arguments: list[str], cwd: str, env: dict[str, str], timeout: int) -> dict:
    """Run Python without a shell, capture its output, and stop its tree on timeout."""
    process = subprocess.Popen(
        arguments, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    try:
        output, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )
        if process.poll() is None:
            process.kill()
        output, _ = process.communicate()
        raise subprocess.TimeoutExpired(arguments, timeout, output=output)
    return {"output": output, "returncode": process.returncode, "exception_info": ""}


class WindowsEnvironment(LocalEnvironment):
    """Use Mini's local environment with explicit multiline-command handling."""

    def execute(self, action: dict, cwd: str = "", *, timeout: int | None = None) -> dict:
        """Execute multiline Python directly or explain unsupported multiline shell syntax."""
        command = action.get("command", "")
        if os.name != "nt" or not any(character in command for character in "\r\n"):
            return super().execute(action, cwd, timeout=timeout)
        try:
            arguments = python_command(command)
            if arguments is None:
                return {
                    "returncode": 2, "exception_info": "",
                    "output": "Windows command was not executed: use one physical cmd.exe line, "
                    "or one standalone python -c command with a double-quoted script. "
                    "Bash heredocs and multiline shell command chains are unsupported.",
                }
            output = run_python(
                arguments, cwd or self.config.cwd or os.getcwd(),
                os.environ | self.config.env, timeout or self.config.timeout,
            )
        except Exception as error:
            captured = getattr(error, "output", "") or ""
            if isinstance(captured, bytes):
                captured = captured.decode("utf-8", errors="replace")
            output = {
                "returncode": -1, "output": captured,
                "exception_info": f"{type(error).__name__}: {error}",
            }
        self._check_finished(output)
        return output
