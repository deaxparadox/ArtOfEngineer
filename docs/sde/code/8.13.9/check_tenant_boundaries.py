from dataclasses import dataclass


SURFACES = ("retrieval", "cache", "checkpoint", "memory", "trace", "tool")


@dataclass(frozen=True)
class Principal:
    tenant: str
    subject: str


@dataclass(frozen=True)
class Record:
    tenant: str
    subject: str
    marker: str


def view(surface, caller, local_id, stores):
    found = stores[surface].get((caller.tenant, local_id))
    if found is None or (found.tenant, found.subject) != (caller.tenant, caller.subject):
        return None
    return {"marker": found.marker}


def main():
    acme = Principal("acme", "sam")
    other = Principal("other", "sam")
    peer = Principal("acme", "lee")
    stores = {
        surface: {
            ("acme", "visit-17"): Record("acme", "sam", f"acme-{surface}-fixture"),
            ("other", "visit-17"): Record("other", "sam", f"other-{surface}-fixture"),
        }
        for surface in SURFACES
    }

    for surface in SURFACES:
        for caller, denied, missed in ((acme, other, "visit-18"), (other, acme, "visit-18")):
            allowed = view(surface, caller, "visit-17", stores)
            assert allowed == {"marker": f"{caller.tenant}-{surface}-fixture"}
            assert f"{denied.tenant}-{surface}-fixture" not in allowed.values()
            assert view(surface, caller, missed, stores) is None
        assert view(surface, peer, "visit-17", stores) is None

    stores["cache"][("acme", "visit-17")] = stores["cache"][("other", "visit-17")]
    assert view("cache", acme, "visit-17", stores) is None
    print("six modeled surfaces passed tenant and subject checks; wrong-owner cache entry withheld")


if __name__ == "__main__":
    main()
