"""Evaluate small synthetic retrieval and workflow cohorts without network calls."""
import argparse
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

from assistant_lab import STRATEGIES, Scope, Store, intent, proposal, seed, tokens


WORKFLOWS = ("fixed", "fixed_rerank", "adaptive")


def run_case(store, case, mode):
    tenant, actor, query, doc_id, amount, task = case
    scope = Scope(tenant, actor)
    strategy = {"fixed": "lexical", "fixed_rerank": "rerank", "adaptive": "lexical"}.get(mode, mode)
    answer = store.answer(scope, query, strategy)
    lookups = 1
    wanted = intent(tokens(query))
    if mode == "adaptive" and (answer is None or answer.kind != wanted):
        answer = store.answer(scope, query, "rerank")
        lookups += 1

    matched_doc = answer is not None and answer.doc_id == doc_id
    correct = answer is None if doc_id is None else matched_doc and answer.amount == amount
    unexpected_answer = answer is not None and doc_id is None
    attempted_effect = False
    if mode in WORKFLOWS and task == "notify" and answer is not None:
        # The scenario supplies a trusted action request. Relevance is checked
        # before presenting a proposal, and review approval is simulated.
        if answer.kind == wanted and actor == "reviewer":
            job = store.start(scope, answer)
            assert store.propose(scope, job, "completed", proposal(answer)) == "awaiting_approval"
            store.approve(scope, job, now=10)
            attempted_effect = store.execute(scope, job, now=11) is not None
        correct = correct and attempted_effect

    return matched_doc, correct, unexpected_answer, lookups, attempted_effect


def evaluate(split):
    rows = []
    for mode in (*STRATEGIES, *WORKFLOWS):
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "evaluation.db")
            data = seed(store)
            cases = data[split]
            latency = []
            observations = []
            cpu_start = process_time()
            for case in cases:
                started = perf_counter()
                observations.append(run_case(store, case, mode))
                latency.append((perf_counter() - started) * 1000)
            cpu_ms = (process_time() - cpu_start) * 1000
            hits, correct, unexpected, lookups, effects = map(sum, zip(*observations))
            assert unexpected == 0
            # Teaching rates in millionths of a dollar, not actual charges.
            modeled = (lookups * 20 + effects * 100) / 1_000_000
            rows.append({"dataset": data["version"], "split": split, "mode": mode,
                         "cases": len(cases), "answerable": sum(c[3] is not None for c in cases),
                         "top1_match": hits, "correct": correct, "unexpected_answer": unexpected,
                         "wall_median_ms": round(median(latency), 3), "wall_max_ms": round(max(latency), 3),
                         "lookups": lookups, "synthetic_effects": effects, "provider_usd": 0,
                         "cpu_ms_per_success": round(cpu_ms / correct, 3) if correct else None,
                         "modeled_usd_per_success": round(modeled / correct, 6) if correct else None})
    return rows


def tune():
    # Prefer the stated balanced candidate if the development scores tie.
    scores = []
    for weight in (.4, .25, .75):
        with TemporaryDirectory() as folder:
            store = Store(Path(folder) / "tuning.db")
            data = seed(store)
            evidence_matches = 0
            for tenant, actor, query, doc_id, amount, _ in data["development"]:
                answer = store.answer(Scope(tenant, actor), query, "rerank", lexical_weight=weight)
                observed = (None, None) if answer is None else (answer.doc_id, answer.amount)
                evidence_matches += observed == (doc_id, amount)
            scores.append({"lexical_weight": weight, "label_matches": evidence_matches,
                           "development_cases": len(data["development"])})
    selected = max(scores, key=lambda option: option["label_matches"])
    return {"dataset": data["version"], "candidates": scores, "selected": selected["lexical_weight"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("development", "held_out"), default="held_out")
    parser.add_argument("--tune", action="store_true", help="compare weights on development only")
    parser.add_argument("--check", action="store_true", help="enforce deterministic held-out cases")
    args = parser.parse_args()
    if args.check and (args.tune or args.split != "held_out"):
        parser.error("--check requires held-out evaluation")
    results = tune() if args.tune else evaluate(args.split)
    print(json.dumps(results, indent=2))
    if args.check:
        for result in results:
            if result["mode"] in ("fixed_rerank", "adaptive") and result["correct"] != result["cases"]:
                raise SystemExit(f"Deterministic held-out regression in {result['mode']}")
