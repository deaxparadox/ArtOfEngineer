from dataclasses import dataclass


@dataclass(frozen=True)
class Candidate:
    name: str
    qualified_tasks: frozenset[str]
    max_ms: int
    approved_for_tenant: bool


def choose(task, failure, time_left_ms, candidates, *, emitted=False, current_evidence=True):
    if emitted or failure not in {"timeout", "overloaded"}:
        return "stop"
    if task == "policy_answer" and not current_evidence:
        return "need_current_evidence"
    for candidate in candidates:
        if (candidate.approved_for_tenant and task in candidate.qualified_tasks
                and candidate.max_ms <= time_left_ms):
            return candidate.name
    return "defer"


def main():
    local = Candidate("local-router", frozenset({"route_request"}), 100, True)
    alternate = Candidate("alternate-policy", frozenset({"policy_answer"}), 260, True)
    candidates = [local, alternate]

    assert choose("route_request", "timeout", 130, candidates) == "local-router"
    assert choose("policy_answer", "overloaded", 310, candidates) == "alternate-policy"
    assert choose("policy_answer", "overloaded", 210, candidates) == "defer"
    assert choose("policy_answer", "timeout", 400, candidates, current_evidence=False) == (
        "need_current_evidence"
    )
    assert choose("policy_answer", "timeout", 400, candidates, emitted=True) == "stop"
    assert choose("policy_answer", "refusal", 400, candidates) == "stop"
    unapproved = Candidate("unapproved", frozenset({"policy_answer"}), 50, False)
    assert choose("policy_answer", "timeout", 400, [unapproved]) == "defer"
    print("local router admitted for routing; policy fallback requires evidence and time")
    print("refusal, visible partial output and unapproved provider stay blocked")


if __name__ == "__main__":
    main()
