<a id="topic-6-3-27"></a>
# 6.3.27 Context window overflow

A long Guide conversation fails when the employee asks a final question about a table. Starting a new session makes the request fit but loses the earlier clarification about which policy applies. A **context window** is the token capacity available to one model request. Where did the budget go, and what can you remove without changing the question?

## 6.3.27.1 Measure the actual request and classify the failure

Check the model version, endpoint, effective context limit, requested output limit, and any truncation settings. Measure the serialized request as closely as the provider supports, including instructions, conversation history, tool schemas and results, and retrieved passages. Depending on the API and model, reasoning usage may also use part of the budget. Distinguish an oversized input rejected before generation, an output that stops after reaching its output budget, and earlier messages silently removed by the application's own history policy. The remedies differ.

In a hypothetical 32,000-token budget, Guide assembles 29,500 input tokens and reserves 4,000 total generated tokens for the answer and any reasoning. It has committed 33,500 tokens, 1,500 too many, before any margin for counting overhead. The latest table is essential and six older tool results repeat the same status.

## 6.3.27.2 Trim repeated material and preserve source scope

Start by removing redundant tool results and duplicate passages. Retain the current question, applicable role and date, critical constraints, and authorized evidence. Summarize older turns into labeled state only after checking what the summary preserves, and keep immutable references to source records rather than relying on an unverified paraphrase. If necessary, split the task into bounded stages or ask the user to narrow it. Verify that large inputs fit with output headroom and still yield a complete, correctly scoped answer. Test the largest tool payload, a missing relevant fact after compaction, and a response that stops before returning its final result.

## 6.3.27.3 Try it with an incomplete response

The input fit and generation began, but the final response stopped at its output token cap. The source facts are in the received content. Is a larger context window the first fix?

**Worked answer.** Check what consumes the output budget and whether an appropriately larger cap or shorter answer style would complete the task. Increasing the context capacity while retaining the same binding output cap may leave the failure unchanged.

## Sources

- OpenAI. Model context and output budgets, with reasoning counted where applicable. [Conversation state](https://developers.openai.com/api/docs/guides/conversation-state#managing-the-context-window)
- OpenAI. Output limits and incomplete responses in the Responses API. [Latency optimization](https://developers.openai.com/api/docs/guides/latency-optimization)

Verified on: 2026-12-28
