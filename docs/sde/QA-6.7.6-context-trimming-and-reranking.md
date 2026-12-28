<a id="topic-6-7-6"></a>
# 6.7.6 Context trimming and reranking

Guide sends 4,200 tokens of policy excerpts to answer two facts about a contractor's weekend access. The relevant lines occupy a small part of that text. When an engineer simply keeps the first 900 tokens, the badge duration survives and the approval rule disappears. The shorter prompt is cheaper to send and can no longer support the full answer.

## 6.7.6.1 Look for information loss before setting a token limit

**Context trimming** reduces which material reaches the model or how much of it is retained. Look at the evidence first. Guide needs `C42`, which states seven days after issuance, and `W9`, which gives the shift supervisor as approver. `E42` discusses a different role. `P42` helps find the Site Operations manual but cannot support the approver by itself. [6.4.2](QA-6.4.2-diagnose-low-context-recall.md#topic-6-4-2) shows how the second authorized lookup finds `W9`. Keep that lookup intact before shortening the evidence. A later stage cannot rank a passage that never reached its candidate set.

Remove duplicate spans, unused markup, and repeated metadata where that material carries no meaning. Preserve section titles, table row labels, exceptions, and effective dates when they determine the scope of a rule. For `C42`, cutting off “after issuance” loses a condition even if the phrase “seven days” remains. Prefer a shorter source excerpt with its provenance to a generated summary that silently changes a qualifier. If a model does compress the context, evaluate that compression and include its own latency and cost.

## 6.7.6.2 Rank the candidates the question actually needs

A **reranker** reorders a bounded set returned by a first search. For example, a **cross-encoder** reads a query and one passage together to score how well they match. That allows a richer comparison than simply searching separately computed vectors, at the cost of scoring the candidate pairs. Guide can score the badge and weekend parts of the question separately so several near-duplicates of `C42` do not crowd out `W9`. Pass only authorized candidates to that stage, including when the ranker is an external service.

In this illustrative replay the final model inputs contain the following evidence. Token counts refer only to the selected evidence text. The measurements of coverage use the reviewed required facts from [6.6.2](QA-6.6.2-retrieval-metrics.md#topic-6-6-2).

| Selection policy | Evidence tokens | Required facts supported |
| --- | ---: | ---: |
| Send the broad candidate set | 4,200 | 2 of 2 |
| Keep only the initial prefix | 900 | 1 of 2 |
| Rerank, preserve qualifiers, then select both needed excerpts | 1,400 | 2 of 2 |

The third row removes 2,800 evidence tokens relative to the broad selection. It still needs an answer evaluation. Keeping evidence is a condition for a grounded answer, and placement can affect use. Liu and colleagues documented position sensitivity on their tested long-context tasks. Check Guide's own outputs on matched cases, including passages with exceptions near the end or in table headings.

## 6.7.6.3 Price the reranker against the tokens it really removes

If the removed tokens would all be ordinary input at the assumed $2 per million, the model charge falls by $0.00560 a call. An added reranker costing $0.00150 would leave $0.00410 in modeled savings before other effects. If instead all the removals come from input that would have been read from the provider cache at $0.20 per million, they save $0.00056. The same reranker then raises the direct bill by $0.00094.

Those calculations hold generation, cache behavior on remaining input, and the rest of the workflow fixed. In reality, changing an earlier passage can invalidate reuse of a later prefix, and extra ranking work can add queue delay. Compare actual usage categories and end-to-end latency on the same requests. Select a token cap with enough room for the authorized evidence and output budget. If two required facts cannot fit together, explicitly handle the missing coverage, or perform a bounded additional lookup or selection where it can resolve the conflict. A shorter answer that has silently lost its evidence is an evaluation regression.

## 6.7.6.4 Try it when the token count stays fixed

Two variants each send 1,400 evidence tokens. One keeps both `C42` and `W9`. The other sends two highly ranked passages for contractor duration and leaves out the weekend rule. Are they equivalent at this budget?

**Worked answer.** The model receives the same quantity and different coverage. Measure answer support and the number of required facts present, then select against all parts of the question. Keep ranker cost visible so higher coverage can be compared with its price and latency. [6.7.7](QA-6.7.7-semantic-caching.md#topic-6-7-7) asks when Guide can avoid repeated generation altogether.

## Sources

- [Sentence Transformers, Retrieve & Re-Rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) explains two-stage retrieval and scoring query-passage pairs.
- [Liu et al., Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/), TACL 2024, measures how evidence position affects performance on long-context tasks.
- [OpenAI Latency Optimization](https://developers.openai.com/api/docs/guides/latency-optimization) discusses filtering retrieved material, keeping necessary context, and measuring cache use and latency.

Verified on: 2026-12-28
