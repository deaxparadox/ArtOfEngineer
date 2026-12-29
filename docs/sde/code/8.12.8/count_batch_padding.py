def capacity(batches, multiple=1):
    useful = allocated = 0
    for batch in batches:
        longest = max(batch)
        width = ((longest + multiple - 1) // multiple) * multiple
        useful += sum(batch)
        allocated += len(batch) * width
    return useful, allocated


def main():
    arrival_order = [[35, 120], [39, 128]]
    length_order = [[35, 39], [120, 128]]
    first = capacity(arrival_order, multiple=8)
    second = capacity(length_order, multiple=8)
    assert first == (322, 496)
    assert second == (322, 336)
    for label, (useful, allocated) in (("arrival order", first), ("length order", second)):
        print(f"{label}: {useful}/{allocated} positions used; padding={allocated - useful}")


if __name__ == "__main__":
    main()
