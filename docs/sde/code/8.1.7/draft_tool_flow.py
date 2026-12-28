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
