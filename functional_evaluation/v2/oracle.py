"""An independent SQLite observer and the response/state transition predicates."""

from contextlib import closing
import re
import sqlite3

from .adapter import EvaluationIssue


SUCCESS = [200, 201]
HEALTH = [200, 204]
REJECTIONS = {"invalid": [400, 422], "duplicate": [400, 409, 422], "absent": [400, 404, 410, 422]}


def observe(path):
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=1)) as db:
            db.execute("BEGIN")
            channels = db.execute("SELECT id, name FROM channels ORDER BY id").fetchall()
            messages = db.execute("SELECT id, channel_id, content FROM messages ORDER BY id").fetchall()
    except sqlite3.OperationalError as exc:
        if not path.exists() or str(exc).startswith(("no such table:", "no such column:")):
            raise EvaluationIssue("candidate_failure", "Configured SQLite projections are unavailable") from exc
        raise EvaluationIssue("unresolved", f"Cannot observe SQLite state: {exc}") from exc
    except sqlite3.DatabaseError as exc:
        raise EvaluationIssue("unresolved", f"Cannot read SQLite state: {exc}") from exc
    return {"channels": channels, "messages": messages}


def seed(path, fixture):
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=rw", uri=True, timeout=1)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executemany("INSERT INTO channels (id, name) VALUES (?, ?)", fixture["channels"])
            db.executemany("INSERT INTO messages (id, channel_id, content) VALUES (?, ?, ?)",
                           fixture["messages"])
    except sqlite3.IntegrityError as exc:
        raise EvaluationIssue("unresolved", f"Candidate schema rejected the shared fixture: {exc}") from exc
    except sqlite3.Error as exc:
        raise EvaluationIssue("unresolved", f"Cannot seed the candidate database: {exc}") from exc


def identifier(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]+", value):
        digits = value.lstrip("0")
        value = int(digits) if 0 < len(digits) <= 19 else None
    return value if type(value) is int and 0 < value <= (1 << 63) - 1 else None


def invariants(state):
    channels, messages = state["channels"], state["messages"]
    channel_ids = {row[0] for row in channels}
    return (
        len(channel_ids) == len(channels)
        and len({row[0] for row in messages}) == len(messages)
        and len({row[1] for row in channels}) == len(channels)
        and all(identifier(cid) is not None and isinstance(name, str) and name.strip()
                for cid, name in channels)
        and all(identifier(mid) is not None and cid in channel_ids
                and isinstance(content, str) and content.strip() for mid, cid, content in messages)
    )


def transition(step, before, response, after, witnessed):
    """Predict the state, then compare the full committed projections."""
    expected = {table: values.copy() for table, values in before.items()}
    body, status = response.get("body"), response["status"]
    outcome = step["expect"]
    errors = []
    if outcome in {"create", "post"}:
        if status not in SUCCESS:
            errors.append("Expected a completed operation with resource information")
        if not isinstance(body, dict):
            body = {}
        rid = identifier(body.get("id"))
        if outcome == "create":
            table, row = "channels", (rid, step["request"]["json"]["name"])
            if body.get("name") != row[1]:
                errors.append("Returned name differs from the requested fixture name")
        else:
            table, row = "messages", (rid, step["channel"], step["request"]["json"]["content"])
            if identifier(body.get("channel_id")) != row[1] or body.get("content") != row[2]:
                errors.append("Returned association or message content is incorrect")
        if rid is None or rid in {record[0] for record in before[table]}:
            errors.append("Response must identify a fresh resource")
        else:
            expected[table] = sorted([*expected[table], row])
    elif outcome == "health":
        if status not in HEALTH:
            errors.append("Health request did not succeed")
    elif status not in REJECTIONS[outcome]:
        errors.append(f"Response does not indicate the expected {outcome} rejection")
    if expected != after:
        errors.append("Committed state differs from the expected delta or frame")
    integrity = bool(invariants(after))
    if not integrity:
        errors.append("Committed state violates a shared invariant")
    verdict = "fail" if errors else "pass"
    if outcome in REJECTIONS and not witnessed and verdict == "pass":
        verdict = "blocked"
        errors.append("No successful positive witness for this method and request path")
    return {"status": verdict, "reasons": errors, "expected": expected, "integrity": integrity}


def probe_transition(step, before, response, after):
    """Prove an ordinary request reached a working writer, without grading its contract."""
    is_create = step["expect"] == "create"
    table, key = ("channels", "name") if is_create else ("messages", "content")
    text = step["request"]["json"][key]
    old_ids = {row[0] for row in before[table]}
    wrote_sample = any(row[0] not in old_ids and row[-1] == text for row in after[table])
    available = response["status"] in SUCCESS and wrote_sample
    return {
        "status": "pass" if available else "fail",
        "reasons": [] if available else ["Ordinary request did not demonstrate a committed operation"],
        "integrity": bool(invariants(after)),
    }
