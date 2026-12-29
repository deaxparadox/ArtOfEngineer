<a id="topic-8-13-5"></a>
# 8.13.5 Memory write policy and provenance

Sam asks for a concise brief on `visit-17`. Later Sam opens a new case and asks for a detailed explanation. If Guide turned the first request into a lasting preference without checking its scope, it would use an instruction from a single visit to override what Sam wants now.

## 8.13.5.1 Decide what may be retained and why

A **memory write policy** names which fields may be stored, the sources that can justify them, who owns them, and when they expire. Guide keeps single-turn preferences in that turn’s input. For a lasting preference it can use a settings action such as selecting “concise” for future briefs. That authenticated action creates a receipt in the application. A model can suggest a preference to confirm. It cannot generate the settings receipt that authorizes persistence.

**Provenance** records the source and conditions under which an item was retained. For the concise setting, Guide needs the subject and tenant, settings event ID, admissible key and value, admission policy version, and expiry. That lets a later reviewer identify the origin without retaining the entire conversation. It also lets Guide separate personal style from mutable facts and permissions. The active Saturday approver belongs to the policy catalog. Stylistic memory cannot determine that role.

## 8.13.5.2 Inspect the evidence for one write

The fixture uses an allowlist with exactly one key, `brief_style`, and two allowed values. It checks that the provided settings receipt is an application record matching the actor, key, and value. A receipt to store “concise” cannot justify “detailed.”

```python
expiry = receipt.occurred_at + 30
if not receipt.occurred_at <= now < expiry:
    return None
return Memory(actor, key, value, receipt.event_id, "prefs-v1", expiry)
```

Times are integer days in the lab. A receipt from day 10 is usable until day 40, exclusive. Retrying admission on day 12 does not grant 30 new days of retention. Run [admit_preference_memory.py](code/8.13.5/admit_preference_memory.py) with Python 3.13. It admits Sam’s preference with its source reference and rejects a missing receipt, a cross-tenant identity, a different value, an unsupported key, and an expired receipt. The fixture takes a verified receipt as input. A real application resolves it by ID from the settings service and commits under current authority.

```python file=admit_preference_memory.py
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
```

Separate authorizing a new preference from committing a retry of an old one. Persist a record revision with the write, enforce ordering under concurrent changes, and provide users a view of what is currently remembered. See [8.5.2 Long-term memory](QA-8.5.2-long-term-memory.md#topic-8-5-2) for how preference memory and past events have different jobs.

## 8.13.5.3 Try deriving a preference from a review transcript

A transcript contains “shorter, please” several times. What can Guide learn from it?

**Worked answer.** It can use that preference in the relevant turn and can offer a durable setting for the user to confirm. The transcript does not establish that all future reviews should be short. A confirmed setting can later be corrected, expire, or be deleted. Those events need their own durable ordering.

## Sources

- W3C describes provenance through source entities, activities, and derivations. [PROV Data Model](https://www.w3.org/TR/prov-dm/)
- OWASP discusses governance of persistent memory and trust boundaries for model input. [LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

Verified on: 2026-12-29
