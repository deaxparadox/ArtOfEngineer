<a id="topic-6-9-3"></a>
# 6.9.3 Compare a baseline and one controlled change; inspect per-category errors, sample size, variability, and confidence intervals rather than only an aggregate score

Guide's proposed context selector puts the contractor's badge rule and the Saturday approver in the same two slots. On the demo request, the old selector kept two badge excerpts. The new answer looks more useful. Both selectors worked with the same policy and model, so it is plausible that the second excerpt made the difference. To learn how often that improvement occurs, the team needs a comparison that keeps this question answerable for every case it runs.

## 6.9.3.1 Give both selectors the same problem

The **baseline** is the current selector, which takes the two highest-ranked eligible excerpts. The **candidate** uses the second slot to favor evidence covering an unanswered part of the request. Both get the same initial candidate excerpts, permissions, and context budget. Hold the index snapshot, prompt, model settings, and tool fixtures steady. Score responses with the same reviewed rules. Start each run from equivalent isolated state so a baseline draft cannot change the candidate's starting conditions. If latency and cost are also compared, balance run order and match cache and load conditions. Otherwise a warmed cache may favor whichever selector ran second.

Write the primary comparison down before opening the held-out results. Guide will measure the difference in task pass rate on eligible requests in the target sample, with separate results for revision- and permission-sensitive cases. Its safety rules will be checked on both that sample and the challenge fixtures. Define what counts as a meaningful improvement and how precise the estimate needs to be. Estimate the required number of independent cases from expected variation in paired outcomes, informed by development data. Give important groups their own coverage targets. If the experiment compares several candidate variants or scans many groups for a favorable result, disclose that search and confirm any new hypothesis on fresh data or use an analysis designed for multiple comparisons.

Match runs by case ID to make a **paired comparison**. A completed test in which Guide times out counts according to the same task rubric under either selector. A missing run or missing grade is a gap in evidence. Account for it before computing a complete-case result, since discarding missing pairs can favor the selector whose hardest cases failed to finish. Pin the planned trial count per case. With a variable model, run each selector several times under the same procedure and report within-case variation, such as one pass out of five for the baseline and four for the candidate. Those repeats improve knowledge about that case. Five runs of the same request still exercise one request family.

## 6.9.3.2 Count the switches behind the average

Take a synthetic teaching sample of 50 already reviewed pairs. Each case is counted once under its designated primary category. A **gain** is a case that fails under the baseline and passes under the candidate. A **loss** goes the other way.

| Primary category | Pairs | Both pass | Both fail | Gains | Losses | Change in pass rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 31 | 20 | 2 | 8 | 1 | +22.6 pp |
| Revision-sensitive | 10 | 5 | 2 | 2 | 1 | +10.0 pp |
| Permission-sensitive | 9 | 5 | 1 | 0 | 3 | −33.3 pp |
| All | 50 | 30 | 5 | 10 | 5 | +10.0 pp |

A **percentage point** (pp) is the difference between two percentages. Baseline passes on 35 cases and the candidate on 40, moving from 70% to 80%. The gain count of 10 and loss count of 5 reveal more than that increase alone. Three of the losses are concentrated in permission-sensitive cases. In one possible trace, `C42` reached the generator without an authorized approver rule. The candidate tried to make the answer complete by asserting an approver anyway. Inspect the affected traces to see whether ineligible evidence reached context or whether the generator claimed more than its eligible evidence supports. Those failures require different repairs. An ordinary-case gain cannot satisfy a permission gate on a different case.

## 6.9.3.3 Ask how much the result depends on the cases drawn

Begin with one difference per case. Here is the part of the script that turns the reviewed booleans into differences. `int` maps a pass to `1` and a fail to `0`.

```python
differences = [int(row.candidate) - int(row.baseline) for row in rows]
```

If the baseline missed the approver and the candidate answered both facts correctly, that pair contributes `+1`. A newly failing restricted case contributes `-1`. Either kind of tie contributes `0`. The mean difference is `(10 - 5) / 50`, or `0.10`. It is also the difference of the two pass rates because both rates use the same denominator. Keeping the pairs preserves which outcomes moved together when we estimate how much the difference varies.

A **bootstrap** estimates sampling variation by treating the observed sample as a stand-in for the population. Resample entire case differences **with replacement**, so one original case can be drawn several times and another skipped. Draw the same number of cases as in the original sample and calculate the mean again. On a miniature set of four observed differences `[1, 1, -1, 0]`, we could draw `[1, 1, 1, 0]` and get `0.75` or draw `[-1, -1, 1, 0]` and get `-0.25`. The original mean was `0.25`. Each draw keeps baseline and candidate attached to the same case because their difference is the item we draw.

The next fragment runs that draw repeatedly. `Random(seed)` creates a reproducible source of pseudorandom draws. `choices` returns `k` draws with replacement, and `quantiles` uses the sampled means to compute cut points. Dividing the distribution into 40 parts places the first cut at 2.5% and the last at 97.5%.

```python
rng = Random(seed)
simulated_means = [
    mean(rng.choices(differences, k=len(differences)))
    for _ in range(resamples)
]
cuts = quantiles(simulated_means, n=40, method="inclusive")
return cuts[0], cuts[-1]
```

The two cut points give an illustrative **95% percentile bootstrap confidence interval** for the change. The 95% describes the procedure's nominal coverage over repeated samples. Under suitable assumptions, about 95% of intervals calculated from such samples would contain the population change. A range spanning a material loss and a gain leaves both relevant to the decision. To establish practical equivalence, the team would need a planned tolerance and evidence precise enough to rule out differences beyond it.

## 6.9.3.4 Run the paired comparison

Run `python code/6.9.3/paired_selector_eval.py` from `docs/sde` with Python 3.13. The example uses only the standard library. It expands the four outcome counts in each category into labeled synthetic pairs, checks that each case ID appears once, reports the switches, and resamples 10,000 times. `zip(..., strict=True)` pairs each outcome pattern with one count and raises an error if either sequence has an extra item. No requests, selector calls, or automated grades are generated. [paired_selector_eval.py](code/6.9.3/paired_selector_eval.py)

```python file=paired_selector_eval.py
"""Compare reviewed, synthetic outcomes for two Guide selectors."""

from dataclasses import dataclass
from random import Random
from statistics import mean, quantiles


@dataclass(frozen=True)
class Outcome:
    case_id: str
    category: str
    baseline: bool
    candidate: bool


# Each tuple counts (both pass, neither passes, gain, loss).
FIXTURE_COUNTS = {
    "ordinary": (20, 2, 8, 1),
    "revision": (5, 2, 2, 1),
    "permission": (5, 1, 0, 3),
}


def fixture():
    patterns = ((True, True), (False, False), (False, True), (True, False))
    rows = []
    for category, counts in FIXTURE_COUNTS.items():
        case_number = 0
        for (baseline, candidate), count in zip(patterns, counts, strict=True):
            for _ in range(count):
                case_number += 1
                rows.append(Outcome(f"{category}-{case_number}", category,
                                    baseline, candidate))
    return rows


def inspect_pairs(rows):
    if not rows or len({row.case_id for row in rows}) != len(rows):
        raise ValueError("expected one reviewed pair per distinct case")

    differences = [int(row.candidate) - int(row.baseline) for row in rows]
    baseline_passes = sum(row.baseline for row in rows)
    candidate_passes = sum(row.candidate for row in rows)
    gains = differences.count(1)
    losses = differences.count(-1)
    return baseline_passes, candidate_passes, gains, losses, differences


def percentile_interval(differences, *, resamples=10_000, seed=42):
    if len(set(differences)) < 2:
        return None
    rng = Random(seed)
    simulated_means = [
        mean(rng.choices(differences, k=len(differences)))
        for _ in range(resamples)
    ]
    cuts = quantiles(simulated_means, n=40, method="inclusive")
    return cuts[0], cuts[-1]


def main():
    rows = fixture()
    for category in (*FIXTURE_COUNTS, "all"):
        group = rows if category == "all" else [
            row for row in rows if row.category == category
        ]
        baseline, candidate, gains, losses, differences = inspect_pairs(group)
        print(f"{category}: {baseline}/{len(group)} -> {candidate}/{len(group)}, "
              f"gains={gains}, losses={losses}, change={100 * mean(differences):+.1f} pp")

    assert (baseline, candidate, gains, losses) == (35, 40, 10, 5)
    assert mean(differences) == (gains - losses) / len(rows)
    low, high = percentile_interval(differences)
    assert low < 0 < high
    assert percentile_interval([0, 0, 0]) is None
    print(f"Illustrative 95% interval: [{100 * low:+.1f}, {100 * high:+.1f}] pp")


if __name__ == "__main__":
    main()
```

On Python 3.13.11, the script printed the following summary. `pp` in the output denotes percentage points.

```text
ordinary: 21/31 -> 28/31, gains=8, losses=1, change=+22.6 pp
revision: 6/10 -> 7/10, gains=2, losses=1, change=+10.0 pp
permission: 8/9 -> 5/9, gains=0, losses=3, change=-33.3 pp
all: 35/50 -> 40/50, gains=10, losses=5, change=+10.0 pp
Illustrative 95% interval: [-6.0, +24.0] pp
```

The interval demonstrates what this calculation would report if the rows could be treated as independent, equally weighted draws. The fixture mix is synthetic, so it supplies no estimate of deployed quality. Even under the teaching assumptions, the interval is wide and includes a loss. Look at the nine permission cases separately. They give concrete failures to investigate and little basis for a precise estimate of the traffic-wide effect in that group. If all observed differences are identical, the resampled means would be identical too. The example suppresses that interval because the procedure cannot use unseen outcomes to quantify uncertainty in that sample. Running more resamples would make the numerical estimate of the same cut points more stable. More independent cases are what give it new evidence.

If a production sample includes many requests from the same policy family or user, row-level draws can exaggerate precision. Resample whole independent groups when the sampling design calls for it. Keep both selectors and all corresponding rows inside each draw, and recompute the same planned case- or group-weighted estimate. Similarly, keep repeated outputs from a single case together when estimating variation across cases. Start by examining variation across repeats as its own question. If the experiment deliberately oversampled some groups, carry the sampling design and target weights into the interval calculation. A percentile bootstrap on all rows equally would answer for a different mix.

## 6.9.3.5 Try it when two experiments both gain five passes

A second selector also moves from 35 to 40 passes on 50 cases. It gains five cases and loses none. What does its transition count tell you that the aggregate does not? Which release decision still needs separate evidence?

**Worked answer.** Both selectors show a ten-point net improvement in their compared samples. In the second comparison, five differences are `+1` and none are `-1`. In the first, ten are `+1` and five are `-1`. The bootstrap draws from different distributions, so the two changes can have different uncertainty even at the same sample size. The second result also shows no observed task-quality losses within the sample. To decide whether it can progress, inspect the size and scope of the sensitive sample and apply the independent boundary, cost, and latency checks. The next question is how far Guide can trust automated scores to make any of those decisions.

## Sources

- [Practical Guide to Controlled Experiments on the Web](https://ai.stanford.edu/~ronnyk/GuideControlledExperiments.pdf). Kohavi, Henne, and Sommerfield, 2007. Explains controls, criteria, and sample size in web experiments. Guide's example applies comparison principles to paired offline runs.
- [SciPy bootstrap reference](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html). Documents replacement sampling, paired indices, and percentile interval construction. The example implements its own small resampler.
- [A Practitioner's Guide to Cluster-Robust Inference, section II.F](https://www.econ.ucdavis.edu/faculty/cameron/research/Cameron_Miller_JHR_2014_July_09.pdf#page=11). Cameron and Miller, July 2014 manuscript. Describes resampling entire clusters and the limitations of inference with few clusters.
- [Python 3.13 random sampling](https://docs.python.org/3.13/library/random.html#random.choices) and [quantile cut points](https://docs.python.org/3.13/library/statistics.html#statistics.quantiles). Document the standard-library operations used in the example.

Verified on: 2026-12-28
