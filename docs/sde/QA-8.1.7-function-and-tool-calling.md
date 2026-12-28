<a id="topic-8-1-7"></a>
# 8.1.7 Function and tool calling

The contractor now asks Guide to check the Saturday rule and open a draft review for Site A. Guide can write “Draft created” in plain text or put it in a JSON field. The ticket still needs to exist in the system that owns it. To complete this request, Guide must get an authoritative policy result and make a controlled state change.

## 8.1.7.1 Follow a tool request through the application

A **tool** is a capability the application provides for a particular job, such as a policy lookup or draft writer. **Function calling** is one way to expose a custom tool. The application supplies a name, a description, and an argument schema. The model can propose a call with named arguments. In the custom-tool flow here, the application inspects the proposal, executes the supported operation if permitted, and returns a result to the model. Provider-hosted tools can have a different execution path, so check where the tool actually runs and who enforces its controls.

```text
Guide -> model: question and tool definitions
Model -> Guide: proposed tool name, args and call ID
Guide -> tool: validated request with trusted identity
Tool -> Guide: observed result or failure
Guide -> model: result referring to that call ID
```

Guide's first proposed tool is `read_policy` for `site-a` and the Saturday date `2026-12-19`. The lookup returns `W9` under the caller's authorized scope. The model can then propose `create_draft`. Guide runs the writer only if the intent actually includes a draft, the caller may create it, the intended site and date match, and current policy was verified. On success the tool result reports the real draft ID. The final answer can cite the policy and confirm the reported draft. A draft leaves the access decision for later review.

The **call ID** ties one result to the particular proposal that requested it. In the OpenAI Responses API, a custom function proposal has a `call_id` and its result is sent back as a `function_call_output` item with the same `call_id`. The app retains the relevant response items or provider-managed context for the next round. A response may request several calls or request another round after reading the results. Enforce the intended order in application state. An independent read can sometimes run in parallel with another read. The draft write depends on the policy result, so sending both proposals together cannot waive that prerequisite. Bound the number of tool calls and time spent across the whole user task, as in [6.7.9](QA-6.7.9-agent-step-and-token-caps.md#topic-6-7-9).

## 8.1.7.2 Keep the model's proposal and the caller's authority distinct

Treat function arguments as untrusted input. After parsing and shape validation, check what the operation means for the actual request. A date can be a valid string for a real Sunday and still be wrong for the Saturday intent. Use the authenticated tenant and caller from the application and let trusted code resolve the intended site and date. The model should supply only arguments needed for the tool. Dispatch through a fixed set of supported functions. A strict schema can reject extra fields or wrong types. The application still checks permissions and actual intent before any effect.

Here is an example function definition to include in the Responses API `tools` list. The model sees which fields to propose. The application validates their values against its resolved scope.

```json
{
  "type": "function",
  "name": "read_policy",
  "description": "Read the authorized weekend policy for a site and date.",
  "strict": true,
  "parameters": {
    "type": "object",
    "properties": {
      "site": {"type": "string"},
      "day": {"type": "string", "description": "Date in YYYY-MM-DD format."}
    },
    "required": ["site", "day"],
    "additionalProperties": false
  }
}
```

Guide uses two identifiers for different reasons. The protocol call ID correlates a model request with its tool result. The **intent ID** identifies the user's logical draft operation across retries. If a connection drops, another model turn may create a new call ID. The writer still uses the same trusted intent key scoped to the tenant and caller. That allows an equivalent retry to return the stored draft instead of creating another. If the same key is reused with different parameters, the writer treats it as a conflict. For a real service, record the identity, accepted arguments, and resulting draft atomically at the system that performs the write. After a timeout with an uncertain outcome, reconcile there before attempting another write.

## 8.1.7.3 Step through a prepared read, write, and repeated call

The fixture gives `ReviewFlow` a trusted `Scope` and two in-memory stores. `Scope` is already resolved by the application. Prepared `Call` records contain normalized argument objects from a simulated model. `run` first checks the supported name and compares the argument object against the exact target. The read branch looks up the authoritative fixture revision and approver and saves them as `verified_policy`. Until it receives `W9` from that successful read, the writer returns `policy_required`. The current revision later changes to `W10`. The writer requires a fresh lookup before it accepts another draft call.

This partial fragment runs after all those checks. `key` identifies `intent-17` for this caller and tenant. The first permitted write finds an empty slot and stores `D-1`. The next proposal can carry `call-3` instead of `call-2`. It looks up the same key, checks that the target matches, and returns the existing draft. `dispatch` puts each result into its own correlated output envelope.

```python
key = (scope.tenant, scope.caller, scope.intent_id)
draft = self.drafts.get(key)
if draft is not None:
    if (draft["site"], draft["day"]) != (scope.site, scope.day):
        return {"status": "intent_conflict"}
    return draft
```

Run `python code/8.1.7/draft_tool_flow.py` with Python 3.13. The fixture has one sequential process, a date-specific policy map, and an in-memory draft store. The permissions are pre-resolved test inputs. `replace` makes a new call or scope with one changed field. No tool request leaves the process. The fixture demonstrates the ordering and idempotency decisions. A production implementation needs durable storage, concurrency controls at the writer, and a plan for rechecking permission and policy changes. [draft_tool_flow.py](code/8.1.7/draft_tool_flow.py)

```python file=draft_tool_flow.py
"""Execute prepared tool calls in a local, single-process Guide fixture."""

import json
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Scope:
    tenant: str
    caller: str
    site: str
    day: str
    intent_id: str
    may_read_policy: bool
    may_create_draft: bool
    draft_requested: bool


@dataclass(frozen=True)
class Call:
    call_id: str
    name: str
    arguments: dict


class ReviewFlow:
    def __init__(self, scope, policies, drafts):
        self.scope = scope
        self.policies = policies
        self.drafts = drafts
        self.verified_policy = None

    def run(self, name, arguments):
        scope = self.scope
        if name not in {"read_policy", "create_draft"}:
            return {"status": "unknown_tool"}
        if arguments != {"site": scope.site, "day": scope.day}:
            return {"status": "invalid_target"}

        policy = self.policies.get((scope.tenant, scope.site, scope.day))
        if name == "read_policy":
            if not scope.may_read_policy or policy is None:
                return {"status": "policy_unavailable"}
            self.verified_policy = policy
            revision, approver = policy
            return {"status": "verified", "source": revision, "approver": approver}

        if not (scope.may_read_policy and scope.may_create_draft and scope.draft_requested):
            return {"status": "not_permitted"}
        if policy is None or self.verified_policy != policy:
            return {"status": "policy_required"}

        key = (scope.tenant, scope.caller, scope.intent_id)
        draft = self.drafts.get(key)
        if draft is not None:
            if (draft["site"], draft["day"]) != (scope.site, scope.day):
                return {"status": "intent_conflict"}
            return draft

        draft = {"draft_id": f"D-{len(self.drafts) + 1}", "status": "draft",
                 "site": scope.site, "day": scope.day}
        self.drafts[key] = draft
        return draft

    def dispatch(self, call):
        return {"type": "function_call_output", "call_id": call.call_id,
                "output": json.dumps(self.run(call.name, call.arguments))}


def main():
    scope = Scope("acme", "caller-1", "site-a", "2026-12-19", "intent-17", True, True, True)
    target = {"site": scope.site, "day": scope.day}
    policy_key = (scope.tenant, scope.site, scope.day)
    policies = {policy_key: ("W9", "shift supervisor")}
    drafts = {}
    flow = ReviewFlow(scope, policies, drafts)
    read = Call("call-read-1", "read_policy", target)
    write = Call("call-2", "create_draft", target)

    early = replace(write, call_id="call-early")
    assert json.loads(flow.dispatch(early)["output"])["status"] == "policy_required"
    assert json.loads(flow.dispatch(read)["output"])["source"] == "W9"
    wrong = replace(write, call_id="call-wrong", arguments=dict(target, day="2026-12-20"))
    assert json.loads(flow.dispatch(wrong)["output"])["status"] == "invalid_target"
    restricted = ReviewFlow(replace(scope, may_create_draft=False), policies, drafts)
    denied = replace(write, call_id="call-denied")
    assert json.loads(restricted.dispatch(denied)["output"])["status"] == "not_permitted"
    policies[policy_key] = ("W10", "site access manager")
    stale = replace(write, call_id="call-stale")
    assert json.loads(flow.dispatch(stale)["output"])["status"] == "policy_required"
    assert not drafts

    renewed = flow.dispatch(replace(read, call_id="call-read-2"))
    assert json.loads(renewed["output"])["source"] == "W10"
    result = flow.dispatch(write)
    replay = flow.dispatch(replace(write, call_id="call-3"))
    assert result["call_id"] == "call-2" and replay["call_id"] == "call-3"
    assert json.loads(result["output"])["status"] == "draft"
    assert replay["output"] == result["output"] and len(drafts) == 1
    print(f"{result['call_id']} and {replay['call_id']} both resolve to: {result['output']}")


if __name__ == "__main__":
    main()
```

The run rejected a premature write, a Sunday target, a caller without the draft grant, and a write after the observed policy revision changed. After checking `W10`, two calls for the authorized Saturday intent returned `D-1` with distinct call IDs and one stored draft. Use authoritative state and action history when scoring the full task, as in [6.9.5](QA-6.9.5-stage-evaluation-and-production-regressions.md#topic-6-9-5). An accepted tool request and a successful final user outcome are measured at different boundaries.

## 8.1.7.4 Try it when a tool result times out

The writer may have saved the draft, but the app got no result. The model proposes a new `create_draft` call with another call ID. What should Guide do before returning a confirmation?

**Worked answer.** Check the authoritative writer using the original intent and its scope. If a matching draft already exists, return its real ID under the new call ID as appropriate. If the outcome remains ambiguous, keep the request unverified and recover under the writer's idempotency contract. A second model round can generate another proposed action. It cannot tell Guide what happened inside the writer. These extra rounds have a time and cost that belong to the same user task.

## Sources

- [Function calling](https://developers.openai.com/api/docs/guides/function-calling). OpenAI describes custom tool definitions, model requests, call IDs, tool results, and handling multiple calls.
- [Guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals). Supports validation at workflow boundaries and approval checks before selected actions.
- [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/). The Amazon Builders' Library explains caller-provided request identity, semantic equivalence, and handling a repeated identity with a different intent.

Verified on: 2026-12-28
