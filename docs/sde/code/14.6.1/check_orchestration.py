from dataclasses import dataclass
from unittest.mock import Mock


@dataclass(frozen=True)
class Record:
    tenant: str
    invoice: str
    text: str


def review(tenant, record, provider, notify, *, approved=False):
    if tenant != record.tenant:
        raise PermissionError("Document is outside the current tenant")
    proposal = provider(record.text)
    if (not isinstance(proposal, dict)
            or set(proposal) != {"invoice", "action"}
            or proposal["invoice"] != record.invoice
            or proposal["action"] not in ("none", "notify")):
        return "review"
    if proposal["action"] == "none":
        return "complete"
    if not approved:
        return "needs_approval"
    notify(record.invoice)
    return "complete"


record = Record("alpha", "F-1042", "Freight invoice F-1042")
provider = Mock(return_value={"invoice": "F-1042", "action": "notify"})
notify = Mock()
try:
    review("beta", record, provider, notify)
except PermissionError:
    pass
else:
    raise AssertionError("wrong tenant reached the review path")
provider.assert_not_called()
notify.assert_not_called()

assert review("alpha", record, provider, notify) == "needs_approval"
notify.assert_not_called()
assert review("alpha", record, provider, notify, approved=True) == "complete"
notify.assert_called_once_with("F-1042")

for candidate in (
    None, {"invoice": "F-1043", "action": "notify"},
    {"invoice": "F-1042", "action": "notify", "extra": True},
    {"invoice": "F-1042", "action": []},
):
    provider.return_value = candidate
    assert review("alpha", record, provider, notify, approved=True) == "review"
notify.assert_called_once_with("F-1042")
print("Authorization, proposal validation, and separate approval preserved the effect boundary.")
