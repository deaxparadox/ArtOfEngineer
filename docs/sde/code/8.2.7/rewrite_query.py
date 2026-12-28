"""Resolve a known Guide follow-up from trusted, structured conversation state."""

from dataclasses import dataclass, replace
from datetime import date


@dataclass(frozen=True)
class Subject:
    site: str
    role: str
    day: date
    reference: str


@dataclass(frozen=True)
class Plan:
    status: str
    queries: tuple[str, ...]
    site_filter: str | None


def approval_plan(question, possible_subjects):
    subjects = set(possible_subjects)
    if len(subjects) != 1:
        return Plan("clarify", (), None)

    subject, = subjects
    expanded = (
        f"Who approves access for a {subject.role} at {subject.site} "
        f"on {subject.day.isoformat()}? Earlier reference: {subject.reference}."
    )
    return Plan("search", (question, expanded), subject.site)


def main():
    saturday = date(2026, 12, 19)
    site_a = Subject("site-a", "contractor", saturday, "C42")
    site_b = replace(site_a, site="site-b")
    question = "Who clears it on Saturday?"
    plan = approval_plan(question, (site_a, site_a))
    assert plan.status == "search" and plan.site_filter == "site-a"
    assert plan.queries[0] == question
    assert plan.queries[1] == (
        "Who approves access for a contractor at site-a on 2026-12-19? Earlier reference: C42."
    )
    assert approval_plan(question, (site_a, site_b)) == Plan("clarify", (), None)
    assert approval_plan(question, ()) == Plan("clarify", (), None)
    print("Search using:", plan.queries)
    print("Trusted site filter:", plan.site_filter)
    print("With two plausible sites:", approval_plan(question, (site_a, site_b)).status)


if __name__ == "__main__":
    main()
