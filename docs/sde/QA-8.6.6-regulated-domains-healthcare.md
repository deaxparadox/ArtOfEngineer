<a id="topic-8-6-6"></a>
# 8.6.6 Regulated domains such as healthcare (concept)

A US clinic considers a Guide-style assistant for scheduling follow-ups. A patient asks, “Is there a slot next Tuesday?” The scheduler can answer using a booking reference, a permitted visit type, and available appointments. An integration that forwards the entire chart could answer the same question. Now consider what happens if that input is retained by a provider, copied to a support trace, or shown in a different appointment thread. The useful task is small. The information flow created by the convenience integration is much larger.

## 8.6.6.1 Start with the intended use and the boundary of the task

This hypothetical deployment supports scheduling and general administrative information. The appointment system owns slots and booking state. A qualified clinical workflow owns decisions that affect care. If a patient asks whether it is medically safe to postpone a follow-up, Guide should send that question through the clinic's authorized process. It can preserve the question and record that it was referred. A model-written statement granting permission to delay would go beyond the scheduling task.

**Protected health information** (PHI) is individually identifiable health information protected under the specific US Health Insurance Portability and Accountability Act framework, known as **HIPAA**, when the applicable entity and circumstances fall within that framework. **Electronic PHI** (ePHI) is PHI in electronic form. An appointment record can be sensitive without a diagnosis if it links an identifiable person to healthcare. Determine the actual scope with the organization's privacy, security, and clinical teams. A hypothetical US clinic illustrates one regime. Requirements for another jurisdiction or another intended use need their own assessment.

The [data minimization pattern in 8.6.3](QA-8.6.3-personally-identifiable-information.md#topic-8-6-3) applies to the design of this scheduler. HIPAA's **minimum necessary** standard is a specific US requirement for covered uses, disclosures, and requests to which it applies. The US Department of Health and Human Services (HHS) lists exceptions, including disclosures to or requests by healthcare providers for treatment purposes. Determine which rules apply to the clinic's actual use. A scheduling application can still choose a narrow projection for its operational purpose even when a different treatment workflow needs more information.

## 8.6.6.2 Follow the appointment from request to retained record

```text
Authenticated patient or staff -> scoped scheduler
   -> authorized slot and booking state -> response

Clinical question -> clinic-approved review or contact
Administrative events -> restricted audit record
```

The policy for the scheduling path defines who can view another person's appointment, what a permitted staff role can change, and how delegation is verified. Only the resolved booking facts enter the answer. A confirmation should follow authoritative scheduler state. A booking request sent just before a timeout needs status reconciliation as in [8.3.11](QA-8.3.11-fallback.md#topic-8-3-11). If the schedule or identity system is unavailable, use the clinic's defined failure or handoff route. An agent can help explain that a booking is unconfirmed without inventing a confirmation or advising on care.

HHS describes administrative, physical, and technical safeguards for ePHI under the HIPAA Security Rule. For cloud service providers that are business associates in the relevant ePHI workflow, HHS describes the requirement for a HIPAA-compliant **business associate agreement** (BAA). The actual permitted products, configurations, data paths, and subprocessors matter. Trace model requests, tool results, prompt logs, retention, backups, evaluation extracts, and incident access. Configure access, encryption and authorized service identities, auditability, retention, and incident response across the participating systems. A shortened prompt does not address an excessive tool credential or a trace copied to an unauthorized system.

Regulated de-identification is a separate determination. HHS describes **Safe Harbor** and **Expert Determination** methods for meeting the HIPAA Privacy Rule's de-identification standard. Stripping a name from a chart extract is insufficient to infer that the extract meets that standard. For labs and most evaluations, use deliberately synthetic data, then decide independently how to handle cases that require access to real records.

## 8.6.6.3 Decide what evidence would support a release

For the booking workflow, test that patients cannot cross case boundaries, that the assistant reads the current booking record, and that a lost acknowledgment does not trigger duplicate appointments. For the escalation path, review examples where a question begins as scheduling and turns into an issue that the intended workflow must refer to staff. Verify who receives the handoff and what context they legitimately need. Default success metrics such as fluent answers or fewer staff contacts can hide bad referrals or dropped requests.

Keep a versioned record of the deployed routes, tool grants, prompts, provider configuration, test evidence, release owner, and rollback path. If incidents require evidence, design a restricted audit trail with enough identity, workflow and reference information to reconstruct what happened. Keep broad access to full prompts out of routine observability. The designated clinic teams should be able to inspect exceptions and decide whether a release, data path, or use case crosses the approved boundary.

## 8.6.6.4 Try it during a provider outage

The approved model provider is unavailable. A general-purpose backup is technically compatible, and the team considers sending complete appointment records there. What can the scheduler still do?

**Worked answer.** Use an authorized deterministic path for confirmed scheduling facts if one is available, or hand the unresolved request to clinic staff. Check whether the backup is approved for this specific data flow and configured use before sending any data. Reachability, transport security, and API compatibility each answer a narrower question than approval for the flow. This same principle applies in payments, where compatibility with a tool is only one condition for permission to spend.

## Sources

- Explains HIPAA's minimum necessary requirement and the circumstances where it does not apply. [HHS, Privacy Rule: Minimum Necessary](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/minimum-necessary-requirement/index.html)
- Describes safeguards for electronic protected health information. [HHS, Summary of the HIPAA Security Rule](https://www.hhs.gov/hipaa/for-professionals/security/laws-regulations/index.html)
- Describes business associate obligations for covered cloud data flows. [HHS, Guidance on HIPAA and Cloud Computing](https://www.hhs.gov/hipaa/for-professionals/special-topics/health-information-technology/cloud-computing/index.html)
- Explains Safe Harbor and Expert Determination under the HIPAA Privacy Rule. [HHS, Guidance Regarding Methods for De-identification of Protected Health Information](https://www.hhs.gov/hipaa/for-professionals/special-topics/de-identification/index.html)

Verified on: 2026-12-28
