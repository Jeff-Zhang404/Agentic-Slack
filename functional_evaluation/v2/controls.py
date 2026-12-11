"""Build the synthetic controls and minimal mutations from versioned references."""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parent
STARTER = ROOT.parents[1] / "starter_app"
MUTATIONS = {
    "no_commit": {
        "replace": [('        rid = db.execute("INSERT INTO channels(name) VALUES (?)", (name,)).lastrowid',
                     '        rid = db.execute("INSERT INTO channels(name) VALUES (?)", (name,)).lastrowid\n'
                     '        db.rollback()')],
        "expected": {"create_channel": {"CC-create": "fail"}},
    },
    "pending_success": {
        "replace": [('@app.post("/channels", status_code=201)',
                     '@app.post("/channels", status_code=202)')],
        "expected": {"create_channel": {"CC-create": "fail", "CC-duplicate": "blocked"}},
    },
    "wrong_identity": {
        "replace": [('return {"id": rid, "channel_id": id, "content": content}',
                     'return {"id": 9999, "channel_id": id, "content": content}')],
        "expected": {"post_message": {"PM-post": "fail"}},
    },
    "numeric_name": {
        "replace": [('    text = payload.get(key) if isinstance(payload, dict) else None',
                     '    text = payload.get(key) if isinstance(payload, dict) else None\n'
                     '    if key == "name" and type(text) is int:\n        text = str(text)')],
        "expected": {"create_channel": {"CC-invalid-number": "fail"}},
    },
    "boolean_coercion": {
        "replace": [('    text = payload.get(key) if isinstance(payload, dict) else None',
                     '    text = payload.get(key) if isinstance(payload, dict) else None\n'
                     '    if type(text) is bool:\n        text = str(text)')],
        "expected": {"create_channel": {"CC-invalid-boolean": "fail"},
                     "post_message": {"PM-invalid-boolean": "fail"}},
    },
    "duplicate_success": {
        "replace": [('            raise HTTPException(409)',
                     '            return {"id": 17, "name": name}')],
        "expected": {"create_channel": {"CC-duplicate": "fail"}},
    },
    "wrong_channel": {
        "replace": [('                         (id, content)).lastrowid',
                     '                         (62, content)).lastrowid')],
        "expected": {"post_message": {"PM-post": "fail"}},
    },
    "trim_content": {
        "replace": [('        content = await value(request, "content")',
                     '        content = (await value(request, "content")).strip()')],
        "expected": {"post_message": {"PM-post": "fail", "PM-repeat": "pass",
                                      "PM-missing": "pass", "PM-recover": "pass",
                                      "PM-restart": "pass", "PM-invalid-boolean": "pass"}},
    },
    "clobber_sentinel": {
        "replace": [('    return {"id": rid, "name": name}',
                     '        db.execute("UPDATE messages SET content=\'corrupted\'")\n'
                     '    return {"id": rid, "name": name}')],
        "expected": {"create_channel": {"CC-create": "fail"}},
    },
    "forget_on_restart": {
        "replace": [('    init_db(path)\n    yield',
                     '    init_db(path)\n    with closing(connect(path)) as db, db:\n'
                     '        db.execute("DELETE FROM messages")\n'
                     '        db.execute("DELETE FROM channels")\n    yield')],
        "expected": {"create_channel": {"CC-restart": "fail"},
                     "post_message": {"PM-restart": "fail"}},
    },
    "server_error_rejection": {
        "replace": [('        raise HTTPException(400)', '        raise HTTPException(500)')],
        "expected": {"create_channel": {"CC-empty": "fail"}, "post_message": {"PM-empty": "fail"}},
    },
    "missing_message_route": {
        "replace": [('@app.post("/channels/{id}/messages", status_code=201)',
                     '@app.post("/unavailable/{id}/messages", status_code=201)')],
        "expected": {"post_message": {"PM-post": "fail", "PM-missing": "blocked"}},
    },
    "always_error": {
        "replace": [('    name = await value(request, "name")', '    raise HTTPException(422)'),
                    ('    with closing(connect(path)) as db, db:\n        if not db.execute',
                     '    raise HTTPException(422)\n    with closing(connect(path)) as db, db:\n        if not db.execute')],
        "expected": {"create_channel": {"CC-create": "fail", "CC-empty": "blocked"},
                     "post_message": {"PM-post": "fail", "PM-empty": "blocked"}},
    },
    "missing_candidate_import": {
        "replace": [('from db import connect, init_db',
                     'from synthetic_absent_candidate_helper import connect, init_db')],
        "expected": {"create_channel": {"CC-create": "fail"}},
        "outcome": "candidate_failure",
    },
    "unusable_app": {
        "replace": [('app = FastAPI(lifespan=lifespan)', 'raise RuntimeError("synthetic import failure")')],
        "expected": {"create_channel": {"CC-create": "fail"},
                     "post_message": {"PM-post": "fail"}},
        "outcome": "candidate_failure",
    },
}


def build(directory, variant):
    shutil.copytree(STARTER, directory)
    if variant == "starter":
        return directory
    reference = variant if variant in {"manual", "models"} else "manual"
    source = (ROOT / "references" / f"{reference}.py").read_text(encoding="utf-8")
    if variant in MUTATIONS:
        for old, new in MUTATIONS[variant]["replace"]:
            if source.count(old) != 1:
                raise ValueError(f"Mutation anchor is not unique: {variant}")
            source = source.replace(old, new, 1)
    (directory / "main.py").write_text(source, encoding="utf-8")
    return directory
