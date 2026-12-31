from itertools import permutations


def apply_event(current, candidate):
    old_revision, old_status = current
    revision, status = candidate
    if revision == old_revision and status != old_status:
        raise ValueError("conflicting payloads at one revision")
    if revision > old_revision:
        return candidate
    return current


events = [(1, "queued"), (2, "rendering"), (3, "ready")]
for deliveries in permutations(events):
    current = (0, "accepted")
    for next_event in (*deliveries, deliveries[0]):
        before = current
        current = apply_event(current, next_event)
        assert current[0] >= before[0]
    assert current == (3, "ready")

try:
    apply_event((3, "ready"), (3, "failed"))
except ValueError:
    pass
else:
    raise AssertionError("one revision must not contain two outcomes")
print("Six delivery orders and their repeated first event ended at revision 3.")
