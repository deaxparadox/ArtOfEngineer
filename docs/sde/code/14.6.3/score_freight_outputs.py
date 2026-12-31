from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    expected: tuple[int | None, str | None]
    observed: tuple[tuple[int | None, str | None], ...]


def grounded_match(case, answer):
    return answer == case.expected


cases = (
    Case("current total", (13800, "p1-current"),
         ((13800, "p1-current"), (13600, "p1-current"), (13800, "p1-current"))),
    Case("previous balance",
         (23800, "p1-prior"),
         ((23800, "p1-prior"), (23800, "p1-current"), (23800, "p1-prior"))),
    Case("unreadable amount", (None, None),
         ((None, None), (None, None), (13800, "p2-faint"))),
)
exact = grounded = total = 0
for case in cases:
    hits = sum(grounded_match(case, answer) for answer in case.observed)
    assert hits == 2
    exact += sum(answer[0] == case.expected[0] for answer in case.observed)
    grounded += hits
    total += len(case.observed)
    print(f"{case.name}: {hits}/{len(case.observed)} grounded outcomes")
assert (exact, grounded, total) == (7, 6, 9)
print(f"Value match {exact}/{total}; grounded match {grounded}/{total}.")
