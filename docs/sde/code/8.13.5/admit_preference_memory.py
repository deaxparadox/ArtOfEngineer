from dataclasses import dataclass


@dataclass(frozen=True)
class Actor:
    tenant: str
    subject: str


@dataclass(frozen=True)
class Receipt:
    actor: Actor
    event_id: str
    key: str
    value: str
    occurred_at: int


@dataclass(frozen=True)
class Memory:
    owner: Actor
    key: str
    value: str
    source_event: str
    policy_version: str
    expires_at: int


def admit(actor, key, value, receipt, now):
    allowed_values = {"brief_style": {"concise", "detailed"}}
    if type(key) is not str or type(value) is not str:
        return None
    if value not in allowed_values.get(key, set()):
        return None
    if receipt is None or (receipt.actor, receipt.key, receipt.value) != (actor, key, value):
        return None

    expiry = receipt.occurred_at + 30
    if not receipt.occurred_at <= now < expiry:
        return None
    return Memory(actor, key, value, receipt.event_id, "prefs-v1", expiry)


def main():
    sam = Actor("acme", "sam")
    same_name = Actor("other", "sam")
    receipt = Receipt(sam, "settings-14", "brief_style", "concise", 10)
    result = admit(sam, "brief_style", "concise", receipt, now=12)
    assert result == Memory(sam, "brief_style", "concise", "settings-14", "prefs-v1", 40)
    assert admit(sam, "brief_style", "concise", None, now=12) is None
    assert admit(same_name, "brief_style", "concise", receipt, now=12) is None
    assert admit(sam, "brief_style", "detailed", receipt, now=12) is None
    assert admit(sam, "approver", "site access manager", receipt, now=12) is None
    assert admit(sam, "brief_style", "concise", receipt, now=40) is None
    print("remembered", result.key, result.value, "from", result.source_event, "through day", 39)


if __name__ == "__main__":
    main()
