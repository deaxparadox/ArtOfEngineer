# Permission-aware freight assistant

Continue the invoice case from Chapter 14 with a local ingestion, retrieval and action fixture. Python 3.13.11 and SQLite 3.45.1 were used for the recorded run. All inputs are synthetic. The evaluator uses exact search over ten small documents, hand-built concept vectors and replayed typed proposals. It makes no model or notification calls.

```sh
python -B code/17.2.1/test_assistant.py
python -B code/17.2.1/evaluate.py --tune
python -B code/17.2.1/evaluate.py --split development
python -B code/17.2.1/evaluate.py --split held_out
```

The [versioned corpus](corpus-v1.json) contains tenant, document ID, invoice, field, synthetic text, amount in cents and readers. Each labelled case supplies authenticated scope, a query, an expected evidence ID and amount, and the requested task. Blank evidence and amount mean the expected answer is an abstention. Documents can share a display invoice ID across tenants. Exact attribution includes the tenant and source revision.

The [tuning run](tuning-results.json) compared three lexical weights on development cases. All tied; the declared tie rule kept 0.4. The [development run](development-results.json) and [held-out run](held-out-results.json) preserve per-mode counts and timings. Dataset cases are small, deliberately selected fixtures and do not represent a production population. The dense baseline scores five weighted concept axes by cosine. The hybrid baseline mixes normalized term overlap with cosine. The reranker promotes the requested field among the three highest-scoring candidates.

## Operating boundaries

- The authoritative document row and its access-control list are checked before ranking or serving a cached answer. Current version must match the index entry. Updates and deletes can leave older index rows physically present, and those stale rows are ineligible until refreshed. The supplied data marker for untrusted content is inert.
- The lab accepts a trusted synthetic scope from its test harness. It persists a typed proposal for one notification action, checks the exact allowed arguments, and requires a time-bounded reviewer approval. It refuses malformed and incomplete outputs and limits provider-shaped attempts to two.
- Effects in the local ledger are unique per tenant, actor, workflow and tool. The effect transaction serializes with access revocation. A separate completion checkpoint lets a reopened process find the same receipt after interruption. The ledger models the external boundary without testing any live provider guarantee.
- The two fixed workflows perform one lookup each, one lexical and one reranked. The adaptive controller can add a rerank lookup if the answer is absent or selects the wrong field. All three use the same approval rule for a requested notification. Cost arithmetic uses observed lookup and effect counts with illustrative per-call prices. Provider spend is zero in this local exercise. CPU time per successful task is a measured resource cost.

Use the [joint evidence guide](../17.3.1/README.md) for expected contracts and the proposed CI checks.
