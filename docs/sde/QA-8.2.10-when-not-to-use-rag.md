<a id="topic-8-2-10"></a>
# 8.2.10 When not to use RAG

A contractor asks Guide, “When does my badge expire?” Guide searches the handbook and retrieves `C42`, the rule that a contractor badge lasts seven days after issuance. It can explain the rule and still leave the contractor without an answer. The person needs the expiry of one badge. The badge service has an issuance record tied to that person, and the handbook has no record of when it was issued. The extra search solved the wrong part of the task.

## 8.2.10.1 Start with the source that can settle the answer

The badge record is the **authoritative source** for that badge’s recorded expiry, meaning the system Acme designates to settle questions about that state. If the record contains an expiry, Guide can fetch it for the authenticated caller and format it in the site’s time zone. Suppose the authorized record gives `2026-12-21T15:00:00+05:30`. Guide can render “21 December 2026 at 3:00 p.m. Site A time” using the site’s configured time zone. Each displayed field comes from a named input. Search similarity contributes nothing to this lookup.

Some badge systems store issuance time and a rule version and let a domain service compute expiry. That service needs the exact rule and the organization’s definition of a day. Seven local calendar days and 168 elapsed hours can differ across a clock change. A known rule ID can be loaded directly. With the timestamp, rule version, and clock convention fixed, ordinary application code can compute the result deterministically. If one of those inputs is missing, Guide may explain the general rule and say it could not confirm the actual expiry. Treating the handbook as a substitute for issuance could send the contractor to a locked gate.

The same reasoning applies when a coordinator asks whether draft `D-41` is open after a disconnected stream. The draft service owns the state. An authorized lookup by draft ID can return its current status even if the earlier chat was interrupted. The [tool flow in 8.1.7](QA-8.1.7-function-and-tool-calling.md#topic-8-1-7) gives the application a place to validate the ID and scope. The [partial-stream drill in 6.10.2](QA-6.10.2-partial-stream-failure.md#topic-6-10-2) explains why a line from a streamed reply cannot serve as a commit receipt.

## 8.2.10.2 Use search for evidence the request has yet to identify

The contractor’s next question is, “Can you put this paragraph in simpler words?” The UI supplies the selected `C42` excerpt, and Guide already has permission to use it. The model can rewrite that text directly. Searching for similar language might also retrieve `E42`, the temporary-employee rule with a thirty-day duration. If the model pulls that duration into the rewrite, an avoidable lookup has turned a straightforward transformation into an evidence-selection problem. If the question instead asks who must sign off on a Saturday visit, and its source is unknown among many authorized manuals, retrieval has useful work to do. Guide can search the manuals and verify the date and applicability of the resulting passages as it did in [8.2.7](QA-8.2.7-query-rewriting.md#topic-8-2-7).

| What the caller needs | Where Guide gets the answer |
| --- | --- |
| Expiry or status for one known record | Authorized exact lookup, followed by formatting or a domain calculation when needed |
| A simpler version of a supplied excerpt | Direct use of the authorized excerpt |
| Applicable policy scattered across manuals | Scoped retrieval, then evidence-based generation |
| Permission to approve the visit | A decision from the application’s access-control service |

The last row matters even when Guide has `W10` in front of it. A sentence naming the site access manager explains the policy to the user. The trusted service checks whether this caller has the corresponding grant for this site and action, using current identity and state. Guide can help a caller understand the rule while the service still enforces it. This is the same separation used when a model proposes a draft tool call and the application decides whether the action is authorized.

## 8.2.10.3 Give each route its own way to fail

A **router** chooses which path handles the request. For a badge page with an authenticated record ID, the UI supplies a reliable signal for exact lookup. A free-text question like “Does it expire then?” may require Guide to ask which badge or date the user means. For “Who approves Saturday access and when does my badge expire?” Guide can use independent reads for the policy and the badge record, then assemble the supported results. Route by the evidence each part needs. A keyword like “badge” occurs on both paths.

A scoped search that finished with no eligible evidence, a timed-out search, and an unavailable badge service imply different internal outcomes. The first leaves the policy unconfirmed within the searched material. The second leaves the search incomplete. The third leaves live badge state unknown even if the policy section is available. Preserve those differences in the outcome log so a deadline problem isn’t diagnosed as weak retrieval. Keep outward messages within the caller’s access scope. An endpoint can use the same outward response for a missing record and a record the caller cannot access, when exposing the distinction would reveal private state.

Check the routes with paired cases that keep almost the same wording. Compare “When do contractor badges expire?” with “When does my badge expire?” and “Could you explain the paragraph I selected?” with “Where is that exception documented?” Label the required source, expected authorization outcome, and what the reply may claim. A **false skip** bypasses retrieval when essential policy evidence is elsewhere. An unnecessary search spends time and can introduce competing evidence into an answer that already had what it needed. Record both, along with task success, added search time, and unwanted disclosures. Replay dependency failures as well as healthy responses. The router should perform well precisely where its decision changes what Guide can substantiate.

## 8.2.10.4 Try it with one dependency down

Guide can retrieve the correct Saturday policy, but the badge service is unavailable. The user asks, “Who approves my visit, and will I still have an active badge when I arrive?” What can Guide return? How would you score it?

**Worked answer.** If site and date are established, state the supported approver with its dated citation. Say that the badge’s active status could not be checked. Do not infer it from the general seven-day rule, and do not infer that access is approved. Mark the policy part successful and the live-state part unavailable in the task ledger. A gate that reports the whole request as a success hides the same failure the caller will encounter on Saturday.

Retrieval earns its place when the answer depends on finding evidence across sources. Once the authoritative record is known, the shortest route to that record often gives Guide the clearest answer and the most useful failure signal.

## Sources

- Asai et al., 2024. Studies a model that retrieves on demand and evaluates retrieved material. [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection](https://arxiv.org/abs/2310.11511)
- Yoran et al., 2024. Evaluates cases in which irrelevant retrieved context harms question answering. [Making Retrieval-Augmented Language Models Robust to Irrelevant Context](https://proceedings.iclr.cc/paper_files/paper/2024/hash/8011b23e1dc3f57e1b6211ccad498919-Abstract-Conference.html)
- The August 2020 publication describes authorization before access to enterprise resources. [NIST SP 800-207, Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)
- Gives examples of exact API reads and application formatting, and explains how to measure end-to-end latency. [Latency optimization](https://developers.openai.com/api/docs/guides/latency-optimization#dont-default-to-an-llm)

Verified on: 2026-12-28
