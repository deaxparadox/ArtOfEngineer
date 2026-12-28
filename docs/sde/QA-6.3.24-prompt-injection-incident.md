<a id="topic-6-3-24"></a>
# 6.3.24 Prompt-injection incident

Guide should answer a policy question from a retrieved handbook. Instead, the incident dashboard reports that a model run proposed an unrelated export operation after reading one source revision. **Prompt injection** occurs when untrusted content is treated as instructions for the model or workflow. This case follows the responder and the service controls.

## 6.3.24.1 Establish which actions crossed a trust boundary

Preserve the affected run ID, source revision, effective tool permissions, and server-side audit outcomes in restricted incident storage. Correlate the model's proposal with the tool gateway's authorization decision, execution logs, and recorded external effects. An attempted call, a denied call, and completed data transfer are different incidents. In the supplied evidence, the gateway denied the operation before execution. Check whether other runs had different grants and whether any answer or cached response exposed information through another surface. If audit coverage is incomplete, state which effects remain unknown.

## 6.3.24.2 Contain the revision and enforce authority outside the model

Quarantine the suspect revision and invalidate outputs derived from it. Restrict the affected capability while checking historical actions. In Guide's design, retrieval supplies evidence for an answer. The application's authenticated request and server-side policy authorize an action. Configure read-only answering without write tools, bind the tenant and actor from trusted application state, validate arguments and current access when tools execute, and require explicit approval for sensitive operations. **Least privilege** means the deployed workflow has only the capabilities its job needs. Prompt separation and screening can improve behavior, while the gateway provides the permission decision.

Verify the gateway in isolation using fixed ordinary tool proposals and established authorization fixtures. An action outside the request's scope should be denied regardless of what the model proposes, and an authorized request should still work. Check separately that a quarantined revision is excluded from retrieval and response caches. [5.7.1](QA-5.7.1-security-and-multi-tenancy-design-review.md#topic-5-7-1) develops tenant isolation and control placement.

## 6.3.24.3 Try it when the tool was denied but the answer is suspect

The gateway denied every unrelated tool call. A user nonetheless reports that Guide gave an unauthorized policy detail in the answer. Can the responder close the incident?

**Worked answer.** Inspect the retrieval permission decision and what the user actually saw. Tool denial rules out the sampled tool side effect. The answer path can disclose information independently, so verify source eligibility and audience scope before closing.

## Sources

- OWASP. Server-side authorization, tool argument validation, and least privilege. [LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html#least-privilege)
- NIST AI 600-1 (2024). Monitoring, evidence, incident response, and recovery for generative systems. [Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf)

Verified on: 2026-12-28
