<a id="topic-8-10-3"></a>
# 8.10.3 Bi-encoder vs cross-encoder

Guide’s fusion stage keeps W10 and C42. For the Saturday approver question, “site access manager” in W10 answers the question. “Contractor badge expires seven days from issuance” in C42 explains a related policy. Both passages mention the situation the worker is in. Only one names the person who can sign off.

## 8.10.3.1 Make a representation that survives the next query

Guide has many more passages than it can jointly inspect for every request. A **bi-encoder** turns the query and each passage into separate vectors. The two encodings can share model weights or use distinct encoders trained to produce compatible vectors. At indexing time Guide computes `document_encoder(W10)`. At query time it computes `query_encoder(question)` and compares the two outputs. W10’s representation is reusable when the next worker asks about a different part of the policy.

That reuse constrains what the score can see. Once W10 is compressed into a fixed vector, its representation does not change when “Saturday” becomes “Sunday,” or when a question changes from “who approves?” to “when does my badge expire?” The query vector changes, so a bi-encoder can learn both distinctions. Its score still has to express them through the interaction between two already-computed vectors.

## 8.10.3.2 Spend joint attention on candidates already in hand

A **cross-encoder** reads the query and one candidate together. In a transformer cross-encoder, tokens from the question and passage can influence one another inside attention layers. This gives the model a way to connect “who signs off” to “approval goes to” in W10 and separately judge whether “Saturday” applies to that same statement. The resulting relevance score belongs to that pair. W10 paired with a badge-expiry question requires a new forward pass.

```text
Index time    W10 text  -> passage vector
Query time    question -> query vector -> ranked IDs
Rerank        (question, W10 text) -> one relevance score
```

Suppose the fused candidate list has 40 passages. Guide can create 40 query–passage pairs in one or several batches. Batching can use hardware more efficiently and still processes all 40 pairs. Longer sequences raise work, and a model input limit may truncate the clause after the first page. Pass the relevant passage and enough context to recover its scope. Record which input was actually scored. Start by timing the query encoder, candidate search, and reranker separately under representative loads. See the runnable shortlist comparison in [8.2.6 Reranking](QA-8.2.6-reranking.md#topic-8-2-6).

## 8.10.3.3 Diagnose the stage that lost the answer

The same poor final answer can come from two different stages. If W10 was candidate 12 and the final list keeps only two, inspect whether it was scored and where the score moved it. If W10 never appears in the candidate list, spending extra compute on the 40 current pairs cannot recover it. Report candidate recall before reranking and the rank of relevant evidence after it, on the same queries. That distinguishes a coverage problem from an ordering problem.

Retired W9 can still look relevant to the joint model because it names a Saturday approver. Guide has policy metadata that determines which revision is eligible. Use that authority before presenting candidate text to the model or the user. A relevance score measures the fit of the words the model sees.

## 8.10.3.4 Try the reversed question

Keep both W10 and C42 in the shortlist. Change the question to “When does my contractor badge expire?” Which values can Guide reuse, and what work must run again?

**Worked answer.** The stored passage vectors are reusable. The new question needs a new query vector, and the new candidate list may differ. Any reranked candidate must be paired with the new question and scored jointly. If C42 is missing from the new candidates, widen or change retrieval and measure the effect there. Even a good first-stage encoder can be undermined by a scoring configuration that rewards the wrong feature of its vectors.

## Sources

- Sentence Transformers describes independent encoding, joint scoring, and the shortlist pattern. [Retrieve & Re-Rank](https://sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)
- Thakur et al., 2021, compare ranking architectures and their compute costs across retrieval tasks. [BEIR](https://arxiv.org/abs/2104.08663)

Verified on: 2026-12-29
