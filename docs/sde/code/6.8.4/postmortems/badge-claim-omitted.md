# Badge claim omitted during rendering

## Impact

A synthetic run gave the Saturday approver and omitted contractor badge duration. One of two required facts was delivered. Both applicable source excerpts were present in the final context.

## Sequence

1. The baseline selected `C42, W9` and rendered a claim for each source.
2. The runner substituted a renderer that dropped the `validity` field while leaving retrieval and context selection intact.
3. The context still contained both IDs. The terminal trace and log showed only an `approver` claim from `W9`.
4. Restoring the original renderer with the same context restored the duration claim from `C42`.

## Cause and recovery

The substituted renderer discarded the validity claim after it read the evidence. The remaining approver claim was faithful to its source. A support-only check could have passed the output even though the response omitted half the requested information. With context held fixed, the baseline renderer restored both facts. The test uses a deterministic renderer and establishes the diagnosis for this fixture.

## Follow-up

| Proposed action | Example owner | Completion evidence |
| --- | --- | --- |
| Add a fixed-context completeness test | Generation team | Removing either required claim fails the gate even when every remaining claim is supported |
| Review partial-answer scoring | Policy evaluation owner | Full and restricted evidence fixtures produce the distinct outcomes the product requires |
