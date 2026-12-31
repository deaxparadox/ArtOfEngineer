from dataclasses import dataclass

MAX_ATTEMPTS = 4
FIRST_DELAY = 30            # seconds; doubles after each failure


class Temporary(Exception):
    """Worth trying again: a timeout, a busy provider."""


class Permanent(Exception):
    """Trying again cannot help: no such number."""


@dataclass
class Delivery:
    key: tuple              # (event, user, channel)
    user: str
    channel: str
    text: str
    due: int = 0
    attempts: int = 0
    status: str = "waiting"  # waiting, sent or failed
    error: str = ""          # the last failure


class Notifier:
    def __init__(self, senders, preferences):
        """senders: {"email": send(key, user, text), ...}"""
        self.senders = senders
        self.preferences = preferences       # user -> channels wanted
        self.deliveries = {}                 # key -> Delivery

    def publish(self, event_id, user, text, now):
        """Record what has to be sent. Sends nothing yet."""
        for channel in self.preferences.get(user, ["email"]):
            key = (event_id, user, channel)
            if key not in self.deliveries:
                self.deliveries[key] = Delivery(
                    key, user, channel, text, due=now)

    def run_due(self, now):
        for d in list(self.deliveries.values()):
            if d.status == "waiting" and d.due <= now:
                self._attempt(d, now)

    def _attempt(self, d, now):
        d.attempts += 1
        send = self.senders.get(d.channel)
        if send is None:
            d.status, d.error = "failed", f"no sender for {d.channel}"
            return
        try:
            send(d.key, d.user, d.text)
        except Permanent as error:
            d.status, d.error = "failed", repr(error)
        except Exception as error:      # Temporary, or unforeseen
            d.error = repr(error)
            if d.attempts >= MAX_ATTEMPTS:
                d.status = "failed"
            else:
                d.due = now + FIRST_DELAY * 2 ** (d.attempts - 1)
        else:
            d.status = "sent"
