<a id="topic-6-3-25"></a>
# 6.3.25 Evaluation regression after a prompt or model change

Guide changed its prompt and model in the same rollout. Its evaluation score rises from 88% to 89%, yet support sees more wrong answers for policies that have expired. An **evaluation**, or eval, runs defined cases and scores their outputs against a rubric. Which comparison would let you stop the harmful change without misreading the overall gain?

## 6.3.25.1 Hold the cases and scoring rule fixed

Compare the same questions, authorized source revisions, expected answers, and scoring rules. Split the results by the kind of case that was affected. In this exercise there are 20 expiration cases and 80 other cases. Expiration cases fall from 18 passes to 11, while the rest rise from 70 to 78. Overall passes rise from 88 to 89 because improvements elsewhere hide the smaller affected group. Spot-check paired examples with a domain reviewer and repeat borderline cases where model output or an automated grader is variable.

## 6.3.25.2 Separate the changes before choosing a fix

Pause the rollout for affected questions and use the last compatible configuration with verified behavior. Replay old prompt with old model, new prompt with old model, old prompt with new model, and both changes together while holding retrieval input and grader fixed. An effect appearing only in the combined case suggests an interaction. A change in what context reached the model needs a separate end-to-end experiment. Record the effective prompt and model versions, retrieval state, evaluation set, rubric, and run counts.

Protect expiration cases with a release criterion specific to that cohort, alongside a broader quality criterion. Keep graded examples where the correct outcome is insufficient evidence or a request for clarification. Verify the repaired configuration in the paired fixture and on a limited rollout with critical-case review. Use live issue reports to improve cases, and retain a held-out set for comparison.

## 6.3.25.3 Try it when the grader changed too

The evaluation framework quietly updated the model that grades answers. What comparison should you run before diagnosing the new answer model?

**Worked answer.** Score the same saved old and new answers under both grader versions with the same rubric and compare disagreements with human labels. If the difference is in the grader, changing the production prompt may respond to a changed ruler rather than changed answer quality.

## Sources

- OpenAI. Task-specific metrics, held-out cases, feedback, and continuous evaluation. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)
- Google. Choosing criteria that can attribute changes to a limited rollout. [Canarying Releases](https://sre.google/workbook/canarying-releases/)

Verified on: 2026-12-28
