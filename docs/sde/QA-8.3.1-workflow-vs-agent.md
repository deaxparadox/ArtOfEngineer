<a id="topic-8-3-1"></a>
# 8.3.1 Workflow vs agent

An Acme coordinator selects a Site A visit and clicks **Prepare review draft**. Guide knows the exact visit, which badge record to read, and which policy revision to check. The same coordinator later asks, “Our contractor might arrive next Saturday with a badge expiring Friday. What can we prepare?” Now Guide has to work out which facts are missing before it can prepare anything. The button and the free-text request may end at the same draft service. They give Guide very different amounts of work to decide along the way.

## 8.3.1.1 Follow the order of the business decisions

Start with the button. The application fetches the visit and applicable policy, checks the caller's grant, and builds a draft for review. If the visit does not exist or the caller lacks access, return the application's defined outcome. If a dependency fails, stop or retry according to its contract. Those branches are known before the request arrives. A **workflow** is a sequence of operations whose possible paths and transitions are defined by the application. The path can depend on data, and it can call a model to do something bounded such as writing the draft's introductory paragraph.

That difference matters when the paragraph says “approved.” In the button flow, the draft service records a draft, and the approval service owns any subsequent decision. The text can describe verified state, but generating the word cannot advance the visit. [8.1.7](QA-8.1.7-function-and-tool-calling.md#topic-8-1-7) follows a proposed tool call through this application boundary. Placing a model at one step leaves the workflow responsible for the step order and the meaning of completion.

## 8.3.1.2 Delegate a decision when the dependencies are unknown

The free-text request starts with no selected visit. A site-specific badge lookup could answer part of it, but the caller may be talking about a proposed visit that has no badge record yet. One approach is to force every open question through the same reads. A sentence such as “Which approvals differ for the two sites?” then triggers irrelevant lookups or a long chain of branches. Guide has a bounded decision to delegate. Given the request and the results so far, select a relevant next read, ask for a missing detail, or answer with confirmed evidence.

An **agent** in this chapter is a system in which a model directs some of those next steps at runtime and receives their results. **Orchestration** is the runtime coordination of the participants, state, and control flow. The orchestrator decides what tools are available, validates proposals, passes back observations, and enforces the point at which the run must stop. Even when a model directs the investigation, the application can require any draft to pass the same validated workflow as the button.

```text
Button -> validate target -> read facts -> prepare draft

Question -> model proposes a read -> check -> read
               ^                               |
               +--------- result --------------+
      -> explain findings or enter draft workflow
```

Suppose the first policy read returns Site A's current approver under `W10`. The model can then ask which visit the coordinator means or use a verified visit reference to read the badge record. If the caller already supplied the record, that extra question is unnecessary. If Guide reaches a condition for which it has no trustworthy source, it can report what it verified and leave the unknown part open. The purpose of allowing a loop is to change the next action when a result makes that action meaningful.

## 8.3.1.3 Decide where to keep flexibility

| Decision | Known visit from the button | Open question in chat |
| --- | --- | --- |
| Which record is in scope? | The application resolves the selected visit | Ask for a reference or use verified context |
| Which fact should be checked next? | The workflow declares its dependencies | A bounded model loop may choose the next read |
| Who may prepare or authorize anything? | The application checks the grant | The same application check applies |
| What counts as completion? | Confirmed draft ID or a defined failure | Supported answer, clarification, or a confirmed draft |

More flexibility increases the number of histories the team must test. The model might pick the right source after two calls in one run and exhaust its read budget in another. A trace should identify which observations were available at each decision and which verified state reached the user. A plain workflow makes it cheaper to reason about a fixed sequence. A bounded agent can handle a genuine choice about the investigation. Test those choices with repeatable cases where the next action should change because the previous result changed.

## 8.3.1.4 Try it when only one branch is uncertain

Guide always knows the visit from the UI, but accommodations may be described across different manuals. The team wants the model to direct the entire run so it can find an exceptional policy. Where would you put the flexible part?

**Worked answer.** Keep record resolution and review-draft creation in the workflow. Delegate the search for the applicable policy if the runner genuinely needs to choose follow-up reads based on evidence. Require the discovery stage to return scoped citations or an explicit missing-evidence outcome. The application can feed those results into the known workflow without letting the search control who may write a draft. The next lesson follows this bounded investigation one observation at a time.

## Sources

- Anthropic, December 2024. Defines code-directed workflows and model-directed agents and compares their use cases. [Building effective agents](https://www.anthropic.com/research/building-effective-agents)
- Describes prompt chaining, routing, and agent loops as distinct orchestration patterns. [LangGraph, Workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

Verified on: 2026-12-28
