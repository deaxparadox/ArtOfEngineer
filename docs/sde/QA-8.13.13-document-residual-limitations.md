<a id="topic-8-13-13"></a>
# 8.13.13 Document residual limitations

Before releasing Guide’s visit review feature, operations reads “tenant isolation tested” and “forgetting supported.” The first statement might refer to a few local checks or every production interface. The second might mean a preference is hidden immediately or erased from every retained copy. The team needs sentences specific enough to tell a reviewer which outcome the evidence supports.

## 8.13.13.1 Record the claim at the boundary where it was tested

A **residual limitation** is a condition that remains after applying a control. The control may work in its verified scope, while other paths, failure combinations, or requirements remain untested. For each claim, name the protected data, the path and actor, the tested environment, the result, and what still needs verification. Give any operational limitation an owner, a condition that triggers investigation, and a response that can be carried out.

| Boundary | Verified here | Remaining dependency |
| --- | --- | --- |
| Tenant-scoped access | Six in-process projections turned away wrong-scope data. PostgreSQL 16.16 returned the correct row under a restricted role and withheld rows with no scope. | Exercise infrastructure, service roles, exports, and connection reuse through the actual deployment. |
| Untrusted inputs | The fixture kept an outside annotation out of the instruction slot and denied drafts missing approval. | Evaluate real model and application behavior, including failure and fallback paths, with the deployed configuration. |
| Memory correction and erasure | SQLite withheld a tombstoned preference and denied stale artifact writes. Cleanup removed three local modeled copies. | Verify propagation latency, backups, external stores, and restoration before stating full removal. |
| Output and trace minimization | The fixture contact stayed out of the serialized success and denial payloads and the local log projection. | Inspect actual collectors, exception paths, and streams. |

Keep the test date and applicable versions with this record. A change to the provider, embedding generation, memory policy, role setup, or telemetry collector changes the relevant evidence scope. Rerun the affected acceptance cases and link the new results from the release record. Model evaluation, fixture assertions, and deployment controls each give different evidence.

## 8.13.13.2 Turn a limitation into a verifiable operating decision

Suppose cleanup in an external cache remains unverified. Guide can keep a current eligibility check on every protected cache hit and retain a scoped deletion-job record. Operations can then verify both how quickly readers are denied and how long the stored copies persist. A failing job can take the affected materialization out of serving until the failure is understood. Assign responsibility for restore procedures as well, so bringing up an older snapshot cannot quietly bypass the current authorization state.

Timing and shared resource use can expose information even when all tested response fields are correct. Some authorized users may copy what they have already seen. Model behavior with arbitrary future inputs cannot be established by a finite test suite. State which consequences are covered by independently enforced controls, and where a human decision or another measurement is still needed. Controls across these boundaries are only as current as the assumptions under which they were verified.

## 8.13.13.3 Try writing a release note

Replace “Guide forgets personal data everywhere” with a statement support can use when a user asks about their preference.

**Worked answer.** “After the authorized deletion commits, the serving path withholds the preference. Cleanup jobs remove registered derived copies. The completion record reports which stores have acknowledged removal, and restore must reapply deletion state before serving.” Add actual propagation and retention bounds only once they have been measured or established for the live system.

Guide’s answer can be accurate and still mishandle the material used to produce it. A boundary is dependable when the team can say who may cross it, how authority travels, and what happens as that authority changes.

## Sources

- NIST describes AI risk management across design, deployment, measurement, and ongoing use. [AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
- OWASP recommends describing scope and limitations when reporting defensive test results. [LLM Prompt Injection Prevention](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)
- OpenTelemetry explains the responsibilities and limits of data handling in telemetry pipelines. [Handling sensitive data](https://opentelemetry.io/docs/security/handling-sensitive-data/)

Verified on: 2026-12-29
