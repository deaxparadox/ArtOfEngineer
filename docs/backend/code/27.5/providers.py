from notify import Temporary


class Provider:
    """Remembers keys, and can lose its answer after delivering."""

    def __init__(self, lose_answers=0):
        self.delivered = {}                  # key -> user
        self.lose_answers = lose_answers
        self.calls = 0

    def send(self, key, user, text):
        self.calls += 1
        self.delivered.setdefault(key, user)
        if self.lose_answers:
            self.lose_answers -= 1
            raise Temporary("answer lost")
