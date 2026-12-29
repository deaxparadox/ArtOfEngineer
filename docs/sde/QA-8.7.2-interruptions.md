<a id="topic-8-7-2"></a>
# 8.7.2 Interruptions; relate these to your Staffmind/LiveKit work

> **Project write-up on hold.** Return here to connect these interruption patterns to the Staffmind/LiveKit work.

Guide begins, “For Site A, the site access manager approves Saturday access.” While it is speaking, the coordinator says, “Actually, Site B.” Some Site A audio is already at the recipient, another part is queued in a buffer, and the model may still be generating more. If Guide merely starts answering the new question, the two responses can overlap. If it stores the whole Site A answer in history, the next response can also assume the caller heard words that never played.

## 8.7.2.1 Treat overlapping speech as a decision

**Barge-in** means the caller takes the conversational turn while the assistant is speaking or preparing to speak. [8.7.1](QA-8.7.1-stt-llm-tts-latency-budget.md#topic-8-7-1) distinguished detecting speech from deciding a turn has ended. Deciding whether speech should interrupt is another question. Someone can say “mm-hm” as a **backchannel**, a brief acknowledgement that invites the speaker to continue. Echo from a speaker, another person in the room, and a deliberate “stop” can all register as sound or speech. The timing policy has to support both quick interruption and ordinary acknowledgements.

A product can pause or lower output quickly on a likely interruption while it classifies what happened. If the caller has taken the turn, retire the old response. If it was an acknowledgement and the audio remains safe to use, resume the same response from its recorded playout position. Short, cautious pauses can reduce overlap and still cost conversational time if triggered repeatedly. Waiting for stronger evidence before pausing can avoid some false stops and leaves the caller speaking over the agent for longer in a genuine interruption. An explicit stop button provides an additional signal. Keep capturing the caller's audio during the decision so the correction's initial words are available when the turn is accepted.

```text
Speaking -> overlap detected -> pause output
                              |-> correction -> new turn
                              |-> acknowledgement -> resume
New turn -> drop old audio, retain played prefix
```

## 8.7.2.2 Stop at the renderer and retain what played

A confirmed interruption changes several parts of the system. Cancel upstream model or synthesis work where supported. Clear unplayed audio at the component that owns the playback queue. In a browser that may be the client scheduler; for a phone call it may be a remote media buffer. Reject further chunks from the retired **generation**, an identifier shared by the audio and response that produced it. That last guard handles frames delivered after cancellation. [5.5.18](QA-5.5.18-voice-agent-platform.md#topic-5-5-18) implements this generation check in a larger session model. Apply it at enqueue and at final publication where late callbacks can race with a change of turn.

A cancellation event from the model says something about generation. The playout cursor says how far the renderer progressed. The two events can arrive at different times. In one documented integration, OpenAI's Realtime WebSocket client tracks played duration and supplies it to a conversation truncation event. OpenAI documents a different allocation of responsibility for its WebRTC and Session Initiation Protocol (SIP) connections. Twilio Media Streams documents that clearing its playback buffer also returns outstanding marks. A mark is a correlation event for queued media, so under that contract a mark received around a clear needs context before it is treated as proof of completed playback.

Use confirmed playout to build the next conversation state. Keep rendered speech with an interruption marker or truncate the old assistant item at its played offset using the provider's supported semantics. The server may receive a complete transcript for an interrupted utterance. That alone cannot establish which portion played. If your API has timing but no word-level alignment, preserve the offset or confirmed portion and avoid assuming the exact words the caller heard. The new response can acknowledge “Site B” and verify its scope rather than continuing the old Site A claim.

## 8.7.2.3 Trace one pause into two different outcomes

The fixture begins after a renderer pauses generation seven. `played_ms` is the known offset within that response's audio, independent of the session wall clock. The first phrase ends at 320 ms, the second at 830 ms, and the pause occurs at 450 ms. The fixture retains only complete phrases in the history prefix. A production integration might retain finer alignment or use the exact audio offset.

```python
if not caller_takes_turn:
    return Decision(paused.generation, paused.played_ms, ())

heard = tuple(phrase.text for phrase in paused.phrases if phrase.end_ms <= paused.played_ms)
return Decision(paused.generation + 1, None, heard)
```

For “Actually, Site B,” the policy decides that the caller takes the turn. Only “For Site A,” is known to have played as a complete phrase. Generation eight becomes current and a late chunk labeled seven cannot play. For a backchannel, there is no interruption to record in history. The renderer can resume generation seven from 450 ms if it kept the remaining media for that short pause. If it discarded the buffer or lost the cursor, use a defined recovery such as restating the unfinished verified fact.

Run `python code/8.7.2/interrupted_playout.py` with Python 3.13. The script uses prepared decisions and playout offsets to verify both outcomes and the case in which no complete phrase played. It makes no audio, recognition, synthesis, or telephony calls. [interrupted_playout.py](code/8.7.2/interrupted_playout.py)

```python file=interrupted_playout.py
"""Resolve prepared interruption decisions at a known playback offset."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Phrase:
    end_ms: int
    text: str


@dataclass(frozen=True)
class PausedResponse:
    generation: int
    played_ms: int
    phrases: tuple[Phrase, ...]


@dataclass(frozen=True)
class Decision:
    active_generation: int
    resume_from_ms: int | None
    heard_prefix: tuple[str, ...]


def resolve_overlap(paused, *, caller_takes_turn):
    if not caller_takes_turn:
        return Decision(paused.generation, paused.played_ms, ())

    heard = tuple(phrase.text for phrase in paused.phrases if phrase.end_ms <= paused.played_ms)
    return Decision(paused.generation + 1, None, heard)


def can_play(chunk_generation, decision):
    return chunk_generation == decision.active_generation


def main():
    phrases = (
        Phrase(320, "For Site A,"),
        Phrase(830, "the site access manager approves Saturday access."),
    )
    paused = PausedResponse(7, 450, phrases)

    interrupt = resolve_overlap(paused, caller_takes_turn=True)
    assert interrupt == Decision(8, None, ("For Site A,",))
    assert not can_play(7, interrupt)
    assert can_play(8, interrupt)
    print("Correction:", interrupt.heard_prefix, "active generation", interrupt.active_generation)

    acknowledgement = resolve_overlap(paused, caller_takes_turn=False)
    assert acknowledgement == Decision(7, 450, ())
    assert can_play(7, acknowledgement)
    print("Acknowledgement: resume from", acknowledgement.resume_from_ms, "ms")

    before_first_phrase = PausedResponse(7, 120, phrases)
    assert resolve_overlap(before_first_phrase, caller_takes_turn=True).heard_prefix == ()


if __name__ == "__main__":
    main()
```

The run retained the first phrase for the correction and blocked the late old generation. The acknowledgement kept the old generation with a 450 ms resume offset. In a voice test, measure the gap from real caller speech onset to the last old response audio at the output boundary, using one timing domain. Also track false stops on acknowledgements, missed corrections, and stale audio after a turn change. Review adjacent events in a correlated trace: detection, pause, last old playout, acceptance, and next useful response. A server reporting cancellation quickly could still leave audio queued at the endpoint.

## 8.7.2.4 Try it when a draft reply was interrupted

The coordinator asks Guide to prepare the review for Site A. Guide dispatches the approved draft intent, and its spoken confirmation is cut off by “Actually, Site B.” The tool response has yet to arrive. Should Guide send another draft immediately?

**Worked answer.** Stop the old audio and use the original intent to resolve whether Site A's draft exists. The business write can complete even though the response that described it was interrupted. Report the confirmed status or the uncertainty, and require a fresh scoped request and approval for Site B. [5.4.4](QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md#topic-5-4-4) covers the gap between an external effect and its acknowledgment. An interruption changes what Guide should say next. It does not change which effects the system already owes the caller an account of.

## Sources

- Documents speech-start and speech-stop events and controls for automatic responses and interruption. [OpenAI, Voice activity detection](https://developers.openai.com/api/docs/guides/realtime-vad)
- Describes cancellation, played-duration tracking, and different buffer ownership for Realtime transports. [OpenAI, Realtime conversations](https://developers.openai.com/api/docs/guides/realtime-conversations)
- Explains media playback marks and how clearing the buffer returns pending marks. [Twilio, Media Streams WebSocket messages](https://www.twilio.com/docs/voice/media-streams/websocket-messages)
- Describes revisable partial transcripts and the trade-off around earlier stabilization. [Amazon Transcribe, Streaming and partial results](https://docs.aws.amazon.com/transcribe/latest/dg/streaming-partial-results.html)

Verified on: 2026-12-29
