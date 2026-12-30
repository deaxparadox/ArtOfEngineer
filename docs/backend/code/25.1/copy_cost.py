import timeit

for size in (500, 5_000, 50_000):
    holders = {i: "x" for i in range(size)}
    runs = 200
    best = min(timeit.repeat(lambda: {**holders, -1: "y"},
                             number=runs, repeat=5))
    print(f"{size:>6} seats: {best / runs * 1e6:8.1f} us per copy")
