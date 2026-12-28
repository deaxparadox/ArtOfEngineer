"""Route and combine prepared shard responses for Guide's synthetic index."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    hits: tuple[tuple[str, float], ...]
    missing_shards: tuple[str, ...]


def collect(routes, replies, tenant, tier, limit):
    expected = routes[(tenant, tier)]
    missing = []
    best = {}
    for shard in expected:
        if shard not in replies:
            missing.append(shard)
            continue
        for chunk_id, score in replies[shard]:
            if chunk_id not in best or score > best[chunk_id]:
                best[chunk_id] = score
    ranking = sorted(best.items(), key=lambda row: (-row[1], row[0]))
    return SearchResult(tuple(ranking[:limit]), tuple(missing))


def main():
    routes = {
        ("acme", "current"): ("acme-a", "acme-b"),
        ("acme", "historical"): ("acme-archive",),
    }
    replies = {
        "acme-a": (("C42", 0.80), ("E42", 0.62)),
        "acme-b": (("W9", 0.93), ("C42", 0.80)),
        "acme-archive": (("W8", 0.96),),
        "other-tenant": (("OTHER-W9", 0.99),),
    }
    current = collect(routes, replies, "acme", "current", 2)
    assert current == SearchResult((("W9", 0.93), ("C42", 0.80)), ())
    historical = collect(routes, replies, "acme", "historical", 2)
    assert historical == SearchResult((("W8", 0.96),), ())
    partial_replies = {key: rows for key, rows in replies.items() if key != "acme-b"}
    partial = collect(routes, partial_replies, "acme", "current", 2)
    assert partial == SearchResult((("C42", 0.80), ("E42", 0.62)), ("acme-b",))
    zero_hits = collect(routes, {**replies, "acme-b": ()}, "acme", "current", 2)
    assert not zero_hits.missing_shards
    print(f"Current: {current}")
    print(f"Historical: {historical}")
    print(f"Shard unavailable: {partial}")


if __name__ == "__main__":
    main()
