import mmap
import os
from pathlib import Path

MIB = 1024 * 1024
SIZE = 32 * MIB


def measure():
    status = Path("/proc/self/status").read_text().splitlines()
    rollup = Path("/proc/self/smaps_rollup").read_text().splitlines()
    virtual = next(int(line.split()[1]) for line in status if line.startswith("VmSize:"))
    resident = next(int(line.split()[1]) for line in rollup if line.startswith("Rss:"))
    return virtual, resident


def main():
    step = os.sysconf("SC_PAGE_SIZE")
    before_virtual, before_rss = measure()
    with mmap.mmap(-1, SIZE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS) as mapping:
        mapped_virtual, mapped_rss = measure()
        for offset in range(0, SIZE, step):
            mapping[offset] = 1
        _, touched_rss = measure()
    assert mapped_virtual - before_virtual >= SIZE // 1024
    assert touched_rss - mapped_rss >= (SIZE - 2 * MIB) // 1024
    print(f"mapping added {mapped_virtual - before_virtual} KiB virtual")
    print(f"RSS before={before_rss} KiB mapped={mapped_rss} KiB touched={touched_rss} KiB")


if __name__ == "__main__":
    main()
