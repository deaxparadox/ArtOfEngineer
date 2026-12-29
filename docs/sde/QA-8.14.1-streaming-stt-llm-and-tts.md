<a id="topic-8-14-1"></a>
# 8.14.1 Streaming STT, LLM, and TTS

A coordinator asks Guide, “Who signs off on Saturday entry?” In a first implementation the browser uploads the entire recording, waits for transcription, waits for a complete answer, and then downloads one audio file. The coordinator hears nothing until all four operations finish. Most of the machinery could have started moving before that.

## 8.14.1.1 Choose a unit of work for each boundary

**Speech-to-text**, or **STT**, recognizes words from captured audio. Send short ordered audio frames as they are produced instead of waiting for the conversation to end. Agree on encoding, sample rate, and channels with the recognizer. For example, a 20 ms frame of mono audio at 16,000 samples per second carries 320 samples. Signed 16-bit pulse-code modulation, a representation that stores one measured amplitude per sample, uses two bytes per sample. That makes 640 bytes per frame before framing or transport overhead. If a supported compressed codec is used, the byte count will be different.

The **large language model**, or **LLM**, receives a committed user turn and the approved W10 excerpt. It can return pieces of an answer as it forms them. A **speakable phrase** contains enough complete text and verified meaning to release to the next stage. Use additional checks before emitting sensitive names, citations, or claims of completed actions. A text token can be part of a word. Sending every model fragment directly to synthesis can produce rough speech or make a later correction audible.

**Text-to-speech**, or **TTS**, converts text into audio. A streaming synthesizer can return audio chunks before finishing the full reply. Some interfaces also accept new text while sending audio. The renderer queues decoded samples into **playout**, the operation that presents audio to the caller’s device. A server event saying an audio chunk arrived establishes only one earlier milestone.

```text
audio frames -> STT -> committed user turn + W10
                            |
                            v
                         model -> checked phrase -> TTS
                                                     |
                                              playable chunks
```

## 8.14.1.2 Overlap consecutive stages without losing order

A **bounded queue** has a fixed number of waiting items. A full queue makes a producer using `await queue.put(...)` wait until the downstream consumer frees a slot. That is **backpressure**. In a voice product, buffering too much old audio turns a short slowdown into a long pause. Track queue age and total buffered duration alongside item count. If the audio device cannot wait, define a bounded overflow policy that reports gaps or restarts capture explicitly.

Run [stream_review_turn.py](code/8.14.1/stream_review_turn.py) with Python 3.13. Four boundaries are staged with a future for the final transcript and queues for frames, phrases, and simulated playout. The frame worker checks increasing sequence numbers. The prepared model produces the first phrase and waits on a test signal, allowing the test to check whether it can reach playout before the later phrase exists.

```python
await phrases.put("The site access manager.")
await first_played.wait()
await phrases.put("That is revision W10.")
```

The test emits `final user text -> first phrase played -> model finished`. It exercises ordering and queue behavior with symbolic frames, text, and playout events. It runs no recognizer, model, synthesizer, or audio device.

```python file=stream_review_turn.py
import asyncio
from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    sequence: int
    end_ms: int


async def capture(queue):
    for number in range(1, 4):
        await queue.put(Frame(number, number * 20))
    await queue.put(None)


async def transcribe(queue, final_text):
    last = 0
    while (frame := await queue.get()) is not None:
        if frame.sequence != last + 1:
            raise ValueError("audio frame sequence has a gap")
        last = frame.sequence
    assert last == 3
    final_text.set_result("Who signs off on Saturday entry?")


async def form_phrases(final_text, phrases, first_played, events):
    question = await final_text
    assert question == "Who signs off on Saturday entry?"
    events.append("final user text")
    await phrases.put("The site access manager.")
    # Hold the later phrase so the test can observe early playout.
    await first_played.wait()
    await phrases.put("That is revision W10.")
    events.append("model finished")
    await phrases.put(None)


async def synthesize(phrases, audio):
    while (phrase := await phrases.get()) is not None:
        # One prepared playout event stands in for a sequence of audio frames.
        await audio.put(phrase)
    await audio.put(None)


async def playout(audio, first_played, events):
    phrases = []
    while (phrase := await audio.get()) is not None:
        phrases.append(phrase)
        if len(phrases) == 1:
            events.append("first phrase played")
            first_played.set()
    return phrases


async def main():
    incoming, phrases, audio = (asyncio.Queue(maxsize=1) for _ in range(3))
    final_text = asyncio.get_running_loop().create_future()
    first_played = asyncio.Event()
    events = []
    async with asyncio.timeout(2):
        async with asyncio.TaskGroup() as group:
            group.create_task(capture(incoming))
            group.create_task(transcribe(incoming, final_text))
            group.create_task(form_phrases(final_text, phrases, first_played, events))
            group.create_task(synthesize(phrases, audio))
            listener = group.create_task(playout(audio, first_played, events))

    assert listener.result() == ["The site access manager.", "That is revision W10."]
    assert events == ["final user text", "first phrase played", "model finished"]
    print(" -> ".join(events))


if __name__ == "__main__":
    asyncio.run(main())
```

## 8.14.1.3 Try an overflowing output queue

The client pauses audio while text keeps arriving. Why might increasing the output queue to hold the full reply make recovery worse?

**Worked answer.** The queued audio gets older. Releasing it all afterward can speak a reply the user has already moved on from. Bound the queue by time and associate audio with the current response. Guide also needs to decide when to commit the user’s question before producing a reply.

## Sources

- Google Cloud Speech-to-Text V2 documents streaming recognition results and final segments. [Speech-to-Text RPC reference](https://cloud.google.com/speech-to-text/v2/docs/reference/rpc/google.cloud.speech.v2#streamingrecognitionresult)
- Google Cloud describes an interface that sends text and receives synthesized audio concurrently. [Bidirectional streaming synthesis](https://cloud.google.com/text-to-speech/docs/create-audio-text-streaming)
- Python 3.13 documents blocking `put` behavior for bounded asynchronous queues. [Asyncio queues](https://docs.python.org/3.13/library/asyncio-queue.html)

Verified on: 2026-12-29
