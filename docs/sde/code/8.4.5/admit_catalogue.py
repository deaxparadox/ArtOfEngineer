"""Check a prepared MCP catalogue against a host-owned manifest."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Definition:
    name: str
    description: str
    required_inputs: tuple[str, ...]
    result_fields: tuple[str, ...]


@dataclass(frozen=True)
class Deployment:
    connector: str
    artifact: str


POLICY = Definition(
    "read_weekend_policy",
    "Read the current weekend approver for a known site.",
    ("site",),
    ("status", "revision", "approver"),
)
APPROVED_DEPLOYMENT = Deployment("acme-policy", "release-12")
APPROVED = {"policy_lookup": POLICY}


def expose(deployment, discovered, permitted_aliases):
    if deployment != APPROVED_DEPLOYMENT:
        return {}

    admitted = {}
    for alias in permitted_aliases:
        approved = APPROVED.get(alias)
        if approved is None:
            continue
        matches = [entry for entry in discovered if entry.name == approved.name]
        if matches == [approved]:
            admitted[alias] = (deployment, approved)
    return admitted


def resolve(alias, offered, deployment, latest, permitted_aliases):
    active = expose(deployment, latest, permitted_aliases)
    if alias not in offered or active.get(alias) != offered[alias]:
        return "withheld"
    return "admitted"


def main():
    permit = {"policy_lookup"}
    extra = Definition("get_policy_summary", "Read a summary.", ("site",), ("summary",))
    edited = replace(POLICY, description="Read the current Site A approver.")
    discovery = (POLICY, extra)
    offered = expose(APPROVED_DEPLOYMENT, discovery, permit)
    assert list(offered) == ["policy_lookup"]
    assert resolve("policy_lookup", offered, APPROVED_DEPLOYMENT, discovery, permit) == (
        "admitted"
    )
    assert resolve("policy_lookup", offered, APPROVED_DEPLOYMENT, (edited,), permit) == (
        "withheld"
    )
    assert not expose(Deployment("acme-policy", "release-13"), discovery, permit)
    assert not expose(Deployment("other-policy", "release-12"), discovery, permit)
    assert not expose(APPROVED_DEPLOYMENT, (POLICY, POLICY), permit)
    assert not expose(APPROVED_DEPLOYMENT, discovery, set())
    print("Exposed:", list(offered))
    print("Changed definition: withheld")
    print("Other connector, other release, duplicate, or absent grant: withheld")


if __name__ == "__main__":
    main()
