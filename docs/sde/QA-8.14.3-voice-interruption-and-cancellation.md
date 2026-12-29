<a id="topic-8-14-3"></a>
# 8.14.3 Interruption and cancellation

Guide says “For Site A,” and starts the next phrase. The caller says “Wait” and corrects the visit date. The model and synthesizer may still have work in flight. If the application stops only the producer, audio already buffered on the client can keep talking over the correction.

## 8.14.3.1 Stop at the audible boundary first

An interruption during assistant speech is often called **barge-in**. A short acknowledgement or microphone echo can also trigger speech detection. The application needs a policy for distinguishing those events from a real request to stop. See [8.7.2](QA-8.7.2-interruptions.md#topic-8-7-2) for the initial decision. This lesson assumes the interruption was accepted and follows what happens next.

A generation ID identifies one assistant reply across model output, TTS chunks, and renderer buffers. The renderer can retire that ID immediately, discard queued chunks, and cancel or stop scheduled audio supported by its output stack. The application also signals upstream cancellation. Packets already in flight can still arrive, even if the upstream task obeys cancellation shortly afterward. The renderer rejects anything belonging to a retired generation on arrival.

## 8.14.3.2 Preserve only the audible portion you can locate

The renderer records a **playhead**, a position reporting how much of the response has played. A synthesis reply that has been generated or queued should not count as completed speech in the conversation. The lab knows that `For Site A,` corresponds to the first 120 ms, so it retains that whole aligned span after the interruption. Real transports may report only a played duration, and exact text recovery requires suitable alignment. Without that evidence, keep the response status as interrupted or retain a coarse confirmed prefix without guessing words.

```python
stopped = (self.generation, self.played_ms, tuple(self.heard))
self.generation += 1
self.pending.clear()
```

Run [fence_playout_on_interrupt.py](code/8.14.3/fence_playout_on_interrupt.py) with Python 3.13. The fixture plays the first segment, queues a second, and then retires response 1. Its acknowledgement reports the last completed aligned segment. A late packet for response 1 is rejected, and the first packet for response 2 can play normally. No real audio callbacks run in this lab.

```python file=fence_playout_on_interrupt.py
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
```

Treat already submitted actions independently. Stopping speech about a review draft does not remove a draft or establish whether it was created. If Guide had sent the write already, retrieve its outcome or reconcile by intent before speaking about it again. See [8.11.4](QA-8.11.4-resumability-and-cancellation.md#topic-8-11-4) and [8.11.9](QA-8.11.9-compensation-and-reconciliation.md#topic-8-11-9).

## 8.14.3.3 Try losing the playout acknowledgement

The browser accepts the interrupt but disconnects before it can report the exact playhead. What should Guide retain?

**Worked answer.** Retain the last trustworthy playout observation and mark the response interrupted. Retire the old render generation when the client reconnects. Avoid assuming the queued suffix was heard. Recognition has a similar distinction between what appeared briefly and what belongs in a confirmed turn.

## Sources

- OpenAI discusses stopping playback, discarding queued output, and truncating a conversation item at observed playback position. [Realtime conversations, interruption](https://developers.openai.com/api/docs/guides/realtime-conversations#interruption-and-truncation)
- Python 3.13 documents cooperative task cancellation. [Coroutines and tasks](https://docs.python.org/3.13/library/asyncio-task.html#task-cancellation)

Verified on: 2026-12-29
