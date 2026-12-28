<a id="topic-6-3-20"></a>
# 6.3.20 Agent loops

Guide's help agent keeps checking the same pending import status. After ten identical calls it still tells the employee it is working. An **agent** here is a workflow that can choose the next step using a model and tool results. A stream of events does not itself show the workflow is making progress.

## 6.3.20.1 Compare consecutive states and the reason for the transition

Trace step number, tool, normalized arguments, result category, and state before and after each transition. In this incident, `get_import_status(43)` repeatedly returns `pending` and the graph sends that outcome straight back to planning with no wait or new information. If each step advanced a different document or changed an external state, the same step count could instead be legitimate progress. Another plausible cause is a worker retry after a lost tool response, so check whether the repeated attempts belong to one orchestration run or to different deliveries.

## 6.3.20.2 Bound the run and make pending explicit

Stop the affected orchestration path at a bounded step or elapsed-time budget and return the confirmed pending status. Cancel unnecessary read calls. If an action could have committed externally, look up its outcome before retrying. Change the graph so `pending` returns a receipt or schedules a bounded recheck with a deadline. Record progress using a meaningful state change rather than any new token or wall-clock timestamp. Replaying the same pending result should take the waiting or terminal route, while a later change to `complete` can advance the workflow. Use [5.5.19](QA-5.5.19-agent-workflow-engine.md#topic-5-5-19) for durable step state and recovery.

## 6.3.20.3 Try it with a legitimate long run

A run traverses 15 different documents and hits its step cap while still making progress. Would increasing the step cap fix the earlier loop?

**Worked answer.** It can admit the longer productive workload if the budget is safe, but the repeated pending state still has no progress rule. Test both workloads and maintain separate checks for repetition and total cost or duration.

## Sources

- LangGraph. A graph's step limit and how repeated transitions can keep it from stopping. [GRAPH_RECURSION_LIMIT](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT)
- OpenAI. Evaluating individual steps and end-to-end behavior in model-driven workflows. [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices)

Verified on: 2026-12-28
