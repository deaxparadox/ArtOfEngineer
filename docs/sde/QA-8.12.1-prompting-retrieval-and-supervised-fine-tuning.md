<a id="topic-8-12-1"></a>
# 8.12.1 Prompting vs retrieval vs supervised fine-tuning

Guide answers “Who signs off on Saturday entry at Site A?” with “the shift supervisor.” That was true in W9. W10 now names the site access manager. Another request says “Prepare the review draft for visit-17,” and Guide gives a policy explanation with the right citation. The failures look similar in a transcript. One comes from missing or stale evidence. The other comes from choosing the wrong task.

## 8.12.1.1 Hold the evidence fixed and inspect the decision

Put W10, including its effective scope, into the prompt for the first request. Ask for the approving role and the supporting sentence. If the base model now answers correctly, the original problem may be in ingestion, retrieval, or how evidence reached the prompt. If it still copies W9 from an example elsewhere, inspect how the prompt distinguishes examples from current evidence. A prompt can specify how Guide should answer, which sources to use, and what to do if the evidence falls short. **Few-shot prompting** puts a small number of demonstrations in the input for the model to follow during that call. The underlying parameters stay as loaded.

For deployment, Guide needs to find the right passage without a person assembling it. **Retrieval** searches an external source at request time and passes selected evidence into the model’s context. That lets an approved policy update reach Guide once it is searchable and eligible. Retrieval adds search and context cost. If a stale W9 passage ranks first, the assembly step must check revision and authorization because word similarity alone cannot verify current policy. See [8.10.11 Deletions, ACL changes, and index freshness](QA-8.10.11-deletions-acl-changes-and-index-freshness.md#topic-8-10-11).

## 8.12.1.2 Change behavior with examples once the task is clear

For the draft request, hold the model and evidence constant and give Guide three allowed routing choices. One route prepares a proposal, one looks up the current policy, and the third asks for clarification or declines an unsupported action. Compare a simple rule, explicit instructions, and a few demonstrations. Keep the same examples of correct outcomes for each comparison. If Guide repeatedly picks the wrong route when the input is clear, **supervised fine-tuning** can adjust trainable parameters using labeled requests and target outputs. It can make behavior more consistent on similar inputs if the labels, model, and objective generalize. It also creates a model artifact that needs a validation and rollback plan. See the training stages in [8.9.13](QA-8.9.13-pretraining-instruction-tuning-and-preference-optimization.md#topic-8-9-13).

| Observation with a controlled input | Change to test |
| --- | --- |
| Correct evidence is present, instruction is ambiguous | Clarify the prompt and test examples. |
| Model answers correctly when given W10 by hand | Improve evidence selection and freshness. |
| Same route errors repeat on clear, labeled requests | Test adaptation against a fixed baseline. |
| Draft output interprets intent correctly but caller lacks access | Enforce authority in application code. |

Guide still checks visit scope, permissions, and required approval after routing. Selecting “prepare review” can direct the request to the right next step, and a distinct subsystem enforces whether a draft can be created.

## 8.12.1.3 Try an updated policy and an old demonstration

An example in a prompt uses W9 to demonstrate the shape of a citation. The retrieved current notice is W10. If Guide returns the old approver, which experiment would you run first?

**Worked answer.** Keep W10 fixed and remove the stale example or replace its specific policy facts with distinct illustrative data. Compare whether the model now cites W10. A persistent failure with only current evidence is different from a retrieval miss. The adaptation experiment that follows isolates the stable behavioral problem of routing, with separate labels for requests that ask for current facts.

## Sources

- Brown et al., 2020, describe few-shot examples placed in the input without updating model weights. [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165)
- Lewis et al., 2020, describe generation using an external retrieved collection. [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- Ouyang et al., 2022, describe supervised instruction fine-tuning using labeled demonstrations. [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155)

Verified on: 2026-12-29
