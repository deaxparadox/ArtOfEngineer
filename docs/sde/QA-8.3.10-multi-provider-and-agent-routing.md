<a id="topic-8-3-10"></a>
# 8.3.10 Multi-provider and agent routing

Guide receives two requests during the same Acme shift. The first asks for a plain-language explanation of a public policy. The second needs a private badge record and a review-draft tool. Routing both to the cheapest model would make the second request incompatible with the approved data location or the required tool interface. Routing both to the review specialist would give a simple explanatory task an unnecessary action surface.

## 8.3.10.1 Ask two questions about execution

**Agent routing** selects the worker responsible for a task. Guide's policy worker may search and explain evidence using read-only tools. The review worker handles the draft-preparation workflow and has its own tool catalogue and case obligations. **Provider routing** selects where and with which model one execution call runs. A worker has a contract for allowed data, needed capabilities, and validated output. A provider is eligible only when its deployed model and configuration meet that contract.

```text
Request -> validate case and choose a worker
   -> allowed provider candidates -> cost/time ranking
   -> provider adapter -> validated application result
```

A worker can use a cheaper local route for simple formatting and a stronger eligible route for a complex synthesis. [6.7.5](QA-6.7.5-model-routing.md#topic-6-7-5) develops the evaluation of that cost-quality choice. Here the badge request makes an important extra constraint visible. If Acme requires processing in a named region, a low-latency endpoint elsewhere is excluded before scoring. `Tools` in a provider feature list also need concrete tests. The relevant provider may accept a JSON schema but differ in parallel tool-call behavior, streaming events, request cancellation, or maximum input and output. An adapter can normalize common message and result fields. Keep provider-specific receipts and preserve the semantics relevant to each workflow.

A **handoff** transfers responsibility to another worker. Pass the authorized case reference, verified evidence needed for the task, unresolved facts, attempt ledger, and current phase. Revalidate any access after the transfer and correlate returned results to the case and attempt. One specialist can ask another for a read while keeping ownership of the final output. Giving another worker ownership of subsequent turns needs a clear hand-back rule. For a write in flight, transferring control must preserve the original effect identity. A second provider or worker must be able to observe that identity before it can do anything consequential.

## 8.3.10.2 Filter candidates before comparing price

In the local example, `purpose` is the previously resolved worker category. Each catalogue row pairs a worker with a provider and declares the capabilities of that deployment. `private` and `region` come from trusted data classification and tenant configuration. The target route for the private review must serve `region-a`, accept the data class, and support the tool operation. An executor estimated to need 95 ms qualifies under 100 ms. With 90 ms remaining it is unavailable in the fixture and the cheaper row without tool support still cannot enter the eligible set.

```python
return min(
    eligible,
    key=lambda item: (item.estimated_cost_units, item.estimated_ms, item.provider),
    default=None,
)
```

The tuple sorts first by illustrative cost, then latency and a stable provider tie-breaker. Real routers first verify a minimum quality established for that task and inspect live health and quotas before making the call. Estimates support admission but provide no performance guarantee. A provider ending with a tool proposal still leaves validation and dispatch with the application. Run `python code/8.3.10/select_executor.py` with Python 3.13. This script ranks prepared catalogue data and executes no provider or agent calls. [select_executor.py](code/8.3.10/select_executor.py)

```python file=select_executor.py
"""Choose an eligible worker and provider for a prepared case."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Executor:
    worker: str
    provider: str
    purpose: str
    region: str
    accepts_private: bool
    supports_tools: bool
    estimated_ms: int
    estimated_cost_units: int


def choose(executors, *, purpose, region, private, tools, remaining_ms):
    eligible = [
        item for item in executors
        if item.purpose == purpose
        and item.region == region
        and (item.accepts_private or not private)
        and (item.supports_tools or not tools)
        and item.estimated_ms <= remaining_ms
    ]
    return min(
        eligible,
        key=lambda item: (item.estimated_cost_units, item.estimated_ms, item.provider),
        default=None,
    )


def main():
    catalogue = (
        Executor("policy", "public-a", "policy", "region-a", False, False, 30, 1),
        Executor("policy", "private-b", "policy", "region-a", True, False, 80, 3),
        Executor("policy", "remote-c", "policy", "region-b", True, True, 40, 2),
        Executor("review", "private-d", "review", "region-a", True, True, 95, 4),
        Executor("review", "private-e", "review", "region-a", True, False, 55, 2),
    )
    for purpose, private, tools, budget, expected in (
        ("policy", False, False, 100, "public-a"),
        ("policy", True, False, 100, "private-b"),
        ("review", True, True, 100, "private-d"),
        ("review", True, True, 90, None),
    ):
        result = choose(
            catalogue, purpose=purpose, region="region-a", private=private,
            tools=tools, remaining_ms=budget,
        )
        provider = result.provider if result is not None else None
        assert provider == expected
        print(purpose, provider if provider else "no eligible executor")


if __name__ == "__main__":
    main()
```

The public policy went to `public-a`, the private policy to `private-b`, and the private draft review to `private-d`. The tighter time budget left no eligible executor. Compare route quality on matched tasks before enabling another provider. Include private cases, tool errors, incomplete outputs, and already-dispatched actions. Track end-to-end cost per successful case and time across the whole run, including handoffs and fallback. Measure extra work created by orchestration before assuming that further specialization saves capacity.

## 8.3.10.3 Try it while the cheapest provider recovers

A read-only worker used an approved alternate while the ordinary provider was down. The ordinary provider recovers before the next model step, but it does not understand a provider-specific continuation token. Can Guide switch immediately?

**Worked answer.** Use compatible application-owned messages, evidence, and task state to start a new eligible attempt only if the remaining budget allows and there is no unresolved side effect. If the workflow depends on opaque provider state, keep the run pinned or stop with the supported partial outcome. Qualifying providers for new requests is easier than migrating one in flight. The next lesson examines when a replacement route actually preserves the user's outcome.

## Sources

- Describes model interfaces and provider integrations, including compatibility qualifications. [OpenAI Agents SDK, Models](https://openai.github.io/openai-agents-python/models/)
- Describes moving active responsibility among specialists and preserving necessary context. [LangChain, Handoffs](https://docs.langchain.com/oss/python/langchain/multi-agent/handoffs)
- Ong et al., 2025 revision. Evaluates learned model selection under quality and cost trade-offs. [RouteLLM: Learning to Route LLMs with Preference Data](https://arxiv.org/abs/2406.18665)

Verified on: 2026-12-28
