from notify import Notifier
from providers import Provider

DAY = 86_400


def next_allowed(t):
    """No SMS from 22:00 to 08:00. t counts seconds from a midnight."""
    seconds = t % DAY
    if seconds >= 22 * 3600:
        return t - seconds + DAY + 8 * 3600
    if seconds < 8 * 3600:
        return t - seconds + 8 * 3600
    return t


class QuietNotifier(Notifier):
    def run_due(self, now):
        for d in self.deliveries.values():
            if d.channel == "sms" and d.status == "waiting":
                if d.due <= now and next_allowed(now) != now:
                    d.due = next_allowed(now)
        super().run_due(now)


if __name__ == "__main__":
    sms = Provider()
    notifier = QuietNotifier({"sms": sms.send}, {"asha": ["sms"]})
    late = 23 * 3600
    notifier.publish("e1", "asha", "Rehearsal moved", now=late)
    notifier.run_due(late)
    d = notifier.deliveries["e1", "asha", "sms"]
    print(d.status, d.due // 3600)
    notifier.run_due(32 * 3600)
    print(d.status, sms.calls)
