<a id="topic-1-4-5"></a>

# 1.4.5 Handle being stuck

You have read the prompt twice. You can name several data structures, but none gives you a next step you can justify. Another minute passes while you silently replay the same possibilities. The missing resource is not another algorithm name; it is a concrete observation that can change the direction of the work.

Being stuck can mean several different things: the task is ambiguous, an approach is missing, a state transition cannot be justified, or code contradicts an otherwise sound plan. Recovery starts by identifying which of those problems you actually have. Then choose one small action that can produce new evidence.

**Scope:** only [study unit 1.4.5](README.md#topic-1-4-5): recovering from an unproductive reasoning state during an interview, making uncertainty precise, requesting and using a hint, and choosing a defensible next deliverable. Prerequisites are [1.4.1 Clarifying requirements](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1), [1.4.2 Choosing an approach](QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2), and [1.4.4 Coding and testing](QA-1.4.4-code-test-and-think-aloud.md#topic-1-4-4). The main worked example revisits [1.2.1 Sliding windows](QA-1.2.1-arrays-and-strings.md#topic-1-2-1).

**Study method:** stop before each proposed recovery action and state what information it should produce. This is a conceptual lesson with hypothetical conversations and worked states, not a new implementation or a clinical account of anxiety or memory. The practice suggestions are author recommendations, not empirically established timing rules or promises about interview outcomes. The curriculum also points to [16.5 Speaking and interview reasoning](README.md#topic-16-5); its later units are related practice, not prerequisites or already-authored lessons assumed by this page.

## 1.4.5.1 Name the blockage precisely enough to act on it

“I do not know the solution” combines several states that need different responses. A **blockage** here means the specific missing decision or fact preventing the next justified step. Naming it narrows the next action.

| Current state | Evidence to look for | Useful next action |
| --- | --- | --- |
| The result is ambiguous | Two plausible outputs fit the prompt | Ask a distinguishing requirement question |
| No approach is available | You can define success but not how to reach it | Construct one small answer manually |
| An improvement is unclear | A valid baseline exists, but its repeated work remains | Trace the baseline and identify repeated information |
| A state transition is unjustified | You know the variables but cannot explain one update | Test that update on a small counterexample |
| Code contradicts the plan | Expected and observed behavior differ | Trace the first disputed state change |
| A dependency fact is unknown | Correctness relies on undocumented behavior | State the needed guarantee and how to verify it |

These categories can overlap. The point is to replace a vague global judgment with a question that can be investigated. If you cannot say whether the requested segment must be contiguous, optimizing a window is premature. If you already have the correct window argument but wrote an incorrect index comparison, replacing the entire approach wastes that evidence.

A useful spoken status has three pieces: what you know, what remains unresolved, and the next action. For example:

> I can identify valid candidate segments, but I cannot yet justify how far to move the left boundary after a repeat. I will trace one repeated value to isolate that update.

This is more useful than repeatedly saying “I am stuck,” because the interviewer can see a precise point at which a question or hint would help. It also avoids pretending that the remaining gap is already solved.

**Try it:** the prompt says “longest sequence without repeats,” and you are debating a stack versus a set. What should be resolved first?

**Answer:** whether “sequence” means a contiguous segment or permits gaps. Those tasks have different acceptable outputs and different useful state. Clarifying the result comes before comparing representations for an unchosen problem.

## 1.4.5.2 Reconstruct a small result before chasing an optimal method

Use the hypothetical prompt: return the length of the longest contiguous substring with no repeated character. A **substring** occupies consecutive positions; removing an interior character and joining the remaining pieces is not allowed. Input characters are compared as supplied, with no additional case folding or text normalization in this example.

An empty input has answer zero under this example's contract. For `'abba'`, valid longest substrings include `'ab'` and `'ba'`, both of length two. `'aba'` is a subsequence obtained by skipping a position, not a substring. The expected answer is therefore two.

If no efficient method comes to mind, a workable baseline is to enumerate contiguous intervals, check whether each contains repeated characters, and retain the largest valid length. Manually inspecting starts already exposes useful information:

```text
start   candidates inspected       observation
0       a, ab, abb                  abb first repeats b
1       b, bb                       bb first repeats b
2       b, ba                       ba is valid; length 2
3       a                           valid; length 1
```

Once an interval contains a duplicate, extending that same interval cannot remove it. The baseline remains potentially expensive on longer inputs, but it gives a concrete answer and a constraint an improved method must preserve. You have made progress without recalling a named template.

Now ask a narrower question: when the second `b` arrives at position two, why reconsider windows beginning at zero or one? Either would contain both occurrences of `b`. Any valid window ending there must start after the earlier `b`, at position two or later. This observation points to a movable left boundary.

The next state to retain follows from that question. You need to know where the previous occurrence was, so a map from character to its most recent earlier position is useful. This does not finish the argument: an earlier occurrence might already lie outside the current window. Keep that uncertainty visible rather than treating a plausible variable as a complete solution.

A concise recovery statement is:

> The baseline finds length two. At the second `b`, any surviving window must start after the first `b`. I will keep the latest earlier position of each character and check whether the same rule remains safe when an old occurrence is already outside the window.

You have turned “no idea” into a candidate representation and a specific question. That question is the next unit of work.

**Try it:** why does manually checking only an all-distinct string such as `'abcd'` do little to explain the left-boundary update?

**Answer:** the boundary never has to move. Such an input can check growth of the candidate segment, but it cannot distinguish safe and unsafe responses to a repeat. Use an example that exercises the missing decision.

## 1.4.5.3 Challenge the exact transition you cannot justify

A tempting rule is to set the left boundary to one position after the current character's previous occurrence whenever that character has appeared before. It handles the second `b` in `'abba'`. Does it handle the final `a`?

Trace the relevant state, using zero-based positions and an inclusive current window:

```text
position  char  previous  left before  required window
0         a     none      0            a
1         b     none      0            ab
2         b     1         0            b; left becomes 2
3         a     0         2            ba; left stays 2
```

At the final row, the previous `a` is at zero, outside the active window starting at two. Moving left to `0+1=1` would reintroduce both `b` occurrences and produce invalid `'bba'`, length three. The map correctly remembers old data; the update incorrectly treats all remembered data as part of the active window.

The missing constraint is now clear: the left boundary must never move backward. If a previous occurrence exists, update to `max(current_left, previous_position+1)`. Here that gives `max(2,1)=2`. When processing the second `b`, it gives `max(0,2)=2`. Record the current character's latest position after using its earlier position.

This is a worked recovery of an invariant, meaning a statement preserved at a chosen point in the scan. After each character, the active window contains no duplicates, and its left boundary has not moved backward. The full algorithm and its cost reasoning are already taught in [1.2.1](QA-1.2.1-arrays-and-strings.md#topic-1-2-1); this lesson's purpose is to reconstruct the missing condition from a small contradiction.

A compact evidence note could be:

| Item | Current understanding |
| --- | --- |
| Known | A repeat inside the active window excludes its earlier occurrence |
| Failed rule | Move left after every previous occurrence, even outside the window |
| Counterexample | Final `a` in `'abba'` would restore invalid `'bba'` |
| Revised condition | Advance left only as far right as needed; never move backward |
| Next check | Repeat the case and a second input with an old out-of-window occurrence |

An **experiment** in this setting is a deliberate check that can distinguish a hypothesis from a competing explanation. It may be a manual trace, a small executed test, or a proof step. Repeating the same thought with no new state or result is not such an experiment.

Cornell's loop-invariant teaching explains why stating and preserving the relevant condition helps justify tricky updates. Google's SRE troubleshooting guidance similarly emphasizes hypotheses checked against evidence. We apply that general discipline here; the sources do not prescribe this exact interview exercise or guarantee recovery within a fixed time.

**Try it:** what should happen on the final character of `'tmmzuxt'` after the active left boundary moved to position two at the second `m`?

**Answer:** the earlier `t` is at zero, so it is outside the active window. The left boundary stays two, yielding the valid substring `'mzuxt'` of length five. Moving it back to one would reintroduce both `m` occurrences. This is the same missing condition in a different input, not a new special case to patch.

## 1.4.5.4 Request a hint about the missing information

An interviewer can help more effectively when the missing step is explicit. If you have a valid baseline but cannot identify the state that avoids repeated work, say so:

> I can enumerate and check the candidate intervals. I do not yet have a justified way to update a window without rescanning it. Would tracking where the repeated character last appeared be a useful direction to investigate?

If you have no candidate direction, a narrower request is still possible:

> I can determine the answer manually for this input, but I have not found what information should survive between iterations. Could you give a hint about that state rather than a full implementation?

These are sample requests, not required wording. The interviewer may give a small hint, a broader direction, or ask you to continue with the baseline. A hint's effect on evaluation depends on the interview; this lesson does not claim that hints are always free, always penalized, or evidence of a particular outcome.

Use a hint as an input to reasoning. If the interviewer says, “Remember the last position,” translate it into the actual variables, trace a repeat, and explain why an out-of-window occurrence must be handled differently. Saying the suggested phrase back without reconstructing the transition leaves the original gap intact.

Give the contribution honest credit:

> That suggests the state I was missing. I will check it on a repeated value, then on a repeat whose earlier occurrence is no longer inside the window.

If the hint conflicts with the current contract, clarify the mismatch. For example, a suggestion that assumes sorted input cannot justify pointer movement on an explicitly unsorted sequence without an additional transformation. A hint guides the search; it does not cancel the problem's requirements.

## 1.4.5.5 Distinguish a reasoning gap from an unknown dependency guarantee

A higher-responsibility backend discussion may stall because correctness depends on behavior outside the algorithm. Suppose a hypothetical generation service submits work to a remote provider, receives no response before its timeout, and considers sending the request again. A **timeout** means the caller stopped waiting; that observation alone does not establish whether the provider accepted the earlier request.

The missing fact is not which Python container to use. It is whether the provider supports a way to recognize retries of the same logical operation and what happens after an ambiguous response. **Idempotency** describes an operation whose repeated execution has the same intended effect as one execution. A request identifier is useful only if the participating service gives it an agreed meaning; merely attaching an identifier does not prove duplicate work is prevented.

Make the evidence boundary explicit:

| Status | Example statement |
| --- | --- |
| Known | The caller received no completion response before its timeout |
| Not established | Whether the provider accepted or completed the request |
| Needed guarantee | How repeated submissions of the same logical job are treated |
| Next investigation | Read the provider's retry and request-identity contract; reproduce the ambiguous path in an appropriate test environment |

A useful response is:

> I cannot infer from the timeout that no job was created. I would verify the provider's retry and idempotency contract before claiming that a retry cannot duplicate work. For this interview version, I can make that guarantee an explicit dependency assumption, or we can discuss the duplicate-risk behavior separately.

This does not solve the unknown integration. It converts a vague block into a precise dependency and an investigation plan. If the interviewer supplies a simplifying assumption, state the resulting conditional guarantee. If the assumption is rejected, revise the design rather than silently retaining it.

The [rate-limiter lesson](QA-1.3.4-rate-limiter.md#topic-1-3-4) provides another familiar boundary: a local lock coordinates one shared object, not independent workers. If a global-quota argument is stalled at that boundary, demonstrate the two-worker counterexample and identify the missing shared decision mechanism. Increasing confidence in the local code cannot establish an absent cross-worker guarantee.

The same discipline applies to a GenAI library whose streaming cancellation behavior you have not verified. **GenAI** means generative artificial intelligence, such as a system producing text from inputs. State which cleanup behavior you need, which interface you know, and which guarantee requires documentation or an experiment. Do not invent a method name or claim that a client-side stop necessarily cancels all remote work. This lesson asserts no particular provider's retry or cancellation behavior.

This is the distinction emphasized by [16.5.5: what you know versus what you would investigate](README.md#topic-16-5-5). Knowing where evidence ends is part of a defensible technical answer; it is not permission to present the investigation as already completed.

## 1.4.5.6 Recover a starting point and choose the next deliverable

Sometimes the difficulty is more basic: you cannot currently reconstruct the representation or the next step. Take a brief pause if needed and return to something externally inspectable: the input, the requested output, or one completed manual case. A suggested sentence is:

> I am going to reconstruct the smallest nontrivial example and write down the state after each decision.

Then do that work. For `'abba'`, write the expected length two and the first point where a repeated `b` invalidates a growing window. If even that step is unclear, return to the contract: contiguous positions, no repeated characters, length of the best valid segment. The aim is one justified transition, not a performance of remembering the entire solution instantly. This is a practice technique, not a claim that a particular pause duration restores recall for everyone.

A **checkpoint** is a moment when you assess whether the latest action changed what you know. After a trace or attempted proof, ask what new fact it produced. If you still have exactly the same unresolved question, repeating the same approach without new evidence is unlikely to be a useful next experiment. Choose a different input, expose the missing precondition, or ask for a targeted hint.

There is no universal number of seconds after which every candidate should abandon a direction. Use the interviewer's stated priorities, the remaining task, and the evidence from your attempts. Avoid repeatedly promising that an unverified optimization is almost finished when you cannot describe the next missing step.

If time is limited, propose a concrete deliverable:

> I have a correct interval-enumeration baseline and a specific optimization gap around retaining the right boundary state. I can finish the baseline and demonstrate its behavior, or continue investigating that gap if the efficient solution is the priority.

The interviewer can choose the emphasis. A correct baseline may be useful partial work, but it is not automatically sufficient when the required scale rules it out. State its cost limitation and the unmet performance requirement. An unfinished optimized solution must likewise be described as unfinished; a plausible invariant is not a tested implementation.

After a hint or a major change, resume the normal workflow: explain the revised state, trace a distinguishing input, then implement and check the resulting version when that is the agreed next task. Do not skip those obligations merely because recovering the idea felt like the main hurdle.

**Try it:** you have a valid method that scans every pair, but the input bound is large and the interviewer's requirement is for a more efficient approach. Time is running out. Is “the problem is solved because the baseline is correct” an accurate close-out?

**Answer:** no. Correctness is established for the baseline, but the required efficiency remains unmet. Report the baseline, its cost, the specific optimization gap, and the next proposed step. Honest partial completion preserves useful work without misrepresenting the outcome.

## 1.4.5.7 Practice the recovery step, not just the final answer

After practice, record the point at which reasoning stopped: the disputed requirement, the missing state, the failing transition, or the unknown external guarantee. Also record the smallest example that changed your understanding and any hint that contributed. “Did not know sliding window” is less actionable than “moved the left boundary backward when the earlier occurrence was outside the active window.”

Reattempt a small related variation without the hint. For example, after resolving `'abba'`, explain `'tmmzuxt'` or another case with an out-of-window earlier occurrence. State why the boundary moves or stays put. Repeating a phrase from the hint does not show that you can reconstruct its use on a new input.

The roadmap's [16.5.4 Recover from a blank](README.md#topic-16-5-4) and [16.5.6 Recorded explanations and realistic mocks](README.md#topic-16-5-6) extend this practice into speaking and fluency work. A **mock interview** is a practice interview with a realistic prompt and feedback. A recording can make pauses, repeated unsupported claims, or unspoken assumptions available for review; one recording does not by itself establish why they occurred or measure a universal improvement.

Microsoft's public interview guidance supports clarifying ambiguity, planning, and making one's reasoning assessable. It does not supply a universal scoring rule for silence, hints, or recovery time. The recovery sequence here is a teaching recommendation whose value should be assessed through actual practice and feedback, not treated as a guaranteed hiring strategy.

**Independent exercise:** a candidate tries to find a pair summing to a target using two pointers on an unsorted input. On `[8,1,6,4]`, target ten, the candidate misses the pair `(6,4)` and begins changing pointer comparisons at random. Write a recovery statement, a small evidence-gathering action, and one justified next direction. Explain what should not yet be claimed.

**One possible solution:**

> The current pointer movement assumes an ordering I have not established. I will trace the actual values it discards before changing the comparisons.

The first sums are twelve, fourteen, and nine as the right boundary moves inward, so the valid pair six and four has already been excluded. That counterexample identifies a missing precondition: sorted order was required by the movement argument. A justified next direction is either a sorted working copy carrying original positions, if that fits the input-preservation and storage constraints, or a mapping of earlier values to positions as in [1.4.2](QA-1.4.2-work-through-examples-and-choose-an-approach.md#topic-1-4-2). Do not claim a repaired algorithm until its state rule is explained and checked; changing one comparison to fit this single example would not establish the missing ordering guarantee.

## Closing thought

Recovery begins when uncertainty becomes specific enough to investigate. Preserve the facts you have established, seek one observation that can change the next decision, and make the remaining gap visible instead of hiding it behind confidence or activity.

## Sources

- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), current guidance checked on the verification date, Problem solving and Testing sections. Supports clarification, planning, and examining boundaries and behavior. It does not establish universal hint penalties, recovery timings, or a prescribed narration script.
- Cornell University, [CS 2112, Fall 2020: Loop invariants](https://www.cs.cornell.edu/courses/cs2112/2020fa/lectures/loopinv/). Supports making state conditions explicit and checking their preservation when investigating an unjustified update. The substring recovery walkthrough is developed for this lesson.
- Chris Jones, [Google SRE: Effective Troubleshooting](https://sre.google/sre-book/effective-troubleshooting/), Theory and Diagnose sections. Supports forming hypotheses, seeking confirming or disconfirming evidence, and distinguishing known facts from missing information. The interview recovery workflow is an author-developed application of that discipline, not a reproduction of an incident or an experimentally validated interview intervention.

Verification: the substring recovery traces, the backward-boundary counterexamples, and the unsorted two-pointer example were cross-checked programmatically. Finite-model checks covered 3,280 short strings, comparing the revised window rule with direct interval enumeration and checking valid active windows and nondecreasing left boundaries. These checks support the worked examples without proving a universal recovery technique. All three primary-source URLs returned HTTP 200 and their relevant guidance was inspected. Relative links, roadmap numbering, the 16.5 cross-references, ASCII diagram widths, and whitespace passed checks. All twenty-three QA files are linked from README. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. This conceptual lesson introduces no runnable implementation and makes no measured claims about cognitive recovery, hint penalties, or hiring outcomes. No provider retry, cancellation, or other external-system behavior was tested; those scenarios explicitly describe facts that would need investigation.

Verified on: 2026-12-09
