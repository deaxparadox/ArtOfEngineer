from math import isclose


def mm1_mean_wait(arrivals_per_second, service_per_second):
    """M/M/1 waiting time, assuming stationary stable conditions."""
    utilization = arrivals_per_second / service_per_second
    if not 0 <= utilization < 1:
        raise ValueError("a finite stationary mean requires utilization below 1")
    return utilization / (service_per_second - arrivals_per_second)


observed = [mm1_mean_wait(rate, 100) for rate in (50, 80, 95)]
assert all(isclose(a, b) for a, b in zip(observed, (.010, .040, .190)))
print("Mean queue waits at 50%, 80%, 95%: " +
      ", ".join(f"{seconds * 1000:.0f} ms" for seconds in observed))
