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
