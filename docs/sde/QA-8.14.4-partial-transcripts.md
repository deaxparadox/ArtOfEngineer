<a id="topic-8-14-4"></a>
# 8.14.4 Partial transcripts

The caption first shows “Who signs off on Sunday entry?” Later words make the recognizer revise Sunday to Saturday. A browser that simply appends every update can display both dates. A workflow that acts on the first caption can look up the wrong rule before the correction arrives.

## 8.14.4.1 Replace provisional text within its segment

A **partial transcript** is a recognition hypothesis for audio that has not yet settled. A recognizer can revise earlier words as it processes more audio. A **final segment** is one span for which the recognizer no longer expects to issue a replacement under its contract. Multiple final segments may belong to one user turn. A final label tells you something about recognition lifecycle, while the words can still be wrong.

Determine how the specific provider identifies segments and whether each event contains a replacement or a suffix. Some APIs expose an audio offset and a stability estimate, the estimate of whether the interim result will change. Translate such events into a local representation and update the corresponding segment. Use recognition or stream identity when reconnecting so revision numbers reused by a new stream cannot overwrite a committed turn.

## 8.14.4.2 Keep the preview and committed turn consistent with their jobs

The fixture uses an adapter-supplied segment number and a monotonic revision within that segment. Segment 2 initially reads “Sunday entry?” and is provisional. Segment 1 arrives final with “Who signs off on”. The preview sorts by segment number. When revision 2 of segment 2 arrives final with “Saturday entry?”, it replaces the provisional text.

```python
expected = set(range(1, segment_count + 1))
if set(self.segments) != expected or not all(part.final for part in self.segments.values()):
    return None
```

A turn-level commit comes after the caller endpoint and after the app knows which finalized segments it expects. The fixture provides the expected count directly. An early call to `finish` sees two segments but fails because the tail is still interim. Delayed updates and duplicate finals leave the committed turn unchanged.

Run [commit_transcript_segments.py](code/8.14.4/commit_transcript_segments.py) with Python 3.13. The sample lists no provider events and uses a single local turn. It prints the committed Saturday question after the Sunday preview was replaced.

```python file=commit_transcript_segments.py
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
```

A low-risk read can prepare a cancellation-safe result while text is provisional. Check that the final query and scope still match before using that result. A write needs the committed intent, current permission, and explicit approval when required. Where a date, identifier, or negation matters, read it back or present it for review even after the speech provider marks the segment final.

## 8.14.4.3 Try a final tail with a missing prefix

Final segment 2 arrives, but segment 1 never arrives. Can Guide send the tail alone to the workflow?

**Worked answer.** The assembler sees a missing required segment. Wait for recovery or ask the caller to repeat the missing portion. Committing the tail loses context. A durable session needs a similarly precise boundary for what the client can safely resend.

## Sources

- Google Cloud Speech-to-Text V2 distinguishes interim and final results, stability, and result offsets. [StreamingRecognitionResult](https://cloud.google.com/speech-to-text/v2/docs/reference/rpc/google.cloud.speech.v2#streamingrecognitionresult)
- OpenAI documents the distinction between transcript updates and completed items, including ordering across turns. [Realtime transcription](https://developers.openai.com/api/docs/guides/realtime-transcription)

Verified on: 2026-12-29
