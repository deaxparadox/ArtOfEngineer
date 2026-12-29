<a id="topic-8-12-14"></a>
# 8.12.14 Quality-aware fallback

Guide’s primary provider times out twice. One caller wants the app to classify a request. The other wants a binding answer about the current Saturday approver. Sending both to the fastest alternate can keep the dashboard green while producing an unsupported policy answer.

## 8.12.14.1 Decide which part of the job can still be done

A fallback candidate should meet the current task’s minimum quality and contract, fit the time left, and be allowed to handle the tenant’s data. Eligibility depends on the actual task. A local router may be fast enough for labels and have no evidence grounding evaluation for policy answers. A policy-answering alternate still needs authoritative W10. When current evidence is absent, retrieving it or asking the caller to defer gives an outcome consistent with the available facts.

A model refusal and a transient outage are different signals. Keep a refusal distinct and apply the application’s handling rules. If partially generated output has already reached the user, the stream needs an explicit state transition or a new response. Switching providers mid-answer can join incompatible output and make both attribution and text validation misleading. Guide’s fixture stops rather than splicing streams.

## 8.12.14.2 Apply eligibility before provider order

The fixture’s local router is hypothetically qualified for routing at a reserved 100 ms. An alternate policy path needs 260 ms. The actual SmolLM2 adapter tested in [8.12.6](QA-8.12.6-compare-held-out-model-quality-latency-and-cost.md#topic-8-12-6) has weak held-out results and is not the qualified router in this example. The rule in the code checks candidate permission, qualified tasks, and remaining time after earlier checks have ruled out an unsuitable failure mode, begun stream, or missing evidence.

```python
if (candidate.approved_for_tenant and task in candidate.qualified_tasks
        and candidate.max_ms <= time_left_ms):
    return candidate.name
```

With 130 ms left, a routing timeout can use the local router. With 310 ms left, the alternate can answer a policy question given authorized current evidence. With 210 ms left, it cannot finish within the candidate allowance, so Guide defers. [choose_qualified_fallback.py](code/8.12.14/choose_qualified_fallback.py) runs on Python 3.13. Its candidates, qualification sets, and timing budgets are fixtures, not measured service outcomes.

```python file=choose_qualified_fallback.py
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
```

Qualification belongs in versioned evaluations, with limits for each high-impact task. Observe rates of successful fallback, deferred requests, and wrong answers on fallback paths. Use the same authorization and receipt rules for side effects regardless of model. A faster alternate must never silently convert uncertainty about a submitted command into a new submission.

## 8.12.14.3 Try a stale answer from the cache

The fallback has a cached W9 answer and W10 is now active. It can deliver W9 in 30 ms within the caller’s deadline. When can Guide use that answer?

**Worked answer.** For a current-policy question it cannot use the superseded evidence. A historical question explicitly asking for W9 could use it if the caller has access and the cache retains the appropriate scope and citation. Fast delivery serves the user only after Guide has established what the fallback can legitimately answer. The final lesson turns that requirement into a verification record.

## Sources

- Anthropic discusses choosing between model capabilities and simpler paths as task needs change. [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- OpenAI documents refusals and incomplete outputs as outcomes the caller handles explicitly. [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- AWS discusses transient failure handling within a bounded timeout and retry budget. [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)

Verified on: 2026-12-29
