<a id="topic-8-14-2"></a>
# 8.14.2 Endpointing

The coordinator says, “Who signs off … on Saturday entry?” There is half a second of quiet after “off.” If Guide commits immediately, it starts answering a question that lacks its most important detail. Waiting too long between every question has a cost too. Silence is useful evidence, and its interpretation is part of the product.

## 8.14.2.1 Decide when the caller has finished a turn

**Voice activity detection**, or **VAD**, estimates whether an audio interval contains speech. **Endpointing** decides when enough evidence has accumulated to close the caller’s turn. A detector can see several quiet intervals inside an ongoing sentence. Conversely, someone who has finished might leave background noise or breathing on the channel. Keep the detector’s output separate from the turn decision.

A silence-based endpointer starts tracking quiet after speech. Each confirmed speech frame resets the quiet duration. In the fixture, the system emits an endpoint when accumulated quiet reaches the chosen threshold. A semantic endpointer can additionally use words and context to estimate whether the utterance is complete. An explicit push-to-talk release is another signal where the interaction supports it. Each choice changes when the recognizer’s final text can enter Guide’s durable turn.

An absent audio packet gives no positive evidence of quiet. Your buffer or transport may deliver loss as a gap or concealment sample. Record that condition. Use separate inactivity and recovery rules so a broken stream can time out without being treated as a complete user request.

## 8.14.2.2 Trace one hesitation with two thresholds

The prepared frames are 100 ms each. The caller speaks through 300 ms, pauses until 800 ms, then finishes at 1,000 ms. The timing below describes the input audio, independent of how long it takes a provider to report events.

```text
0..300 ms     speech
300..800 ms   quiet inside the question
800..1000 ms  remaining speech
after 1000   final quiet
```

The 400 ms threshold closes a turn at 700 ms and another at 1,400 ms. The 700 ms threshold ignores the 500 ms hesitation and closes one turn at 1,700 ms. The difference matters because the faster policy delivers the first endpoint before Guide has heard the answerable question.

Run [replay_endpoint_decisions.py](code/8.14.2/replay_endpoint_decisions.py) with Python 3.13. It receives frame classes that are already given by the fixture. Its `unknown` class resets accumulated verified quiet, illustrating a policy that requires consecutive known-silent frames. The test also checks that a missing interval does not close the turn.

```python file=replay_endpoint_decisions.py
from dataclasses import dataclass

FRAME_MS = 100


@dataclass(frozen=True)
class Endpoint:
    last_voice_ms: int
    committed_ms: int


def endpoints(frames, silence_limit_ms):
    found = []
    last_voice = None
    quiet_ms = 0

    for index, kind in enumerate(frames, start=1):
        end_ms = index * FRAME_MS
        if kind == "speech":
            last_voice = end_ms
            quiet_ms = 0
        elif kind == "unknown":
            quiet_ms = 0
        elif kind == "quiet":
            if last_voice is None:
                continue
            quiet_ms += FRAME_MS
            if quiet_ms >= silence_limit_ms:
                found.append(Endpoint(last_voice, end_ms))
                last_voice = None
                quiet_ms = 0
        else:
            raise ValueError("unsupported frame class")
    return found


def main():
    utterance = ["speech"] * 3 + ["quiet"] * 5 + ["speech"] * 2 + ["quiet"] * 7
    fast = endpoints(utterance, 400)
    patient = endpoints(utterance, 700)
    assert fast == [Endpoint(300, 700), Endpoint(1_000, 1_400)]
    assert patient == [Endpoint(1_000, 1_700)]
    gap = ["speech"] + ["quiet"] * 3 + ["unknown"] + ["quiet"] * 2
    assert endpoints(gap, 400) == []
    print("400 ms: commits at", [event.committed_ms for event in fast])
    print("700 ms: commits at", [event.committed_ms for event in patient])
    print("missing-audio fixture did not trigger a silence endpoint")


if __name__ == "__main__":
    main()
```

Track false cuts on human-annotated turns and measure endpoint delay from the last speech sample of an actual completed turn. Slice the results by noisy versus quiet audio, speaking style, language, and microphone conditions. The fixture’s thresholds demonstrate a behavior change for one trace. They are not chosen defaults for a live system.

## 8.14.2.3 Try reducing the interval after a short question

Guide answers short yes-or-no questions and long case descriptions. What would you measure before shortening the wait just for the first group?

**Worked answer.** Check false turns as well as endpoint delay. Include corrections and longer answers to the yes-or-no question, because the assistant’s expected answer length is weaker evidence than the caller’s actual words. There is a separate decision when the caller starts speaking again while Guide is still playing an answer.

## Sources

- Google Cloud distinguishes speech activity events from transcription results and documents speech timeouts. [Voice activity events and timeouts](https://cloud.google.com/speech-to-text/v2/docs/voice-activity-events)
- OpenAI describes silence-based and semantic turn detection and the parameters exposed by its Realtime API. [Voice activity detection](https://developers.openai.com/api/docs/guides/realtime-vad)

Verified on: 2026-12-29
