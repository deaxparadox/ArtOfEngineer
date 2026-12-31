from collections import deque


def booking(name, log):
    log.append(f"{name}: charging card")
    yield                            # "I would block here"
    log.append(f"{name}: rendering ticket")
    yield
    log.append(f"{name}: done")


def run(tasks):
    ready = deque(tasks)
    while ready:
        task = ready.popleft()
        try:
            next(task)               # run until its next yield
        except StopIteration:
            continue
        ready.append(task)


if __name__ == "__main__":
    log = []
    run([booking("asha", log), booking("ben", log)])
    print("\n".join(log))
