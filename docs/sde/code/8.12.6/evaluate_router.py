import os
from pathlib import Path
import sys
from math import ceil
from statistics import mean, median
from time import perf_counter_ns

from peft import PeftModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.12.5"))
from train_router import TEST, encode, fit, predict, setup

HOURLY_PRICE = 0.30  # Illustrative machine-hour rate in USD.


def timed_prediction(model, inputs, label_ids):
    start = perf_counter_ns()
    answer, = predict(model, inputs, label_ids)
    return answer, (perf_counter_ns() - start) / 1_000_000


def report(label, readings):
    predicted = [answer for answer, _ in readings]
    milliseconds = [elapsed for _, elapsed in readings]
    correct = sum(case.expected == answer for case, answer in zip(TEST, predicted, strict=True))
    p95 = sorted(milliseconds)[ceil(0.95 * len(milliseconds)) - 1]
    per_thousand = mean(milliseconds) * HOURLY_PRICE * 1_000 / 3_600_000
    print(f"{label}: {correct}/{len(TEST)} median={median(milliseconds):.2f} ms "
          f"p95={p95:.2f} ms modeled USD/1k={per_thousand:.5f}")
    for family in dict.fromkeys(case.family for case in TEST):
        selected = [(case.expected, answer) for case, answer in zip(TEST, predicted)
                    if case.family == family]
        print(f"  {family}: {sum(want == got for want, got in selected)}/{len(selected)}")
    return predicted


def main():
    tokenizer, base, label_ids = setup()
    adapter_path = os.environ.get("GUIDE_ADAPTER_PATH")
    if adapter_path is None:
        model, _, _, _ = fit(tokenizer, base, label_ids)
    else:
        model = PeftModel.from_pretrained(base, adapter_path).eval()

    inputs = [encode(tokenizer, [case]) for case in TEST]
    for batch in inputs[:3]:
        with model.disable_adapter():
            predict(model, batch, label_ids)
        predict(model, batch, label_ids)

    base_results, tuned_results = [], []
    for i, batch in enumerate(inputs):
        if i % 2 == 0:
            with model.disable_adapter():
                base_result = timed_prediction(model, batch, label_ids)
            tuned_result = timed_prediction(model, batch, label_ids)
        else:
            tuned_result = timed_prediction(model, batch, label_ids)
            with model.disable_adapter():
                base_result = timed_prediction(model, batch, label_ids)
        base_results.append(base_result)
        tuned_results.append(tuned_result)

    before = report("base", base_results)
    after = report("tuned", tuned_results)
    tokens = sum(batch["attention_mask"].sum().item() for batch in inputs)
    print(f"each arm: input tokens={tokens}, route selections={len(inputs)}")
    for i, (case, baseline, tuned) in enumerate(zip(TEST, before, after), 1):
        if case.expected != baseline or case.expected != tuned:
            print(f"case {i:02} ({case.family}): expected {case.expected}, base {baseline}, tuned {tuned}")
    assert set(before + after) <= {"A", "B", "C"}


if __name__ == "__main__":
    main()
