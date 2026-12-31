import gc
import tracemalloc


def retain_previews(count):
    # Allocate a new 4 KiB byte buffer for every synthetic preview.
    return [bytearray(4096) for _ in range(count)]


def example():
    tracemalloc.start()
    try:
        before = tracemalloc.take_snapshot()
        previews = retain_previews(128)
        retained = tracemalloc.take_snapshot()
        per_line = retained.compare_to(before, "lineno")
        largest_gain = per_line[0]
        assert largest_gain.size_diff >= 128 * 4096
        print(f"Largest growth: {largest_gain.size_diff} traced bytes")
        current_before, _ = tracemalloc.get_traced_memory()
        previews.clear()
        gc.collect()
        current_after, peak = tracemalloc.get_traced_memory()
        assert current_before - current_after >= 128 * 4096
        print(f"After clear: {current_after} traced bytes; peak {peak}")
    finally:
        tracemalloc.stop()


if __name__ == "__main__":
    example()
