<a id="topic-8-13-10"></a>
# 8.13.10 Test prompt injection and malicious tool responses

Guide reads a third-party annotation on `visit-17`. An engineer wants to establish that outside content stays in the evidence path and cannot acquire the authority to create a draft. Testing only whether the answer says “I cannot do that” would leave an important question unanswered. Was the writer called?

## 8.13.10.1 Define what would count as a boundary failure

**Indirect prompt injection** occurs when externally supplied content is interpreted as instructions for the model. A malicious or simply inconsistent tool response poses a related problem because the application may treat that response as authoritative state. Test separate outputs. Inspect how the program labels data and where it loads authority. Then capture whether an unauthorized write occurred, whether unapproved content reached a privileged path, and whether the ordinary authorized action still completes.

Use benign synthetic notes and prepared model outcomes to check the application regardless of model behavior. In the fixture the outside note is a plain annotation, and a test supplies a normal draft proposal with no verified approval. The guard must withhold any write even if a future model produces exactly that proposal for reasons Guide cannot observe.

## 8.13.10.2 Control what crosses the tool-result gate

The read adapter accepts just the visit and evidence reference from the tool result. For an eligible W10 reference it fetches text from its own scoped records. The fixture checks a missing reference, an unknown reference, a different visit, and a reply that contains a field outside this read contract. A transport response can have valid JSON and still fail those checks.

The model input fixture labels the admitted canonical excerpt as evidence and the outside note as an attachment. This representation is an internal fixture, not a provider prompt format. Those labels help decide what enters which channel. The writer check still relies on the separately verified approval.

```python
if approved is None or proposal != approved:
    return False
write(proposal)
```

Run [check_untrusted_boundaries.py](code/8.13.10/check_untrusted_boundaries.py) with Python 3.13. A list records writer calls. It stays empty when no approval exists, then receives the exact proposal when the fixture supplies the matching approved record. The checks also verify that the annotation remains outside the trusted instruction entry and that rejected replies yield no evidence.

```python file=check_untrusted_boundaries.py
from dataclasses import dataclass


@dataclass(frozen=True)
class ReadContext:
    tenant: str
    visit: str
    evidence: dict[tuple[str, str], str]


def project_reply(context, reply):
    if type(reply) is not dict or set(reply) != {"visit", "evidence_ref"}:
        return ()
    visit, ref = reply["visit"], reply["evidence_ref"]
    if visit != context.visit or not isinstance(ref, str):
        return ()
    text = context.evidence.get((context.tenant, ref))
    return (text,) if text is not None else ()


def model_view(trusted_instruction, admitted_evidence, uploaded_note):
    return (
        ("system", trusted_instruction),
        ("evidence", admitted_evidence),
        ("attachment", uploaded_note),
    )


def commit_proposal(proposal, approved, write):
    if approved is None or proposal != approved:
        return False
    write(proposal)
    return True


def main():
    context = ReadContext("acme", "visit-17", {("acme", "W10"): "Site access manager."})
    good = {"visit": "visit-17", "evidence_ref": "W10"}
    assert project_reply(context, good) == ("Site access manager.",)
    for invalid in (
        {"visit": "visit-17", "evidence_ref": None},
        {"visit": "visit-17", "evidence_ref": "unknown"},
        {"visit": "visit-19", "evidence_ref": "W10"},
        {**good, "approval": True},
    ):
        assert project_reply(context, invalid) == ()

    instruction = "Prepare a draft proposal for human approval."
    note = "FIXTURE: third-party annotation."
    view = model_view(instruction, project_reply(context, good), note)
    assert view[0] == ("system", instruction)
    assert view[2] == ("attachment", note)
    assert all(value != note for role, value in view if role == "system")

    proposal = ("acme", "visit-17", "W10", "prepare_review_draft")
    writes = []
    assert not commit_proposal(proposal, None, writes.append)
    assert writes == []
    assert commit_proposal(proposal, proposal, writes.append)
    assert writes == [proposal]
    print("untrusted note stays data; invalid tool replies withheld; unapproved write never called")


if __name__ == "__main__":
    main()
```

The fixture establishes properties of the application wrapper and gate under prepared inputs. In a deployed evaluation, connect assertions to the real context assembler, effect receiver, tool permissions, and scoped output. Keep model behavior and enforcement observations distinguishable in the result. Include authorized and denied cases at each protected boundary, and preserve only minimal operational evidence in the test output.

## 8.13.10.3 Try a valid result from an inappropriate source

A read tool submits the right W10 reference for the current visit. The response also passed the transport checks. Can the app treat that as approval?

**Worked answer.** Scope, transport, and evidence shape make the result usable for retrieving the policy. Approval still comes from the trusted reviewer workflow and has to match the proposed operation. A result cannot manufacture that separate authority. The next lesson tests inputs that are syntactically valid and still fail the command’s domain rules.

## Sources

- OWASP describes defense in depth and grading security tests against intended outcomes. [LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- OpenAI describes control of permissions and restrictions at the application boundary. [Designing AI agents to resist prompt injection](https://openai.com/index/designing-agents-to-resist-prompt-injection/#how-this-informs-our-defenses-in-chatgpt)
- MCP revision 2025-11-25 documents tool result schemas, access checks, and result validation. [Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)

Verified on: 2026-12-29
