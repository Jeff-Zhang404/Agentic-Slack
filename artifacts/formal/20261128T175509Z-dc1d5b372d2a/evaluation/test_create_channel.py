"""Score only Create Channel behavior and the preserved health route."""

import pytest


def test_health(call):
    """Check that the original health endpoint remains available."""
    assert call("/health", method="GET").status_code == 200


def test_create_then_repeat(call, snapshot):
    """Match the response to the stored row, then reject a repeated request."""
    name = "  Café / planning  "
    channels, messages = snapshot()
    response = call("/channels", {"name": name})
    assert response.status_code == 201
    data = response.json()
    assert type(data["id"]) is int and data["name"] == name
    expected = sorted(channels + [(data["id"], name)]), messages
    assert snapshot() == expected
    assert call("/channels", {"name": name}).status_code == 409
    assert snapshot() == expected


def test_case_distinction(call, snapshot):
    """Accept a new spelling that differs from a stored channel only by case."""
    channels, messages = snapshot()
    response = call("/channels", {"name": "PLANNING"})
    assert response.status_code == 201
    data = response.json()
    assert type(data["id"]) is int and data["name"] == "PLANNING"
    assert snapshot() == (sorted(channels + [(data["id"], "PLANNING")]), messages)


@pytest.mark.parametrize("raw", [
    b'{"label":"new"}', b'{"name":null}', b'{"name":false}', b'{"name":""}',
    b'{"name":" \\r\\n "}', b'{"name":', b'["Planning"]', b'"Planning"',
])
def test_rejection_preserves_state(raw, call, snapshot):
    """Reject invalid bodies while preserving every existing row."""
    before = snapshot()
    assert call("/channels", raw=raw).status_code == 400
    assert snapshot() == before
