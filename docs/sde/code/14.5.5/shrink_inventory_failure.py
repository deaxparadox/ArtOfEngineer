from hypothesis import find, settings, strategies as st


def broken_reservations(requests):
    initial = available = 1
    for quantity in requests:
        if quantity <= initial:
            available -= quantity
    return available


example = find(
    st.lists(st.integers(min_value=1, max_value=4), max_size=6),
    lambda requests: broken_reservations(requests) < 0,
    settings=settings(database=None, derandomize=True),
)
assert len(example) == 2 and broken_reservations(example) == -1
print(f"Capacity 1, reservations {example}, flawed remaining count {broken_reservations(example)}")
