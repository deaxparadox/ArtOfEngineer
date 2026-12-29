from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Scope:
    tenant: str
    principal: str
    permission_epoch: int
    source_generation: str
    memory_version: int
    answer_contract: str


@dataclass(frozen=True)
class CachedAnswer:
    answer: str
    evidence: frozenset[tuple[str, str]]


def eligible_answer(cache, scope, query, current_evidence, *, may_read):
    if not may_read:
        return None
    answer = cache.get((scope, query))
    if answer is None or not answer.evidence <= current_evidence:
        return None
    return answer.answer


def main():
    acme = Scope("acme", "sam", 4, "index-8", 2, "answer-v1")
    query = "Who approves Saturday entry?"
    w10 = frozenset({("weekend-entry-policy", "W10")})
    cache = {(acme, query): CachedAnswer("Site access manager.", w10)}

    assert eligible_answer(cache, acme, query, w10, may_read=True) == "Site access manager."
    for changed in (
        replace(acme, tenant="other"), replace(acme, principal="lee"),
        replace(acme, permission_epoch=5), replace(acme, source_generation="index-9"),
        replace(acme, memory_version=3), replace(acme, answer_contract="answer-v2"),
    ):
        assert eligible_answer(cache, changed, query, w10, may_read=True) is None
    assert eligible_answer(cache, acme, query, set(), may_read=True) is None
    assert eligible_answer(cache, acme, query, w10, may_read=False) is None
    print("eligible cache hit; changed scope and retired evidence miss")


if __name__ == "__main__":
    main()
