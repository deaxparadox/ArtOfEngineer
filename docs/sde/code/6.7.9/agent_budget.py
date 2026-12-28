"""Exercise a shared step and token budget in one Python process."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock


class RunBudget:
    def __init__(self, steps, tokens):
        if any(type(limit) is not int or limit <= 0 for limit in (steps, tokens)):
            raise ValueError("limits must be positive integers")
        self.step_limit = steps
        self.token_limit = tokens
        self.pending = {}
        self.settled = {}
        self.spent = 0
        self.bound_exceeded = False
        self.lock = Lock()

    def admit(self, attempt_id, input_bound, output_cap):
        if any(type(count) is not int or count < 0 for count in (input_bound, output_cap)):
            raise ValueError("token bounds must be nonnegative integers")
        reservation = input_bound + output_cap
        if reservation == 0:
            raise ValueError("reservation must be positive")
        with self.lock:
            if attempt_id in self.pending or attempt_id in self.settled:
                return False
            if self.bound_exceeded or len(self.pending) + len(self.settled) >= self.step_limit:
                return False
            committed = self.spent + sum(self.pending.values())
            if committed + reservation > self.token_limit:
                return False
            self.pending[attempt_id] = reservation
            return True

    def settle(self, attempt_id, actual):
        if type(actual) is not int or actual < 0:
            raise ValueError("actual usage must be a nonnegative integer")
        with self.lock:
            if attempt_id in self.settled:
                if self.settled[attempt_id] != actual:
                    raise ValueError("conflicting receipt")
                return
            bound = self.pending.pop(attempt_id)
            self.settled[attempt_id] = actual
            self.spent += actual
            if actual > bound:
                self.bound_exceeded = True


def main():
    budget = RunBudget(steps=4, tokens=3000)
    assert budget.admit("final", input_bound=500, output_cap=400)
    assert budget.admit("plan", input_bound=500, output_cap=300)
    budget.settle("plan", 500)
    rendezvous = Barrier(2, timeout=5)

    def propose(attempt_id):
        rendezvous.wait()
        return attempt_id, budget.admit(attempt_id, input_bound=600, output_cap=400)

    with ThreadPoolExecutor(max_workers=2) as pool:
        decisions = list(pool.map(propose, ("review-a", "review-b")))
    (accepted,) = [attempt_id for attempt_id, allowed in decisions if allowed]

    assert not budget.admit("retry", input_bound=500, output_cap=200)
    budget.settle(accepted, 600)
    budget.settle(accepted, 600)
    assert budget.admit("retry", input_bound=500, output_cap=200)
    budget.settle("retry", 550)
    assert not budget.admit("extra", input_bound=10, output_cap=10)
    budget.settle("final", 750)
    assert budget.spent == 2400 and len(budget.settled) == 4

    over = RunBudget(steps=4, tokens=3000)
    assert over.admit("call", input_bound=300, output_cap=200)
    over.settle("call", 550)
    assert over.spent == 550 and over.bound_exceeded
    assert not over.admit("next", input_bound=10, output_cap=10)
    print("Parallel admission, reserved final step, retry, and overrun checked.")


if __name__ == "__main__":
    main()
