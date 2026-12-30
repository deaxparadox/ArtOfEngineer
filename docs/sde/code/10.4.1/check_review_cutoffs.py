from dataclasses import dataclass


@dataclass(frozen=True)
class LabeledCase:
    score: float
    checks_pass: bool
    correct: bool


def review_stats(cases, cutoff):
    accepted = [case for case in cases if case.checks_pass and case.score >= cutoff]
    return len(accepted), len(cases) - len(accepted), sum(not case.correct for case in accepted)


def main():
    cases = [
        LabeledCase(0.99, True, True),
        LabeledCase(0.98, False, False),
        LabeledCase(0.95, True, True),
        LabeledCase(0.91, True, False),
        LabeledCase(0.88, True, True),
        LabeledCase(0.75, True, False),
    ]
    for cutoff, expected in ((0.90, (3, 3, 1)), (0.95, (2, 4, 0))):
        result = review_stats(cases, cutoff)
        assert result == expected
        accepted, reviewed, wrong = result
        error_rate = f"{wrong / accepted:.1%}" if accepted else "undefined"
        print(f"cutoff={cutoff:.2f} accepted={accepted} reviewed={reviewed} "
              f"accepted_errors={wrong} rate={error_rate}")
    assert review_stats(cases, 1.0) == (0, 6, 0)


if __name__ == "__main__":
    main()
