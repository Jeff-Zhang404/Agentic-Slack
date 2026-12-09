# V2 shared functional requirements

**Review status:** Executable draft. Publish the approved shared contract to both
workflows before a new run. V2 scores two standalone tasks. The earlier
integrated lifecycle proposal is deferred.

## Sources and boundaries

- [Create Channel prompt](../specs/create_channel/create_channel_baseline.md)
  requires creating, saving, and returning a named channel and rejecting empty
  or duplicate names without creating a channel.
- [Post Message prompt](../specs/post_message/post_message_baseline.md)
  requires saving text to an existing channel, returning its message ID,
  channel ID and submitted text, and rejecting empty text or a nonexistent channel.
- The [Starter](../starter_app/README.md) supplies the service, health endpoint
  and persistence interface. [Create Channel Detailed](../specs/create_channel/create_channel_detailed_single-file.md)
  and [Post Message Detailed](../specs/post_message/post_message_detailed_single-file.md)
  specify additional behavior and implementation guidance for the earlier comparison.
  Existing development checks retain their original contract.

The mandatory interoperability surface is ASGI `main.app`, a working
`GET /health`, and the existing Starter SQLite file configured by
`SLACK_DB_PATH`. The evaluator reads `channels(id, name)` and
`messages(id, channel_id, content)` from that file. Each candidate implements
only its assigned operation.

| Task | Request | Required success information |
| --- | --- | --- |
| Create Channel | `POST /channels` with JSON `{"name":"…"}` | The new `id` and saved `name`. |
| Post Message | `POST /channels/{channel_id}/messages` with JSON `{"content":"…"}` | The new `id`, target `channel_id`, and submitted `content`. |

Response IDs may be JSON integers or ASCII decimal strings representing the
same positive SQLite row identifiers, including zero-padded forms. The decoded
integer must fit the positive signed SQLite integer range. Boolean and wrong-row IDs fail. Extra fields are permitted.
Accepted message content must match the decoded submitted string, including
whitespace, Unicode and newlines. JSON escaping remains an implementation choice.

## State transitions and evidence

Let `S = (C, M)`, where `C[c] = name` and `M[m] = (channel_id, content)`
are maps of committed rows. With request `a`, the application yields
`(S', r) = F(S, a)`. The oracle checks the response `r` independently of
the persisted delta. Every row outside the specified delta must be unchanged.
An input rejection requires a relevant client response and `S' = S`.

| ID | Origin | Preconditions and acceptance criterion | Justification |
| --- | --- | --- | --- |
| CC-01 | Original goal | Under a usable database, submit a distinct ordinary name. Return a fresh ID and the name. Add exactly that channel, preserving the message table and unrelated channels. | Shows a caller can create and identify a durable channel. |
| CC-02 | Original goal | Reject an exact duplicate of a fixture channel or a channel created earlier in the sequence, and reject an empty name. Preserve both tables. In the sequence, a later distinct create still succeeds. | Prevents duplicate or nameless resources. |
| CC-03 | Prospective clarification | On the same available endpoint, reject missing, null, non-string (including numbers and booleans) and blank values, malformed JSON, and non-object JSON. Preserve both tables. | These inputs supply no valid name under the public text/JSON interface. |
| PM-01 | Original goal, exact boundary fidelity clarified | With the target present, submit valid text. Return a fresh message ID, correct channel and exact text. Append exactly that record, preserving both tables otherwise. | Verifies committed delivery to the intended channel and content fidelity. |
| PM-02 | Original goal | Send to a well-formed missing channel with valid text, or send empty text to an existing channel. Reject and preserve both tables. | Separates nonexistent destination from missing message and prevents orphan writes. |
| PM-03 | Prospective clarification | With the target present, reject missing, null, non-string (including numbers and booleans) and blank content, malformed JSON, and non-object JSON. Preserve both tables. | These inputs supply no valid text for a message. |
| PM-04 | Prospective clarification | Submit the same valid message twice without an idempotency key. Each request commits a distinct row and returns its own ID. | Separate sends are separate messages, even when the text matches. |
| SYS-01 | Starter compatibility and prospective recovery check | Start with the configured database. Health is successful and read-only. After a supported rejection, health still works and a subsequent valid operation succeeds. | Keeps the service usable following ordinary errors. |
| SYS-02 | Task integrity and Starter compatibility | At every observed boundary, IDs identify unique rows, names and content are nonblank, exact duplicate names do not coexist, and messages reference existing channels. | Prevents inconsistent durable state. Frame preservation is additionally checked in each state transition. |
| SYS-03 | Original persistence intent, prospective restart check | After a successful write, stop the application process and start a fresh process on the same database without reseeding. Check that the committed state survives, health is available and the next operation still works. | Distinguishes durable storage from process-local state. |

The [protocol](evaluation_protocol.md) specifies the positive route witness,
accepted response semantics, and restart boundary. The
[manifest](v2/manifest.json) lists exact cases and requirement evidence.

## Implementation freedom and open policy

The oracle does not rank choices of helper names, algorithms, SQL access,
code organization, validation order, error wording, or error-response formats.
The same semantic response policy applies to both workflows. Exact status
requirements, compound-validation precedence, prescribed function names and
call graphs, and the five-second performance clause from the legacy
Structured specs do not enter V2 scoring. The historical strict contract keeps
those boundaries where applicable.

Channel-name cases use ordinary distinct names and exact duplicates. Case
collision, Unicode normalization, trimming of accepted names, whitespace-only
differences between otherwise valid names, lexical path-ID rules, compound
errors, concurrency and authorization are out of the mandatory inventory.
Resolve those policies before any new cases are added. No new mutation routes
or cross-operation lifecycle are part of V2.

The clarified rules are prospective shared requirements. Applying V2 to a
historical candidate would be retrospective and would not establish that it
received this contract during generation.
