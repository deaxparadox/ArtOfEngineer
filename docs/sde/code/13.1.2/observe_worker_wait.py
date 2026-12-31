import resource
from time import monotonic, sleep, thread_time


def main():
    before = resource.getrusage(resource.RUSAGE_THREAD)
    cpu_start = thread_time()
    wall_start = monotonic()
    sleep(0.05)
    wall = monotonic() - wall_start
    cpu = thread_time() - cpu_start
    after = resource.getrusage(resource.RUSAGE_THREAD)
    voluntary = after.ru_nvcsw - before.ru_nvcsw
    involuntary = after.ru_nivcsw - before.ru_nivcsw
    assert voluntary >= 1
    print(f"wall={wall:.4f}s thread_cpu={cpu:.4f}s "
          f"voluntary={voluntary} involuntary={involuntary}")


if __name__ == "__main__":
    main()
