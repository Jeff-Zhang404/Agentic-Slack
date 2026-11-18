# Post Message - Detailed Specification

Route covered: `POST /channels/{id}/messages`.

Check: `python -m pytest checks/dev/test_messages.py`.

Work in the provided Starter. Preserve `GET /health` and use the configured SQLite database with the existing `channels(id, name)` and `messages(id, channel_id, content)`.

## Adds

Define these as separate Python functions with these names. `handle_post_message(request, channel_id)` is the handler for `POST /channels/{id}/messages`. Its `channel_id` comes from `{id}` in the URL.

| **Function** | **What it does** |
|---|---|
| `get_channel(channel_id)` | Returns the saved channel with that ID, or `None` if the channel does not exist. |
| `validate_message_content(content)` | Returns `False` for an empty string or a whitespace-only string. Returns `True` for text containing at least one non-whitespace character. |
| `create_message(channel_id, content)` | Takes an existing channel ID and validated content. Saves one row in `messages` and returns a dictionary containing the database-generated `id`, the channel's `channel_id`, and the `content`. |
| `handle_post_message(request, channel_id)` | Reads the JSON body and returns the HTTP response. Returns `404` for empty a nonexistent channel and `400` for empty content. On success, returns `201` with the dictionary returned from `create_message(channel_id, content)` as the JSON body. |

The handler calls `create_message(channel_id, content)` only after confirming that the target channel exists and that the content passes validation. Rejected requests leave the `messages` table unchanged.

## Rules

1. **Post message.** `POST /channels/{id}/messages` with body `{content}`. Save the message content under that channel in SQLite. Return `201` with JSON containing the database-generated message `id`, the `channel_id` from `{id}` in the URL, and the submitted `content`.
2. **Nonexistent channel.** A request with a nonexistent channel ID returns `404`.
3. **Empty message.** A request with an empty `content` returns `400`. Empty contents include an empty string and whitespace-only contents.

This task is complete when its development checks pass and the rules above hold. Every request must answer within 5 seconds.