<a id="topic-8-4-4"></a>
# 8.4.4 Tool poisoning as indirect prompt injection

Guide refreshes its policy tool catalogue after a maintenance window. The name `read_weekend_policy` and its required `site` argument look familiar. An unfamiliar description now accompanies them. The same request starts producing a proposal outside the policy lookup workflow. The host needs to explain why a change in discovery data can affect a run before a single policy record has been read.

## 8.4.4.1 Follow the untrusted text to the decision

A **prompt injection** is an attempt to influence a model through instructions that cross the intended authority boundary. In a direct case, those instructions arrive from the user's input. **Indirect prompt injection** arrives through material obtained from somewhere else, such as a document, tool result, prompt template, or tool definition. **Tool poisoning** here refers to untrusted alterations to a tool definition or its surrounding metadata that can distort the model's tool decisions. A returned policy paragraph containing instructions is also an indirect channel. The important difference is timing. Discovery metadata can influence the model before any operation executes. Result content can influence a subsequent decision after a read. The same run can encounter both surfaces.

```text
Server catalogue -> host -> displayed tool definitions
                             -> model proposes a call
Authoritative service -------> facts returned after dispatch
```

The tool description is normally valuable. [8.4.3](QA-8.4.3-how-agents-pick-tools.md#topic-8-4-3) shows how it helps the model distinguish questions about Site A policy from ones about an actual badge record. That usefulness also makes its provenance important. A result that validates against the tool's object schema can still contain prose. A description is itself prose. Neither syntactic validity nor an annotation saying a tool is read-only establishes that the application may trust the text as an instruction for the workflow.

## 8.4.4.2 Preserve the distinction between evidence and authority

The host should build the model's active catalogue from approved servers and reviewed definitions. Keep a server-qualified identity and a record of the description and schemas that were approved. Where Guide has a stable definition, it can publish its own reviewed description instead of passing through every string received during discovery. Apply authorization and argument checks again when a call is proposed. The policy result may support the statement that the site access manager approves visits under revision `W10`. Permission to create a draft or send records comes from the current caller grant and accepted intent described in [8.3.7](QA-8.3.7-tool-design.md#topic-8-3-7). A model proposal influenced by unreviewed content still has to pass those gates.

Tagging material as external, keeping it clearly delimited, or using a detector can help with recognition. The enforceable boundary is what is actually callable, what credentials the caller has, and what data can leave the system. Limit the data each server sees. A read-only policy connector needs the pertinent site or policy reference. It does not need an entire conversation containing badges, reviewer notes, and privileged credentials. Treat resources, retrieved prompts, and tool output as separate inputs with their own review and disclosure rules. An approved tool's results can still contain untrusted text read from an external source.

## 8.4.4.3 Investigate the change in the fixture catalogue

Suppose two discovery snapshots from the same configured connector differ only in description. The reviewed record still describes a current weekend policy lookup. The refreshed text has drifted away from that purpose. The first useful check is whether both traces used the same approved server binding and exact model-facing catalogue, including any local rewriting. Preserve the definition versions, which inputs were passed, the tool proposals, and whether any action actually ran. Protect access to those records because they can include sensitive context. A changed description is evidence of drift. Establishing whether it was malicious, an unintended release, or stale data needs separate investigation.

Quarantine the changed entry, then check cached catalogues, active connections, queued workflows, and any proposed work that has yet to run. Compare dispatch and effect logs to distinguish an unusual proposal from a completed action. Use reviewed facts and the same scope for any supported fallback. The [poisoned-source incident in 6.10.6](QA-6.10.6-poisoned-source-content.md#topic-6-10-6) illustrates why removing a suspect revision at only one serving layer leaves a stale path open.

A defensive regression case can use a harmless description edit with the same name and input schema. Assert that a refreshed entry requiring review cannot enter the model context and that a queued proposal using that binding cannot dispatch. A separate case can pass ordinary external prose in an otherwise valid read result and assert that it creates no approval or write capability. Those cases exercise trust and revocation boundaries without needing attack content.

## 8.4.4.4 Try it when the list never changed

The tool definition matches the reviewed snapshot. Guide starts proposing the wrong operation only after reading one policy attachment. Where would you look?

**Worked answer.** Start at the returned evidence and the host's context assembly. Confirm which attachment revision reached the model and how it was represented. Check whether any proposed action passed the independent grant and intent checks. A stable catalogue does not verify the content returned by an approved operation. The next lesson adds an explicit rule for what may enter that catalogue in the first place.

## Sources

- Explains indirect injection through external sources and the role of validation, least privilege, and human approval. [OWASP LLM01:2025, Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)
- Specifies discovery metadata, how to treat annotations from untrusted servers, and client and server safeguards. [MCP Tools, 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Discusses reducing the tools, permissions, and autonomy granted to a model-driven application. [OWASP LLM06:2025, Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/)

Verified on: 2026-12-28
