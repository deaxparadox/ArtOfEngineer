# Approval passage lost during selection

## Impact

A synthetic run answered when the contractor badge expires and omitted who approves Saturday entry. One of two required facts was delivered. The search had already found both necessary passages.

## Sequence

1. In the baseline, search returned `C42, W9, E42` and the answer context contained `C42, W9`.
2. The runner set the final context limit to one passage.
3. Search returned the same candidates. The context contained only `C42`, supporting the badge duration. No approver claim was produced.
4. Restoring the default two-passage limit returned `W9` to the context and restored both claims.

## Cause and recovery

The selection step applied a single positional cutoff to a two-part question. The candidate list established that lookup had found `W9`. Comparing it with the context located the evidence loss before rendering. Restoring the old selection limit worked on this fixture. A similar fix in a larger corpus would need tests for evidence coverage and prompt size under representative questions.

## Follow-up

| Proposed action | Example owner | Completion evidence |
| --- | --- | --- |
| Add multi-part coverage cases to selection changes | Retrieval team | The gate fails when either required fact lacks an authorized witness in final context |
| Review selection limits by task | Evaluation lead | Compare coverage and selected token counts on held-out single- and multi-part questions |
