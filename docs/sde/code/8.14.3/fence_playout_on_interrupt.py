from collections import deque
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Packet:
    generation: int
    begin_ms: int
    end_ms: int
    text_span: str


@dataclass
class Renderer:
    generation: int = 1
    played_ms: int = 0
    pending: deque[Packet] = field(default_factory=deque)
    heard: list[str] = field(default_factory=list)

    def enqueue(self, packet):
        if packet.generation != self.generation:
            return False
        expected = self.pending[-1].end_ms if self.pending else self.played_ms
        if packet.begin_ms != expected or packet.end_ms <= packet.begin_ms:
            return False
        self.pending.append(packet)
        return True

    def play_one(self):
        packet = self.pending.popleft()
        self.played_ms = packet.end_ms
        self.heard.append(packet.text_span)

    def interrupt(self):
        stopped = (self.generation, self.played_ms, tuple(self.heard))
        self.generation += 1
        self.pending.clear()
        self.played_ms = 0
        self.heard.clear()
        return stopped


def main():
    renderer = Renderer()
    assert renderer.enqueue(Packet(1, 0, 120, "For Site A,"))
    assert renderer.enqueue(Packet(1, 120, 240, "ask the site access manager."))
    renderer.play_one()
    stopped = renderer.interrupt()
    assert stopped == (1, 120, ("For Site A,",))
    assert not renderer.pending
    assert not renderer.enqueue(Packet(1, 240, 360, "That is policy W10."))
    assert renderer.enqueue(Packet(2, 0, 100, "I heard your correction."))
    renderer.play_one()
    assert renderer.heard == ["I heard your correction."]
    print("generation 1 stopped at", stopped[1], "ms; aligned prefix:", stopped[2][0])
    print("late generation 1 packet discarded; generation 2 played")


if __name__ == "__main__":
    main()
