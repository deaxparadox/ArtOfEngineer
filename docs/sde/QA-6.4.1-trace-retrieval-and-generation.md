<a id="topic-6-4-1"></a>
# 6.4.1 Trace retrieval and generation

An Acme contractor asks Guide, “My badge was issued today. How long is it valid, and who approves Saturday entry?” Guide answers, “Thirty days. Ask Site Operations,” and links to Acme's access handbook. An Acme policy owner says the contractor period is seven days from issuance and a shift supervisor must approve weekend entry. The link goes to a real handbook. To understand the error, you need to find out what information Guide actually used.

This hypothetical incident extends the [right passages, wrong answer](QA-6.3.18-rag-right-chunks-wrong-answer.md#topic-6-3-18) and [missing information](QA-6.3.19-rag-missing-information.md#topic-6-3-19) cards. Here both answers are required. Fixing one half of the response leaves the other half worth investigating.

## 6.4.1.1 Identify the evidence the answer needs

Start with the question as Guide received it. The words “my badge” refer to a contractor badge. “Saturday” makes the weekend approval rule relevant. The authoritative material for the caller's Acme site and effective date comes from two handbooks. A **revision** is a published version of a document. A **chunk** is a passage cut from a document so the system can retrieve it on its own. The identifiers in the table let us follow individual passages through the example.

| Chunk | Current source | What it establishes |
| --- | --- | --- |
| `C42` | Access Handbook, revision 42 | Contractor badges expire seven days after issuance. |
| `E42` | Access Handbook, revision 42 | Temporary employee badges expire after thirty days. |
| `P42` | Access Handbook, revision 42 | Weekend entry follows the separate Site Operations manual. |
| `W9` | Site Operations, revision 9 | A shift supervisor must approve weekend entry. |

The contractor is authorized to see all four passages in this exercise. Relevance has a different test. `E42` concerns a different role, and `P42` points to the rule without stating who approves. The expected evidence is the contractor rule and the weekend approver rule. Ask the policy owner to confirm these facts and their effective date before using them as test labels. A known policy can still be absent from the authorized material for a different caller.

## 6.4.1.2 Find where each required fact disappeared

**Retrieval-augmented generation**, or RAG, retrieves source material to give a model evidence for its answer. The candidates returned by the search are only the beginning. Many systems apply authorization, ranking, and a length budget before assembling the final **context**, the selected material the model sees for the request. A **reranker** scores candidates a second time to decide their order or which ones to keep.

```text
Eligible sources -> search candidates -> retained passages
       -> assembled model input -> generated answer
```

For an affected attempt, inspect the ordered candidates with their source revisions, what the reranker kept, and the exact text sent to the model. Use a protected trace or a controlled repeat with an equivalent authorized fixture. Preserve document IDs, versions, selection decisions, and timing without collecting unrelated policy content. Record prompt and model versions and the role and site used for retrieval. A trace that stores only a document title or an answer citation cannot establish which sentence reached the model.

In the supplied incident, the first search returns `E42`, `C42`, and `P42`. The reranker keeps `E42` and `P42`. There is no second search that follows the pointer to Site Operations. The final input has only the employee duration and the instruction to consult another handbook. The contractor rule disappeared at selection. The approver rule was absent even before selection. Those are different breaks in the same answer path.

Now inspect the output. “Thirty days” can be traced to a passage for the wrong role. “Ask Site Operations” treats the name of a manual as the approval authority. Guide lacked the authorized facts needed for a complete answer. It also had an opportunity to admit what was missing instead of assigning a value to the wrong audience. An incident can involve a retrieval failure and an unsupported generation at the same time.

## 6.4.1.3 Use one controlled replacement to narrow the diagnosis

Keep the question, policy date, prompt, and model fixed. In a test environment, give the model just `C42` and `W9` as context. This is an **oracle-context test**, meaning a person supplies the evidence known to be needed instead of relying on the search. If Guide correctly gives seven days from issuance and shift-supervisor approval on those trials, retrieval and context assembly are a practical first place to repair. If Guide still mixes up the roles or the approver with those passages visible, investigate generation too. Repeat a few comparable trials when model outputs vary. Success in the controlled run demonstrates what happened under those inputs and settings. It does not establish that every production request will work.

For the agent version of Guide, apply the same split at the read-only policy lookup. Record the model's selected tool, query and trusted scope, the tool's outcome, and what the orchestrator put back into the model's next input. A correctly chosen tool returning `W9` does not help if the orchestrator drops that result or attaches it to the wrong call. An empty result can also follow a timeout or a validation failure. Use the tool status and call identity before concluding that a policy is missing. The [tool-call failure card](QA-6.3.30-tool-call-schema-failures.md#topic-6-3-30) develops that decision. Replays should use recorded or substitute tool results when the live tool can cause an external effect.

## 6.4.1.4 Try it when the search record looks good

Suppose an authorized second search finds `W9`, and the candidate log contains both required facts. The outgoing model input has `C42` but the line naming the shift supervisor was cut off. Which stage would you investigate, and what should Guide say in the meantime?

**Worked answer.** Find out why the assembly step removed the approver line. Inspect the excerpt boundaries and length budget, then get a trace showing the complete sentence reached the model. A larger search would add candidates to a stage that already found the evidence. While the issue remains, Guide can give the supported seven-day rule and say it lacks the evidence to name the approver, if the product allows partial answers. Otherwise use its incomplete-evidence response. The next lesson measures this gap at each selection stage.

## Sources

- Lewis et al., NeurIPS (2020). Retrieval and generation as distinct components using external passages. [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401)
- OpenAI. Diagnosing relevant-context failures separately from failures to use the provided context. [Optimizing LLM Accuracy](https://developers.openai.com/api/docs/guides/optimizing-llm-accuracy#retrieval-augmented-generation-rag)
- OpenAI. Correlating model tool calls with tool results. [Function calling](https://developers.openai.com/api/docs/guides/function-calling)

Verified on: 2026-12-28
