from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Item:
    tenant: str
    subject: str
    key: str
    value: str
    source: str
    source_revision: int


def select_style(candidates, tenant, subject, settings_head):
    expected = settings_head.get((tenant, subject, "brief_style"))
    if expected is None:
        return None
    eligible = {
        item.value for item in candidates
        if (item.tenant, item.subject, item.key) == (tenant, subject, "brief_style")
        and item.source == "settings"
        and (item.source_revision, item.value) == expected
    }
    return eligible.pop() if len(eligible) == 1 else None


def main():
    current = Item("acme", "sam", "brief_style", "detailed", "settings", 8)
    outdated = replace(current, value="concise", source_revision=7)
    derived = replace(current, value="concise", source="summary", source_revision=9)
    other = replace(current, tenant="other")
    candidates = [outdated, derived, other, current]
    head = {("acme", "sam", "brief_style"): (8, "detailed")}
    assert select_style(candidates, "acme", "sam", head) == "detailed"
    assert select_style(candidates[:-1], "acme", "sam", head) is None
    assert select_style([replace(current, value="concise")], "acme", "sam", head) is None
    assert select_style(candidates, "acme", "sam", {}) is None
    print("current explicit setting wins; stale, inferred and other-scope records ignored")


if __name__ == "__main__":
    main()
