# Functional requirements and state transitions

**Status:** Protocol draft for independent review. The integrated task and the clarified shared contract are prospective. Publish the approved contract to both workflows before generating candidates.

## Scope and provenance

| Source | What it supports |
| --- | --- |
| [Create Channel Baseline](../specs/create_channel/create_channel_baseline.md) | Create and save a named channel, return its generated ID and name, reject empty or duplicate names without creating a channel. |
| [Post Message Baseline](../specs/post_message/post_message_baseline.md) | Save text to an existing channel, return its generated message ID, channel ID and submitted text, reject empty messages and nonexistent channels. |
| [Shared Starter](../starter_app/README.md) | Retain the application entry point, health route, configured SQLite file and shared tables. |
| [Create Channel Detailed](../specs/create_channel/create_channel_detailed_single-file.md) and [Post Message Detailed](../specs/post_message/post_message_detailed_single-file.md) | Additional explicit input rules, exact statuses, validation precedence, name and content preservation, timing and named helpers. A rule is shared in this proposal only where the tables below adopt it and both workflows receive it. |

**Core profile** evaluates the original tasks separately. Seed channels for Post Message so it can be evaluated even when Create Channel is absent. **Integrated profile** assigns one application containing all five operations. It includes the applicable Core requirements, the three new operations, and integrated consistency and restart checks. Both profiles are new evaluation versions when applied to archived candidates. Those scores are retrospective, and the integrated profile applies to future integrated submissions only.

## Minimum shared interaction contract

Supply this section and all applicable mandatory requirement IDs in both workflow inputs. Use the same Starter and fixture policy. Direct prompting describes the requirements in natural language. Detailed may add structure, implementation guidance and development feedback. The held-out evaluator applies the same criteria to both.

| Operation | Request | Required information on success |
| --- | --- | --- |
| Health | `GET /health` | A successful, ready response. No specific body. |
| Create Channel | `POST /channels` with JSON `{"name":"…"}` | JSON object with new `id` and saved `name`. |
| Rename Channel | `PATCH /channels/{channel_id}` with JSON `{"name":"…"}` | Completed acknowledgement. If a resource representation is returned, its ID and name must be current. |
| Post Message | `POST /channels/{channel_id}/messages` with JSON `{"content":"…"}` | JSON object with new `id`, `channel_id` and submitted `content`. |
| Edit Message | `PATCH /channels/{channel_id}/messages/{message_id}` with JSON `{"content":"…"}` | Completed acknowledgement. If a resource representation is returned, its ID, association and content must be current. |
| Delete Message | `DELETE /channels/{channel_id}/messages/{message_id}` | Completed acknowledgement. An optional deletion receipt must identify the correct resource if it supplies identifiers. |

Retain `main.app`, the Starter's SQLite path configuration through `SLACK_DB_PATH`, and readable `channels(id, name)` and `messages(id, channel_id, content)` projections in the configured database. The three new routes are proposed prospective interfaces and require approval before freeze. Their route templates are the interoperability surface for automation. Extra routes, fields, tables, and internal abstractions may coexist. No factory signature, specific helper, SQL technique, or validation order is graded.

Treat resource identity as a positive Starter row identifier. A JSON integer or an ASCII decimal digit string representing the same integer is equivalent within the Starter's SQLite integer range. Booleans, floats, missing values, and values identifying a different row fail. Use observed IDs in subsequent requests, and use valid identifiers supplied by the fixture for independent operation tests. No exact generated number, order of IDs, or reuse policy is assumed.

## State model

Let `S = (C, M)`, where `C[c] = name` and `M[m] = (channel_id, content)` are maps of committed rows in the configured database. For a request `a`, the candidate yields `(S', r) = F(S, a)`. The oracle compares the independently observed state with the expected update, and classifies the response `r` separately. Map equality is order-independent. `C[c ↦ name]` denotes inserting or updating a binding, and `M − {m}` denotes removing one. Any map or entry outside the listed update must be unchanged.

Preconditions below describe the state and input for a successful operation. The rejection cases deliberately violate one precondition while holding the others valid. For a required rejection, `S' = S` and the response must indicate a relevant business or input rejection under the [response policy](evaluation_protocol.md#response-semantics). A declared success with incorrect persistence fails.

| ID | Applies | Successful precondition | Mandatory postcondition |
| --- | --- | --- | --- |
| CC-01 | Core and Integrated | A valid name `n` unused in `C` under the agreed name policy. | Return a new `c` and its name. `S' = (C[c ↦ n], M)`, with `c` absent before the request. |
| RC-01 | Integrated | Channel `c` exists. A valid new name `n` differs from the current name and is unused by other channels. | Acknowledge completion. `S' = (C[c ↦ n], M)`. Channel and message IDs and message associations are unchanged. |
| PM-01 | Core and Integrated | Channel `c` exists and message text `t` is valid. | Return a new `m`, `c`, and exact `t`. `S' = (C, M[m ↦ (c, t)])`, with `m` absent before the request. |
| EM-01 | Integrated | `M[m] = (c, previous)` and new message text `t` is valid. | Acknowledge completion. `S' = (C, M[m ↦ (c, t)])`. Preserve the ID and association. |
| DM-01 | Integrated | `M[m] = (c, t)`. | Acknowledge completion. `S' = (C, M − {m})`. Remove the targeted record from the shared projection and preserve everything else. |

### Rejection, repetition, and system requirements

| ID | Applies | Acceptance criterion and provenance |
| --- | --- | --- |
| CC-02 | Core and Integrated | Reject an empty name and an already-used name. This is explicit in the original Create Channel prompt. A name held by another channel is a conflict even when the resource ID differs. |
| CC-03 | Core and Integrated | Reject missing, null, non-string or blank names, and malformed or non-object JSON. These clarify the original empty-name and JSON-interface boundary for future shared inputs. |
| RC-02 | Integrated | Reject a missing channel, a name held by another channel, or an invalid name or body under CC-03. Newly introduced. |
| PM-02 | Core and Integrated | Reject an empty message or a nonexistent channel. This is explicit in the original Post Message prompt. |
| PM-03 | Core and Integrated | Reject missing, null, non-string or blank content, and malformed or non-object JSON. These clarify the original text and JSON boundary. |
| PM-04 | Core and Integrated | Repeating a valid post without an idempotency key creates a distinct message with its own ID, even with identical text. Prospectively explicit. |
| EM-02 | Integrated | Reject a missing channel or message, a message from a different channel, or invalid content or body under PM-03. Newly introduced. |
| DM-02 | Integrated | Reject a missing channel or message, or a message from a different channel. After deleting a valid target, a further edit of it must be rejected. A repeated delete is excluded pending the idempotency decision below. Newly introduced. |
| SYS-01 | Core and Integrated | Start against the configured SQLite file. Health succeeds before and after task operations and leaves business state unchanged. This preserves the existing service and shared Starter; checking both points is prospective. |
| SYS-02 | Core and Integrated | At each observable boundary every message references an existing channel, identifiers uniquely identify their rows, names are valid and exact duplicates do not coexist, and successful and rejected actions preserve unrelated rows. Shared integrity derived from task intent and the Starter. |
| SYS-03 | Core and Integrated | Committed task state survives shutdown and startup in a new process using the same database. No reseeding on restart. Prospective explicit check of persistence. |
| SEQ-01 | Integrated | IDs returned by Create and Post remain usable in dependent operations. Rename preserves associations, Edit preserves identity and ownership, and Delete removes only the target. Check every intermediate response and state transition and verify the resulting state after restart. Newly introduced composition requirement. |

For valid message text, fidelity means exact equality of decoded string values, including interior and boundary whitespace, line breaks and Unicode. No JSON serialization or escape style is required. The original prompt asks for the submitted text; the exact boundary policy is made explicit in the prospective input. For channel names, the draft scores ordinary nonempty names, identical duplicates and distinctly named fixtures. Cases involving only differences in case, normalization or surrounding whitespace remain outside scoring pending an agreed policy.

Detailed-only implementation guidance includes named helpers and prescribed control flow. Legacy structured constraints such as exact statuses, a five-second request limit and precedence on compound errors remain part of the archived strict protocol. They do not count toward this functional score. Implementation freedom includes routing or handler structure, transactions, error wording, status choice within the response semantics, and internal database access strategy.

## Decisions before freeze

- Ratify the three proposed mutation routes and whether an empty success acknowledgement is sufficient for Rename, Edit and Delete. The draft permits one.
- Decide name normalization, case policy and rename-to-current-name semantics before adding tests for them. The draft scores none of those cases.
- Decide repeated-delete and ID reuse semantics. The draft checks absence and rejects subsequent edit within the sequence before any new message is created. It allows neither deletion of an unrelated resource nor resurrection, but leaves the second DELETE and reuse after later creation out of score.
- Decide whether invalid lexical path IDs are a published shared input class. Until then, use well-formed nonexistent IDs for mandatory resource rejections and retain lexical edge cases only as diagnostics. Scope is single-user and serial; author permissions, limits, concurrency and performance require separate requirements.
