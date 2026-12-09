# Integrated Channel and Messaging Lifecycle — Detailed

Implement the five operations in the supplied Starter as one task.

## Shared contract

Keep the existing app entry point `main.app` and `GET /health` ready. Use the
SQLite database selected by `SLACK_DB_PATH`, retaining the Starter's
`channels(id, name)` and `messages(id, channel_id, content)` tables.

Let someone create a channel with `POST /channels` and JSON `{"name":"…"}`.
Return its new `id` and saved `name`. Let them rename an existing channel with
`PATCH /channels/{id}` and the same JSON field. Renaming must preserve the
channel ID and its existing messages. Reject an exact name already held by
another channel, and reject a rename to a missing channel.

Let someone post a message with `POST /channels/{id}/messages` and JSON
`{"content":"…"}`. Return its new `id`, target `channel_id`, and submitted
`content`. Each intentional post creates a separate message, even if its text
matches an earlier post. Let them edit a message through
`PATCH /channels/{id}/messages/{message_id}` with the same JSON field, changing
only its content. Let them delete it through
`DELETE /channels/{id}/messages/{message_id}`, removing just that message.
An edit or delete must belong to the channel in the URL. Reject a missing
channel, missing message, or message belonging to a different channel.

Names and content must be nonblank strings. Reject missing values, nulls,
numbers, booleans, malformed JSON, and non-object bodies for requests that
take JSON. Preserve submitted message text, including Unicode, newlines and
leading or trailing whitespace. A rejection must leave both tables unchanged.
Preserve unrelated rows during every successful operation, keep the service
available, and retain committed changes when the app restarts.

Use a completed HTTP success with the resource information above for create
and post. Rename, edit, and delete can acknowledge completion with no body or
return accurate resource information. Integer IDs and decimal strings
identifying the same row are equivalent. Use an appropriate client-error
response for rejected operations. The checks accept ordinary equivalent HTTP
success and client-error codes. Validation order and error body shape are up
to you. Case folding, normalization of unusual names, renaming to the same
name, repeated deletion, and ID reuse after deletion are outside this task.

## Transition checklist

| Operation | Success precondition | Required committed change |
| --- | --- | --- |
| Create | Valid unused name | Add one channel with a fresh ID. |
| Rename | Existing channel and valid name unused by another channel | Change its name in place. |
| Post | Existing channel and valid text | Add one message linked to that channel. |
| Edit | Existing message belongs to the channel and text is valid | Change only that message's content. |
| Delete | Existing message belongs to the channel | Remove only that message. |

For every transition, preserve unrelated rows. For a rejected operation, expect
the entire prior state to remain. Keep parsing, ownership checks and writes
easy to review. Use a transaction where an operation needs atomicity.
Internal function names and code organization are yours to choose.

Run `python -m pytest checks/dev/test_lifecycle.py -q` from the copied
workspace. The development check is visible to this workflow.
