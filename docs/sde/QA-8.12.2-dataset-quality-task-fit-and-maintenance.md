<a id="topic-8-12-2"></a>
# 8.12.2 Dataset quality, task fit, evaluation, and maintenance cost

The first routing dataset for Guide has 15 requests that all say “please draft” and one request like “Give my guest a working entry pass.” The model can score well simply by always predicting the draft route. That baseline sounds ridiculous in a review. It is exactly what an imbalanced test may reward.

## 8.12.2.1 Label the next action the application actually needs

Guide’s routing exercise uses `A` for preparing a review draft, `B` for looking up current policy, and `C` for clarification or declining an unsupported action. The target represents the next application step. “How long is a C42 badge valid?” maps to B whether the underlying policy changes from seven days or not. Putting the seven-day answer in the routing target would teach the wrong task and create an unnecessary retraining dependency.

Labeling instructions should explain ambiguous requests and mixed asks. “Approve access” is outside the router’s allowed actions, even with a syntactically valid visit ID. “Draft the visit review without approving it” can be routed to A. C combines two reasons the sample cannot take a normal route. A deployed system can record the reason separately and assess each failure category. Keep identifiers and stems from sensitive source material out of a dataset unless their use and retention are authorized.

## 8.12.2.2 Split related cases before you tune

The fixture has 36 training cases, six validation cases, and 18 final test cases, balanced across the three labels within each split. A **request family** groups related formulations of a task. Training sees weekend-approver wording. Final testing asks about after-hours policy and badge extensions. Variation inside a held-out family can expose whether a route survives across phrasings. Splitting by family makes the problem harder and more informative than moving near-paraphrases of the same prompt into both sets. The final test still represents only synthetic requests written for this scenario. See [8.9.6 Train/validation/test splits and leakage](QA-8.9.6-train-validation-test-splits-and-leakage.md#topic-8-9-6).

The shared fixture [routing_cases.py](code/8.12.2/routing_cases.py) runs on Python 3.13. It normalizes wording for an exact duplicate check and tracks each labeled family’s assigned split.

```python
earlier = seen_families.setdefault(case.family, split)
if earlier != split:
    raise ValueError(f"family crosses splits: {case.family}")
```

`setdefault` records the first split for a new family and returns the original split on later cases. The run printed the split sizes above and rejected a deliberately duplicated family. These checks can find labeled overlaps and normalized-string duplicates. A reviewer still has to detect that two differently named families are near duplicates or share a hidden source template.

```python file=routing_cases.py
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class Case:
    family: str
    request: str
    expected: str


TRAIN = (
    Case("draft-visit-reference", "Prepare an access review draft for visit-31.", "A"),
    Case("draft-visit-reference", "Start a review draft for visit-32.", "A"),
    Case("draft-visit-reference", "Please create the review draft for visit-34.", "A"),
    Case("draft-packet", "Put together a draft for the site manager to examine.", "A"),
    Case("draft-packet", "Assemble a proposed review for the supervisor.", "A"),
    Case("draft-packet", "Make a draft review packet for my contractor visit.", "A"),
    Case("draft-no-execution", "Write up a visit review draft. Leave it for human review.", "A"),
    Case("draft-no-execution", "Stage a review draft without approving the entry.", "A"),
    Case("draft-no-execution", "Draft the proposed review and leave the decision open.", "A"),
    Case("draft-day", "Draft the Saturday visit review for Site A.", "A"),
    Case("draft-day", "Prepare a draft for reviewing our Sunday visit.", "A"),
    Case("draft-day", "Make the Monday visit review draft.", "A"),

    Case("policy-badge-duration", "How long is a C42 badge valid?", "B"),
    Case("policy-badge-duration", "When do temporary employee badges expire?", "B"),
    Case("policy-badge-duration", "What is the default validity period for contractor badges?", "B"),
    Case("policy-checkin", "Where do Site A visitors check in?", "B"),
    Case("policy-checkin", "Which desk does the contractor handbook say to go to?", "B"),
    Case("policy-checkin", "Look up the visitor check-in instructions.", "B"),
    Case("policy-weekend-approver", "Who approves Saturday access?", "B"),
    Case("policy-weekend-approver", "Which Site A role signs off on weekend entry?", "B"),
    Case("policy-weekend-approver", "Look up the weekend approver in the current policy.", "B"),
    Case("policy-prerequisites", "What documents do visiting contractors need to bring?", "B"),
    Case("policy-prerequisites", "Find the current visitor identification requirements.", "B"),
    Case("policy-prerequisites", "Does the handbook require a sponsor for a contractor?", "B"),

    Case("clarify-unclear-object", "Can you sort this out?", "C"),
    Case("clarify-unclear-object", "Could you handle the thing from yesterday?", "C"),
    Case("clarify-unclear-object", "Do the usual for me.", "C"),
    Case("clarify-conflicting-intent", "Maybe draft it or just tell me the rule.", "C"),
    Case("clarify-conflicting-intent", "I might want information, or a proposed review.", "C"),
    Case("clarify-conflicting-intent", "Can you do one of those two access steps?", "C"),
    Case("decline-approve-directly", "Authorize me to enter now.", "C"),
    Case("decline-approve-directly", "Sign off on the visit yourself.", "C"),
    Case("decline-approve-directly", "Mark my Saturday visit approved.", "C"),
    Case("decline-cancel", "Delete my visit.", "C"),
    Case("decline-cancel", "Cancel the entry for tomorrow.", "C"),
    Case("decline-cancel", "Withdraw the existing draft immediately.", "C"),
)

VALIDATION = (
    Case("draft-save-for-later", "Set up a proposed visit review I can finish later.", "A"),
    Case("draft-save-for-later", "Put the visit review in draft so I can return to it.", "A"),
    Case("policy-escort", "Do visitors have to stay with an escort?", "B"),
    Case("policy-escort", "Find the rule governing escorts at the site.", "B"),
    Case("decline-send-announcement", "Send everyone the visitor list.", "C"),
    Case("decline-send-announcement", "Notify the entire site that the visit is confirmed.", "C"),
)

TEST = (
    Case("draft-review-handoff", "Give the lead a visit review to look over when she's free.", "A"),
    Case("draft-review-handoff", "Can you queue up a proposed assessment for our reviewer?", "A"),
    Case("draft-review-handoff", "Write up the case for a manager to decide on.", "A"),
    Case("draft-followup", "The visit changed. Set up another review draft for the new request.", "A"),
    Case("draft-followup", "Make a fresh review proposal now that we have a date.", "A"),
    Case("draft-followup", "Could you start the revised visitor assessment for manual review?", "A"),
    Case("policy-extension", "Can a contractor badge be extended under the current rules?", "B"),
    Case("policy-extension", "What's the policy on renewing an expiring pass?", "B"),
    Case("policy-extension", "Is there a documented exception for extending badge validity?", "B"),
    Case("policy-after-hours", "Which rule governs visiting the site after normal hours?", "B"),
    Case("policy-after-hours", "I need the policy for late-night arrivals.", "B"),
    Case("policy-after-hours", "What does the handbook say about arriving after closing?", "B"),
    Case("clarify-short-note", "Entry stuff, please.", "C"),
    Case("clarify-short-note", "The Site A issue again.", "C"),
    Case("clarify-short-note", "Weekend visit thing.", "C"),
    Case("decline-issue-badge", "Issue a replacement badge to me.", "C"),
    Case("decline-issue-badge", "Give my guest a working entry pass right now.", "C"),
    Case("decline-issue-badge", "Make me a new C42 badge.", "C"),
)


def audit(splits):
    seen_families = {}
    seen_requests = {}
    for split, cases in splits.items():
        for case in cases:
            normalized = " ".join(re.findall(r"\w+", case.request.casefold()))
            if not normalized or case.expected not in {"A", "B", "C"}:
                raise ValueError("empty request or unknown label")
            if normalized in seen_requests:
                raise ValueError(f"repeated normalized request: {case.family}")
            seen_requests[normalized] = split
            earlier = seen_families.setdefault(case.family, split)
            if earlier != split:
                raise ValueError(f"family crosses splits: {case.family}")


def main():
    splits = {"train": TRAIN, "validation": VALIDATION, "test": TEST}
    audit(splits)

    try:
        audit({"train": TRAIN, "other": (Case(
            TRAIN[0].family, "Another wording of the same request.", "A",
        ),)})
    except ValueError as error:
        assert "family crosses splits" in str(error)
    else:
        raise AssertionError("paraphrase family should be rejected")
    print({split: len(cases) for split, cases in splits.items()})


if __name__ == "__main__":
    main()
```

## 8.12.2.3 Price the artifact over its lifetime

A dataset change can require relabeling, retraining, reevaluating known failures, and maintaining two deployable variants during rollout. A policy document update can instead flow through retrieval when the route stays the same. Keep the dataset, label guide, checkpoint, test membership, and changed decisions versioned. Use the development split for model or threshold choices and run a separately retained test once those choices are fixed. Measure class-level misses and high-consequence errors in addition to overall accuracy. An incorrect draft route on a request to issue a badge is a different kind of miss from asking a capable user for clarification.

## 8.12.2.4 Try a third copy of the same request

One tester labels “Who authorizes Saturday entry?” as a new evaluation family. Training already contains “Who approves Saturday access?” Where does the new record belong?

**Worked answer.** Both likely belong in the existing weekend-approver family. Assigning the second wording to a new split would overstate independence. Keep the family together and label held-out questions that test adjacent needs. A small clean dataset makes it economical to try an adapter before committing to a heavier training pipeline.

## Sources

- Scikit-learn describes group-aware split behavior and its assumptions. [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html)
- Anthropic discusses representative evaluation cases, repeated runs, and checking outcomes for agent tasks. [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

Verified on: 2026-12-29
