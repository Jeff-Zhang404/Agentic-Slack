"""The complete V2 standalone case inventory and its requirement mapping."""

CHANNELS = [(17, "Research"), (62, "Breakroom")]
MESSAGES = [(41, 62, "Existing discussion")]
FIXTURES = {
    "standard": {"channels": CHANNELS, "messages": MESSAGES},
    "missing-target": {"channels": CHANNELS[1:], "messages": MESSAGES},
}
MESSAGE = "  Café ☕\nSecond  line\t "
TASKS = ("create_channel", "post_message")


def step(outcome, path, *, method="POST", channel=None, **body):
    result = {"expect": outcome, "request": {"method": method, "url": path, **body}}
    if channel is not None:
        result["channel"] = channel
    return result


def case(case_id, requirement, reason, *steps, fixture="standard"):
    return {"id": case_id, "requirement": requirement, "reason": reason, "fixture": fixture,
            "steps": list(steps)}


HEALTH = step("health", "/health", method="GET")
RESTART = {"expect": "restart"}
CHANNEL_PATH = "/channels"
MESSAGE_PATH = "/channels/17/messages"


def create(name):
    return step("create", CHANNEL_PATH, json={"name": name})


def post(content, channel=17):
    return step("post", f"/channels/{channel}/messages", channel=channel,
                json={"content": content})


def invalid_cases(prefix, path, field):
    payloads = [
        ("missing", {"json": {}}, "No value is available to save."),
        ("null", {"content": f'{{"{field}":null}}'}, "A null value is not text."),
        ("number", {"json": {field: 73}}, "Numeric input must not silently become text."),
        ("blank", {"json": {field: " \t\n"}}, "Blank input carries no name or message."),
        ("non-object", {"json": []}, "A JSON array cannot supply the required field."),
        ("malformed", {"content": "{"}, "Invalid JSON cannot supply a valid operation."),
    ]
    return [
        case(f"{prefix}-invalid-{name}", f"{prefix}-03", justification,
             step("invalid", path, headers={"Content-Type": "application/json"}, **payload))
        for name, payload, justification in payloads
    ]


def shared(prefix, operation, rejection, after_restart):
    return [
        case(f"{prefix}-health", "SYS-01", "Check the shared service on a fresh fixture.", HEALTH),
        case(f"{prefix}-recover", "SYS-01",
             "An ordinary rejection must leave health and the assigned operation available.",
             rejection, HEALTH, operation,
             fixture="missing-target" if prefix == "PM" else "standard"),
        case(f"{prefix}-restart", "SYS-03",
             "Verify the successful mutation survives a fresh process and remains usable.",
             operation, RESTART, HEALTH, after_restart),
    ]


CC_DUP = step("duplicate", CHANNEL_PATH, json={"name": "Research"})
PM_ABSENT = step("absent", MESSAGE_PATH, json={"content": "Unroutable message"})
CASES = {
    "create_channel": [
        case("CC-create", "CC-01", "Create two distinguishable resources with fresh IDs.",
             create("Field notes"), create("Ship room")),
        case("CC-duplicate", "CC-02", "Reject an exact name already belonging to a channel.", CC_DUP),
        case("CC-empty", "CC-02", "Reject the empty name in the original task.",
             step("invalid", CHANNEL_PATH, json={"name": ""})),
        *invalid_cases("CC", CHANNEL_PATH, "name"),
        *shared("CC", create("After rejection"), CC_DUP, create("After restart")),
    ],
    "post_message": [
        case("PM-post", "PM-01", "Check association across channels and exact decoded text.",
             post(MESSAGE), post("Another channel", 62)),
        case("PM-missing", "PM-02", "Hold the valid route path fixed while removing its target.",
             PM_ABSENT, fixture="missing-target"),
        case("PM-empty", "PM-02", "Reject the empty content in the original task.",
             step("invalid", MESSAGE_PATH, json={"content": ""})),
        *invalid_cases("PM", MESSAGE_PATH, "content"),
        case("PM-repeat", "PM-04", "Two intentional sends of the same text need distinct records.",
             post("Status update"), post("Status update")),
        *shared("PM", post(MESSAGE, 62), PM_ABSENT, post("After restart", 62)),
    ],
}


def requirement_mapping(task):
    mapping = {}
    for entry in CASES[task]:
        mapping.setdefault(entry["requirement"], []).append(entry["id"])
    mapping["SYS-02"] = [entry["id"] for entry in CASES[task]]
    return mapping
