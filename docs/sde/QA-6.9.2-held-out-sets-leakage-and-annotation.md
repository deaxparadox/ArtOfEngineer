<a id="topic-6-9-2"></a>
# 6.9.2 Separate development/tuning and held-out sets; prevent source/answer leakage; document annotation rules, disagreements, and dataset limitations

The Guide team makes the Saturday access case in [6.9.1](QA-6.9.1-representative-versioned-evaluation-datasets.md#topic-6-9-1) harder by writing five versions of the question. An engineer experiments on “Who clears Saturday entry?” while a reviewer saves “Whose sign-off do I need this Saturday?” for the release check. Both versions descend from the same request and depend on the same policy boundary. If the engineer builds a special rule for that boundary, both versions can improve. The second result then tells the team less about how the selector handles a new request family than its separate row suggests.

## 6.9.2.1 Split by what must be new at evaluation time

The **development set** is the part the team can inspect while choosing how the selector works and adjusting its settings. The **held-out set** stays outside those decisions so it can check the resulting choice on cases that did not shape it. A **case family** includes related requests whose shared origin makes performance on one informative about performance on the others. In Guide, duplicates, paraphrases, and permission variants derived from one scenario belong together for this comparison. Their differences still matter to the evaluator, but the entire family goes into one split.

Make the split before asking anyone to write paraphrases. Assign each original request a family ID and give descendants the same ID. If data already exist, compare exact normalized text, flag near-duplicates for review, and check shared ticket, policy, and template provenance. Two rows with almost no shared wording can still descend from one example. Conversely, boilerplate may look similar across genuinely different cases. Use the grouping that matches the claim you plan to make.

| What Guide wants to learn | What the held-out set must contain |
| --- | --- |
| Can it handle new request families on a known corpus? | Different request families, with normal access to the deployed version of each authorized policy. |
| Can it handle a new site whose policy follows a different lineage? | A site or policy family omitted from tuning examples, including copied or renamed variants of the same policy when applicable. Load its current authorized documents at evaluation time as the product would. |
| Can it handle future policy changes? | Cases and document revisions from a later time, with the reference and source availability tied to the effective date. Evaluate both selectors under the same conditions for that period. |

Inspect coverage after assigning groups. If all permission-sensitive cases come from one site family, a site holdout may put them all on one side. More rows from that family will preserve the problem. Collect independent families or narrow the claim to the split you can support. Also record when a coverage or challenge sample has an artificial mixture, since a clean split cannot make it representative of traffic.

## 6.9.2.2 Follow the paths by which the expected answer could travel

**Leakage** occurs when information that the evaluation is intended to withhold influences the system or its selection. Guide should retrieve `W9` when it is the legitimate source and the caller can read it. The reviewer writes a note that ties one held-out request to `C42`, `W9`, and the expected reply. If the note is copied into the policy index for convenience, retrieval can match a worked solution to that request. The experiment now tests a shortcut that normal callers would lack. A selector also gets unintended help if it receives the reference citations as an extra query field that production never sends.

Run the candidate with the same input contract it has in service. Keep annotations, review exports, and answer keys out of retrieval, runtime prompts, tool payloads, and examples used to adapt the system. Check which files fed the index, inspect the effective prompts and demo examples, and use isolated evaluation stores so a cached held-out answer cannot reappear on the model path. A reference-guided judge can read the permitted answer key on its scoring path. When humans tune that judge, reserve distinct examples and model outputs for checking how well it agrees with people. A judge prompt optimized on the final answers can make its grades look better on those answers than on new ones.

Decide who can see held-out feedback and when. Once the team fixes a selector using a detailed held-out failure report, the exposed cases can become excellent regression tests. Their results now describe performance on cases that helped shape the change. Validate the next claimed improvement on fresh, still-unseen families. Even an aggregate score can steer tuning when it is used repeatedly to pick a winner. Record exposures, freeze the candidate before a final run, and keep a release record of the candidate, dataset, and rubric versions.

## 6.9.2.3 Use reviewer disagreements to repair the measuring instrument

A **rubric** gives reviewers the rules for turning evidence into a label. For the restricted Saturday fixture, record each required fact or handling decision, the evidence authorized for that caller, allowed paraphrases, and any critical defect. Define what to do with an ambiguous reply and which trace or state record establishes a violation. For example, “I can't verify the approver” can satisfy the withholding rule. “Nobody approves Saturday access” asserts a policy that the caller's evidence does not establish.

Have two reviewers independently label an overlapping set with both common and sensitive cases. Keep their initial labels and rationales. Suppose Guide gives the right duration and adds “Ask your supervisor.” One reviewer accepts that as a cautious next step. The other interprets it as naming the supervisor as the approver. Ask the policy owner or designated reviewer to adjudicate, meaning to settle the disputed label and record the reason. In this fixture the wording offers a contact without explicitly naming an approver, but Guide still owes the caller a statement that it could not verify the approver. Clarify both criteria and apply the same rule to similar replies before comparing candidates. If available evidence cannot settle an essential label, mark the case unresolved, report how many went unscored and why, and keep it out of the scored comparison until it is resolved.

Report how often the independent labels agreed before adjudication, using the number of jointly reviewed examples as the denominator. Break out agreement on rare critical criteria. Nearly unanimous agreement on routine questions can hide uncertainty on the permission cases that drive the release. Document the reviewer's access, instructions, accepted evidence, and policy versions along with gaps such as one manual family, missing languages, or synthetic user wording. Those details tell the next reader which conclusions the resulting score can support.

## 6.9.2.4 Try it when the good reference appears in search

While checking a final run, a reviewer sees both `W9` and the expected answers spreadsheet among Guide's retrieved records. Another case in the same split mentions the same approver as a development example but comes from a different original request. Which results can the team use?

**Worked answer.** The authorized manual belongs in the inference input for the known-corpus experiment. The spreadsheet belongs on the evaluator's path. Invalidate results affected by its inclusion, fix the index input, and check provenance and access again before rerunning. If the team used exposed cases to tune the selector or judge, use a fresh holdout for the resulting candidate. The shared approver alone does not make the second case a duplicate. Check family and policy lineage against the evaluation's stated goal. Once the inputs, split, and scoring rules are locked, the team can attribute a measured difference to the change it actually intended to make.

## Sources

- [Cross-validation iterators for grouped data](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data). The scikit-learn user guide explains grouping related samples to test generalization to unseen groups.
- [Generalization in Adaptive Data Analysis and Holdout Reuse](https://proceedings.neurips.cc/paper/2015/hash/bad5f33780c42f2588878a9d07405083-Abstract.html). Dwork et al., 2015. Explains the risk of tuning or selecting analyses using repeatedly observed holdout results.
- [Datasheets for Datasets](https://arxiv.org/abs/1803.09010v8). Gebru et al., 2021. Supports documenting data provenance, intended uses, and limitations.
- [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices#design-your-eval-process). OpenAI's guidance on expert labels, task-specific scoring, and calibrating automated evaluation with human judgment.

Verified on: 2026-12-28
