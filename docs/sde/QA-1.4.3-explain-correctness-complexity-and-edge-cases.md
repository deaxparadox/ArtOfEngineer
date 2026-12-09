<a id="topic-1-4-3"></a>

# 1.4.3 Explain correctness, complexity, and edge cases

You have chosen a dictionary-based two-sum approach and traced a successful example. The interviewer asks, “Why can it not miss an answer?” Repeating the same example does not answer that question. Neither does saying that the method is linear: a fast algorithm can still return the wrong pair.

A convincing explanation connects the meaning of retained state to every possible result, accounts for the work performed on that state, and identifies where the reasoning could fail. Correctness, complexity, and edge cases are related obligations. Treating them as three memorized speeches hides the connections that make them useful.

**Scope:** only [study unit 1.4.3](README.md#topic-1-4-3): a correctness argument, honest time and space accounting, and edge cases derived from the argument. We continue the choice made in [1.4.2](QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2); coding and implementation testing remain in 1.4.4. Prerequisites are [1.4.1 The agreed contract](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1), [1.1.1 Complexity models](QA-1.1-foundations.md#topic-1-1-1), and [1.1.2 Amortized work](QA-1.1-foundations.md#topic-1-1-2). The top-K extension also draws on [1.2.8](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8).

**Study method:** follow the concrete states before using the general statements. This is a conceptual interview lesson, so its algorithm outlines are explanatory pseudocode rather than a new runnable implementation. Numerical examples and interview statements are hypothetical. Runtime claims specify their cost model; they are not measured latency results. Formal reasoning applies only while the input and stated operation contracts remain stable.

## 1.4.3.1 Separate a successful trace from a general guarantee

The contract asks for any pair of distinct original positions whose integer values sum to the target, or `None` when no such pair exists. The input is finite and unchanged during the scan. Repeated and negative values are allowed, and additional memory proportional to input length is permitted.

The selected approach scans left to right. Before recording the current occurrence, it searches a mapping of earlier values to original positions for the needed complement. For this explanation, preserve the first earlier position for each value; keeping another earlier position could also meet the any-pair contract, but the state rule must be explicit.

The outline is:

```text
start with an empty value-to-position map
for each original position j and value x:
    need = target - x
    if need is already in the map:
        return (remembered position for need, j)
    if x is not already in the map:
        remember x at position j
return None
```

Trace the smallest repeated-value success, `[3,3]` with target six:

```text
j   current   earlier map   needed   decision
0   3         {}            3        remember 3 at 0
1   3         {3:0}         3        return (0,1)
```

Position zero is in the past when position one checks the map. The equal values are legitimate because their positions differ. A single `[3]` never has an earlier partner: its unsuccessful lookup happens before insertion, and the scan then ends.

These observations suggest what must hold about the map. They do not establish the result for every sequence length or value arrangement. The next step is to state a relationship that remains true as the scan advances.

A **soundness** argument shows that any returned pair is valid. A **completeness** argument shows that a valid pair cannot be overlooked. **Termination** shows that the computation finishes under the input assumptions. For this contract, we need all three: returning an invalid pair is wrong, returning `None` when a pair exists is wrong, and searching forever is also wrong.

**Try it:** a routine correctly returns `(0,1)` for `[3,3]` but returns `None` for every other input. Which obligation does that successful example fail to establish?

**Answer:** completeness. It misses valid pairs such as `[4,6]` with target ten. A collection of valid returned answers says nothing by itself about the valid answers the routine fails to find.

## 1.4.3.2 State what is true at the decision boundary

A **loop invariant** is a statement that holds at a specified boundary of every loop iteration. Choose the boundary precisely: here it is immediately before examining position `j`, before the current value is inserted.

At that point:

1. The map contains exactly the distinct values appearing at positions before `j`.
2. Each mapped position is an earlier original position holding its mapped value; in this version it is the first such position.
3. If the scan has reached this point without returning, no valid pair lies entirely in the processed prefix.

A **prefix** is the part of the sequence before the current position. The word “exactly” in the first clause matters. Saying only “every stored value appeared earlier” would allow a map that silently forgot some earlier values, which could make the algorithm miss a pair.

For `[8,1,6,4]` and target ten, immediately before position three, the map is `{8:0, 1:1, 6:2}`. Every distinct earlier value is represented. Each stored position is earlier than three and has the indicated value. None of the pairs among `8,1,6` sums to ten. The current value four can now be compared with that summarized past.

```text
processed positions           current       future
[8, 1, 6]                     4             []
     |
     v
map = {8:0, 1:1, 6:2}
lookup asks whether 10 - 4 is represented
```

The invariant describes the map's meaning, not merely its type. “The map is a dictionary” would establish neither that the current position is absent nor that all possible earlier partners remain represented.

### Establish the empty state

Before position zero, there are no earlier values and the map is empty. It therefore contains exactly the distinct values of the empty prefix. There is no mapped position to violate the earlier-position condition, and an empty prefix cannot contain a pair. The invariant holds before the first decision.

### Preserve the meaning after an unsuccessful lookup

Assume the invariant holds before position `j`. If its complement is absent, the current value cannot pair with any earlier position: every earlier value is represented, and the required one is not. By the third clause, no pair existed entirely inside the older prefix either.

Record the current value if it is new, then advance to `j+1`. The map now represents exactly the distinct values in the enlarged prefix. Keeping an existing earlier position preserves the first-occurrence rule; recording a new value supplies its first occurrence. No pair exists entirely inside that enlarged prefix, because any newly possible pair would have had position `j` as its later member and would have matched the lookup. All three clauses are restored for the next decision.

This is an induction argument: establish the statement at the start, then show one completed step carries it to the next boundary. The statement need not describe every intermediate line of a future implementation, but the implementation must restore it at the promised boundary.

### Explain a successful return

If the complement is present, its stored position `i` is before `j`, and the original value there equals `target-current_value`. Thus `i` and `j` differ, and their values sum to the target. Returning their original positions satisfies the required result. This is soundness. The outline only reads the input and writes to its separate map, so input preservation follows from those operations separately from the sum argument.

Notice which facts made the conclusion possible. Membership alone establishes a matching value; the stored position establishes a usable witness; the earlier-position rule excludes pairing the current occurrence with itself. Each clause has a job.

### Explain a no-result return

If the loop reaches its end, the processed prefix is the entire sequence. The invariant's third clause says that no valid pair exists inside it. Returning `None` is therefore correct.

Another way to see completeness is to choose any valid pair with positions `i<j`. If no earlier answer has already returned, the map must contain the value at `i` when position `j` is examined. The lookup then finds a valid partner. The method cannot finish with `None` while such a pair remains undiscovered.

### Establish progress separately

For `n` input entries, let the remaining-work measure be `n-j`. It is a nonnegative integer at each decision boundary. Every unsuccessful iteration advances `j` once, reducing that measure by one; a successful one returns immediately. The finite scan therefore ends, provided the primitive operations themselves finish.

**Partial correctness** means that if the routine returns normally, its result satisfies the contract. Combining that with termination gives **total correctness** under the assumptions. Nonterminating custom callbacks or concurrent input mutation would break those assumptions; the mathematical argument does not silently cover them.

**Try it:** a “memory-saving” variant keeps only the most recently seen value. It still stores only valid earlier positions. Which invariant clause fails, and what input exposes the problem?

**Answer:** it no longer represents every distinct earlier value. On `[1,8,9]` with target ten, discarding one when eight arrives loses the partner needed by nine. It can return `None` despite the valid pair `(0,2)`. A true but weak invariant is insufficient to establish the desired postcondition, meaning the required state when the routine finishes.

## 1.4.3.3 Count operations and the cost of each operation

Let `n` be the number of input entries. At most `n` positions are examined. Each iteration performs one subtraction, a bounded number of dictionary operations, and a bounded amount of index bookkeeping. The code's number of lines is not the relevant count; the number and cost of these operations are.

Under bounded-cost integer operations and the usual well-distributed hashing assumptions, dictionary lookup has expected constant probe work, and insertion has amortized resizing cost. Together these yield expected/amortized O(`n`) total work for the full scan. A very early successful pair can return after a constant number of iterations; the stated linear bound describes growth in the full-scan case, not a claim that every input consumes exactly `n` steps.

**Expected** and **amortized** qualify different things. Expected hashing work depends on assumptions about the distribution of candidate probes or keys. Amortized work spreads an occasional structural cost, such as resizing, over a sequence of operations. An operation may be expensive on one occasion even when the aggregate bound is good. Neither word means that a particular request is guaranteed to complete within a fixed wall-clock duration.

If collisions make individual lookups linear in the number of stored entries, the scan can accumulate quadratic work. If integers have large digit representations, subtraction, hashing, and equality can cost more than constant time in value size. State the bounded-cost model first and then name the relevant limitation, rather than reciting “O(n)” as an unconditional runtime guarantee. [1.1.1](QA-1.1-foundations.md#topic-1-1-1) develops those cost-model distinctions.

### Count retained storage at peak

At most one position is retained per distinct processed value, with no more than `n` dictionary entries. This is O(`n`) auxiliary storage in entry count. A no-match sequence of distinct values can approach that bound; an all-equal sequence may retain only one entry, but that does not improve the worst-case claim.

**Auxiliary space** means working storage beyond the already supplied input and the returned output. The returned pair contains two positions, so its output size is O(1). If an implementation first copies the input, that copy is extra storage and must be counted too. Retaining references to existing integer objects differs from deeply copying their digits, and dictionary metadata and index objects still consume real memory. An O(`n`) entry bound is not a byte estimate.

The same discipline applies to sorted indexed records from the prior lesson. Preserving original positions in a new sorted record list costs O(`n`) storage for that list, independently of any additional working memory used by sorting. Calling only the two-pointer scan constant-space does not make the whole described approach constant-space.

**Try it:** a single-loop implementation recreates `values[:j]` before every lookup. May it keep the original linear-time claim because there is only one explicit loop?

**Answer:** no. For a Python list, the slice creates a list of `j` references. Across the scan, the copied lengths sum to `0+1+...+(n-1)`, which is quadratic. If each temporary slice is discarded before the next iteration, peak slice storage is O(`n`), not the quadratic sum of all transient allocations. Total work and peak retained space answer different questions.

## 1.4.3.4 Derive edge cases from claims that could fail

An **edge case** is an input or state that stresses a boundary, an assumption, or a branch of the reasoning. It is not merely a list of values memorized before an interview. Ask what would expose a missing part of the argument, then choose the smallest input that does so.

| Input and target | Required outcome | Reasoning obligation it probes |
| --- | --- | --- |
| Empty input, target ten | `None` | Initialization followed immediately by completion |
| `[3]`, target six | `None` | Current occurrence is not its own earlier partner |
| `[3,3]`, target six | `(0,1)` | Equal values may occupy distinct positions |
| `[4,6]`, target ten | `(0,1)` | Original position zero is a valid witness |
| `[-2,5]`, target three | `(0,1)` | No hidden positivity assumption |
| `[0,0]`, target zero | `(0,1)` | Zero is ordinary data, not an absence marker |
| `[1,2]`, target nine | `None` | Exhaustion justifies absence |
| `[2,4,3,3]`, target six | Any valid distinct pair | One result is enough; tie choice is not a new requirement |

The index-zero case exposes a Python-specific translation hazard. If a future implementation tests the truth of a remembered position instead of testing whether the complement is present, the valid stored position zero is false in a Boolean condition. On `[4,6]`, finding `{4:0}` must count as success. Use explicit membership or a deliberately unambiguous absence convention. The invariant's witness is an index; it is not a Boolean flag.

The repeated and zero cases probe two different forms of identity confusion. A value equal to another value is not the same occurrence; a numeric zero is not a missing record. The initial `[3]` case checks ordering, while `[3,3]` ensures that correcting self-pairing did not accidentally forbid equal-valued pairs altogether.

Maximum-size and collision-heavy cases serve a different purpose. They challenge resource claims, not the sum equation. A successful run on a four-element example gives little evidence about collision behavior or a large temporary copy. Similarly, an ordinary input can satisfy the proof while an implementation mutates the input, violating a separate part of the agreed contract. Tie each proposed check to the claim it can actually support.

Invalid types are not automatically valid edge cases within the algorithm's contract. If the input is specified as a sequence of integers, a string input may be outside the problem domain. State whether validation is required at this boundary rather than quietly promising an exception type the proposed routine does not define. In an exposed backend, validating the request can be a separate necessary component; that does not make validation implicit in the mathematical algorithm.

A useful interview statement connects case to consequence:

> I will check a one-entry input to verify that insertion follows lookup, then two equal entries to verify that distinct occurrences can still form a pair. I will also check a match stored at index zero, because a truth-value test could reject that valid witness.

This is more informative than announcing “empty, duplicates, negatives” without explaining what each example is meant to reveal. Microsoft’s public interview guidance asks candidates to consider boundaries and error conditions. The specific checks here are derived from our chosen algorithm, not attributed to an employer-mandated list.

**Try it:** a candidate says the no-match example `[1,2]`, target nine, proves that the routine never misses a pair. What is the logical gap?

**Answer:** that example contains no valid pair, so returning `None` is consistent with both a correct routine and one that always returns `None`. A no-match example can exercise the absence path; completeness needs reasoning about all possible valid pairs, such as examining the moment their later position is processed.

## 1.4.3.5 Keep a backend guarantee inside its actual boundary

The previous lesson also selected a bounded heap for the top three **eligible** document candidates with supplied fixed integer scores. Eligibility means the candidate is permitted for this caller under the stated input policy. Higher scores rank first, and earlier arrival breaks equal-score ties. The required result is exact over the supplied finite candidate stream.

Before generalizing, trace the decision that makes tie handling visible. Three retained candidates have scores nine, seven, and nine. A new score-nine candidate displaces seven. The retained scores are now all nine. If another score-nine candidate arrives later, the earlier-arrival rule means it does not displace any of those three. Comparing only scores would leave that decision underspecified.

One complete priority key is `(score, -arrival_position)`, where larger is better. Negating the arrival position makes an earlier occurrence larger among equal scores. Arrival positions are unique within the stream, so the key provides a complete tie order without comparing document payloads.

The invariant after each processed candidate has two parts: the retained set has size `min(3, number_of_processed_eligible_candidates)`, and it contains the best such candidates under the full priority key. Equivalently, every retained candidate outranks every excluded eligible candidate once enough candidates exist to fill the retained set.

Initialization retains nothing, which is correct for zero candidates. An ineligible candidate does not change the eligible comparison universe. An eligible candidate fills an unused slot if fewer than three exist. Otherwise, it either fails to outrank the weakest retained candidate and is safely excluded, or replaces that weakest candidate. In both cases, the retained set is again the best three for the enlarged processed input. At finite exhaustion, the processed universe is the complete supplied universe, establishing the result.

This proof is about the supplied candidates and their eligibility facts. It does not establish that an earlier search stage found every relevant document, that a permission decision remained current while a response was generated, or that selected passages support a model's final answer. Those require additional contracts and evidence. A component-level invariant cannot supply facts its state never represented.

The cost explanation needs the same boundary. If eligibility checks and comparisons are bounded-cost, a general positive top-K count `k` needs O(`n log(k+1) + k log(k+1)`) selection and final-ordering work for `n` candidate arrivals, with O(`k`) retained records. Final sorting is included because the heap itself is not a sorted result. For fixed `k=3`, retained candidate count is bounded independently of `n`.

If candidate retrieval or permission checks have costs `c1, c2, ...`, total work must also include their sum. A local heap bound does not turn remote calls into constant-time operations. Retaining three records also does not imply retaining three bytes: referenced document bodies may be large, and the upstream reader may hold its own buffers. Distinguish algorithm metadata, payload retention, and source storage before making a memory claim.

**Try it:** the ranking component proves exact top three over one hundred supplied candidates, but an upstream service selected those candidates approximately from a much larger collection. May the response be described as the exact global top three without another assumption?

**Answer:** no. The ranking proof covers only the supplied set. It needs evidence that the upstream stage included all candidates capable of entering the global answer, or the advertised guarantee must remain limited to the candidate set. An exact final component does not retroactively make an earlier approximate stage exact.

## 1.4.3.6 Deliver the explanation at a useful level of detail

A concise correctness statement should identify the retained state's meaning and connect it to the output. A concise cost statement should identify input size, relevant operation costs, and peak retained storage. The edge-case statement should name the obligations most likely to be mistranslated into code.

For our two-sum approach, one possible explanation is:

> Before each position, the map represents every distinct earlier value with a valid earlier index. Finding the complement therefore returns two different original positions with the required sum. If a valid pair exists, its earlier value is represented when its later position is reached, so the scan cannot return `None` without a match. Each unsuccessful iteration advances through the finite input. The full scan uses expected/amortized O(n) work under ordinary hashing and bounded-cost integer operations, and O(n) auxiliary entries. I will check self-pairing, repeated values, and an index-zero witness because those directly stress the lookup and insertion rules.

This speech is a compressed version of the developed reasoning, not a substitute for understanding it. If asked why every earlier value remains represented, unpack initialization and preservation. If asked about worst-case hash collisions, separate that limitation from the count of loop iterations. If asked about an error case outside the agreed domain, return to the validation contract rather than inventing behavior on the spot.

Examples, proof arguments, and implementation tests provide different kinds of evidence. A counterexample refutes a universal claim. A finite set of passing examples does not establish that universal claim. A proof of the outlined algorithm also does not prove that a future implementation follows the outline; a misplaced insertion or truth-value check can violate the established invariant. The next study unit addresses translating the approach into code and checking that translation.

**Independent exercise:** someone proposes this invariant: “The dictionary contains valid positions, and the loop index increases.” Identify what it fails to establish for two-sum. Then improve it enough to explain both a successful return and `None`, and state the separate cost assumption needed for a linear-time claim.

**One possible solution:** validity of stored positions does not establish that they are earlier than the current one, that their keys match the input values, or that all distinct earlier values remain represented. An increasing loop index helps termination but says nothing about missed pairs. State instead that before position `j`, every distinct value in the earlier prefix has a mapped earlier position holding that value, and no pair entirely in that prefix has been skipped by a continuing scan. Establish it for the empty prefix and preserve it by checking the complement before recording the current occurrence. A found complement gives a valid earlier witness; at full exhaustion, the no-pair prefix is the entire input. Separately, linear expected/amortized work requires bounded-cost numeric operations and ordinary hashing assumptions; increasing `j` alone does not bound the cost inside an iteration.

## Closing thought

A clear correctness explanation says why retained information is sufficient, not merely what the algorithm does next. Count the work required to maintain that information, and choose edge cases that attack its assumptions; the three explanations then reinforce one another.

## Sources

- Cornell University, [CS 2112, Fall 2020: Loop invariants](https://www.cs.cornell.edu/courses/cs2112/2020fa/lectures/loopinv/). Supports specifying a decision boundary, establishing and preserving an invariant, connecting it to the postcondition, and treating termination separately. The two-sum and ranking proofs here are developed for this lesson.
- MIT OpenCourseWare, [6.006, Fall 2011: Python Cost Model](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/pages/readings/python-cost-model/). Supports accounting for the primitive operations hidden inside high-level expressions. Its historical implementation details and timing measurements are not used as Python 3.13 performance claims.
- Python 3.13 documentation, [Built-in Types: Mapping Types, `dict`](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), [Truth Value Testing](https://docs.python.org/3.13/library/stdtypes.html#truth-value-testing), and [Numeric Types](https://docs.python.org/3.13/library/stdtypes.html#typesnumeric). Support mapping membership and stored values, zero's false truth value, and arbitrary-precision integer qualifications.
- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), current guidance checked on the verification date, Algorithms and Testing sections. Supports explaining algorithmic complexity and considering boundaries and error conditions. The proof structure and edge-case selections on this page are teaching recommendations, not a universal interview rubric.

Verification: programmatic finite-model checks on CPython 3.13.11 covered 2,912 two-sum cases, inspecting the stated invariant at 11,346 decision boundaries, and 341 eligible-ranking sequences. Worked examples, index-zero behavior, pair-count arithmetic, and the forgotten-history counterexample were cross-checked. These finite checks corroborate the explanations; they do not establish a universal proof or validate a future implementation. All six primary-source URLs returned HTTP 200 and documentation fragment anchors were checked. The historical MIT cost reference is used for primitive-cost reasoning, not current benchmark numbers. Relative links, roadmap numbering, ASCII diagram widths, and whitespace passed checks. All twenty-one QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. This conceptual lesson introduces no runnable implementation, and no remote service, model-quality evaluation, load benchmark, or interview outcome was tested.

Verified on: 2026-12-09
