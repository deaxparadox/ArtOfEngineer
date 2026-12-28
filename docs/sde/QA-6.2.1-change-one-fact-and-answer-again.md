<a id="topic-6-2-1"></a>
# 6.2.1 Change one fact and answer again

An interviewer says Guide's policy answers slowed just after a rollout. You give a reasonable response. Then the interviewer says, “The original path slowed too.” If your next action is still to disable the new feature for exactly the same reason, your answer was anchored to the release rather than the evidence. This drill trains the point at which a new fact should change what you do.

The drill uses the hypothetical incident from [6.1.1](QA-6.1.1-structure-a-scenario-debugging-answer.md#topic-6-1-1). Give your first answer using the initial evidence below. Then read the changed fact and answer aloud again before reading the worked comparison.

## 6.2.1.1 Commit to a first action

Guide usually answers questions within eight seconds. A release enabled a reranker for a small share of questions in one region at 10:05 UTC. The reranker scores retrieved passages before the answer model uses them. The new and original paths share retrieval and the answer-model account. The original path is still a supported destination for new traffic. In the first settled ten-minute arrival window, 92 of 100 enabled-path attempts complete successfully within eight seconds, compared with 900 of 900 original-path attempts. The stage timings are still unknown.

Say what you would check first, what each result would mean, and when you would act before you had a diagnosis. Use [6.1.2](QA-6.1.2-rule-out-questions.md#topic-6-1-2) if you need to turn a generic “check traces” into a question that changes the next action.

**One defensible first answer.** “We have a latency regression concentrated in the enabled group, with eight eligible attempts missing the target. I'll also check which of those ended in a failure. I'd compare similar requests from both paths in the affected region and find where elapsed time first diverges. If the delay accumulates while the reranker waits to start, I'd inspect dispatch and capacity. If the difference starts in the model call, I'd compare the model inputs and account usage. I'd pause expansion now. If disabling the feature safely restores the established path, I'd move new arrivals off it while we investigate and verify timely completion for formerly exposed users.”

The original group gives you a contemporaneous comparison. Coverage and traffic mix still matter. If the enabled group happens to serve the largest tenants, the comparison can reflect that workload as well as the flag.

## 6.2.1.2 Change only the original-path outcome

An updated query shows that 828 of the 900 original-path attempts completed within eight seconds. The enabled path still has 92 of 100 timely successes. Keep the operation, region, rollout time, dependency graph, and available controls fixed. Only the original group's timely-success count changes.

Answer again. Which assumption in your first response lost its support? Which check has the best chance of distinguishing a shared failure from a change that harms both paths?

**Worked comparison.** Both groups now have 92% timely success. That weakens the idea that the symptom is limited to execution inside the reranker. Look for the earliest stage that slowed on both paths. If both start generation at the usual time and then spend longer on the outbound model call, ask for provider account saturation and model work per question before and after the rollout. If the extra time is already present at retrieval on both paths, inspect the shared retrieval boundary first.

The changed feature can still be involved. Suppose it sends longer inputs to the model. If its extra demand competes for shared model capacity, original-path requests can also slow down. This is a **shared failure domain**, a resource or dependency that can affect both groups. A safe flag-off action can still be worthwhile if it reduces the shared pressure. In that case, predict a measurable fall in model demand from the enabled workload and then check whether both groups improve. If the accounts and capacity are isolated, the same explanation loses force. Ask what the groups really share before inferring the effect of the flag.

One concise second response would be, “The incidence is shared across both paths. I still want to localize the wait, but I'm going to compare both paths against their own baselines at each shared stage. If the model account is saturated and the new path increases its work, I'll use the flag to remove that demand and verify recovery for both groups. If retrieval is the first shared slowdown, I'll work there and keep expansion paused.”

## 6.2.1.3 Put a different fact under pressure

Reset to the original exercise with 900 of 900 timely successes on the original path. Change only the onset. Users who were later exposed to the flag had their first confirmed abnormal attempts five minutes before it became effective. You learn this by grouping the users retrospectively and inspecting actual flag decisions on the individual attempts. What would you say about the release, and what is your next check?

**Worked answer.** Calls that ran entirely before activation could not have executed the new flagged stage. Check the per-request exposure in the records and look for a change affecting that group before the flag, such as a tenant-specific traffic increase. Then compare the rate and stage timing of the later calls with the pre-activation slowdown. A separate increase after activation could still reveal a release contribution. Explain which part of the incident the timeline rules out and which part still needs testing.

Practise naming the premise you changed and the first decision it moved. Your check should be specific enough that another answer can turn out to be better.

## Sources

- Google, *Site Reliability Engineering*, Chapter 12 (2016). Testing predictions and updating causal hypotheses as evidence changes. [Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/)
- Google, *The Site Reliability Workbook*, Chapter 16 (2018). Limits of rollout comparisons when groups share dependencies or receive different traffic. [Canarying Releases](https://sre.google/workbook/canarying-releases/)

Verified on: 2026-12-28
