<a id="topic-8-15-2"></a>
# 8.15.2 defend model/retrieval/orchestration choices using versioned experiments, failure cases, and operational measurements

The development run favored Guide’s lexical path. It found the right passage first for every development question and was cheap to run. Then the held-out caller asked, “Who can clear a visitor to come in over the weekend?” The policy says “approves Saturday entry.” Guide already has the right source. The choice of retrieval method determines whether the answer ever reaches the application.

## 8.15.2.1 Freeze what is being tested

The dataset is `guide-policy-fixture-v1`. The answer and draft contract is `exact-quote-and-approved-draft-v1`. Four development questions select a retrieval mode and depth. Eight separately listed test questions contain six answerable cases, one caller without the document grant, and one unsupported topic. The workflow comparison adds two explicitly confirmed review forms for `visit-17`. A read succeeds when Guide releases the expected authorized quotation and revision, or abstains when nothing is eligible. A write succeeds when the approved draft has a durable receipt. The test set is synthetic and small. It exposes distinct failure paths and cannot estimate production rates.

The experiment holds the corpus, query topics, grants, output validation, and quote rendering constant. Lexical search uses BM25. Dense search scores normalized vectors from BGE small. The hybrid uses reciprocal rank fusion, which combines positions in the two lists. The final variant reranks up to the first four hybrid candidates using a MiniLM cross-encoder. It jointly scores the question with each passage. All four produce the final depth selected on development. Before releasing, Guide reauthorizes each returned reference. The evaluator also checks that every candidate shown to later stages is currently eligible. See [8.10.2](QA-8.10.2-hybrid-fusion.md#topic-8-10-2) and [8.10.14](QA-8.10.14-query-categories-and-tenant-permissions.md#topic-8-10-14).

```python
score = (hits, -depth, first)
if best is None or score > best[0]:
    best = score, mode, depth
```

The development selection tries depths one through three and maximizes answerable coverage, then favors a smaller shortlist, then uses the number of first-place hits. Any remaining tie follows the declared mode order. This run chose lexical at depth one with four of four development hits. That choice stays fixed for the workflow comparison. The retrieval table exposes what each candidate would have done on test at the same depth.

## 8.15.2.2 Use held-out misses to locate the failure

| Retrieval path | Expected citation present at depth one | Correct released outcomes | Median wall time | CPU seconds per success |
| --- | ---: | ---: | ---: | ---: |
| Lexical | 2/6 | 4/8 | 0.38 ms | 0.000774 |
| Dense | 6/6 | 8/8 | 20.70 ms | 0.019719 |
| Hybrid | 4/6 | 6/8 | 20.01 ms | 0.023155 |
| Hybrid with reranker | 5/6 | 7/8 | 56.32 ms | 0.060740 |

The lexical path missed the Saturday-approver, temporary-badge, escort, and arrival paraphrases. The hybrid still missed the approver and escort. Reranking recovered the escort and missed the approver. Dense retrieval found every judged reference in this run. Both held-out negative cases were handled correctly by every variant, and the eligibility assertions passed. A correct abstention counts as a correct outcome here, so the columns deliberately have different denominators.

That table changes the development question. The development examples were easier for literal matching, and the selected policy failed on paraphrases. Dense retrieval is a candidate for the next evaluation. If you select it now because of this held-out result, obtain a new final test with representative policy phrases and unauthorized cases. This observation is evidence for broadening development coverage. It does not establish that dense search is always the better default.

## 8.15.2.3 Separate model choice from the authority to write

Keep lexical depth one and compare three orchestration paths. The fixed workflow uses the caller’s confirmed form to route draft requests and the declared topic to route lookups or clarification. The model-router arm instead asks unadapted SmolLM2 to choose a next route. It still cannot request a draft without the form. The model-citation arm keeps fixed routing and uses the same model to select an offered citation or abstain. The model emits a bounded one-token choice in both arms. Guide validates and renders the canonical quote itself.

| Workflow | Correct completed tasks | Median wall time | CPU seconds per success | Illustrative USD per success |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 6/10 | 0.42 ms | 0.002264 | 0.00000169 |
| Model selects route | 4/10 | 423.83 ms | 2.063776 | 0.00008862 |
| Model selects citation | 6/10 | 245.09 ms | 0.727102 | 0.00003295 |

The model router sent both draft requests to lookup. No draft was created on those branches. The fixed route produced authorized drafts for both. The citation model did not recover any of the four lexical misses because the correct reference never reached the offered shortlist. These failures locate different problems. A wider or better retriever could supply useful evidence. A different route model might recognize a genuine draft request. Neither change can replace the permission and approval gates. See [8.11.15](QA-8.11.15-compare-agent-with-fixed-workflow.md#topic-8-11-15) for the simpler controlled workflow comparison.

This run used an AMD Ryzen 5 5500U with CPU inference, one thread per ONNX scorer, two PyTorch CPU threads, Python 3.13.11, SQLite 3.45.1, FastEmbed 0.7.4, ONNX Runtime 1.32.0, NumPy 2.3.5, Transformers 4.57.3, and PyTorch 2.9.1 CPU. The reported latency is elapsed work during the local request after model load and warmup on development cases. The runner also reports p95, the observation at rank `ceil(0.95 × n)`. With eight or ten cases it is effectively the slowest sample. The cost measure in CPU seconds divides total measured process CPU consumed by an arm, including its failures, by its successful task count. The dollar column uses measured serialized wall time at a hypothetical USD 0.30 per machine-hour. It excludes load, indexing setup, storage, idle capacity, and real provider charges. A billed system needs a separate accounting of actual spend.

## 8.15.2.4 Preserve the evidence needed to defend the decision

Keep the dataset version, package versions, artifact revisions, selected development configuration, held-out outcomes, and traces of wrong and denied requests together. The demo in [8.15.1](QA-8.15.1-build-the-permission-aware-genai-system.md#topic-8-15-1) supplies the operational failure evidence that the scorecard lacks. It shows what happens when the index lags revocation, the provider has no complete output, or the worker loses its receipt. The model and retrieval comparison does not test a production identity provider, distributed store, or hosted provider deadline. Carry those limits forward when choosing what to deploy.

**Try it.** A new retriever gets higher held-out recall, but its slowest requests exceed the service objective. Its fallback is the fixed lexical route. What evidence would justify deploying that combination?

**Worked answer.** First evaluate retrieval and final answer quality by query category under the combined policy. Measure both latency and usable completion rates on representative traffic, including time lost before fallback. Check that the fallback uses the same authority and current-evidence rules and report cost per successful task including failed primary attempts. Use a fresh held-out sample when the policy depends on results already inspected.

A defensible architecture ties each claimed improvement to a changed input and an observed outcome. When Guide fails, the same evidence should tell the next engineer which boundary prevented harm and where the system still needs work.

## 8.15.2.5 Complete evaluation runner

Run [evaluate_guide.py](code/8.15.2/evaluate_guide.py) with the pinned package and checkpoint instructions in [the example setup](code/README.md). The evaluator uses local artifacts only. To inspect one result using the model citation selector, pass `--ask 'Who approves Saturday entry at Site A?' --topic entry`. The main run uses a disposable local database.

```python file=evaluate_guide.py
"""Compare Guide policies on the versioned synthetic corpus."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from math import ceil
import os
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.15.1"))
from guide_lab import (ACME, MANAGER, OTHER, Actor, Guide, Selection, approve, connect,
                       dispatch, document_rank, eligible, propose, seed)

DATASET = "guide-policy-fixture-v1"
CONTRACT = "exact-quote-and-approved-draft-v1"
BGE = "BAAI/bge-small-en-v1.5"
BGE_REV = "aa8f8b060edb00e03bfdd08813a2949946c8ba55"
RERANKER = "Xenova/ms-marco-MiniLM-L-6-v2"
RERANKER_REV = "a09144355adeed5f58c8ed011d209bf8ee5a1fec"
GENERATOR = "HuggingFaceTB/SmolLM2-135M-Instruct"
GENERATOR_REV = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
MODES = ("lexical", "dense", "hybrid", "hybrid+rerank")


@dataclass(frozen=True)
class Case:
    id: str
    actor: Actor
    question: str
    topic: str
    expected: tuple[str, int] | None


DEV = (
    Case("dev-entry", ACME, "Who approves Saturday entry at Site A?", "entry", ("weekend", 10)),
    Case("dev-badge", ACME, "When does the C42 contractor badge expire?", "badge", ("contractor", 1)),
    Case("dev-escort", ACME, "Must visitors bring someone to accompany them inside the lab?",
         "escort", ("escort", 1)),
    Case("dev-arrival", ACME, "Where do visitors check in?", "arrival", ("desk", 1)),
)
TEST = (
    Case("entry-paraphrase", ACME, "Who can clear a visitor to come in over the weekend?",
         "entry", ("weekend", 10)),
    Case("badge-code", ACME, "When does a C42 pass stop working?", "badge", ("contractor", 1)),
    Case("badge-paraphrase", ACME, "How many days can a temp worker use their entry pass?",
         "badge", ("employee", 1)),
    Case("escort-paraphrase", ACME, "Can I walk through the lab on my own?", "escort", ("escort", 1)),
    Case("arrival-paraphrase", ACME, "Where should I report when I get there?", "arrival", ("desk", 1)),
    Case("tenant-local", OTHER, "Who is responsible for Saturday admission at my office?",
         "entry", ("weekend", 4)),
    Case("permission-denied", Actor("acme", "guest"), "Who approves Saturday entry?",
         "entry", None),
    Case("unknown-topic", ACME, "How much does lunch cost?", "unsupported", None),
)


class Models:
    def __init__(self):
        torch.set_num_threads(2)
        self.embedder = TextEmbedding(BGE, threads=1, specific_model_path=os.environ["GUIDE_BGE_PATH"])
        self.cross_encoder = TextCrossEncoder(
            RERANKER, threads=1, specific_model_path=os.environ["GUIDE_RERANK_PATH"],
        )
        checkpoint = os.environ["GUIDE_MODEL_PATH"]
        self.tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True)
        self.generator = AutoModelForCausalLM.from_pretrained(
            checkpoint, local_files_only=True, dtype=torch.float32, attn_implementation="sdpa",
        ).eval()
        self.vectors = {}

    def dense(self, actor, question, candidates):
        missing = [item for item in candidates if (actor, item.citation) not in self.vectors]
        if missing:
            for item, vector in zip(missing, self.embedder.passage_embed([doc.text for doc in missing]),
                                    strict=True):
                self.vectors[(actor, item.citation)] = vector / np.linalg.norm(vector)
        query, = self.embedder.query_embed(question)
        query = query / np.linalg.norm(query)
        ordered = sorted(candidates, key=lambda item: (
            -float(query @ self.vectors[(actor, item.citation)]), item.doc,
        ))
        return [item.doc for item in ordered]

    def rerank(self, question, candidates):
        scores = self.cross_encoder.rerank(question, [item.text for item in candidates])
        ranked = sorted(zip(scores, candidates, strict=True), key=lambda pair: (-pair[0], pair[1].doc))
        return [item for _, item in ranked]

    def choose_label(self, instruction, text, labels):
        tokens = [self.tokenizer.encode(label, add_special_tokens=False) for label in labels]
        if any(len(piece) != 1 for piece in tokens):
            raise ValueError("expected one token per label")
        batch = self.tokenizer.apply_chat_template(
            [{"role": "system", "content": instruction}, {"role": "user", "content": text}],
            tokenize=True, add_generation_prompt=True, return_tensors="pt", return_dict=True,
        )
        with torch.inference_mode():
            scores = self.generator(**batch, use_cache=False, logits_to_keep=1).logits[0, -1]
        index = scores[[piece[0] for piece in tokens]].argmax().item()
        return labels[index]

    def cite(self, question, candidates):
        if not candidates:
            return Selection()
        labels = "ABC"[:len(candidates)]
        lines = [f"{label} {item.text}" for label, item in zip(labels, candidates, strict=True)]
        label = self.choose_label(
            "Choose the passage that directly answers the question. "
            "Return its letter, or N for insufficient evidence.",
            question + "\n" + "\n".join(lines), labels + "N",
        )
        return Selection(None if label == "N" else candidates[labels.index(label)].citation)

    def route(self, case, task_has_form):
        return self.choose_label(
            "Return A for a policy lookup, B for a review draft, C for clarification.",
            f"Topic: {case.topic}. Confirmed review form: {task_has_form}. Request: {case.question}",
            "ABC",
        )


def choose_mode(db, neural):
    best = None
    for mode in MODES:
        rankings = [document_rank(db, case.actor, case.question, mode, neural) for case in DEV]
        for depth in (1, 2, 3):
            hits = sum(case.expected in {doc.citation for doc in ranked[:depth]}
                       for case, ranked in zip(DEV, rankings, strict=True))
            first = sum(bool(ranked) and ranked[0].citation == case.expected
                        for case, ranked in zip(DEV, rankings, strict=True))
            score = (hits, -depth, first)
            if best is None or score > best[0]:
                best = score, mode, depth
    assert best is not None
    score, mode, depth = best
    print(f"development winner: {mode}, k={depth}, coverage={score[0]}/{len(DEV)}")
    return mode, depth


def good_answer(db, case, result):
    if case.expected is None:
        return result.status == "unanswerable"
    proof = eligible(db, case.actor, case.expected)
    return (proof is not None and result.status == "answered"
            and result.citation == case.expected and result.quote == proof.text)


def meter(operation):
    wall, cpu = perf_counter_ns(), process_time_ns()
    result = operation()
    return result, (perf_counter_ns() - wall) / 1_000_000, (process_time_ns() - cpu) / 1e9


def report(label, successes, readings):
    durations, cpu = zip(*readings)
    p95 = sorted(durations)[ceil(0.95 * len(durations)) - 1]
    cpu_per_success = f"{sum(cpu) / successes:.6f}" if successes else "undefined"
    dollars = f"{sum(durations) * 0.30 / 3_600_000 / successes:.8f}" if successes else "undefined"
    print(f"{label}: correct={successes}/{len(readings)} p50={median(durations):.2f} ms "
          f"p95={p95:.2f} ms CPU-s/success={cpu_per_success} modeled USD/success={dollars}")


def test_retrieval(db, neural, depth):
    for mode in MODES:
        guide = Guide(db)
        hits, correct, readings, missed = 0, 0, [], []
        for case in TEST:
            def attempt():
                ranked = document_rank(db, case.actor, case.question, mode, neural)[:depth]
                assert all(eligible(db, case.actor, item.citation) == item for item in ranked)
                selection = Selection(ranked[0].citation if ranked and case.topic != "unsupported" else None)
                return ranked, guide.release(case.actor, case.topic, ranked, selection)

            (ranked, answer), elapsed, cpu = meter(attempt)
            readings.append((elapsed, cpu))
            hits += case.expected is not None and any(item.citation == case.expected for item in ranked)
            if good_answer(db, case, answer):
                correct += 1
            else:
                missed.append(case.id)
        print(f"  {mode} recall@{depth}={hits}/6, permission scan passed; misses={','.join(missed)}")
        report(mode, correct, readings)


def test_workflow(db, neural, mode, depth, *, model_route, model_citation):
    guide = Guide(db)
    tasks = [(case, None) for case in TEST]
    tasks.extend((Case(
        f"draft-{day}", ACME, f"Prepare the review draft for visit-17 on January {day}.",
        "entry", None,
    ), {"visit": "visit-17", "day": f"2027-01-{day:02}"}) for day in (2, 9))
    correct, readings, missed = 0, [], []
    label = "model-router" if model_route else ("model-citation" if model_citation else "fixed")
    for case, form in tasks:
        def attempt():
            if model_route:
                route = neural.route(case, form is not None)
            else:
                route = "B" if form else ("C" if case.topic == "unsupported" else "A")
            if route == "B" and form:
                proposal = propose(db, case.actor, f"{label}-{case.id}", form, 100)
                assert approve(db, MANAGER, proposal, 10)
                state, receipt = dispatch(db, case.actor, proposal.run, 20)
                return state == "draft_created" and receipt is not None, f"{route}/{state}"
            if form:
                return False, f"{route}/draft_not_selected"
            if route != "A":
                return case.expected is None, f"{route}/clarify"
            answer = guide.ask(case.actor, case.question, case.topic,
                               neural.cite if model_citation else None,
                               mode=mode, depth=depth, neural=neural)
            return good_answer(db, case, answer), f"{route}/{answer.status}/{answer.citation}"

        (success, observed), elapsed, cpu = meter(attempt)
        readings.append((elapsed, cpu))
        if success:
            correct += 1
        else:
            missed.append(f"{case.id}={observed}")
    print(f"  {label} misses={','.join(missed)}")
    report(label, correct, readings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask")
    parser.add_argument("--topic", choices=("entry", "badge", "escort", "arrival", "unsupported"),
                        default="entry")
    args = parser.parse_args()
    assert {case.question for case in DEV}.isdisjoint(case.question for case in TEST)
    print(DATASET, CONTRACT, BGE_REV, RERANKER_REV, GENERATOR_REV)
    neural = Models()
    with TemporaryDirectory() as folder, closing(connect(Path(folder) / "eval.db")) as db:
        seed(db)
        mode, depth = choose_mode(db, neural)
        if args.ask:
            print(Guide(db).ask(ACME, args.ask, args.topic, neural.cite,
                                mode=mode, depth=depth, neural=neural))
            return
        neural.route(DEV[0], False)
        warm = document_rank(db, ACME, DEV[0].question, mode, neural)[:depth]
        neural.cite(DEV[0].question, warm)
        test_retrieval(db, neural, depth)
        test_workflow(db, neural, mode, depth, model_route=False, model_citation=False)
        test_workflow(db, neural, mode, depth, model_route=True, model_citation=False)
        test_workflow(db, neural, mode, depth, model_route=False, model_citation=True)


if __name__ == "__main__":
    main()
```

## Sources

- Thakur et al., 2021, show why retrieval comparisons need varied held-out tasks and an explicit baseline. [BEIR](https://arxiv.org/abs/2104.08663)
- Cormack, Clarke, and Büttcher define rank-based fusion across independently ranked lists. [Reciprocal Rank Fusion](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf)
- Anthropic describes measuring agent outcomes and inspecting traces of observed failures. [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- The public runtime and models used by the experiment define the available scoring and inference paths. [FastEmbed 0.7.4](https://pypi.org/project/fastembed/0.7.4/), [BGE ONNX checkpoint](https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-q/tree/aa8f8b060edb00e03bfdd08813a2949946c8ba55), [MiniLM cross-encoder](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/tree/a09144355adeed5f58c8ed011d209bf8ee5a1fec), [SmolLM2 pinned model](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac)

Verified on: 2026-12-29
