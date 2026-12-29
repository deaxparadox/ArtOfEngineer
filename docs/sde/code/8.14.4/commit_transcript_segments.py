from dataclasses import dataclass


@dataclass(frozen=True)
class Update:
    segment: int
    revision: int
    text: str
    final: bool


class Transcript:
    def __init__(self):
        self.segments = {}
        self.committed = None

    def apply(self, update):
        previous = self.segments.get(update.segment)
        if self.committed is not None or (
            previous is not None and (previous.final or update.revision <= previous.revision)
        ):
            return False
        self.segments[update.segment] = update
        return True

    def preview(self):
        return " ".join(self.segments[key].text for key in sorted(self.segments))

    def finish(self, segment_count):
        expected = set(range(1, segment_count + 1))
        if set(self.segments) != expected or not all(part.final for part in self.segments.values()):
            return None
        if self.committed is None:
            self.committed = self.preview()
        return self.committed


def main():
    turn = Transcript()
    assert turn.apply(Update(2, 1, "Sunday entry?", False))
    assert turn.apply(Update(1, 1, "Who signs off on", True))
    assert turn.preview() == "Who signs off on Sunday entry?"
    assert turn.finish(2) is None
    assert turn.apply(Update(2, 2, "Saturday entry?", True))
    assert not turn.apply(Update(2, 1, "Sunday entry?", False))
    assert not turn.apply(Update(2, 2, "Saturday entry?", True))
    assert turn.finish(2) == "Who signs off on Saturday entry?"
    assert not turn.apply(Update(2, 3, "Sunday entry?", True))
    print("provisional ‘Sunday’ replaced; committed:", turn.finish(2))


if __name__ == "__main__":
    main()
