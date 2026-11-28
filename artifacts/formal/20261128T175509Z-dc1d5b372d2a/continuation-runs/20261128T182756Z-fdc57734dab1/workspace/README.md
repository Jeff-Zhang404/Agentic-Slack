# Agentic-Slack Starter

`main.py` defines the FastAPI app and its routes. `db.py` provides SQLite
connections and schema initialization. `requirements.txt` pins the direct
runtime dependencies.

## Local setup

Use Python 3.10 or later. From the repository root, using a virtual environment:

```sh
python -m pip install -r starter_app/requirements.txt
python -m uvicorn main:app --app-dir starter_app
```

Open `http://127.0.0.1:8000/docs` for the route list.

| Route | Starter behavior |
| --- | --- |
| `GET /health` | `200 OK` with `{"status":"ok"}` |
| `POST /channels` | `501 Not Implemented` for requests such as `{"name":"general"}` |
| `POST /channels/{id}/messages` | `501 Not Implemented` for requests such as `{"content":"hello"}` |

The Coding Agent implements request validation, channel creation, duplicate-name
responses, channel lookup, message creation, and business error precedence.

## SQLite

FastAPI's startup lifecycle calls `init_db()`. The schema has
`channels(id, name)` with unique names and `messages(id, channel_id, content)`
with a foreign key to channels. Calling `init_db()` again preserves data.
`db.connect(database_path)` enables foreign keys for each connection. Callers
manage transactions and close connections.

`SLACK_DB_PATH` takes a SQLite file path. It defaults to `slack.sqlite3` under
the working directory when the app is created. The parent directory must exist.
The setup command above keeps the database at the repository root. Keep runtime
database files outside `starter_app/` so the Runner copies a clean Starter.
For tests, `create_app(database_path=tmp_path / "test.sqlite3")` selects a
fresh database and takes precedence over the environment variable. Use
`TestClient` as a context manager so the startup lifecycle runs.

## Runner integration

Pass `--starter ./starter_app` from the repository root in either mode. The
Runner copies its contents into `runs/<run_id>/workspace/` and starts the
Agent and pytest from that directory. There, import `from main import app` or
`from main import create_app`, and launch with `python -m uvicorn main:app`.
Run with `SLACK_DB_PATH` unset or use a distinct file per workspace.
The same absolute override in two runs points to the same database. Set an
environment override before importing the module-level `app`.

C1 infrastructure tests live outside the copied Starter in `tests/starter/`. To
run them locally from the repository root:

```sh
python -m pip install pytest==8.3.5 httpx==0.28.1
python -m pytest tests/starter/
```
