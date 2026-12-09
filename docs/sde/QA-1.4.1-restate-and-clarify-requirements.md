<a id="topic-1-4-1"></a>

# 1.4.1 Restate the problem and clarify requirements

The interviewer asks, “Find two numbers that add to a target.” You recognize the problem and begin describing a hash map. A minute later, the interviewer asks why your answer returns values rather than positions, and why it uses the same occurrence twice. The algorithm you remembered may be correct for a different problem.

The first design task is to make the requested result precise. Restating a prompt in your own words exposes your interpretation; clarification resolves the differences that would change whether a solution is correct. This is useful in an interview and in a backend design discussion, where a confident implementation can otherwise conceal an unagreed contract.

**Scope:** only [study unit 1.4.1](README.md#topic-1-4-1). We develop restatement, targeted clarification, explicit assumptions, and a compact agreed problem contract. Choosing an approach, presenting its proof, and coding belong to the subsequent study units. Prerequisites are basic familiarity with inputs and outputs and the [1.2.2 two-sum examples](QA-1.2.2-hashing.md#topic-1-2-2); the solution algorithm is not needed here. Backend and GenAI terms needed for the later examples are defined as they arise. All interview conversations, quantities, and product requirements below are hypothetical.

**How to study this page:** pause before each proposed clarification and answer it yourself. Compare the behaviors each interpretation permits. This is a conceptual lesson with worked conversations and exercises; executable code is unnecessary for its learning objective. Employer guidance cited at the end supports the general practice of clarification, not the claim that every interviewer uses the same script or scoring rule.

## 1.4.1.1 Restate the outcome before naming a technique

A **requirement** is a condition the requested solution must satisfy. A **constraint** restricts the inputs, resources, or permitted operations. A **contract** collects enough of those conditions to distinguish an acceptable result from an unacceptable one. It need not be a legal document or a long specification.

For the two-sum prompt, “I will use a dictionary” is not a restatement. It names a possible implementation while leaving the result undefined. A better opening is:

> My understanding is that I receive a sequence and a target, and should identify two distinct input occurrences whose values sum to that target. Should I return their positions or the values themselves?

This sentence reveals the interpretation and asks about a difference that affects the output. “Distinct occurrences” means two separate positions; their values may be equal. Avoid treating that interpretation as already confirmed: the question invites correction.

Suppose the interviewer answers, “Return the positions, and use different positions.” Now you know what identity means. You still do not know whether to return one pair or every pair, or what to return when no pair exists. Ask those next, rather than burying them inside an implementation detail.

A useful restatement describes the transformation: given this kind of input, return this kind of result while preserving these agreed conditions. It should be short enough that the other person can correct it. Repeating the original wording verbatim offers little evidence that you noticed its ambiguities.

```text
prompt
  |
  v
candidate's interpretation
  |
  v
question exposing a meaningful difference
  |
  v
answer or explicitly stated assumption
  |
  v
compact contract to work against
```

The diagram is a feedback loop in practice: a correction can change your interpretation and trigger another question. It is not a requirement to complete a formal checklist before every small problem.

**Try it:** the prompt is “remove duplicates.” What is one question that changes the requested result?

**Answer:** ask whether to keep one occurrence of each value or remove every value that occurs more than once. On `[7,7,4]`, those interpretations produce `[7,4]` and `[4]`. Order preservation and mutation may also matter, but establish what “remove duplicates” means before choosing a data structure.

## 1.4.1.2 Use a small distinguishing input to expose ambiguity

A **distinguishing example** is a small input on which two plausible interpretations require different behavior. It is a tool for clarifying meaning, not yet an algorithm walkthrough. Choose an example that forces the disputed decision.

For “two numbers,” `[3,3]` with target six asks whether equal values at different positions are permitted. `[3]` with target six asks whether one occurrence may be reused. `[2,4,3,3]` with target six asks what happens when more than one valid pair exists.

| Unresolved question | Distinguishing input | Why the answer matters |
| --- | --- | --- |
| Positions or values? | `[10,3,7]`, target ten | Positions `(1,2)` differ from values `(3,7)` |
| Must occurrences differ? | `[3]`, target six | Reusing position zero would invent a pair |
| May values repeat? | `[3,3]`, target six | Two valid occurrences have the same value |
| One answer or all answers? | `[2,4,3,3]`, target six | `(0,1)` and `(2,3)` are both valid position pairs |
| What if no pair exists? | `[1,2]`, target nine | Failure needs a specified representation |

Do not ask whether negatives exist merely as a ritual. State the consequence when it is relevant: “Can values be negative? I want the input assumptions to cover the full numeric domain before assessing the approach.” Similarly, a sorted-input guarantee is useful only if it is actually part of the contract, not something inferred from one sorted example.

Questions become easier to answer when you show the fork. Instead of “How do duplicates work?”, say:

> For `[3,3]` and target six, is `(0,1)` a valid answer because those are separate occurrences?

This gives the interviewer a concrete proposition to accept or correct. It also prevents you from using one vague word, “duplicates,” to cover distinct questions about values, positions, and output multiplicity.

There is no need to invent every imaginable boundary before making progress. An empty input and a one-item input already distinguish the no-solution rule from any guarantee that a pair always exists. A discussion of exotic custom numeric classes is unnecessary when the interviewer has specified ordinary integers.

**Try it:** “Return the most frequent item” allows several values to tie. Give an input that forces a tie rule and two legitimate rules the interviewer might choose.

**Answer:** `[8,5,8,5]` ties eight and five at two occurrences each. The contract might require the first encountered tied value, yielding eight, or the smallest tied value, yielding five. “Any tied maximum is acceptable” is another possible contract. You cannot test for one exact answer until that choice is settled.

## 1.4.1.3 Turn the conversation into a working contract

Continue the hypothetical two-sum discussion:

> **Candidate:** Should I return any one valid pair, or all pairs?
>
> **Interviewer:** Any one is enough. Return `None` if none exists.
>
> **Candidate:** May the input contain repeated or negative integer values, and must I preserve its order?
>
> **Interviewer:** Yes to repeated and negative values. Do not modify the input.
>
> **Candidate:** What is the largest expected input, and may I use extra memory proportional to its length?
>
> **Interviewer:** Up to one hundred thousand entries; that extra memory is acceptable.

These are teaching choices for this example, not universal interview defaults. They lead to the following restatement:

> Given a finite sequence of integers and an integer target, I will return two different zero-based positions whose values sum to the target, or `None` when no pair exists. Equal values at separate positions are allowed, any valid pair is acceptable, and I will preserve the input. I will work with up to one hundred thousand entries and may use additional memory proportional to input length.

**Zero-based** means the first position is zero. **Proportional memory** means the permitted extra storage can grow in relation to the number of entries, rather than being limited to a fixed number of slots. The restatement names that allowance without selecting the particular representation yet.

Now the examples are acceptance evidence, meaning concrete observations that would satisfy or violate this contract:

| Input and target | Acceptable outcome | Unacceptable outcome |
| --- | --- | --- |
| `[3,3]`, six | Positions zero and one | Reusing position zero |
| `[3]`, six | `None` | A pair formed from the sole occurrence twice |
| `[2,4,3,3]`, six | Either distinct pair `(0,1)` or `(2,3)` | Requiring every pair despite the one-pair contract |
| `[-2,5,8]`, three | Positions zero and one | Rejecting negatives without a requirement |
| Empty input, any target | `None` | Accessing a nonexistent first entry |

If pair order has not been specified, do not silently claim that `(1,0)` is forbidden when `(0,1)` is valid. You can ask whether positions must be returned in increasing order, or state that you will normalize their order as an output convention. That convention must not change which two occurrences qualify.

The examples expose meaning; deciding how to find the pair efficiently comes next. Keep this opening phase focused enough that the interview still has time for the actual solution. A short agreement is more useful than a long inventory of questions whose answers change nothing.

## 1.4.1.4 Separate facts, assumptions, and open decisions

A requirement explicitly provided by the interviewer is different from an assumption you propose to make. An **assumption** fills a gap temporarily; it remains revisable. An **open decision** is a gap whose answer is still needed before a particular commitment can be justified.

| Status | Example | Appropriate wording |
| --- | --- | --- |
| Confirmed | Interviewer requires original positions | “The result contains original positions.” |
| Proposed assumption | Integer inputs were not specified | “I propose to use integers for this version.” |
| Open | No-solution behavior is unresolved | “Should no solution return `None` or raise an error?” |

Avoid compressing all three into “we agreed.” An unanswered question or silence does not become a confirmed requirement. In an interview, if the interviewer delegates a choice, make the choice explicit and explain its scope: “I will return `None` for an absent result in this version; that keeps absence distinct from a valid position pair.”

When a detail is unspecified but does not block the next reversible reasoning step, state a reasonable assumption and continue at the interviewer's direction. When it changes safety or a fundamental output requirement, surface the consequence before depending on it. For example, missing authorization scope in a document service is more consequential than the spelling of a response field.

A useful filter for a question is: could the answer change correctness, the admissible input, the resource bound, or failure behavior? If so, ask it near the point where it affects the work. If not, it can often wait. This is an author-recommended decision aid, not a researched scoring formula or a mandated employer checklist.

Requirements can also change mid-discussion. If “return one pair” becomes “return every pair,” say what changed and revise the contract before proceeding. The larger output may alter resource needs; retaining an earlier one-pair memory assumption would hide that dependency. Clarification is not limited to the first minute.

**Try it:** the interviewer says, “Choose sensible defaults.” You choose an empty list when no result exists. May you describe that return value as an interviewer-provided requirement?

**Answer:** no. It is a delegated design choice. State it as your convention, explain why it is unambiguous for that output type, and remain willing to revise it. Delegation gives room to decide; it does not change the origin of the decision.

## 1.4.1.5 Backend requirements include the observation boundary

Consider a hypothetical request: “Design a fast document lookup service.” A **service** here is software receiving requests from callers and returning document results. The prompt gives neither a measurable meaning for “fast” nor an answer to “which document version may be returned?” Choosing a cache immediately would leave both questions unresolved.

Start with the user-visible outcome:

> A caller supplies a document identifier and receives that document if permitted. Do callers need the latest accepted revision, or may they receive a slightly older revision for a defined interval?

This separates two possible contracts. If the response must reflect every completed update, returning an older revision is wrong even when quick. If bounded staleness is permitted, an older revision can be acceptable within that bound. **Staleness** means how far a result lags behind the required source state. Defining it requires a reference event, such as the source accepting a revision, rather than only a vague word like “recent.”

Next clarify identity and authority. A **tenant** is a customer or organization whose data must remain appropriately isolated from other customers. Is a document identifier globally unique, or only unique within its tenant? Which trusted identity establishes that the requester may read it? Those answers affect whether two requests that look similar are actually asking for the same authorized data.

Suppose the hypothetical interviewer establishes that identifiers are tenant-local, access must be checked, and a successful lookup must return the latest revision accepted before the request begins. This is a demanding requirement, not proof that a particular storage or caching technique can meet it. The restatement should preserve that distinction.

Now clarify performance with a concrete measurement question:

> Does “fast” refer to the complete document response or the first bytes, measured at the service or at the caller, and for which document sizes and load?

**Latency** is elapsed time from a defined start event to a defined completion event. **Offered load** is the request volume presented to the service over a stated interval, including requests it does not successfully serve. The workload description may also need a burst pattern and a mix of document sizes. A proposal might be “at least 95% of successful lookups finish within two seconds over each day, measured from service receipt to the last response byte, for documents up to 1,000,000 bytes at the agreed offered load.” Those numbers are illustrative targets to discuss, not measured results or promises that a design already meets them.

That proposal still needs a load value and a success definition. It also excludes failed lookups from its latency denominator. A service that fails most requests quickly could appear healthy under that measure alone, so success rate needs a separate requirement. Ask what fraction of eligible requests must succeed and how unknown identifiers, denied access, and dependency failures are classified. An **eligible request** must itself be defined, for example a well-formed authorized lookup for an existing document; otherwise the denominator can hide disagreement.

Google's SRE guidance distinguishes measured service indicators from desired objectives and emphasizes measurement conditions. We borrow that discipline without importing a whole reliability framework into this opening conversation. “Two seconds” becomes useful only when the start, finish, population, observation point, and load conditions are understood.

A compact resulting contract might be:

> Return the tenant-scoped document only to an authorized caller, reflecting the latest revision accepted before request receipt. We will distinguish absent documents, access denial, and dependency failure. The proposed latency target measures complete successful responses under agreed size and offered-load bounds; its numeric load and the separate success-rate target remain open.

This restatement makes progress while honestly preserving the two remaining gaps. It does not disguise them with “highly available and scalable.” If the interviewer wants a simplified version, revise the guarantees explicitly rather than quietly dropping them while choosing an architecture.

**Try it:** “The endpoint returns in two seconds” is satisfied when it sends an empty response header immediately but finishes the document a minute later. Which missing requirement allowed that interpretation?

**Answer:** the completion event was unspecified. A time-to-first-byte requirement measures when response data begins; a complete-response requirement measures when the full result has arrived at the chosen observation boundary. Neither metric can stand in for the other without agreement.

## 1.4.1.6 GenAI prompts need acceptance behavior, not only model names

Extend the hypothetical service: “Answer employees' questions using company documents.” **Generative AI**, abbreviated **GenAI**, produces outputs such as text from supplied inputs. The requested output is now an answer, not merely an existing document. Naming a model does not specify what makes that answer acceptable.

Restate the useful behavior first:

> An authenticated employee asks a question, and the service returns an answer supported by documents that employee is allowed to access. What should it do when those documents do not contain enough evidence?

An **abstention** is an explicit decision not to provide an unsupported answer. The product might require an “insufficient evidence” result, a follow-up question, or escalation to a person. Those are different observable behaviors. A blanket promise to “always answer correctly” supplies no rule for questions the authorized documents cannot answer.

Suppose the question asks, “What is my remaining leave balance?” but the permitted documents describe only the leave policy. The policy might explain how balances are calculated without containing this employee's actual balance. An answer that confidently invents a number is unacceptable under a document-supported contract. The clarification should determine whether the service may consult another authorized source or must abstain. This is a hypothetical acceptance example, not a claim about the measured behavior of a particular model.

Also define what citations mean. A **citation** is a reference identifying supporting material. Requiring a citation field to be nonempty does not establish that the referenced passage supports the answer or that the caller may access it. Ask whether answers must identify document revisions and supporting passages, and whether an unavailable or unauthorized source can be used at all. Do not infer permission merely because a retrieval component found a document.

Quality evaluation needs a stated task and a decision procedure. A proposed contract could distinguish answerable questions, insufficient-evidence questions, and access-restricted questions, with reviewers checking whether each response follows its required behavior and whether its cited material supports its factual claims. The acceptable error levels and representative evaluation set remain product decisions; an invented accuracy percentage without that setup is not a clarified requirement.

Streaming introduces another observation boundary. **Streaming** sends output incrementally rather than waiting for a complete response. Time until the first displayed text can differ greatly from time until the full answer and its citations are available. Clarify which experience matters, whether partial output may be shown before checks finish, and how an interrupted response should be represented. Do not start promising an exact latency merely because a stream can begin early.

A useful scoped restatement is:

> For this version, answer questions from an agreed set of tenant-scoped documents the employee may access. Responses must identify supporting material; when evidence is insufficient, return an explicit insufficient-evidence result. Personal balances are outside scope unless an authorized balance source is added. We still need agreement on evaluation cases, acceptable quality, update freshness, and whether the latency target covers first output or the completed answer.

This contract makes the authorization, evidence, and uncertainty boundaries visible without choosing a retrieval system or a model provider. If an answer requires a tool that modifies an external system, clarify the permitted actions and approval boundary separately; permission to answer a question is not automatically permission to execute a change.

## 1.4.1.7 Keep clarification selective and collaborative

Microsoft's public technical-interview guidance explicitly asks candidates to clarify ambiguities and form a plan before implementation. Amazon's public SDE II preparation guidance encourages questions that complete and validate a system design. These are first-party examples of the practice, not evidence that every interview has the same duration, format, or expectations.

In a short interview, ask the highest-impact questions first. Begin with the requested outcome, identity of returned objects, and failure representation; then resolve the constraints that materially affect the solution. Use the prompt's existing facts instead of asking the interviewer to repeat them. If the answer to a question is already explicit, acknowledge it and move forward.

Explain a question's purpose when the consequence is not obvious: “I am asking whether the input can be reordered because the return values are original positions.” That makes clarification part of shared problem solving. Avoid presenting a catalogue of every term you know or repeatedly asking for permission to take routine reasoning steps.

You have enough of a working contract when you can state what result is required, what input assumptions and major resource limits apply, how a meaningful failure is represented, and which unresolved details you are temporarily setting aside. This is a stopping rule for progress, not a guarantee that no later question will arise. The next lesson will use that contract to work through examples and choose an approach.

**Independent exercise:** an interviewer says, “Find the top three documents for a question.” Write a brief restatement with two targeted clarification questions. Identify one assumption you may propose and one unresolved choice that should not be silently decided. Do not choose an algorithm.

**One possible solution:**

> I understand that the input is a question and a collection of eligible documents, and the output is up to three document identifiers ordered by the agreed relevance measure. Is relevance supplied as a score, or must this component produce it? Must eligibility already incorporate the caller's access permissions, or is this component responsible for enforcing them?

A possible proposed assumption is that fewer than three eligible documents means returning all eligible results rather than fabricating placeholders. It must be stated because the prompt said “three.” An unresolved tie rule can affect which identifiers are acceptable at the cutoff; ask whether tied documents need deterministic ordering, any tied choice is allowed, or all cutoff ties must be returned. Producing all ties can exceed three, so that choice cannot be hidden inside a top-three implementation.

Another valid answer might prioritize whether the documents arrive as a stream and whether scores can change. Judge a clarification by the ambiguity it resolves and the consequence of getting it wrong, not by whether it matches this sample wording.

## Closing thought

A useful restatement is the first compact model of the problem you intend to solve. Clarify the differences that can invalidate that model, label the assumptions that remain, and carry the resulting contract into the next decision.

## Sources

- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), current guidance checked on the verification date, Problem solving section. Supports asking clarifying questions about ambiguity and developing a plan before implementation; no universal interview script is inferred.
- Amazon Jobs, [SDE II Interview Prep](https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii), current guidance checked on the verification date, System design section. Supports asking questions to complete and validate a design. Company-specific interview logistics are outside this lesson's claims.
- Chris Jones, John Wilkes, and Niall Murphy with Cody Smith, [Google SRE: Service Level Objectives](https://sre.google/sre-book/service-level-objectives/), Service Level Terminology and Standardize Indicators sections. Supports separating measured indicators from desired targets and stating measurement populations, boundaries, and conditions. All numeric service targets and interview dialogues on this page are author-created hypothetical examples.

Verification: the numerical two-sum, duplicate-removal, and frequency-tie examples were cross-checked programmatically. Worked contracts were checked for consistency between inputs, required outputs, failure behavior, and explicitly unresolved choices. All three primary-source URLs returned HTTP 200 and their relevant guidance was inspected. Relative links, roadmap numbering, ASCII diagram widths, and whitespace passed checks. All nineteen QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. This conceptual lesson introduces no runnable implementation; no application, performance benchmark, model evaluation, or interview outcome was tested. The service targets, dialogues, and GenAI acceptance examples are hypothetical requirements, not measured results.

Verified on: 2026-12-09
