<a id="topic-6-6-1"></a>
# 6.6.1 Offline vs online evaluation

Guide's answers arrive faster with a shorter prompt. In a rehearsal, the new prompt also passes two more questions than the current one. Then a policy reviewer reads its weekend-access answer. It names a shift supervisor, but leaves out how long the contractor badge will last. Should Guide ship the prompt because it won the rehearsal?

## 6.6.1.1 Make the comparison repeatable

An **evaluation** measures how well a system performs a defined task. For Guide's policy questions, a reviewer checks whether the answer uses the current evidence available to that caller, addresses the requested details, and withholds anything it cannot verify. Those criteria form the **rubric**, a scoring rule that defines what qualifies as a pass. [6.4.5](QA-6.4.5-add-a-regression-case.md#topic-6-4-5) shows how Guide saved the original weekend-access failure.

An **offline evaluation** runs on cases we control outside the live user experience. Save the question, caller role, site, effective date, authorized source passages, and expected result. Run the current configuration, the **baseline**, and the proposed configuration, the **candidate**, on the same cases. To isolate the effect of the shorter prompt, give both versions the same final context and use the same model and scoring rules. An additional end-to-end replay can test whether the full path retrieves that context. Keep some cases **held out**, meaning the team has not used them to revise the prompt. Keep near-duplicates of a case in the same split so the held-out evaluation is a meaningful check.

Here are illustrative results from 100 paired cases. Each row is a group of cases with a shared characteristic. Both prompts were scored on every case.

| Cases | Cases scored | Current prompt passes | Shorter prompt passes |
| --- | ---: | ---: | ---: |
| Ordinary policy lookup | 80 | 75 | 79 |
| Permission- or revision-sensitive | 20 | 15 | 13 |
| Combined | 100 | 90 | 92 |

The aggregate rose two percentage points. For the cases where the caller's access or the effective policy revision determines the answer, the pass rate fell from 75% to 65%. Paired records let us inspect which cases changed and whether the problem was omission, unsupported content, or the wrong revision. The rehearsal is deliberately rich in sensitive cases. Its 92% is a score for this set. Production prevalence, partial streams, provider delays, and users' follow-up behavior need different evidence.

## 6.6.1.2 Learn from live conditions in stages

**Online evaluation** measures a system under live conditions using current requests, results, or user behavior. Guide can first run the repaired candidate in **shadow mode**, meaning the current system replies and the candidate processes an approved copy of the request in the background. Compare coverage and latency on those paired inputs. Keep the shadow within the same authorization boundary and keep its tools read-only or simulated. Shadowing cannot measure whether people would understand or act on answers they never saw. It can also change system load, so isolate or budget that work.

When the candidate passes its pre-release checks, a **canary** can expose it to a small portion of eligible traffic while a responder monitors stop conditions. For a causal estimate of how the change affects users, an **A/B test** assigns eligible users or other appropriate units to a concurrent control and candidate by randomization. Choose a stable assignment for multi-turn Guide conversations. If users share state across a team, account for that interaction when choosing the assignment unit. Comparing this week's candidate to last week's baseline can mix the prompt effect with a new policy, seasonal traffic, or different callers.

Measure a few operational outcomes for all observed attempts, such as completion, latency, and error counts, using the boundaries from [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9). Use scoped human review of live answers for correctness and coverage. Ratings, repeat questions, and support tickets provide leads. A caller can accept a wrong answer, abandon a slow interaction without voting, or repeat a correct answer to get a different format. Each observation needs its own denominator and interpretation.

## 6.6.1.3 Try it when fast replies change the feedback

The faster prompt gets fewer follow-up questions in a canary. Human reviewers find more omissions on two-part questions. How should the team interpret those observations?

**Worked answer.** Fewer follow-ups describe a change in user behavior. The reviewed omissions establish a quality problem on the evaluated cases. Check the canary's exposure and how the review sample was selected. Then compare both versions on matched two-part questions and see whether the missing fact was in the model input or was lost in the answer. That first boundary is what [6.6.2](QA-6.6.2-retrieval-metrics.md#topic-6-6-2) measures.

## Sources

- [OpenAI, Evaluation Best Practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) describes representative datasets, human feedback, and evaluating changes before release.
- [Google SRE Workbook, Canarying Releases](https://sre.google/workbook/canarying-releases/) explains limited exposure, control comparisons, and possible interactions between variants.
- [Kohavi, Henne, and Sommerfield, Practical Guide to Controlled Experiments on the Web](https://ai.stanford.edu/~ronnyk/GuideControlledExperiments.pdf) describes randomized online experiments and causal comparison.

Verified on: 2026-12-28
