# Create Channel - Detailed Specification

Route covered: `POST /channels`.

Check: `python -m pytest checks/dev/test_channels.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` table.

## Adds

Define these as separate Python functions with these names. The `POST /channels` handler calls them to validate the submitted name, store the channel, and build the response.

| **Function** | **What it does** |
|---|---|
| `validate_channel_name(name)` | Returns `False` for a empty name or whitespace-only names and `True` otherwise. |
| `create_channel(name)` | Takes a validated name. Returns `None` on a duplicate name and leaves the table unchanged. Otherwise, saves one row in `channels` and returns a dictionary with the saved channel's database-generated `id` and its `name`. |
| `handle_create_channel(request)` | Reads `name` from the JSON request and returns the HTTP response. Returns `400` for an empty name and `409` for a duplicate name. On success, returns `201` with the dictionary from channel_to_json(channel) as the JSON body. |

The handler calls `validate_channel_name(name)` first and returns `400` if it returns `False`. If it returns `True`, the handler calls `create_channel(name)` and returns `409` if it returns `None`. On success, the handler returns the dictionary returned from `create_channel(name)` as the response body with HTTP `201`.

## Rules

1. **Create channel.** `POST /channels` with body `{name}`. Save one channel in SQLite. Return `201` with JSON containing the database-generated `id` and the submitted `name`.
2. **Empty name.**  A request with an empty `name` returns `400` and creates no channel. Empty names include an empty string and whitespace-only names.
3. **Duplicate name.** A request with a `name` of an existing channel returns `409` and creates no channel.

This task is complete when it passes all checks and the rules above hold. Every request must answer within 5 seconds.
