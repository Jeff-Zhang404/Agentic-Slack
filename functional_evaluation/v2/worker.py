"""Private stdio bridge to a real candidate application process."""

from contextlib import redirect_stdout
from importlib import import_module
import json
from pathlib import Path
import sys


def main():
    protocol = sys.stdout

    def send(**record):
        protocol.write(json.dumps(record, ensure_ascii=True) + "\n")
        protocol.flush()

    # Application output belongs in stderr, away from the protocol.
    with redirect_stdout(sys.stderr):
        try:
            import httpx
            import pydantic
            import uvicorn
            from fastapi.testclient import TestClient

            # Verify the shared harness can build a client before importing candidate code.
            async def control(scope, receive, send):
                for phase in ("startup", "shutdown"):
                    await receive()
                    await send({"type": f"lifespan.{phase}.complete"})

            with TestClient(control):
                pass
        except Exception as exc:
            send(error="infrastructure_failure", detail=str(exc))
            return
        try:
            sys.path.insert(0, str(Path.cwd()))
            module = import_module("main")
            if Path(module.__file__).resolve() != Path.cwd() / "main.py":
                raise RuntimeError("main was not loaded from the candidate workspace")
            with TestClient(module.app, follow_redirects=False, raise_server_exceptions=False) as client:
                send(ready=True)
                for line in sys.stdin:
                    command = json.loads(line)
                    if command.get("stop"):
                        break
                    try:
                        response = client.request(**command)
                    except Exception as exc:
                        send(error="unresolved", detail=f"Request transport failed: {type(exc).__name__}: {exc}")
                        break
                    try:
                        body = response.json()
                    except ValueError:
                        body = None
                    send(status=response.status_code, body=body)
            send(stopped=True)
        except Exception as exc:
            send(error="candidate_failure", detail=f"{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
