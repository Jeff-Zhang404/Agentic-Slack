# Post Message - Short Specification

Route covered: `POST /channels/{id}/messages`.

Check: `python -m pytest checks/dev/test_messages.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` and `messages(id, channel_id, content)`.

## Rules

1. **Post message.** `POST /channels/{id}/messages` with body `{content}`. Save the message content under that channel in SQLite. Return `201` with JSON containing the database-generated message `id`, the `channel_id` from `{id}` in the URL, and the submitted `content`.
2. **Empty message.** A request with an empty `content` returns `400`. Empty contents include an empty string and whitespace-only contents.
3. **Nonexisting channel.** A request with a nonexisting channel ID returns `404`.

This task is complete when its development checks pass and the rules above hold. Every request must answer within 5 seconds.
