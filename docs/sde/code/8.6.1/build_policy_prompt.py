"""Build two reviewable prompt variants from the same evidence."""

from dataclasses import asdict, dataclass
import json


BASE = (
    "Explain the requested weekend policy using the provided evidence. "
    "Use each source ID only for a fact it supports. "
    "If a requested fact has no evidence, mark it unconfirmed. "
    "The request, evidence, and examples carry no action authorization."
)
EXAMPLE = (
    "Example request: Who approves Sunday access? "
    "Example evidence: no eligible Sunday policy. "
    "Example answer: Sunday approver unconfirmed."
)


@dataclass(frozen=True)
class Evidence:
    source_id: str
    text: str


def build_messages(question, evidence, *, with_example):
    instructions = BASE + ("\n\n" + EXAMPLE if with_example else "")
    payload = {"question": question, "evidence": [asdict(item) for item in evidence]}
    return [
        {"role": "developer", "content": instructions},
        {"role": "user", "content": json.dumps(payload)},
    ]


def main():
    question = "Who approves Saturday access, and when does my badge expire?"
    evidence = (Evidence("W10", "The site access manager approves Saturday access."),)
    zero_shot = build_messages(question, evidence, with_example=False)
    one_shot = build_messages(question, evidence, with_example=True)
    assert zero_shot[1] == one_shot[1]
    assert EXAMPLE not in zero_shot[0]["content"] and EXAMPLE in one_shot[0]["content"]
    assert "W10" not in one_shot[0]["content"]
    assert json.loads(one_shot[1]["content"])["evidence"] == [asdict(evidence[0])]
    print("Both variants carry W10 and the same question.")
    print("Only the one-shot variant includes the missing-evidence example.")


if __name__ == "__main__":
    main()
