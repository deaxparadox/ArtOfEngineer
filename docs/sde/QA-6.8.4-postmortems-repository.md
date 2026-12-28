<a id="topic-6-8-4"></a>
# 6.8.4 Create a public postmortems repository with 4 entries

The four Guide drills passed, and the terminal buffer now contains their outcomes. Two traces show incomplete answers for different reasons. A reader who gets the summary “RAG failed twice” cannot recover that distinction. A good postmortem preserves enough of the evidence to show why the recovery worked and what should change next.

## 6.8.4.1 Give the reader a path from symptom to proof

A **postmortem** is a written account of an incident or exercise that records its impact, evidence, cause, recovery, and follow-up. Blameless writing describes the conditions that allowed the failure and the decisions available to responders. In the selection drill, the cause was a cutoff applied to a question requiring two facts. Name the setting, show `W9` among candidates, then show its absence from the model context. “The retrieval team made a mistake” supplies none of that evidence.

Start with what the caller observed and which requests or fixture runs were affected. Order the observations as a short timeline. Keep the baseline, change, and recovery evidence close together. State the first point at which the behavior diverged and any contributing condition that made it hard to detect. Put recovery and follow-up on separate lines of reasoning. Reverting a setting proves that one intervention recovered the fixture. A test or monitoring change can help catch the same pattern sooner.

## 6.8.4.2 Review the four reports as a portfolio

The [local repository starter](code/6.8.4/postmortems/README.md) is a self-contained reading bundle with four entries from the actual lab runs in [6.8.3](QA-6.8.3-break-things-in-the-exercise-environment.md#topic-6-8-3). It uses synthetic data and an identified local measurement. Follow-up roles and completion criteria are proposals for the exercise.

| Report | Evidence a reviewer should be able to reconstruct |
| --- | --- |
| [Slow policy lookup](code/6.8.4/postmortems/slow-policy-lookup.md) | A successful response, a slow child span, and a 50 ms bucket that does not increment |
| [Policy lookup unavailable](code/6.8.4/postmortems/policy-lookup-unavailable.md) | An error on the dependency span, one terminal failure, and recovery to 200 |
| [Approval passage lost during selection](code/6.8.4/postmortems/approval-passage-lost.md) | The approver passage appears in candidates and is removed before rendering |
| [Badge claim omitted during rendering](code/6.8.4/postmortems/badge-claim-omitted.md) | Both facts are available but only one claim reaches the output |

Review whether every proposed action has an owner and completion evidence. “Improve monitoring” is hard to finish. “Add a case that fails when either required fact is absent despite full authorized context” gives a reviewer a result to check. Preserve the distinction between a measured fixture result and an estimate of what might happen in deployment.

## 6.8.4.3 Prepare a clean public copy

The five Markdown files are the starting contents for a separate portfolio repository. Copy those files into a new directory so the publication does not inherit unrelated project history. Open the landing README and each report. Check links, impact claims, and continuity from the evidence to the actions. A public copy should contain only material approved for that audience, including any attachments and commit history. Replace private incident traces with authorized synthetic evidence and label it clearly.

On a host such as GitHub, create a repository under an account or organization authorized to own it. Import the reviewed files into that repository and choose public visibility when ready. Check the index and all four entries from a signed-out browser to verify what a public reader sees. The supplied starter exists locally, with contact details, credentials, and production data outside its scope.

## 6.8.4.4 Try it when the clearest evidence is private

A production incident has a useful internal trace, but its operation attributes include customer data. How would you preserve the reasoning in a public postmortem?

**Worked answer.** Retain the internal report for authorized readers. In the public write-up, use an approved synthetic example with the same stage relationships and identify which figures came from that exercise. Keep the causal test intact, such as the presence of the approver passage in candidates and its absence from final context. Remove private values, identifiers, and attachments so a reader can follow the diagnosis without access to the original trace. [6.8.5](QA-6.8.5-spoken-script-debug-a-slow-api.md#topic-6-8-5) turns one such investigation into a short spoken answer.

## Sources

- [Google SRE, Postmortem Culture](https://sre.google/sre-book/postmortem-culture/) explains how a blameless incident record supports learning.
- [Google SRE Workbook, Postmortem Practices](https://sre.google/workbook/postmortem-culture/) discusses concrete actions, measurable outcomes, owners, and impact evidence.
- [GitHub Docs, Adding Locally Hosted Code to GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) documents a clean local import and handling of sensitive files.
- [GitHub Docs, Setting Repository Visibility](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility) documents visibility options and consequences.

Verified on: 2026-12-28
