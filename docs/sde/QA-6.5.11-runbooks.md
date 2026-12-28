<a id="topic-6-5-11"></a>
# 6.5.11 Runbooks

At 17:44, the engineer carrying the Guide pager receives `GuideAvailabilityBudgetBurn`. Its message says terminal failures are consuming the availability budget. Three dashboards disagree about the affected region, and two unrelated deployments landed that afternoon. The engineer needs a short sequence that turns the alert into a decision while people are still waiting for answers.

## 6.5.11.1 Give the responder a starting point and an owner

A **runbook** is an operating procedure for a recognizable condition. It can contain steps and decision branches. For Guide, the key `guide-availability-burn` in the [alert rule](code/6.5.10/availability_burn.rules.yml) should resolve to this procedure in the team's alerting system. The production alert should take the responder to the relevant views and name the owning team. If the alert is regional, include that region in the message. If it is global, make the first dashboard group outcomes by region so the responder can discover the scope.

The following example is a tabletop procedure for hypothetical Guide operations. A **tabletop** is a drill in which responders work through supplied evidence and decisions without applying changes to production. It assumes the on-call can see terminal counters, eligible arrival counts, the release timeline, and approved full-stream probes. It also assumes the previous flush configuration is available through Guide's normal rollback mechanism. Restore a known acceptable configuration only after checking compatibility with the currently running release.

## 6.5.11.2 Confirm the symptom and choose a reversible mitigation

1. **Acknowledge and scope.** Record when the alert began, which burn pair fired, the observed count of bad terminal outcomes, and the eligible volume. Compare arrivals to classified attempts with the usual completion lag in mind. Open a full-stream probe in the affected region and verify the client receives the final application event. Review first-content and terminal-completion times separately.
2. **Follow the first boundary that failed.** If attempts fail after successful HTTP headers, check the terminal log reason and one correlated affected trace against a healthy trace. If eligible arrivals rise but attempts are being refused before streaming, check slot occupancy, oldest queue age, and admission timeout reasons. If telemetry goes quiet while the probe still sees traffic, inspect collection coverage and use the probe and other independent evidence to scope user impact.
3. **Limit impact at the smallest supported scope.** In the buffering case, check the release timeline and whether model output continues during the gap in downstream writes. If the new flush setting matches the affected cohort and a controlled check reproduces the gap, restore the previous setting in the affected region. For a saturated shared model pool with retry amplification, use the approved retry or admission control for that pool. Keep deadline and authorization checks in force. Record the setting, region, start time, and responsible operator before making the change.
4. **Verify and hand off.** Repeat the same full-stream probe. Check that real terminal failure counts and fractions fall with comparable traffic and that the interrupted-stream reason recedes. Inspect the appropriate short burn window and any other active page branch. If traffic has dropped or evidence is missing, keep investigating before declaring recovery. Share the scope, mitigation, current outcome counts, and remaining hypothesis in the incident record. Escalate to the edge or model dependency owner when their boundary is implicated, or to the incident lead if impact widens or the approved action is unavailable.

## 6.5.11.3 Rehearse the case the alert was written for

Suppose the one-hour and five-minute availability windows both show a burn rate of 20, and the incident appears in the west region. The east probe receives its final event. The west probe starts at one second and closes four seconds later without a terminal event. West's affected traces show model output while the edge receives no new bytes. The change history points to a west-only flush setting. A controlled replay using the previous setting delivers the final event.

Those facts justify the scoped rollback and give the responder a good recovery test. Suppose the next west probe passes, but only 12 west requests reached the edge since the change. One successful probe establishes that one path can work. It cannot yet establish normal reliability for the affected cohort. Keep watching comparable user outcomes and verify that no other region inherited the change. In general, mitigation can precede a complete root-cause account. Preserve the before-and-after evidence for that investigation.

## 6.5.11.4 Try it when the expected release is unrelated

The new flush setting exists only in west, but both regions fail before sending first content. Slot occupancy is full in both, provider attempts per user attempt are rising, and oldest queue age is growing. What action should the runbook lead you to?

The flush change cannot explain the unaffected release scope or a queue before generation. Confirm the attempt-to-call multiplier and engage the shared model dependency owner. Use the reversible retry or admission action approved for this pool and compare queue age, refusals, and timely completion while traffic remains comparable. Add this case to the drill so the next responder learns which observation changes the branch. [6.5.12](QA-6.5.12-health-checks.md#topic-6-5-12) looks at what supervisors can safely act on without that human investigation.

## Sources

- [Google SRE Workbook, On-Call](https://sre.google/workbook/on-call/) connects an actionable page with a playbook and discusses the level of detail playbooks can provide.
- [Google SRE Workbook, Incident Response](https://sre.google/workbook/incident-response/) develops mitigation-first response, escalation, communication, and drills through documented incidents.
- [Google SRE Workbook, Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) explains paired burn windows and what they establish about continuing impact.

Verified on: 2026-12-28
