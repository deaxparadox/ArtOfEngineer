<a id="topic-8-7-1"></a>
# 8.7.1 STT → LLM → TTS latency budget

An Acme coordinator calls Guide about Site A and asks who approves Saturday access. A developer opens the server trace and sees that the model emitted its first token about a tenth of a second after it started. The caller still waited almost a second before hearing the answer. Most of that silence accumulated outside the timing span the developer was looking at.

## 8.7.1.1 Start the clock where the caller starts waiting

Measure the gap from the end of the caller's speech to the first **playout** of task-relevant speech. Playout is when the client or media gateway renders audio for the caller. A packet arriving at a browser, an audio frame entering a queue, and a provider's first audio byte are earlier events. Record first audible response, first useful speech, and final outcome separately. A quick “One moment” can acknowledge the turn without answering it. Track session setup separately too, so reconnections and cold calls are visible.

**Speech-to-text** (STT) turns incoming audio into text. Streaming STT can issue **interim transcripts** that change as more audio arrives and finalized segments when recognition commits them. A final transcript can still be mistaken. **Voice activity detection** (VAD) estimates whether a frame of audio contains speech. **Endpointing** decides when the caller has completed a turn. A pause might mean somebody is searching for a word. A final transcript of one segment might arrive before the caller finishes their full question. Guide's example requires both a turn decision and the usable transcript before answering.

**LLM** stands for large language model. Guide uses it to form a spoken answer from the approved `W10` policy. **Text-to-speech** (TTS) converts the model's text into audio. A token is a unit of model text. Time to the first token can be useful for diagnosing startup, but the first token may be part of a word. Guide waits for a **speakable phrase**, a piece it can pronounce and safely release. Then TTS can stream playable audio while later phrases are still being produced. The first chunk's arrival and the time to synthesize the whole answer are different measurements. A **jitter buffer** holds packets briefly to smooth variation in their arrival times. It protects continuity at the cost of some additional delay before playout.

## 8.7.1.2 Find the work that actually extends the wait

Start a hypothetical turn at time zero, the last frame of useful caller speech on an aligned timeline. Endpointing commits at 230 ms and the needed transcript is ready at 300 ms. STT was already streaming during the call, so those times are both measured from the same origin in the fixture. The user turn is ready at `max(230, 300) = 300` ms. Adding 230 and 300 would count time twice.

```text
Last user speech -> endpoint decision ------+
                 -> required STT result ----+-> turn ready
Scoped policy read -------------------------+-> model
     -> speakable phrase -> first TTS audio -> playout
```

If Guide starts the 180 ms policy read only after the turn is ready, the model cannot start before 480 ms. It produces an initial token 110 ms later and finishes the first phrase 65 ms after that. TTS needs 125 ms for its first playable chunk, and delivery and initial buffering take another 90 ms. The caller hears the first phrase at `480 + 110 + 65 + 125 + 90 = 870` ms.

In this call the application already knows the authorized site from the session. It can **prefetch**, meaning start a read before the transcript is ready, then use the result only if it matches the completed request and passes current access and revision checks. The policy can arrive at 180 ms, so the model starts at 300 ms and the caller hears the phrase at 690 ms. Prefetch the narrowly scoped read. Keep writes and decisions based on mutable interim transcripts behind the final confirmation and authorization boundaries from [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7). A discarded prefetch still consumes capacity.

| Milestone in the fixture | Read after the turn | Prefetch at time zero |
| --- | ---: | ---: |
| Endpoint decision | 230 ms | 230 ms |
| Required transcript ready | 300 ms | 300 ms |
| Policy ready | 480 ms | 180 ms |
| Model starts | 480 ms | 300 ms |
| First speakable phrase ready | 655 ms | 475 ms |
| First playable audio ready at sender | 780 ms | 600 ms |
| First useful playout | 870 ms | 690 ms |

The **critical path** is the chain of dependencies that determines when the chosen milestone can occur. In the prefetch case, deciding the endpoint at 140 ms still leaves the model waiting for the 300 ms transcript. If the policy service takes 410 ms even with prefetch, the read becomes the gate and playout moves to 800 ms. The durations that matter change with each trace.

## 8.7.1.3 Check the timeline with runnable arithmetic

The fixture stores the absolute times of endpoint and transcript readiness and the durations of later work. The two uses of `max` implement the dependency joins. One waits for both parts of the user turn. The other waits until both the turn and approved policy are available.

```python
turn_ready = max(timing.endpoint_ms, timing.transcript_ready_ms)
policy_start = 0 if prefetch_policy else turn_ready
policy_ready = policy_start + timing.policy_read_ms
model_start = max(turn_ready, policy_ready)
```

Run `python code/8.7.1/voice_latency_budget.py` with Python 3.13. The script checks each milestone and reports whether first playout meets an illustrative 750 ms budget. [voice_latency_budget.py](code/8.7.1/voice_latency_budget.py)

```python file=voice_latency_budget.py
"""Compare first-audio budgets on a synthetic voice timeline."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Timing:
    endpoint_ms: int
    transcript_ready_ms: int
    policy_read_ms: int
    first_token_ms: int
    remainder_of_phrase_ms: int
    first_tts_chunk_ms: int
    delivery_and_playout_ms: int


@dataclass(frozen=True)
class Timeline:
    turn_ready_ms: int
    policy_ready_ms: int
    model_started_ms: int
    phrase_ready_ms: int
    audio_ready_ms: int
    first_playout_ms: int


def plan(timing, *, prefetch_policy):
    turn_ready = max(timing.endpoint_ms, timing.transcript_ready_ms)
    policy_start = 0 if prefetch_policy else turn_ready
    policy_ready = policy_start + timing.policy_read_ms
    model_start = max(turn_ready, policy_ready)
    phrase_ready = model_start + timing.first_token_ms + timing.remainder_of_phrase_ms
    audio_ready = phrase_ready + timing.first_tts_chunk_ms
    return Timeline(
        turn_ready, policy_ready, model_start, phrase_ready,
        audio_ready, audio_ready + timing.delivery_and_playout_ms,
    )


def main():
    timing = Timing(
        endpoint_ms=230, transcript_ready_ms=300, policy_read_ms=180,
        first_token_ms=110, remainder_of_phrase_ms=65,
        first_tts_chunk_ms=125, delivery_and_playout_ms=90,
    )
    budget_ms = 750
    cases = (
        ("serial lookup", timing, False, Timeline(300, 480, 480, 655, 780, 870)),
        ("prefetch", timing, True, Timeline(300, 180, 300, 475, 600, 690)),
        (
            "earlier endpoint", replace(timing, endpoint_ms=140), True,
            Timeline(300, 180, 300, 475, 600, 690),
        ),
        (
            "slower prefetch", replace(timing, policy_read_ms=410), True,
            Timeline(300, 410, 410, 585, 710, 800),
        ),
    )
    for label, data, prefetch, expected in cases:
        observed = plan(data, prefetch_policy=prefetch)
        assert observed == expected
        budget_result = "within budget" if observed.first_playout_ms <= budget_ms else "late"
        print(f"{label}: {observed.first_playout_ms} ms, {budget_result}")


if __name__ == "__main__":
    main()
```

The run produced 870 ms for the serial read, 690 ms for the prefetch and earlier endpoint cases, and 800 ms for the slow prefetch. These are calculated timelines from supplied durations. A deployed measurement must obtain endpoints in a common timing domain. For a controlled client test, timestamp input and output on the same clock or use an audio loopback test. Diagnose service stages with correlated turn IDs and local monotonic durations. Subtracting unsynchronized client and server wall clocks can produce a misleading gap. Receiver jitter statistics help explain buffering, while a test at the output boundary measures what was actually rendered.

Track the distribution of first useful playout across transport, language, and tool-required paths. The [percentile lesson in 6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) explains why per-stage tail percentiles cannot simply be combined into an end-to-end tail. Count unplayed or failed turns separately and include them as misses against a timely-success objective. Measure quality at the same time. Shortening endpoint delay can improve latency for clean turns and increase premature responses after a hesitant pause.

## 8.7.1.4 Try it when the first token improves

The model's first-token time drops by 40 ms. To make speech sound natural, the TTS integration now waits 60 ms longer for a complete phrase. What would the caller experience in the fixture?

**Worked answer.** If the rest of the path stays fixed, the first useful audio arrives 20 ms later. The model improved at one boundary and the speakable phrase became ready later overall. Measure phrases and playout to see that trade-off. The next lesson follows what happens when the caller starts speaking before that audio has finished.

## Sources

- Describes interim and complete transcription segments and changing partial results. [Amazon Transcribe, Streaming and partial results](https://docs.aws.amazon.com/transcribe/latest/dg/streaming-partial-results.html)
- Documents both silence-based and semantic turn detection in a concrete realtime API. [OpenAI, Voice activity detection](https://developers.openai.com/api/docs/guides/realtime-vad)
- Shows an API that accepts text and returns audio with bidirectional streaming. [Google Cloud, Synthesize speech with bidirectional streaming](https://docs.cloud.google.com/text-to-speech/docs/create-audio-text-streaming)
- Defines WebRTC receiver jitter-buffer statistics. [W3C, Identifiers for WebRTC's Statistics API](https://www.w3.org/TR/2026/CRD-webrtc-stats-20261210/)

Verified on: 2026-12-29
