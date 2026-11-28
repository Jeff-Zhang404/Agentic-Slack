"""Score only Post Message behavior and the preserved health route."""

import pytest


def test_health(call):
    """Check that the original health endpoint remains available."""
    assert call("/health", method="GET").status_code == 200


def test_messages_stay_in_their_channels(call, snapshot):
    """Follow two writes across channels and match returned IDs to committed rows."""
    channels, messages = snapshot()
    for target, text in [(73, "  café review  "), (14, "line one\nline two")]:
        response = call(f"/channels/{target}/messages", {"content": text})
        assert response.status_code == 201
        data = response.json()
        assert type(data["id"]) is int and type(data["channel_id"]) is int
        assert (data["channel_id"], data["content"]) == (target, text)
        messages = sorted(messages + [(data["id"], target, text)])
        assert snapshot() == (channels, messages)


@pytest.mark.parametrize(("target", "raw", "status"), [
    ("no-id", b'{"content":"valid"}', 400), ("-7", b'{"content":', 400),
    ("0", b'{}', 400), ("4041", b'{"content":"valid"}', 404),
    ("4041", b'{"content":', 404), ("4041", b'[true]', 404),
    ("14", b'{"message":"wrong field"}', 400), ("14", b'{"content":null}', 400),
    ("14", b'{"content":true}', 400), ("73", b'{"content":""}', 400),
    ("73", b'{"content":" \\r\\n "}', 400), ("73", b'{"content":', 400),
    ("73", b'["text"]', 400), ("14", b'"text"', 400),
])
def test_validation_priority(target, raw, status, call, snapshot):
    """Check path, channel lookup, and payload precedence with existing data."""
    before = snapshot()
    assert call(f"/channels/{target}/messages", raw=raw).status_code == status
    assert snapshot() == before
