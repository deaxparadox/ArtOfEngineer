<a id="topic-8-9-13"></a>
# 8.9.13 Pretraining vs instruction tuning vs preference optimization: mechanisms and limitations

A base language model continues a sample handbook prompt in fluent policy language. When Guide asks it to answer a contractor directly, it starts another paragraph of the handbook. An instruction-tuned model instead gives a short response. It still claims to know who currently approves Site A access without citing `W10`. Different training stages can explain those changes, but the authority for the answer still lives in Acme's current policy.

## 8.9.13.1 Follow the target that creates each behavior

**Pretraining** fits a model on a broad dataset before adapting it to downstream use. For a common causal language model, the target at each position is the actual next token in the training text. The sequence supplies its own labels, so the task is **self-supervised**. Use the [cross-entropy in 8.9.3](QA-8.9.3-entropy-and-cross-entropy.md#topic-8-9-3) to increase the probability of observed next tokens. Predicting those tokens requires learning useful regularities in syntax, discourse, facts, and how different contexts continue. With text beginning like a manual, continuing the manual can be a reasonable answer to the training objective.

**Supervised instruction tuning** adapts a pretrained model with examples of instructions and desired replies. For Guide, examples can pair a request and dated evidence with an answer that names the verified approver, cites the revision, and marks unsupported parts unconfirmed. Depending on the setup, loss may be applied chiefly to the target answer tokens and exclude prompt tokens from the target loss. The next-token mechanism remains the same, and the data now show where the assistant should answer instead of continuing the input document. A demonstration set can still omit unusual or ambiguous tasks.

**Preference optimization** uses signals about which of several possible outputs are better. Two responses for the same prompt can both sound like assistant replies. Reviewers may prefer the one that identifies a verified policy and admits uncertainty about the badge. That comparison provides a choice between candidates without requiring the reviewer to write a single exact answer for every prompt.

| Stage | Example signal for Guide | What to evaluate after training |
| --- | --- | --- |
| Pretraining | The next token in a broad corpus | Predictive loss on a separate text sample |
| Supervised instruction tuning | A task and reviewed demonstration answer | Task completion, format, and handling of missing evidence |
| Preference optimization | A ranked pair of candidate replies | Preferred behavior on new cases plus independent factual and safety outcomes |

## 8.9.13.2 Compare two ways to use a preference

In **reinforcement learning from human feedback** (RLHF), one documented approach fits a reward model to human comparisons, then adapts the language model to produce outputs that score well under that reward. The InstructGPT work used **proximal policy optimization** (PPO), an algorithm for updating a policy using reward-related signals, and a penalty discouraging large deviations from a reference. The reward model is a proxy for reviewer judgment. If the proxy favors confident tone too much, maximizing it can move the system away from careful factual behavior.

**Direct preference optimization** (DPO) uses preference pairs and a reference model in a direct training objective. For a given prompt, it compares the trainable model's log-probability difference between a chosen and rejected reply with the same difference in the reference model. The objective rewards improving that relative preference. Suppose the chosen minus rejected log probability is -0.2 under the trainable model and -0.5 under the reference. The relative margin is 0.3. The trainable model improved the pairwise difference relative to the reference even though it still assigns the rejected reply a higher total probability in that example. The mechanism is more specific than “copy the nicer answer,” and it can only learn the signals reflected in its comparison data.

## 8.9.13.3 Diagnose before choosing a training intervention

If Guide receives only stale `W9`, more demonstrations about response format cannot supply the applicable dated rule. Fix retrieval or obtain the current authorized source, as in [8.2.9](QA-8.2.9-rag-fine-tuning-and-long-context.md#topic-8-2-9). If `W10` was provided and missing-evidence wording remains inconsistent, compare a prompt demonstration and a supervised tuning candidate on the same held-out prompts. If two well-formed styles differ in whether they abstain safely and reviewers consistently prefer one, preference data can provide a more direct training signal. Test behavior on new families, dates, and authority boundaries. Better reviewer rankings do not establish truth, current permissions, or safe execution.

## 8.9.13.4 Try it when reviewers favor the wrong thing

A preference-trained model gets higher ratings for short, confident answers. On newly published policies it is less likely to report missing evidence. What should change?

**Worked answer.** Verify the authorized evidence path and revise the preference and evaluation rubric so supported uncertainty is rewarded. Include hard cases with unavailable policy and distinguish answer usefulness from unsupported certainty. Keep the permission checks at runtime. Training changes the behavior Guide is likely to produce. Current facts and action authority still need independent evidence.

## Sources

- Brown et al., 2020. Describes autoregressive pretraining and in-context task demonstrations. [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165)
- Ouyang et al., 2022. Describes demonstration fine-tuning, comparison-based reward modeling, and PPO. [Training language models to follow instructions with human feedback](https://arxiv.org/abs/2203.02155)
- Rafailov et al., revised 2024. Derives a direct preference objective relative to a reference model. [Direct Preference Optimization](https://arxiv.org/abs/2305.18290)

Verified on: 2026-12-29
