<a id="topic-6-6-7"></a>
# 6.6.7 Drift

Weeks after Guide clears the release gate, the share of correct answers falls from 91% to 83% in two equally sized review samples. The deployed prompt and model identifiers are the same. During that time Acme added a weekend shift, and many more questions now concern contractor and site rules. Did Guide get worse at the same work, or is it doing a larger share of work it already found difficult?

## 6.6.7.1 Compare the mix before blaming the model

**Input drift** is a change over time in the distribution of requests or input characteristics. Guide can watch the share of routine lookups, permission-sensitive questions, and requests about a revised policy. A policy owner reviews two illustrative samples of 1,000 attempts. The samples cover their respective windows and use the same categories and review criteria.

| Group | Earlier correct / reviewed | Current correct / reviewed | Correct within group |
| --- | ---: | ---: | ---: |
| Ordinary lookup | 760 / 800 | 380 / 400 | 95% in both windows |
| Permission- or revision-sensitive | 150 / 200 | 450 / 600 | 75% in both windows |
| Overall | 910 / 1,000 | 830 / 1,000 | 91% earlier, 83% current |

The sensitive group grows from 20% to 60% of the sample. It has a lower pass rate in both windows, so giving it more weight lowers the aggregate. Ask what the current rates would produce under the earlier mix. Multiply 95% by the earlier ordinary share of 80%, and 75% by the earlier sensitive share of 20%. Their sum is 91%. This **fixed-mix comparison** makes the effect of changing weights visible. The observed 83% still describes what today's reviewed users got. Equal group averages can also hide changes within a broad group. Retain counts, review how the sample was drawn, and inspect subgroups when the operational consequence justifies it.

## 6.6.7.2 Ask whether the correct answer changed

Now suppose Acme publishes Site Operations revision 10. Starting on its effective date, the site access manager takes over weekend approvals. Before the change, Guide's shift-supervisor answer was correct for the same site and role. For the equivalent present-day question, that answer is wrong. In supervised machine learning, **concept drift** refers to a change in how the correct outcome relates to the measured inputs over time. Guide sees the analogous failure when a policy changes and the version or effective date that determines the correct answer is absent from the system's decision. Once that date and authoritative revision are part of the case, both answers can remain correct for their own time.

Check which revision the source owner published, which it made effective, which revision the index contains, and which excerpt reached the model. If `W9` appears where the current case needs `W10`, trace publication and ingestion as in [6.3.28](QA-6.3.28-stale-vector-index.md#topic-6-3-28). If `W10` was supplied but Guide still says shift supervisor, check generation against the new evidence. If Guide correctly names the site access manager while the evaluator expects the shift supervisor, version the evaluation reference. Keep an historical case for the old rule and create a current one for the new rule. A single score cannot tell these cases apart.

## 6.6.7.3 Keep independent comparisons running

Keep a fixed set of historical regression cases with frozen authorized evidence alongside a reviewed sample of current requests and applicable sources. A fixed-case regression is reason to inspect serving configuration, dependencies, or measurement. When the same saved answer changes grade under a new judge, measure the grader change separately, using the reviewed labels from [6.6.5](QA-6.6.5-llm-as-judge-limits.md#topic-6-6-5). When fixed outputs still score the same and the current set fails, compare request mix, effective policy, and authorized retrieval results for the current cases.

Track the signals the team can act on. Guide follows category shares and counts, publishes index freshness and policy revision evidence, and reviews examples of wrong answers and excessive abstention. Group by bounded attributes where possible and use access-controlled cases for sensitive detail, as in [6.5.4](QA-6.5.4-cardinality-cost.md#topic-6-5-4). User reports provide useful examples but miss many errors that nobody reports. Sample both successful-looking and failed interactions for review. Check whether a shift persists through comparable periods before interpreting an aggregate. A verified critical failure still calls for immediate attention.

## 6.6.7.4 Try it when two things change at once

Guide's current sample contains more sensitive cases, and its pass rate for those cases falls from 75% to 65%. Ordinary cases still pass at 95%. Using the earlier 80/20 mix, what is the new fixed-mix pass rate? What should the team inspect?

**Worked answer.** The fixed-mix rate is `0.8 × 95% + 0.2 × 65% = 89%`. That is below the original 91%, so the changed weights alone no longer explain the decline. Under the current 40/60 mix the aggregate is 77%. Review misses inside the sensitive group and check whether its internal mix, source revisions, retrieval behavior, or grading changed. The two calculations tell you where to look. They do not identify the cause by themselves.

Guide's evaluations became more useful each time a score was tied to a specific observation, from a missing passage to an incorrect draft. Keep the evidence and the conditions that make it valid. Then a change in the score gives the next engineer a question they can investigate.

## Sources

- [Rabanser, Günnemann, and Lipton, Failing Loudly](https://proceedings.neurips.cc/paper/2019/hash/846c260d715e5b854ffad5f70a516c88-Abstract.html), NeurIPS 2019, studies detecting dataset shift and determining whether it harms performance.
- [Gama et al., A Survey on Concept Drift Adaptation](https://mpechen.win.tue.nl/publications/pubs/Gama_ACMCS_AdaptationCD_accepted.pdf), author copy of the 2014 ACM Computing Surveys article, distinguishes input distribution changes from changes in the input-to-target relationship.
- [Google, Rules of Machine Learning](https://developers.google.com/machine-learning/guides/rules-of-ml) discusses changes over time, later evaluation samples, and discrepancies between offline and serving pipelines.
- [NIST AI 600-1, Generative Artificial Intelligence Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf), 2024, discusses post-deployment monitoring, provenance, and structured feedback.

Verified on: 2026-12-28
