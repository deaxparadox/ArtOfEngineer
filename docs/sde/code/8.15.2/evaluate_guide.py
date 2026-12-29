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
