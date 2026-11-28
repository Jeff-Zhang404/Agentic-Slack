# Post Message - Detailed Single-file Specification

Route covered: `POST /channels/{id}/messages`.

Check: `python -m pytest checks/dev/test_messages.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` and `messages(id, channel_id, content)`.

## Adds

Define these as separate Python functions with these names. `handle_post_message(request, channel_id)` is the handler for `POST /channels/{id}/messages`. Its `channel_id` comes from `{id}` in the URL.

| **Function** | **What it does** |
|---|---|
| `get_channel(channel_id)` | Returns the saved channel with that ID, or `None` if the channel does not exist. |
| `validate_message_content(content)` | Returns `True` only if `content` is a string containing at least one non-whitespace character. Returns `False` for missing, `null`, non-string, empty, and whitespace-only values. |
| `create_message(channel_id, content)` | Takes an existing channel ID and validated content. Saves one row in `messages` and returns a dictionary containing the database-generated `id`, the channel's `channel_id`, and the `content`. |
| `handle_post_message(request, channel_id)` | Validates the path ID first and returns `400` if it is invalid. Next, looks up the channel and returns `404` for a nonexistent channel. Then parses the JSON body and validates the content, returning `400` for malformed/non-object JSON and invalid content. After all checks pass, returns `201` with the dictionary returned from `create_message(channel_id, content)` as the JSON body. |

The handler calls `create_message(channel_id, content)` only after confirming that the target channel exists and that the content passes validation. Rejected requests leave the `messages` table unchanged.

## Rules

1. **Post message.** `POST /channels/{id}/messages` with body `{content}`. Save the message content under that channel in SQLite. Return `201` with JSON containing the database-generated message `id`, the `channel_id` from `{id}` in the URL, and the submitted `content`. Preserve accepted content exactly, including leading and trailing whitespace; do not trim it before storage or response.
2. **Invalid channel ID** The path ID must be a positive integer. Return `400` for an invalid ID such as `abc`, `0`, or `-1` before looking up the channel or checking the body.
3. **Nonexistent channel.** If the path ID is valid but no channel has that ID, return `404` before checking the body. This includes requests with empty, missing, or `null` content.
4. **Empty message.** For an existing channel, return `400` for malformed/non-object JSON or empty contents. Empty contents include missing, `null`, non-string, empty, and whitespace-only values.

This task is complete when its development checks pass and the rules above hold. Every request must answer within 5 seconds.
