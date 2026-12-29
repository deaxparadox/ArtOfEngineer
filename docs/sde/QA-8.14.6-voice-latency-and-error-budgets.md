<a id="topic-8-14-6"></a>
# 8.14.6 Latency and error budgets

Guide’s model starts streaming tokens quickly. Callers still complain that the agent waits too long and sometimes talks after they say “Wait.” The token metric measures an internal dependency well. It misses the endpointing wait, the audio buffer, and whether the caller got a usable answer.

## 8.14.6.1 Start and stop the clock at user-observable events

For first-audible latency, start at the last voiced sample of the completed user turn when that boundary can be established. End when the client renderer starts playing the first usable piece of the answer. Log endpoint confirmation, transcript commit, model first token, first eligible phrase, first playable audio chunk, and playout separately. Recognition can overlap capture and synthesis can overlap later generation. The latency budget follows the longest dependency path for that turn. Adding independently measured p95 times from each stage does not yield the end-to-end p95. See [8.7.1](QA-8.7.1-stt-llm-tts-latency-budget.md#topic-8-7-1).

Use a client monotonic clock for local start and playout events where possible. Correlate server spans using a turn reference and separately measured durations. Subtracting raw timestamps from different machines can turn clock skew into apparent latency. Packet loss, jitter-buffer delay, and synthesized audio availability are useful diagnostics. They do not by themselves establish the exact time the caller heard a phrase.

## 8.14.6.2 Define what counts as good and keep the denominator

A **service-level indicator**, or **SLI**, measures a service behavior users rely on. Here the measure is the fraction of turns with an acceptable outcome. A **service-level objective**, or **SLO**, sets the target for that indicator over a defined window. Guide’s illustrative SLI counts an eligible turn as good when a usable answer starts playing within 800 ms. Its illustrative objective is 90% good. The **error budget** is the share of eligible turns the target allows to fall short. In ten eligible turns, a 90% target permits one failure.

The [grade_voice_turn_budgets.py](code/8.14.6/grade_voice_turn_budgets.py) lab uses Python 3.13 and prepared outcomes. Eight turns meet the objective’s condition. One answer starts at 920 ms and another turn has no audible result. Both miss, so the fixture uses two failures against an allowance of one. The reported **p95**, the value at rank `ceil(0.95 × n)` after sorting the observed durations, is 920 ms on nine observations. The absent turn belongs in the user-facing objective’s denominator even though it has no latency value.

```python file=grade_voice_turn_budgets.py
from dataclasses import dataclass
from math import ceil


@dataclass(frozen=True)
class Turn:
    first_audible_ms: int | None
    usable: bool


def meets_turn_target(turn, threshold_ms):
    return (
        turn.usable and turn.first_audible_ms is not None
        and turn.first_audible_ms <= threshold_ms
    )


def main():
    turns = [
        Turn(450, True), Turn(510, True), Turn(590, True), Turn(620, True),
        Turn(680, True), Turn(700, True), Turn(730, True), Turn(780, True),
        Turn(920, True), Turn(None, False),
    ]
    observed = sorted(turn.first_audible_ms for turn in turns if turn.first_audible_ms is not None)
    p95 = observed[ceil(0.95 * len(observed)) - 1]
    good = sum(meets_turn_target(turn, 800) for turn in turns)
    allowed_bad = len(turns) - ceil(0.90 * len(turns))
    bad = len(turns) - good

    interruption_tail_ms = [40, 110, None]
    stopped = sum(tail is not None and tail <= 75 for tail in interruption_tail_ms)
    assert (good, allowed_bad, bad, p95, stopped) == (8, 1, 2, 920, 1)
    assert not meets_turn_target(Turn(500, False), 800)
    print(f"usable within deadline: {good}/{len(turns)}; missed {bad}, allowed {allowed_bad}")
    print(f"observed first-audible p95: {p95} ms over {len(observed)} observations")
    print(f"verified stop within 75 ms: {stopped}/{len(interruption_tail_ms)}")


if __name__ == "__main__":
    main()
```

The second fixture counts one of three accepted interruptions with a verified stop within 75 ms. One is late and one has no observation. Track missing instrumentation separately while avoiding credit for unverified successes. Depending on the product, keep separate rates for premature endpoints, task errors involving dates and IDs, and successful reconnections. A quick response containing the wrong approver can hurt more than a slightly late but otherwise sound reply. Use an error-budget policy to decide when to investigate or pause a rollout, and preserve authorization and approval as independent invariants.

## 8.14.6.3 Try a faster model with the same audible result

A smaller model emits its first token 100 ms earlier, but Guide waits the same time for a complete safe phrase. How would you judge the change?

**Worked answer.** Compare paired full-turn and phase measurements under the same traffic conditions. If first-audible time and accuracy stay unchanged, the first-token improvement has moved an internal metric without improving this objective. The next lessons apply the same discipline to documents, where an extraction score alone can hide a wrong field.

## Sources

- The Google SRE Workbook explains good-event indicators, objectives, and error-budget policies. [Implementing SLOs](https://sre.google/workbook/implementing-slos/)
- W3C defines WebRTC statistics related to jitter-buffer delays and emitted samples. [WebRTC Statistics API](https://www.w3.org/TR/webrtc-stats/#dom-rtcinboundrtpstreamstats-jitterbufferdelay)

Verified on: 2026-12-29
