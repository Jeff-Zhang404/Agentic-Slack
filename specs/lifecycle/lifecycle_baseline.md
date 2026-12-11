# Integrated Channel and Messaging Lifecycle

Implement this whole workflow in the supplied Starter in one run. A person
should be able to create a channel, post messages, rename the channel, and
then edit or remove its messages without breaking prior data.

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
