# Integrated Channel and Messaging Lifecycle — Detailed

Implement the five operations in the supplied Starter as one task.

## Shared contract

Keep the existing app entry point `main.app` and `GET /health` ready. Use the
SQLite database selected by `SLACK_DB_PATH`, retaining the Starter's
`channels(id, name)` and `messages(id, channel_id, content)` tables.

Let someone create a channel with `POST /channels` and JSON `{"name":"…"}`.
Return its new `id` and saved `name`, and reject a name already in use. Let them
rename an existing channel with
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

## Preconditions, postconditions, and frames

| Operation | Preconditions | Postcondition and response | Frame |
| --- | --- | --- | --- |
| Create | JSON object with a valid unused name. | Commit one channel with a fresh ID and return its ID and saved name. | Existing channels and every message are unchanged. |
| Rename | Channel exists. The submitted name is valid and belongs to no other channel. | Commit the new name for the same channel ID and acknowledge completion. | All other channels and every message are unchanged. |
| Post | Channel exists. JSON object contains valid content. | Commit one new message linked to that channel. Return its ID, channel ID, and exact content. | Existing messages and all channels are unchanged. |
| Edit | Channel and scoped message exist. JSON object contains valid content. | Commit the new content on that message and acknowledge completion. | Message ID and channel association, all other messages, and all channels are unchanged. |
| Delete | Channel and scoped message exist. | Commit removal of that message and acknowledge completion. | All channels and every other message are unchanged. |

For inputs that violate a precondition, return a relevant client error and
leave both tables unchanged. Reject malformed and non-object bodies and
missing, null, non-string, empty or blank input fields. Reject exact
name collisions on create or rename. Reject absent channels and absent or
wrong-channel messages as applicable. Scope edit and delete to both URL
identifiers, so the existence of an ID in another channel never permits an
update or deletion. Preserve availability after rejection and maintain the
committed state across app restart.

## Implementation decomposition

Use small functions with these responsibilities in the Detailed workflow.
The names below make the requested decomposition concrete. The independent
evaluator measures only the outcomes in the shared contract.

| Suggested function | Responsibility |
| --- | --- |
| `read_text_field(request, field)` | Parse the object and validate the named nonblank string without changing submitted message text. |
| `find_channel(connection, channel_id)` | Resolve a channel ID where an operation needs to check existence. |
| `create_channel(name)` | Write the new channel and obtain its generated ID. |
| `rename_channel(channel_id, name)` | Update only the name of an existing channel. |
| `post_message(channel_id, content)` | Insert one message and report its new ID and channel association. |
| `edit_message(channel_id, message_id, content)` | Update the scoped message and distinguish a missing target from a successful write. |
| `delete_message(channel_id, message_id)` | Delete the scoped message and distinguish a missing target from a successful write. |

Have route handlers translate validation, collision, and missing-target
outcomes into appropriate HTTP responses. Use parameterized SQL and use the
Starter's uniqueness and foreign key constraints. Keep each write atomic and
commit before acknowledging completion. A scoped SQL predicate can check
ownership as part of an edit or delete. Avoid implementing a fixed validation
order or replacing the Starter database at startup.

Run `python -m pytest checks/dev/test_lifecycle.py -q` from the copied
workspace. This check is visible only to the Detailed workflow.
