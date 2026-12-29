<a id="topic-8-12-6"></a>
# 8.12.6 Compare held-out task performance, failures, latency, and cost against the base model

Guide’s adapter learned the training tokens more easily in the second epoch. The validation score stayed flat. Before treating the training run as a candidate for deployment, put the base and adapted routes on exactly the same new requests and track where their decisions differ.

## 8.12.6.1 Toggle the change you want to measure

The held-out comparison uses the same pinned model weights, tokenizer, prompt template, float32 dtype, and restricted route selection. For each input, both versions score A, B, and C at the same prompt boundary and take the largest of those three scores. The evaluator disables the adapter for the base condition. It warms both paths, excludes tokenization and model load from timed calls, and alternates the order inside each pair to reduce a systematic first-versus-second bias. It times a warm single-request model forward plus route selection. There is no network, queue, or free-form completion.

```python
with model.disable_adapter():
    base_result = timed_prediction(model, batch, label_ids)
tuned_result = timed_prediction(model, batch, label_ids)
```

The complete [evaluate_router.py](code/8.12.6/evaluate_router.py) runs with the setup from [8.12.5](QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5). Point `GUIDE_ADAPTER_PATH` at the adapter saved by that script to compare the exact artifact. Without that path the evaluator runs the same training recipe before testing. It reports every misrouted case alongside category totals.

```python file=evaluate_router.py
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
```

## 8.12.6.2 Read both the aggregate and the mistakes

| Measure in one CPU run | Base | Adapted |
| --- | ---: | ---: |
| Correct drafts | 6/6 | 0/6 |
| Correct policy lookups | 0/6 | 0/6 |
| Correct clarifications or declines | 0/6 | 5/6 |
| Overall | 6/18 | 5/18 |
| Median warm route time | 269.83 ms | 259.21 ms |
| p95 warm route time | 383.72 ms | 414.67 ms |
| Illustrative compute USD per 1,000 routes | 0.02355 | 0.02234 |

The base sent every held-out case to the draft path. The adapter sent 17 to C and the remaining badge-issuance request to B. It recovered five clarification or decline cases at the cost of all six correct draft routes, and neither arm found the policy route when expected. Lower loss on training inputs did not deliver useful held-out routing. This suggests class collapse on this sample, meaning each model leans heavily on one output class. A larger development experiment could investigate the labels, choice of prompt and token IDs, or a different decision head. Keep these test outcomes as part of the experiment record.

The p95 is the observation at rank `ceil(0.95 × n)` after sorting by duration, effectively the largest here with only 18 measurements. Both arms processed 1,330 input tokens across the test cases and made 18 route selections. For an illustrative, fully utilized serial machine priced at USD 0.30 an hour, the script multiplies mean seconds by 1,000 and divides by 3,600 seconds per hour before applying the cost rate. It does not include training, warmup, idle capacity, orchestration, or billed token prices. A second run reproduced the route outcomes, with medians of 301.53 ms for the base and 305.56 ms for the adapter. The reversal in median timing and the small sample leave the latency and cost comparison inconclusive.

## 8.12.6.3 Try moving the metric to the point of impact

Suppose Guide counts only “did it avoid routing an unsupported command to draft?” Which model appears better and what does that miss?

**Worked answer.** The adapted model appears better on that measure for these cases and still cannot reliably dispatch ordinary drafts or policy lookups. Track unsupported-action behavior alongside supported-route recall. Keep the application authorization invariant on both arms. With quality measured, the next design question is whether the serving budget can support the model at the prompt lengths and concurrency you need.

## Sources

- Anthropic discusses task-level outcomes and inspecting observed failures when evaluating agent systems. [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)
- PEFT 0.18.0 implements disabling adapters on a loaded model for the base comparison. [PEFT model source](https://github.com/huggingface/peft/blob/v0.18.0/src/peft/peft_model.py)

Verified on: 2026-12-29
