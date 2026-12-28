"""Plan Guide's input using synthetic, already-counted context blocks."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Budget:
    window: int
    max_output: int
    output_reserve: int
    margin: int


@dataclass(frozen=True)
class Block:
    name: str
    tokens: int


def plan(budget, fixed_input, required, optional):
    if not 0 < budget.output_reserve <= budget.max_output:
        raise ValueError("output reserve exceeds the supported cap or is empty")
    remaining = budget.window - budget.output_reserve - budget.margin - fixed_input
    remaining -= sum(block.tokens for block in required)
    if remaining < 0:
        raise ValueError("fixed input and required evidence do not fit")

    selected = [block.name for block in required]
    for block in optional:
        if block.tokens <= remaining:
            selected.append(block.name)
            remaining -= block.tokens

    input_tokens = budget.window - budget.output_reserve - budget.margin - remaining
    return tuple(selected), input_tokens, remaining


def main():
    budget = Budget(window=512, max_output=160, output_reserve=120, margin=12)
    required = (Block("C42", 40), Block("W9", 70))
    optional = (Block("repeated tool result", 70), Block("verified state summary", 12))
    selected, input_tokens, remaining = plan(budget, 250, required, optional)
    assert selected == ("C42", "W9", "verified state summary")
    assert input_tokens == 372 and remaining == 8
    print(f"Selected {selected}: input={input_tokens}, spare={remaining}")

    for changed_budget, expected in (
        (replace(budget, output_reserve=180), "supported cap"),
        (replace(budget, window=490), "required evidence"),
    ):
        try:
            plan(changed_budget, 250, required, optional)
        except ValueError as error:
            assert expected in str(error)
        else:
            raise AssertionError("accepted a plan beyond its budget")


if __name__ == "__main__":
    main()
