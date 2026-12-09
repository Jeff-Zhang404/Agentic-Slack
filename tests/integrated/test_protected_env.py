"""Verify accidental credential propagation protections without an AWS call."""

import json
import shlex
import sys

import pytest

from agent import adapter
from agent.protected_env import TOKEN_ENV, candidate_env, check_workspace, protected_environment, scrub


def test_tool_environment_credential_and_startup_file_isolation(tmp_path, monkeypatch):
    secret = "bedrock-" + "api-key-synthetic-test"
    monkeypatch.setenv(TOKEN_ENV, secret)
    monkeypatch.setenv("MSWEA_GLOBAL_CONFIG_DIR", str(tmp_path / "mini"))
    monkeypatch.setenv("AWS_PROFILE", "should-not-inherit")
    monkeypatch.setenv("BASH_ENV", str(tmp_path / "external-settings"))
    monkeypatch.setenv("PYTHONPATH", str(tmp_path / "private-repo"))
    workspace = tmp_path / "candidate"
    workspace.mkdir()
    home = tmp_path / "tool-home"
    env = protected_environment(workspace, home, secret)
    code = "import json,os; print(json.dumps(dict(os.environ)))"
    result = env.execute({"command": shlex.join([sys.executable, "-c", code])})
    assert result["returncode"] == 0
    actual = json.loads(result["output"])
    assert not {TOKEN_ENV, "AWS_PROFILE", "BASH_ENV", "PYTHONPATH"} & actual.keys()
    assert actual["HOME"] == str(home) and secret not in str(env.get_template_vars())
    assert TOKEN_ENV not in candidate_env(home)
    (workspace / "marker.py").write_text(repr(secret))
    with pytest.raises(ValueError, match="Credential marker") as error:
        check_workspace(workspace, secret)
    assert secret not in str(error.value)


def test_provider_worker_receives_only_needed_credential(tmp_path, monkeypatch):
    fake = "bedrock-" + "api-key-provider-only"
    monkeypatch.setenv(TOKEN_ENV, fake)
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "not-needed")
    monkeypatch.setenv("BASH_ENV", "/some/operator/config")
    monkeypatch.setenv("HOME", str(tmp_path / "personal"))

    def capture(command, workspace, **kwargs):
        assert fake not in str(command)
        assert "--protected" in command
        env = kwargs["env"]
        assert env[TOKEN_ENV] == fake
        assert env["AWS_REGION_NAME"] == "us-east-2"
        assert env["HOME"].endswith("/provider-home")
        assert not {"AWS_SECRET_ACCESS_KEY", "BASH_ENV"} & env.keys()
        assert kwargs["secret"] == fake
        return 0

    monkeypatch.setattr(adapter, "run_process", capture)
    assert adapter.run_agent("task", tmp_path, tmp_path / "agent.json",
                             unattended=True, protected=True) == 0


def test_protected_output_and_json_redact_credentials(tmp_path):
    fake = "bedrock-" + "api-key-do-not-log"
    output = tmp_path / "output.txt"
    # Put the synthetic key in the child environment, not the command arguments.
    code = f"import os; print(os.environ[{TOKEN_ENV!r}]); raise SystemExit(1)"
    rc = adapter.run_process([sys.executable, "-c", code], tmp_path, output=output,
                             env={TOKEN_ENV: fake}, secret=fake)
    assert rc == 1 and "REDACTED" in output.read_text()
    assert fake not in output.read_text()
    assert fake not in json.dumps(scrub({"messages": [{"content": fake}]}, fake))


def test_worker_trajectory_serialization_does_not_persist_model_secret(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("MSWEA_GLOBAL_CONFIG_DIR", str(tmp_path / "mini"))
    import minisweagent.agents.default
    import minisweagent.models

    fake = "bedrock-" + "api-key-for-model-only"
    monkeypatch.setenv(TOKEN_ENV, fake)
    monkeypatch.chdir(tmp_path)

    class SyntheticAgent:
        def __init__(self, model, environment, output_path, **kwargs):
            self.path = output_path
            assert model == "synthetic"

        def serialize(self, *args):
            return {"messages": [{"content": fake}]}

        def add_messages(self, *messages):
            assert fake not in str(messages)
            return messages

        def run(self, task):
            self.add_messages({"content": fake})
            self.path.write_text(json.dumps(self.serialize()))
            return {"exit_status": "Submitted", "submission": fake}

    monkeypatch.setattr(minisweagent.agents.default, "DefaultAgent", SyntheticAgent)
    monkeypatch.setattr(minisweagent.models, "get_model", lambda *args, **kwargs: "synthetic")
    trajectory = tmp_path / "trajectory.json"
    assert adapter.run_worker("task", trajectory, 0.75, 45, protected=True) == 0
    assert fake not in trajectory.read_text() and "REDACTED" in trajectory.read_text()
    assert fake not in capsys.readouterr().out
