import time

from work import charge_card, render_ticket


def measure(step):
    wall, cpu = time.perf_counter(), time.process_time()
    step()
    wall = time.perf_counter() - wall
    cpu = time.process_time() - cpu
    print(f"{step.__name__:14} wall {wall:.2f}s  cpu {cpu:.2f}s")


if __name__ == "__main__":
    measure(charge_card)
    measure(render_ticket)
