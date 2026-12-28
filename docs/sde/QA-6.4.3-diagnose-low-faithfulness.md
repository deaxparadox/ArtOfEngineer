<a id="topic-6-4-3"></a>
# 6.4.3 Diagnose low faithfulness with adequate recall

Guide now retrieves the contractor expiration rule and the weekend approval rule. The model actually receives both. On a longer request it replies, “Your contractor badge lasts thirty days after issuance, and a shift supervisor approves Saturday entry.” The second half is right. The first half adopts the employee rule from another passage in the same input.

In [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2), the repaired context covered both expected facts. Full recall establishes that the answer was possible with the supplied evidence. The next question is what the model did with it.

## 6.4.3.1 Judge the answer one claim at a time

**Faithfulness** measures whether the claims in a response are supported by its context. Check the complete claim, including its audience and conditions. A statement is **entailed** when the context supports it as stated. A number appearing somewhere in the text is weaker evidence. In the example, the model sees the following passages.

| Response claim | Evidence available to the model | Judgment |
| --- | --- | --- |
| A contractor badge lasts thirty days after issuance. | `C42` says seven days for contractors. `E42` says thirty days for temporary employee badges. | Unsupported. The applicable rule specifies a different duration. |
| A shift supervisor approves Saturday entry. | `W9` requires shift-supervisor approval for weekend entry. | Supported. |

For this manually scored example, one of two claims is supported, so faithfulness is 50%. Recall is still 100% because both required facts are present in the input. The phrase “from the same handbook” cannot repair a misapplied rule. A citation is useful when it points to the particular evidence that establishes the claim for the question's role, date, and site.

Notice the denominators. Recall counts what the question needs. Faithfulness counts what the answer asserts. If Guide gives only the correct approver, the one claim is faithful and the response still omits the expiration rule. Evaluate completeness independently. For a refusal or a reasoned insufficient-evidence answer with no factual claims to score, record the outcome and judge whether it was appropriate for the evidence available.

## 6.4.3.2 Keep the right material while testing what confuses the answer

Begin with a short evidence-only control. Keep the question, model, and prompt version fixed and supply `C42` and `W9` alone. Compare that answer with the same request plus `E42`. If failures concentrate when the employee passage is present, test preserving the role labels in the same lines as their values and filtering clearly irrelevant roles before adding context. In other questions the contract might require comparing both roles, so verify those side by side. Removing all nearby policy categories would make those questions worse.

Passage position is a separate question. Hold the exact text constant, include the same rest of the context, and change only where `C42` appears. Blindly moving it forward while deleting several paragraphs changes both position and noise. Liu and colleagues found that passage order affected some models on their long-context tasks. This gives you a reason to test position on Guide's prompts, while the model, context length, and evidence structure determine what you observe here.

**Noise** means input that distracts from the task without helping support the requested answer. In this example `E42` is noise for the contractor's question but useful for an employee inquiry. A **conflict** occurs when passages appear to give incompatible rules for the same question. Suppose Guide receives an older approved handbook that named a facilities coordinator and the current handbook that names a shift supervisor. Establish which revision and scope actually control. If the original context was allowed to include a superseded rule, fix eligibility or label a genuine historical comparison. If two equally authoritative current documents really disagree, disclose the conflict and direct the user to the policy owner. Reordering them cannot make the disagreement disappear.

## 6.4.3.3 Test instructions and model behavior with the evidence held fixed

If Guide still uses the wrong rule with short, clearly labeled evidence, inspect its **grounding instructions**, the directions about when it may answer from a source and when it should say the source is insufficient. An instruction to “answer every question from the handbook” leaves the model to guess how to choose between employee and contractor rules. A more testable instruction asks Guide to resolve the caller's role and the requested date, give the applicable value and supporting passage for each question part, and say which part is missing if it lacks support. Try that change with the same context and model so any shift in outcomes is attributable to the prompt change under the tested conditions.

A model may also default to a familiar answer pattern despite a clear local rule. **Model priors** in this discussion are learned tendencies to prefer one answer over another when presented with the task. A repeated wrong value can suggest such a tendency, but a trace cannot prove where the model learned it. To distinguish it from a context-selection error, run matched cases with clearly applicable authorized evidence and vary the policy values between fixtures. The output should follow the changed evidence. If needed, compare model versions on those same cases. For policy fields that require dependable exact handling, a verified rule lookup can supply the structured value and applicable source before any model renders the explanation. Validate the rendered answer and preserve a way to abstain safely.

For Guide's agent path, check what the tool actually established. A tool result that contains the approver rule can support an answer about who must approve. It cannot by itself prove that approval has happened. A statement that an action succeeded needs the matching verified result from the action boundary. Keep tool execution and separate confirmation evidence visible during scoring.

## 6.4.3.4 Try it when the citation looks right

The answer now cites `C42` and says, “The badge is valid for seven business days after your first shift.” The cited passage says seven days from issuance and says nothing about business days. What would you change before reporting an improvement?

**Worked answer.** Score the duration and the start condition as asserted. The citation contains a related number, but the response changes the unit and the event that starts the clock. Use tests with those qualifiers marked and check that any structured value and rendering preserve both. Once the answer is fully supported and complete, a persisting low grade calls for a check of the reference and the grader itself.

## Sources

- Ragas documentation. Claim-level faithfulness measured against the retrieved context. [Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)
- Liu et al., TACL (2024). Experiments on evidence position and long-context task performance. [Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/)
- OpenAI. Inadequate context, distracting context, and incorrect use of otherwise sufficient context. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy)
- NIST AI 600-1 (2024). Reviewing generated claims and verifying their sources and citations. [Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)

Verified on: 2026-12-28
