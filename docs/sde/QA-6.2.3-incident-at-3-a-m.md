<a id="topic-6-2-3"></a>
# 6.2.3 Incident at 3 a.m.

At 03:00 UTC, your pager says Guide users are missing the eight-second completion target in one region. In the latest settled five-minute window, 12 of 40 reranked questions missed the target, including three timeouts. The recent baseline was about one miss per 40 attempts. You are the only responder awake in your rotation. The person who owns the reranker is reachable through a separate escalation schedule. You have the incident dashboard, the runbook, and access to the feature flag.

This is the slow-answer incident from [6.1.1](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1) with a different staffing constraint and a new sample window. Say what you do before you know the cause. The exercise times and thresholds illustrate a response, and an actual team's incident policy sets its own escalation conditions.

## 6.2.3.1 Acknowledge, confirm, and assign ownership

Acknowledge the page so the alerting system knows someone is responding. Open the runbook, the written procedure for this alert, and name the operation, region, cohort, and window. Check that the completion data is current and that these are eligible attempts with terminal outcomes. Compare timely success, timeouts, and request volume for the original path in the same region. Fresh data shows that all 300 original-path attempts met the target. That combination gives you a concrete reason to pause expansion and consider removing the new path from service.

Start an incident using the team's criteria. Record your first observations, actual flag state, change times, and next action in one place. Here the affected employees are receiving late or incomplete answers, and the only awake responder is about to make a production change. Page the backup responder to take coordination and updates while you act. Bring in the owning team's on-call if there is no supported mitigation, if scope is spreading, if impact persists after the observation window, or if the runbook requires their involvement sooner. If the backup page is unacknowledged, use the next contact on the escalation schedule and continue the approved actions you can safely perform. An escalation transfers attention or asks for help. Transfer of incident command requires an explicit handoff.

Watch the deadline and the size of the sample with equal care. Twelve misses warrant investigation. If traffic falls to zero, a dashboard that records zero new failures has lost its denominator. A representative synthetic probe, a test request sent through the real user path, can show that a known authorized workflow works. It cannot establish how the full affected population is behaving.

## 6.2.3.2 Apply a known action with a way to tell whether it worked

Guide's runbook permits disabling reranking in the affected region after checking that the original route still serves current data, has capacity for the returned traffic, and enforces the same access checks. The deployment record confirms those conditions here. Pause expansion globally and change only the affected region's flag. In-flight work can finish or hit its existing deadline. Record who changed the setting and when the expected runtime state appears on serving instances. That receipt tells the next person whether the operation is pending or already effective.

Define success before the change. Newly arriving attempts from the formerly affected cohort should use the original path. For two settled windows with comparable request volume, timely success and timeouts should return to their recent range. Check that the original cohort stays healthy under the added traffic. A decision to keep observing depends on how much relevant traffic actually arrived, so write down counts and the next check time. If flag exposure changes but completion fails to recover, escalate and revisit the shared dependencies. [6.2.1](QA-6.2.1-change-one-fact-and-answer-again.md#topic-6-2-1) shows how the comparison can change when both paths slow down.

Suppose the flag takes effect at 03:05 UTC and the next two settled windows contain 38 and 41 attempts by formerly exposed users. Each window has one late completion and zero timeouts. The original group stays healthy. The observed windows support keeping the feature disabled and continuing to watch for recurrence. Preserve traces from before the change so the owning team can determine whether the batching wait, worker capacity, or another part of the path caused the slowdown.

## 6.2.3.3 Hand over a response someone can continue

Send an update as soon as you can state impact and the action under way. For example, “Since about 03:00 UTC, some Guide users in one region have waited longer than eight seconds for policy answers. Three of 40 affected-path attempts timed out in the first window. We disabled reranking for new questions in the region and are checking whether full answers recover. Next update at 03:20 UTC.” State a time for your next update even when you cannot estimate resolution.

When the backup arrives, communicate who has command, who may perform changes, and who will check the next window. At a handoff, pass the live record, actual flag state, relevant windows, reasons for the actions already taken, and the triggers for escalating again. Ask the incoming lead to confirm ownership, then update the incident record. A responder who wakes up later should be able to tell that the path is serving through the old route and that reranking is still disabled pending investigation.

After mitigation, assign the follow-up. Reproduce the slow stage from saved evidence, validate the fix on an appropriately small rollout, and update the runbook if a missing query, access grant, or contact route slowed this response. The operating lesson is as important as the code change because the next responder will have the same time pressure.

## 6.2.3.4 Try it when the flag console is unavailable

Keep the original scope and severity, but the flag console fails to load and the runbook lists no alternate way to change the flag. The secondary on-call has not acknowledged the page. What can you do in the next few minutes, and what would justify declaring recovery?

**Worked answer.** Escalate through the listed backup chain and contact the flag or deployment owner. Preserve current request counts, flag exposure, and representative traces. Pause expansion through a separate approved release control if that control is available. Check whether a documented routing control can isolate the affected path while preserving access checks and capacity. If there is no supported control, communicate that mitigation is pending and keep measuring scope and impact. Recovery requires observations from the affected population or an explicitly qualified result from a narrower probe. A quiet pager while the controls are unavailable is weak evidence about user outcomes.

At 3 a.m., the response should be easy for the next awake person to continue. Give every production action an owner, an observed result, and a trigger for the next decision.

## Sources

- Google, *Site Reliability Engineering*, Chapter 11 (2016). On-call escalation, responder support, and actionable alerting. [Being On-Call](https://sre.google/sre-book/being-on-call/)
- Google, *Site Reliability Engineering*, Chapter 14 (2016). A live incident record and acknowledged ownership transfer. [Managing Incidents](https://sre.google/sre-book/managing-incidents/)
- Google, *The Site Reliability Workbook*, Chapter 9 (2018). Incident declaration, roles, and coordination. [Incident Response](https://sre.google/workbook/incident-response/)

Verified on: 2026-12-28
