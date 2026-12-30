from semaphore import Gateway


class PatientGateway(Gateway):
    def __init__(self, limit, wait=2.0):
        super().__init__(limit)
        self.wait = wait

    def pay(self, seat, name):
        if not self._slots.acquire(timeout=self.wait):
            return "busy, try again"
        try:
            self._call(name)
            return "paid"
        finally:
            self._slots.release()


if __name__ == "__main__":
    gateway = PatientGateway(limit=1, wait=0.1)
    gateway._slots.acquire()             # somebody has the permit
    print(gateway.pay("A1", "Asha"))
    gateway._slots.release()
    print(gateway.pay("A1", "Asha"))
