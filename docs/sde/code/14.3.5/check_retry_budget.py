from collections import deque


def read_status(send, remaining, wait, delay):
    for attempt in range(2):
        budget = remaining()
        if budget <= 0:
            return "unavailable"
        result = send(timeout=budget)
        if result == 200:
            return "ready"
        if result != 503 or attempt == 1 or remaining() <= delay:
            return "unavailable"
        wait(delay)


def run_case(statuses, initial):
    replies = deque(statuses)
    calls = []
    available = initial

    def send(timeout):
        calls.append(timeout)
        return replies.popleft()

    def remaining():
        return available

    def advance(elapsed):
        nonlocal available
        available -= elapsed

    return read_status(send, remaining, advance, delay=20), calls


assert run_case([503, 200], 30) == ("ready", [30, 10])
assert run_case([503, 200], 20) == ("unavailable", [20])
assert run_case([403], 30) == ("unavailable", [30])
print("A transient read used the remaining budget; expired and forbidden reads did not retry.")
