# Create Channel - Short Single-file Specification

Route covered: `POST /channels`.

Check: `python -m pytest checks/dev/test_channels.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` table.

## Rules

1. **Create channel.** `POST /channels` with body `{name}`. Save one channel in SQLite. Return `201` with JSON containing the database-generated `id` and the submitted `name`. Preserve the accepted name exactly, including leading and trailing whitespace; do not trim it before storage or response.
2. **Empty name.**  A request with an empty `name` returns `400` and creates no channel. Empty names include missing, `null`, non-string, empty, and whitespace-only values. The request body must be a JSON object; return `400` for malformed or non-object JSON, with no database writes.
3. **Duplicate name.** A request with a `name` of an existing channel returns `409` and creates no channel. The duplication checking is case-sensitive.

This task is complete when it passes all checks and the rules above hold. Every request must answer within 5 seconds.
