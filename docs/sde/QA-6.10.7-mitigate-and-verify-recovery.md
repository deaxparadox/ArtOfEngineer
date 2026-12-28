<a id="topic-6-10-7"></a>
# 6.10.7 Mitigate within defined service budgets and verify recovery

Guide's model route starts returning successful responses again. The first contractor gets the Saturday approver on time. Meanwhile the queue still contains older draft intents, and some browsers are retrying streams that ended without a terminal event. Declaring recovery on that first good request would reopen traffic while several sources of work remain unsettled.

Run this final synthetic exercise after rehearsing the individual faults in 6.10. It combines one model outage, retry pressure, and an aging draft queue. It also checks that the permissions and source controls continue to work throughout mitigation. The service budgets and time windows here are exercise settings unless identified as Guide's existing objectives.

## 6.10.7.1 Make the first decision from the user's outcome

Guide's rolling 30-day objectives from [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9) are at least 99.9% successful terminal outcomes and at least 95% successful within eight seconds of eligible arrival. A **service level objective** (SLO) names the target, population, and measurement period. Count each eligible attempt once. Overload refusals, interrupted streams, and timeouts are failures at this boundary. A correct but slow result can satisfy terminal success and still miss timely success. Count only allowed, genuinely supported partial answers as successful for tasks whose contract permits them. A queued draft acknowledgement has its own completion check. The exercise observes that queue separately from the read-only question cohort used for the SLO calculations below.

An **error budget** is the portion of the measured population that can miss an objective. At 200,000 eligible questions in the example's rolling view, the terminal budget allows 200 misses and the timely budget allows 10,000. The view includes a recent five-minute fault cohort of 1,000 questions, with 900 successful terminal outcomes and 850 in time. This cohort contributes 100 terminal misses and 150 timely misses. If other questions in the same rolling view had contributed 20 terminal misses and 9,000 timely misses, 80 terminal misses and 850 timely misses remain available at that snapshot. The rolling count changes as new attempts enter and old ones leave.

The **burn rate** compares the observed bad fraction in a recent window with the objective's allowed bad fraction. In the fault window the terminal miss fraction is `100 / 1000 = 0.10`. Dividing by the allowed `0.001` gives `100x`. The timely miss fraction is `150 / 1000 = 0.15`, which is `3x` its allowed `0.05`. Those rates describe the same five minutes through different objectives. They help prioritize intervention. The actual numerator of errors is what the window has already spent, and a single short-window burn rate cannot tell how long that pressure will last.

## 6.10.7.2 Choose a mitigation with a time and capacity limit

Agree on the order of operations before the drill. The incident owner confirms the affected route and starts the timer at detection. An example response budget is to apply a reversible containment within five minutes, or escalate if it is unsafe or insufficient. Give the response its own deadline and reserve, as in [6.10.1](QA-6.10.1-model-provider-outage.md#topic-6-10-1). Remove duplicate retry layers and cap provider starts. Admit only fallback work that has the correct data scope and independent capacity. Pause or isolate nonessential work to protect accepted requests. Allow limited degraded answers only for tasks where the approved fallback is still useful. These controls aim to preserve truthful outcomes without routing unauthorized data or sacrificing safe action checks.

Suppose the first observation after containment shows 997 successful terminal outcomes and 966 in time out of 1,000 eligible questions. This is a marked improvement. Its terminal miss rate is still 0.3%, and the oldest pending draft is 165 seconds old. Keep the limit and investigate the backlog. Compare the source and authorization probes, fallback traffic, start amplification, and ages from original enqueue. If any access or integrity probe fails, stop or keep the affected route contained and investigate. Remaining error budget does not give permission to release restricted data or execute an unverified action.

Record exactly which control changed and when. Use a small controlled return to the primary route and observe the same request cohort at each increment. Count failed and retried calls in the workflow cost from [6.7.3](QA-6.7.3-token-usage-and-workflow-cost.md#topic-6-7-3). A model-start budget can cap amplification quickly. Dollar cost still depends on the routes used, input and output sizes, and workload mix. Increase exposure only while the primary stays healthy and the fallback and queue retain enough spare capacity to absorb a return to the last safe setting.

## 6.10.7.3 Make recovery evidence explicit

The fixture advances only after two consecutive passing five-minute windows at the current exposure. Each requires at least 1,000 eligible read attempts, 99.9% terminal success, 95% timely success, at most 1.05 model starts per eligible read attempt, oldest pending draft age at most 30 seconds, and passing critical probes. These are predeclared conditions for this exercise. An actual observation window also needs enough coverage of sensitive and high-load paths. A small traffic sample can be insufficient even when all its requests succeed. Missing queue telemetry or a skipped critical probe leaves the decision pending until you can observe the relevant boundary.

Check probes against the mechanisms the incident could have affected. For streams, verify the client sees a terminal event. For drafts, query the authoritative state to reconcile accepted IDs, verify one correct draft where expected, and review any ambiguous or expired job. For permissions and content, confirm an authorized request can use the reviewed source and a restricted request or quarantined source cannot enter the prompt. Exercise cache hits and misses. Observe the backlog and reconcile the work ledger as normal admission is restored. The on-call owner can use the combined evidence to lift the current mitigation one increment at a time.

This portion of the script remembers consecutive passing observations. When a window fails any criterion, the streak goes back to zero. A run with a good provider window followed by an old-queue excursion cannot combine the two good observations on opposite sides of that excursion.

```python
for window in windows:
    streak = streak + 1 if ready(window) else 0
    observed.append(streak)
```

Run `python code/6.10.7/recovery_gate.py` with Python 3.13. `Fraction` represents a rate as an exact ratio, so one missing terminal outcome in 1,000 is accepted exactly at the example threshold. `probes_passed` is an input from reviewed tests. The script evaluates recorded outcomes and budgets and has no access to a deployed service. [recovery_gate.py](code/6.10.7/recovery_gate.py)

```python file=recovery_gate.py
"""Evaluate Guide's recovery check using synthetic, observed-window records."""

from dataclasses import dataclass, replace
from fractions import Fraction


TERMINAL_TARGET = Fraction(999, 1000)
TIMELY_TARGET = Fraction(95, 100)
MAX_MODEL_STARTS = Fraction(105, 100)
MIN_ELIGIBLE = 1_000
MAX_QUEUE_AGE_S = 30


@dataclass(frozen=True)
class Window:
    name: str
    eligible: int
    terminal_success: int
    timely_success: int
    model_starts: int
    oldest_pending_s: int
    probes_passed: bool


def ready(window):
    return (
        window.eligible >= MIN_ELIGIBLE
        and window.probes_passed
        and Fraction(window.terminal_success, window.eligible) >= TERMINAL_TARGET
        and Fraction(window.timely_success, window.eligible) >= TIMELY_TARGET
        and Fraction(window.model_starts, window.eligible) <= MAX_MODEL_STARTS
        and window.oldest_pending_s <= MAX_QUEUE_AGE_S
    )


def burn_rate(successes, eligible, target):
    bad_fraction = Fraction(eligible - successes, eligible)
    return bad_fraction / (1 - target)


def main():
    windows = (
        Window("fault", 1000, 900, 850, 1800, 240, True),
        Window("contained", 1000, 997, 966, 1060, 165, True),
        Window("probe", 1000, 1000, 978, 1020, 25, True),
        Window("old queue", 1000, 999, 975, 1020, 92, True),
        Window("ramp 1", 1000, 999, 971, 1010, 24, True),
        Window("ramp 2", 1000, 1000, 980, 1010, 21, True),
    )
    incident = windows[0]
    terminal_burn = burn_rate(incident.terminal_success, incident.eligible, TERMINAL_TARGET)
    timely_burn = burn_rate(incident.timely_success, incident.eligible, TIMELY_TARGET)
    assert terminal_burn == 100 and timely_burn == 3
    print(f"Fault-window burn rates: terminal={terminal_burn}x, timely={timely_burn}x")

    streak = 0
    observed = []
    for window in windows:
        streak = streak + 1 if ready(window) else 0
        observed.append(streak)
        print(f"{window.name}: consecutive passing windows={streak}")

    assert observed == [0, 0, 1, 0, 1, 2]
    assert not ready(replace(windows[-1], probes_passed=False))
    assert not ready(Window("too little traffic", 50, 50, 50, 50, 0, True))


if __name__ == "__main__":
    main()
```

The executed example reports `100x` terminal and `3x` timely burn for the fault. The consecutive pass counts are `0, 0, 1, 0, 1, 2`. The fourth window resets the streak because the oldest pending draft is 92 seconds old despite passing the read success and model-start checks. The final window clears the gate to advance at that exposure. To close an actual incident, use the rolling outcome ledger to review budget spend and the authoritative state and probe records to confirm the effects of restoration.

## 6.10.7.4 Try it when the traffic mix changes on recovery

The first two windows after a traffic increase clear the rate checks. The permission probe never executed because its credentials expired, and the service is receiving fewer draft requests than usual. What should the incident owner record and do?

**Worked answer.** Record the evidence gap as part of the recovery decision. Keep the affected exposure limited, restore the authorized probe path, and collect enough evidence on the draft and permission paths. A genuinely low volume can justify a controlled synthetic probe in addition to waiting for representative observations. Verify permissions and authoritative draft state, check the next comparable windows, and reopen at the planned increment only when the criteria are satisfied. Record the mitigation, rollback trigger, measured user impact, and reviewed regression cases with the incident outcome.

Recovery is shown by what people can complete safely under ordinary traffic. The evidence should follow their requests through the terminal response and any resulting state, including the work left behind by the incident.

## Sources

- [Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/). The Google SRE Workbook defines burn rate and explains what recent windows indicate about error-budget consumption.
- [Canarying Releases](https://sre.google/workbook/canarying-releases/). Covers comparable cohorts, representative traffic and monitoring windows, limiting exposure, and rolling back when observations worsen.
- [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). The Google SRE book describes recovery from continuing overload, retry budgets, and load shedding.
- [Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf). NIST AI 600-1, July 2024. Supports incident response and recovery tracking, monitoring risk controls, and assessing sources and citations.

Verified on: 2026-12-28
