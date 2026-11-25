# Post Message - Short Single-file Specification

Route covered: `POST /channels/{id}/messages`.

Check: `python -m pytest checks/dev/test_messages.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` and `messages(id, channel_id, content)`.

## Rules

1. **Post message.** `POST /channels/{id}/messages` with body `{content}`. Save the message content under that channel in SQLite. Return `201` with JSON containing the database-generated message `id`, the `channel_id` from `{id}` in the URL, and the submitted `content`. Preserve accepted content exactly, including leading and trailing whitespace; do not trim it before storage or response.
2. **Invalid channel ID** The path ID must be a positive integer. Return `400` for an invalid ID such as `abc`, `0`, or `-1` before looking up the channel or checking the body.
3. **Nonexistent channel.** If the path ID is valid but no channel has that ID, return `404` before checking the body. This includes requests with empty, missing, or `null` content.
4. **Empty message.** For an existing channel, return `400` for malformed/non-object JSON or empty contents. Empty contents include missing, `null`, non-string, empty, and whitespace-only values. Rule 2, 3, 4 are checked in the order of 2, 3, 4.

This task is complete when its development checks pass and the rules above hold. Every request must answer within 5 seconds.
