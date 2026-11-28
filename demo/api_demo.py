"""Replay the two evaluated Slack endpoints with a fresh local SQLite database."""

from contextlib import closing
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
BATCH = Path("artifacts/formal/20261128T175509Z-dc1d5b372d2a")
CHANNEL_RUN = "20261128T175557Z-b7223124a9b3"
MESSAGE_RUN = "20261128T175658Z-3d0ca337e739"


def load_candidate(bundle, run_id, module_name, database):
    """Load one archived candidate and give its app the demonstration database."""
    workspace = bundle / "runs" / run_id / "workspace"
    spec = spec_from_file_location(
        module_name, workspace / "main.py", submodule_search_locations=[str(workspace)],
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load the candidate from {workspace}")
    candidate = module_from_spec(spec)
    sys.modules[module_name] = candidate
    spec.loader.exec_module(candidate)
    return candidate.create_app(database_path=database)


def request(client, method, path, expected, **kwargs):
    """Check a response and print the status and JSON for the audience."""
    response = client.request(method, path, **kwargs)
    if response.status_code != expected:
        raise RuntimeError(f"{method} {path}: expected HTTP {expected}, got {response.status_code}")
    data = response.json()
    print(f"{method} {path} -> {response.status_code} {json.dumps(data)}")
    return data


def run_demo(bundle):
    """Create a channel, post a message to it, and check error cases and stored rows."""
    with TemporaryDirectory(prefix="agentic-slack-demo-") as temporary:
        database = Path(temporary) / "demo.sqlite3"
        channel_app = load_candidate(bundle, CHANNEL_RUN, "channel_candidate", database)
        message_app = load_candidate(bundle, MESSAGE_RUN, "message_candidate", database)
        with TestClient(channel_app) as channels, TestClient(message_app) as messages:
            request(channels, "GET", "/health", 200)
            channel = request(channels, "POST", "/channels", 201, json={"name": "demo"})
            request(channels, "POST", "/channels", 409, json={"name": "demo"})
            path = f"/channels/{channel['id']}/messages"
            message = request(messages, "POST", path, 201, json={"content": "Hello, Slack!"})
            request(messages, "POST", path, 400, json={"content": "  "})
            request(messages, "POST", "/channels/999/messages", 404, content="{")

        with closing(sqlite3.connect(database)) as connection:
            channels = connection.execute("SELECT id, name FROM channels").fetchall()
            messages = connection.execute("SELECT id, channel_id, content FROM messages").fetchall()
        expected_channels = [(channel["id"], "demo")]
        expected_messages = [(message["id"], channel["id"], "Hello, Slack!")]
        if channels != expected_channels or messages != expected_messages:
            raise RuntimeError("The persisted rows differ from the demonstration contract")
        if channel["name"] != "demo" or message["channel_id"] != channel["id"] or message["content"] != "Hello, Slack!":
            raise RuntimeError("The response fields differ from the demonstration contract")
        print(f"SQLite verified: {len(channels)} channel, {len(messages)} message")


if __name__ == "__main__":
    run_demo(ROOT / BATCH)
