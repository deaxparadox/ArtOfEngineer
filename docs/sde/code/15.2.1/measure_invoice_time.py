from time import perf_counter, process_time, sleep


def measure(operation):
    wall, cpu = perf_counter(), process_time()
    result = operation()
    return result, (perf_counter() - wall) * 1000, (process_time() - cpu) * 1000


def fake_renderer():
    sleep(.040)
    return 13_800


def check_invoice():
    # Repeat only to make the CPU interval visible in this tiny experiment.
    for _ in range(25_000):
        total = sum((10_000, 3_800))
    return total


for name, operation in (("renderer wait", fake_renderer), ("arithmetic", check_invoice)):
    cents, wall_ms, cpu_ms = measure(operation)
    assert cents == 13_800
    print(f"{name}: wall {wall_ms:.2f} ms, process CPU {cpu_ms:.2f} ms")
