import unittest

from notify import MAX_ATTEMPTS, Notifier, Permanent, Temporary


def failing(error):
    def send(key, user, text):
        raise error("no")
    return send


class NotifyTests(unittest.TestCase):
    def run_for(self, error):
        notifier = Notifier({"email": failing(error)}, {})
        notifier.publish("e", "u", "hi", 0)
        times = []
        for now in range(0, 1000, 10):
            before = notifier.deliveries["e", "u", "email"].attempts
            notifier.run_due(now)
            if notifier.deliveries["e", "u", "email"].attempts > before:
                times.append(now)
        return times, notifier.deliveries["e", "u", "email"]

    def test_temporary_failures_back_off_then_give_up(self):
        times, d = self.run_for(Temporary)
        self.assertEqual(times, [0, 30, 90, 210])
        self.assertEqual((d.status, d.attempts), ("failed", MAX_ATTEMPTS))

    def test_an_unexpected_error_is_retried_and_starves_nobody(self):
        times, d = self.run_for(TimeoutError)
        self.assertEqual((times, d.status), ([0, 30, 90, 210], "failed"))
        sent = []
        notifier = Notifier(
            {"email": failing(KeyError), "sms": lambda *a: sent.append(a)},
            {"u": ["fax", "email", "sms"]})
        notifier.publish("e", "u", "hi", 0)
        notifier.run_due(0)
        self.assertEqual(len(sent), 1)

    def test_similar_ids_do_not_collide(self):
        notifier = Notifier({}, {})
        notifier.publish("show:1", "a", "x", 0)
        notifier.publish("show", "1:a", "y", 0)
        self.assertEqual(len(notifier.deliveries), 2)

    def test_permanent_failures_are_not_retried(self):
        times, d = self.run_for(Permanent)
        self.assertEqual((times, d.status), ([0], "failed"))


if __name__ == "__main__":
    unittest.main()
