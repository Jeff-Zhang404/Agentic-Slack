"""Start and stop candidate processes without starting a network service."""

from contextlib import contextmanager
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
from threading import Thread


WORKER = Path(__file__).with_name("worker.py").resolve()
MESSAGE_SECONDS = 10
EXIT_SECONDS = 3


class EvaluationIssue(Exception):
    def __init__(self, category, detail):
        super().__init__(detail)
        self.category = category


@contextmanager
def application(candidate, database):
    home = database.parent
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL")
           if key in os.environ}
    env.update(SLACK_DB_PATH=str(database), HOME=str(home), USERPROFILE=str(home),
               PYTHONIOENCODING="utf-8")
    try:
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", str(WORKER)], cwd=candidate, env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8",
        )
    except OSError as exc:
        raise EvaluationIssue("infrastructure_failure", str(exc)) from exc

    messages = Queue()

    def read():
        try:
            for line in process.stdout:
                messages.put(line)
        finally:
            messages.put(None)

    reader = Thread(target=read, daemon=True)
    reader.start()

    def receive(expected):
        try:
            line = messages.get(timeout=MESSAGE_SECONDS)
        except Empty as exc:
            raise EvaluationIssue("unresolved", f"Timed out waiting for {expected}") from exc
        if line is None:
            raise EvaluationIssue("unresolved", f"Process exited before {expected}")
        try:
            response = json.loads(line)
        except ValueError as exc:
            raise EvaluationIssue("unresolved", "Invalid worker response") from exc
        if not isinstance(response, dict):
            raise EvaluationIssue("unresolved", "Invalid worker response")
        if "error" in response:
            raise EvaluationIssue(response["error"], response["detail"])
        if expected not in response:
            raise EvaluationIssue("unresolved", f"Worker response omitted {expected}")
        return response

    def send(command, expected):
        try:
            process.stdin.write(json.dumps(command, ensure_ascii=True) + "\n")
            process.stdin.flush()
        except OSError as exc:
            raise EvaluationIssue("unresolved", "Candidate process pipe closed") from exc
        return receive(expected)

    try:
        receive("ready")
        yield lambda **request: send(request, "status")
        send({"stop": True}, "stopped")
        try:
            if process.wait(timeout=EXIT_SECONDS):
                raise EvaluationIssue("unresolved", "Nonzero process exit after shutdown")
        except subprocess.TimeoutExpired as exc:
            raise EvaluationIssue("unresolved", "Process did not exit after shutdown") from exc
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stdin.close()
        reader.join(timeout=EXIT_SECONDS)
        process.stdout.close()
