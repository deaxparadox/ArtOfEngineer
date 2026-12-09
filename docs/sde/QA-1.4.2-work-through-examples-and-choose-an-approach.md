<a id="topic-1-4-2"></a>

# 1.4.2 Work through examples and choose an approach

The requirements are settled. You must return two different original positions whose integer values sum to a target, preserve the input, and return `None` if no pair exists. You recognize several familiar tools: nested loops, sorting, two pointers, and a dictionary. Naming all four does not explain which one deserves the next ten minutes.

A worked example can do more than illustrate the answer. It can expose repeated work, reveal the information a faster method must retain, and disqualify an attractive method whose assumptions do not hold. This lesson develops that discovery process and turns it into a concise approach decision an interviewer can assess.

**Scope:** only [study unit 1.4.2](README.md#topic-1-4-2): selecting informative examples, tracing a baseline, deriving a candidate approach, checking alternatives against constraints, and communicating the choice. Formal correctness arguments and detailed complexity explanations belong to 1.4.3; coding and implementation tests belong to 1.4.4. Some cost estimates and counterexamples are necessary here because they affect the choice itself.

**Prerequisites:** [1.4.1 Restate and clarify requirements](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1), [1.2.2 Hashing](QA-1.2.2-hashing.md#topic-1-2-2), [1.2.1 Two pointers](QA-1.2.1-arrays-and-strings.md#topic-1-2-1), and [1.2.8 Top-K](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8). We use those mechanisms instead of presenting their implementations again. All conversations, workload sizes, and document scores are hypothetical. Operation estimates assume bounded-cost integer arithmetic, comparisons, and hashing unless qualified.

**Study method:** pause at each trace and predict the next state before reading it. This is an interview-reasoning lesson, not another implementation chapter; no runnable code is required. The aim is to reconstruct why an approach follows from a problem's constraints rather than attach a memorized pattern name to a familiar prompt.

## 1.4.2.1 Choose an example that makes the decision visible

Continue the contract from 1.4.1: finite integer input, original zero-based positions, distinct occurrences, any one valid pair, no input mutation, and additional storage proportional to the input length permitted. Repeated and negative values are valid. The stated maximum is one hundred thousand entries. A zero-based position counts from zero for the first item.

Use `[8,1,6,4]` with target ten. The required pair is positions two and three because `6+4=10`. The successful pair appears late enough to expose unsuccessful work. A tiny input such as `[4,6]` gives the right answer immediately under many methods and tells us little about what each method must remember or discard.

One example should not carry every teaching responsibility. Keep a normal trace large enough to reveal movement, then add small examples that isolate a concern:

| Example | Expected behavior | What it isolates |
| --- | --- | --- |
| `[8,1,6,4]`, target ten | Return positions two and three | Search progression before success |
| `[3,3]`, target six | Use both positions | Equal values are distinct occurrences |
| `[3]`, target six | Return `None` | A position cannot pair with itself |
| `[-2,5,8]`, target three | Return positions zero and one | Negative values are legitimate |
| `[2,4,3,3]`, target six | Either valid position pair | Output contract allows more than one answer |

These examples are **diagnostic**: their purpose is to reveal a mechanism or expose a flaw. They do not prove correctness for every input and do not form a complete implementation test suite. Later study units develop those separate obligations.

When presenting one to an interviewer, say the expected result first: “For `[8,1,6,4]`, target ten, I expect positions two and three. I will trace how we discover them.” This makes a wrong state transition easier to notice than a narration that reveals its intended answer only at the end.

**Try it:** you want to distinguish “any one pair” from “every pair.” Why is `[3,3]` a weak example, and what small replacement helps?

**Answer:** `[3,3]` has only one unordered position pair, so both output contracts can produce the same result. `[2,4,3,3]` with target six has pairs `(0,1)` and `(2,3)`. It forces the question of whether the second solution must also be returned.

## 1.4.2.2 Establish a baseline you can explain completely

A **baseline** is a straightforward valid method against which a proposed improvement can be compared. For two-sum, examine every pair of distinct positions, counting each unordered pair once. Fix a first position `i`; compare it with each later position `j`. Return as soon as the sum matches.

Trace that method before dismissing it:

```text
values: [8,1,6,4]     target: 10

i   j   values examined   sum   decision
0   1   8 and 1           9     continue
0   2   8 and 6           14    continue
0   3   8 and 4           12    continue
1   2   1 and 6           7     continue
1   3   1 and 4           5     continue
2   3   6 and 4           10    return (2,3)
```

The `j>i` restriction prevents self-pairing and avoids comparing both `(i,j)` and `(j,i)`. If all candidates are exhausted, the method returns `None`. It preserves the input and requires only a fixed number of position variables beyond its returned pair. This is a credible solution to the contract, even though its worst-case work may be unattractive.

For `n` entries, an unsuccessful search examines `n*(n-1)/2` pairs. At the illustrative bound of one hundred thousand entries, that is 4,999,950,000 candidate pairs. This is a derived operation count, not a timing measurement. It explains why quadratic work is an unsuitable default direction for that scale; it does not establish a particular runtime on a particular machine.

The baseline has taught us where effort repeats. Every new value is compared individually with many other values, although the question for that new value is just whether one particular partner exists. For the value six, the required partner is four; comparing six with unrelated values merely establishes that they are not four.

A baseline is useful even when you do not implement it. It states what a valid answer would mean, supplies a small-input reference later, and identifies the work the next representation should avoid. Do not spend the whole interview elaborating it once its limitation is clear. Explain the decisive limitation and move to the improvement it motivates.

## 1.4.2.3 Derive the remembered information from the next question

For a current value `x` and target `t`, the needed partner is `t-x`, called its **complement** here. We can process positions from left to right and ask whether that complement appeared earlier. The past no longer needs to be rescanned if it can answer that lookup directly.

First ask what the result requires. A set of prior values can answer whether a complement exists, but it does not retain the original position needed for the return value. A mapping from value to one earlier position preserves both membership and a usable answer location. Because any one pair is acceptable, we do not yet need all positions for every repeated value.

Trace the mapping before compressing the idea into “use hashing”:

```text
j   x   need   earlier value -> position   action
0   8   2      {}                          remember 8:0
1   1   9      {8:0}                       remember 1:1
2   6   4      {8:0, 1:1}                  remember 6:2
3   4   6      {8:0, 1:1, 6:2}             return (2,3)
```

The mapping contains only positions earlier than `j`. On the final row, looking up six returns position two, and the current position is three. The input sequence remains untouched. We stop after finding one pair because that is the agreed output, not because later pairs are impossible.

Order the two actions carefully: **look up the complement before recording the current occurrence**. On `[3]` with target six, the earlier map is empty, so there is no match. Recording position zero first would make the current three appear to be its own earlier partner. On `[3,3]`, the first position is recorded only after its unsuccessful lookup; the second position then finds it and returns `(0,1)`.

This sequence answers a narrower design question than a full correctness proof: what must already be true about retained state for the next action to make sense? That check often exposes an implementation hazard before code exists. The formal argument for covering all valid pairs belongs to the following lesson.

For ordinary well-distributed hashes and bounded-cost key operations, this direction uses expected/amortized linear dictionary work and up to linear extra entries. The qualifiers matter: a dictionary does not supply worst-case constant lookup for arbitrary collision-heavy keys. Large integer operations can also cost more than the bounded-cost model assumes. The implementation chapter on hashing discusses those limits; here they are part of an honest selection rationale.

A concise transition in the interview could be:

> Each new value needs one complement lookup against earlier values. I will map prior values to original positions and perform the lookup before insertion so the current occurrence cannot match itself. The input remains unchanged, and the allowed proportional memory makes this trade-off reasonable.

That explanation identifies the problem property, the retained information, the key operation order, and the relevant constraint. It is stronger evidence of reasoning than simply announcing a remembered complexity class.

**Try it:** the output changes from one pair of positions to the number of position pairs. Is one earlier position per value still enough?

**Answer:** no. In `[3,3,3]` with target six there are three unordered position pairs. One earlier position loses multiplicity. A frequency map can retain how many earlier complements exist; an all-position-pairs output instead needs enough earlier positions to emit each requested pair. The necessary summary follows from the output question, not just from the numeric input.

## 1.4.2.4 Compare alternatives by their obligations

Sorting is a plausible alternative. With values in order, a two-pointer method can discard candidates based on how moving a boundary changes the sum. But original positions are still required, and the caller's input must remain unchanged. A sorted working copy of `(value, original_position)` records can preserve both obligations; sorting only the bare values and returning their new indices cannot.

| Candidate | Preserves the contract how? | Main cost or condition |
| --- | --- | --- |
| Enumerate all distinct pairs | Compare original positions directly | Quadratic worst-case candidate count |
| Sort indexed records, then use two pointers | Retain original positions in copied records | O(`n log(n+1)`) sorting; O(`n`) working records |
| Map earlier values to positions | Retain an original position per remembered value | Expected/amortized O(`n`) work; O(`n`) entries |

Costs refer to the described versions, not every possible specialized algorithm. The sorted-copy version is viable; it is not invalid merely because another direction has a better expected asymptotic bound. Conversely, calling it “constant extra space” would omit the indexed copy required by this version's identity and mutation contract.

Two pointers on the **unsorted** input have no such ordered-discard justification. On `[8,1,6,4]`, starting with the leftmost and rightmost values gives twelve. A rule that reduces the right boundary because the sum is too large next sees fourteen, then nine, and stops when the boundaries meet. It has discarded the actual pair six and four. The familiar movement rule depends on sorted order; seeing two numbers at a boundary does not establish that prerequisite.

In an interview, compare only alternatives that illuminate the choice. There is little value in listing graph search, dynamic programming, and heaps for this problem without identifying a concrete role for them. A short comparison of the credible baseline, sorting, and lookup approaches is enough to explain this decision.

The decision remains conditional. If memory becomes tightly restricted, or the input is already sorted and the required output changes, revisit the comparison. If the maximum length were tiny, the baseline might be the clearest adequate choice. A practical approach is chosen under stated constraints; it is not a permanent ranking of techniques for every version of the problem.

## 1.4.2.5 A changed output can change the limiting cost

Suppose the interviewer now requires **every pair of original positions**. With `[0,0,0,0]` and target zero, every two distinct positions form an answer: six pairs. For `n` zeros, the output itself contains `n*(n-1)/2` pairs.

The earlier one-pair mapping is no longer an adequate representation. Remembering only one occurrence per value loses other required pairings. More importantly, even a perfect lookup scheme cannot emit a quadratic number of pairs in linear total time. The output contract supplies a lower bound: at least enough work to produce all requested outputs.

This is why the answer “hash maps are linear” is incomplete. The data structure's lookup behavior does not bound an algorithm that must enumerate many matches. An approach can be described as **output-sensitive** when its work explicitly accounts for how much output it produces, rather than expressing everything only in input length. Choosing such a direction requires saying whether results may be streamed incrementally or must all be retained before return.

For a count-only contract, `[0,0,0,0]` still produces the number six, but the result is one integer rather than six position pairs. Retaining frequencies can summarize multiplicity without emitting each pair. Those are different problems even though their input and sum condition are identical.

When a requirement changes, revisit three connected choices: what past information survives, when processing may stop, and how much output must exist. The original algorithm lessons provide the implementations; this interview skill is recognizing that the old justification no longer fits.

**Try it:** the interviewer changes “return one pair” to “report whether a pair exists.” What information may be removed, and what must still remain true about operation order?

**Answer:** original positions no longer need to be returned, so a set of earlier values can be enough. Lookup must still precede recording the current occurrence if two distinct occurrences are required. Removing output identity does not remove the self-pairing restriction.

## 1.4.2.6 Transfer the reasoning to a backend ranking decision

A hypothetical document endpoint receives a finite stream of candidates with supplied integer relevance scores. A **relevance score** here is an already computed ordering value, not a promise about a model's quality. The agreed result is up to three eligible document identifiers in descending score order, with earlier arrival breaking ties. The caller may stop reading input only after it can justify that no unseen candidate changes the answer.

Start with a clear baseline: determine eligibility, retain eligible candidates, sort them by the full result key, and take the first three. This is an exact solution over the supplied candidates. It stores all eligible candidates and maintains their entire order even though only three results are requested.

Now ask what the next candidate needs to know. If three candidates are already retained with scores nine, nine, and seven, an incoming score three needs comparison only with the weakest retained candidate, seven. It cannot improve the answer. A score eight can replace the weakest. This is the boundary maintained by the [1.2.8 top-K heap](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8): keep only the strongest candidates seen so far, with the weakest retained one accessible for the next decision.

That motivates a heap when the input is long and the requested count is small. For a general positive requested count `k`, the bounded-heap approach uses O(`k`) retained records and O(`n log(k+1) + k log(k+1)`) selection-and-result-ordering work over `n` candidates, under bounded-cost comparisons and eligibility checks. The result itself still needs ordering; the heap is not automatically a fully sorted answer. For a fixed count of three, this uses a fixed number of retained candidate records as the input grows. Input retrieval, scoring, and access-check costs are separate from the heap's work.

Full sorting remains reasonable for a small collection already in memory, or when later work needs the complete ranking. A heap is a direction supported by the small output requirement, not a reflexive response to the word “top.” If only one result is needed, a running best candidate is simpler. If scores can change after admission, the fixed-score comparison no longer describes the whole task.

### Eligibility must precede irreversible pruning

Suppose the input is:

| Document | Score | Caller may access it? |
| --- | --- | --- |
| A | 100 | No |
| B | 99 | No |
| C | 98 | Yes |
| D | 97 | Yes |
| E | 96 | Yes |

Taking the global top three first gives `A,B,C`. Filtering those results afterward leaves only `C`. But the correct eligible top three is `C,D,E`. Pruning before applying the contract's eligibility condition discarded candidates needed to complete the answer.

A compatible direction checks eligibility before a candidate can displace an eligible retained entry, or obtains equivalent eligibility-filtered input from a trusted upstream boundary. This is a requirement on the whole selection path, not proof that an arbitrary search provider enforces authorization correctly. For private data, also consider whether a rejected document was exposed to another processing stage before the final output filter.

If candidates were produced by an earlier approximate search, exact heap selection is exact only over that supplied candidate set. It cannot establish that omitted documents were worse. **Approximate** means the earlier stage does not promise to return every candidate needed for the exact global result under the desired ranking. Clarify whether the contract accepts that limitation before calling the endpoint globally exact.

For a GenAI service, generating scores or candidate passages can dominate costs the selection structure does not address. **GenAI**, generative artificial intelligence, produces outputs such as text; selecting passages supplied to a generation stage is only one part of that workflow. A heap's memory bound says nothing by itself about model context size, answer support, or which documents a user may read. Keep the choice connected to the component's actual responsibility.

**Try it:** the source is an infinite stream with no upper bound on future scores. Can the component return its final exact top three after observing a finite prefix?

**Answer:** generally no. A later candidate could exceed every score seen so far. It can maintain the top three **so far**, or return a final result under an agreed stopping rule or a trustworthy bound on unseen candidates. A streaming representation does not create evidence that unseen input cannot change the answer.

## 1.4.2.7 State the choice as a chain of reasons

A good approach proposal connects the problem's requirements to the operations it needs. Avoid reporting only a pattern label or presenting many alternatives without a decision. For the original two-sum contract, the chain is:

```text
one pair of original positions required
                 |
                 v
each new value needs one earlier complement
                 |
                 v
retain value -> earlier position
                 |
                 v
lookup before insertion; stop on the first match
```

Each arrow expresses a reason. The output needs positions, so membership alone is insufficient. The complement asks about prior values, so remembered lookup avoids repeated comparisons. Distinct occurrences require lookup before current insertion. Any one pair permits early stopping. Change one requirement and one or more arrows may change.

A short hypothetical proposal might be:

> The pair scan is a valid baseline but may examine nearly five billion pairs at the stated bound. For each new value I only need to find its complement among earlier values, so I will retain an earlier original position per value. I will look up before insertion to avoid using the current position twice. This uses the allowed proportional memory and gives expected/amortized linear lookup work under the usual hashing assumptions. I will return when a pair is found and return `None` after the scan otherwise.

This is an approach explanation, not a full proof or a runtime benchmark. It exposes enough state and ordering for the next discussion to challenge it. If the interviewer points out a missing constraint, revise the reason chain rather than defending the technique by name.

Microsoft's public interview guidance emphasizes planning before implementation and knowing data-structure trade-offs. Amazon's public SDE II guidance includes practicality and efficiency among its system-design objectives. These support a reasoned comparison, not a universal requirement to use this exact presentation or to discuss a fixed number of alternatives.

Do not keep searching for an abstractly perfect method after you have an adequate justified direction. State the choice, its essential assumption, and the limitation that matters; then move to correctness and implementation at the interviewer's pace. If a critical question remains unanswered, mark it explicitly rather than embedding it as a silent precondition.

**Independent exercise:** you must process up to one hundred thousand integer records without modifying them and return whether **any** value repeats. Consider a pair scan, a sorted copy with adjacent comparison, and a set of previously seen values. Choose an initial approach, name one example that exposes its update order or stopping condition, and state one changed constraint that could make another approach preferable. Do not write code.

**One possible solution:** a set is a reasonable initial choice when proportional extra memory is permitted. For each record, check whether its value was seen; if so, return true, otherwise remember it. On `[4,9,4]`, the set evolves from empty to `{4}` to `{4,9}`, then the final four produces the first repeat and allows immediate stopping. On `[4]`, inserting before a naive membership check would falsely identify the new entry as an earlier repeat, so distinguish past state from the current value. If no repeat appears, return false after the input ends.

This direction has expected/amortized linear set work under ordinary hashing assumptions. A sorted copy is another viable direction with a sorting cost and linear extra storage for the copied values. If records are already sorted, adjacent comparison can avoid storing a set. If hashing behavior is a concern, a comparison-based approach may have more predictable work under its own comparison assumptions. A pair scan remains simple for a tiny input but is a poor default at the stated large bound. An extremely tight memory constraint does not automatically validate the copied-sort version, because that copy also consumes proportional storage.

## Closing thought

An informative example shows what the next decision must know and what work the baseline repeats. Choose a representation that supplies that information under the agreed constraints, then explain the chain of reasons so the next step can test it.

## Sources

- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), current guidance checked on the verification date, Problem solving and Data structures sections. Supports planning before implementation and explaining data-structure trade-offs; no universal interview script is inferred.
- Amazon Jobs, [SDE II Interview Prep](https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii), current guidance checked on the verification date, System design objectives. Supports assessing practicality and efficiency. The candidate dialogues and selection workflow on this page are author-developed teaching examples.
- Python 3.13 documentation, [Built-in Types: Mapping Types, `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), and [Sorting Techniques](https://docs.python.org/3.13/howto/sorting.html). Support key-to-value lookup, retained mapping values, key-based sorting, and the distinction between in-place sorting and creating a sorted list. Hashing cost qualifications and algorithm derivations also build on the linked prerequisite lessons.
- Python 3.13 documentation, [`heapq`: `nlargest` and selection guidance](https://docs.python.org/3.13/library/heapq.html#heapq.nlargest). Supports the relationship between top-K selection and full sorting, with selection particularly relevant when the requested count is small. The custom bounded-heap cost model and mechanism are taught in 1.2.8; no benchmark comparison is claimed here.

Verification: the pair-scan trace, complement-map states, unsorted two-pointer counterexample, pair-count arithmetic, duplicate and negative-value cases, and eligibility-before-selection example were cross-checked programmatically on CPython 3.13.11. Approach comparisons were checked against the stated identity, mutation, memory, ordering, and output requirements. All five primary-source URLs returned HTTP 200; relevant guidance and documentation were inspected, and documentation fragment anchors were checked. Relative links, roadmap numbering, ASCII diagram widths, and whitespace passed checks. All twenty QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. This conceptual lesson introduces no runnable implementation; no runtime benchmark, remote service, model-quality evaluation, or interview outcome was tested. Workload quantities and document scores are hypothetical, and derived operation counts are not measured timings.

Verified on: 2026-12-09
