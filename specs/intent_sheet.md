# Intent Sheet

This document maps each task's baseline natural-language prompt, developer intent, constraints, structured specifications, and development checks. For a Baseline run, give the agent only the corresponding Baseline prompt; do not include this intent sheet, the Short/Detailed specifications, or development-test feedback. For a structured-specification run, select the corresponding specification and let the runner supply the agreed development-test feedback.

## Task A - Create Channel

### Baseline prompt

[`create_channel_baseline.md`](./create_channel/create_channel_baseline.md) - the natural-language prompt used for the Baseline run.

### Developer intent

Allow a user to create a Slack-like channel with a user-provided name. Store the channel in SQLite, return its database-generated identifier, and reject invalid or already-used names without creating a channel.

### Constraints

- **Route:** `POST /channels` with JSON object body `{name}`. `name` is a user-supplied string.
- **Success:** Save exactly one row in `channels(id, name)` and return HTTP `201` with JSON containing `id` and the submitted `name`.
- **Empty or invalid name:** Return HTTP `400` and create no channel if `name` is missing, `null`, not a string, empty, or whitespace-only. Malformed JSON or a non-object JSON body also returns `400`.
- **Duplicate name:** Return HTTP `409` without modifying `channels` when an identical name already exists. Channel names are **case-sensitive**: `general` and `General` are distinct.
- **Validation order:** Validate the request and name before checking for a duplicate. Do not trim or otherwise change an accepted name before storage or response.
- **Environment:** Work in the provided Starter, use its configured SQLite database, and preserve `GET /health`.
- **Request latency:** Each HTTP request must complete within 5 seconds.

### Specifications

- **Short:** [`create_channel_short_single-file.md`](./create_channel/create_channel_short_single-file.md) - observable rules, without required implementation functions.
- **Detailed:** [`create_channel_detailed_single-file.md`](./create_channel/create_channel_detailed_single-file.md) - the same behavioral contract plus `Adds`: specific implementation functions and handler responsibilities.

### Checks

- **Proposed development-test command:** `python -m pytest checks/dev/test_channels.py` .
- The checks should cover successful persistence/response, empty and whitespace-only names, duplicate names, distinct case, invalid JSON bodies, missing/`null`/wrong-type `name`, validation order, and no writes on rejected requests.

## Task B - Post Message

### Original prompt

[`post_message_baseline.md`](./post_message/post_message_baseline.md) - the natural-language prompt used for the Baseline run.

### Developer intent

Allow a user to send messages to an existing Slack-like channel. Store the message in SQLite, and return a response containing the new message and the channel to which it belongs. Reject invalid channel identifiers, nonexistent channels, and invalid message content without writing a message.

### Constraints

- **Route:** `POST /channels/{id}/messages`, where `{id}` is the target channel's ID; JSON object body `{content}`. `channel_id` is not required in the request body.
- **Success:** Save a row in `messages(id, channel_id, content)` and return HTTP `201` with JSON containing database-generated message `id`, `channel_id` from the URL, and the originally submitted `content`.
- **Invalid path ID:** Return HTTP `400` if `{id}` is not a positive integer.
- **Nonexistent channel:** Return HTTP `404` if a channel ID is valid but does not exist.
- **Invalid content/body:** For an existing channel, return HTTP `400` on malformed/non-object JSON, missing/`null`/non-string `content`, or empty/whitespace-only `content`.
- **Validation Order:** Check path ID format first, then channel existence, then request body/content. A syntactically valid but nonexistent channel takes precedence over invalid or empty content (`404`).
- **Environment:** Work in the provided Starter, use its configured SQLite database, and preserve `GET /health`.
- **Request latency:** Each HTTP request must complete within 5 seconds.

### Specifications

- **Short:** [`post_message_short_single-file.md`](./post_message/post_message_short_single-file.md) - observable rules, without required implementation functions.
- **Detailed:** [`post_message_detailed_single-file.md`](./post_message/post_message_detailed_single-file.md) - the same behavioral contract plus `Adds`: specific implementation functions and handler responsibilities.

### Checks

- **Proposed development-test command:** `python -m pytest checks/dev/test_messages.py` 
- The checks should cover successful persistence/response, missing/nonexistent/invalid channel IDs, empty/whitespace-only/missing/`null`/wrong-type content, validation order, and no writes on rejected requests..
- To test content validation independently, must first ensure that the requested channel exists.
