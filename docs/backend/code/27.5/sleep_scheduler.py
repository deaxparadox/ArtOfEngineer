def run(jobs, sleep):
    """jobs: (time, name). Sleep until each one and run it."""
    now, ran = 0, []
    for at, name in sorted(jobs):
        sleep(at - now)
        now = at
        ran.append((now, name))
    return ran


if __name__ == "__main__":
    jobs = [(60, "report")]

    def sleep(seconds):
        if not ran_once:
            jobs.append((5, "reminder"))     # arrives while we sleep
            ran_once.append(True)

    ran_once = []
    print(run(jobs, sleep))
