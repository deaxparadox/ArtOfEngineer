<a id="topic-8-12-10"></a>
# 8.12.10 Profile a small local model when resources permit; document hardware limits

Guide is slow on a longer Site A packet. A single “inference time” cannot tell us whether reading the prompt, generating later tokens, or waiting in a queue caused it. Run the model locally with a short and a longer prompt and measure the operations separately.

## 8.12.10.1 Define the clock and workload

The lab profiles the same pinned SmolLM2-135M-Instruct base on a Linux x86-64 host with an AMD Ryzen 5 5500U, two PyTorch CPU threads, and float32 parameters. The host reported about 14 GiB of RAM visible to the OS, with memory shared with other work. No GPU is used. The workload is one sequence at a time. Prompts are 64 or 512 tokens cut from repeated synthetic policy prose. There is one warmup at each length followed by three measured runs.

Prefill is the forward pass over the full tokenized prompt with cache enabled. The first next token is selected from that output. Three further forward passes each consume the most recent token and build on the existing cache. We time these forwards, without timing token selection, tokenizer work, or an HTTP response. This keeps the meaning of “prefill time” and “decode forward time” narrow enough to reproduce.

```python
output = model(input_ids=token, past_key_values=cache, use_cache=True, logits_to_keep=1)
token = output.logits[:, -1].argmax(dim=-1, keepdim=True)
cache = output.past_key_values
```

Starting at 64 cached positions, each decode consumes one token. The cache has 67 positions when measured. We inspect the actual key and value tensors and match their bytes to the formula in [8.12.7](QA-8.12.7-weight-and-kv-cache-memory-budgets.md#topic-8-12-7).

## 8.12.10.2 Record enough detail to repeat the run

The complete [profile_local_model.py](code/8.12.10/profile_local_model.py) uses the Python 3.13 and package setup from [8.12.5](QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5). It prints wall-time measurements before running the heavier operator profiler in a separate pass. The output’s peak resident set size, or **RSS**, is the largest amount of process memory resident in RAM up to that point. On Linux, `ru_maxrss` is reported in KiB. Its peak includes more than weights and KV tensors and can include loading transients.

```python file=profile_local_model.py
from pathlib import Path
import platform
import resource
from statistics import median
import sys
from time import perf_counter_ns

import torch
from torch.profiler import ProfilerActivity, profile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.12.5"))
from train_router import setup

MIB = 2 ** 20


@torch.inference_mode()
def measure(model, input_ids):
    started = perf_counter_ns()
    output = model(input_ids=input_ids, use_cache=True, logits_to_keep=1)
    prefill_ms = (perf_counter_ns() - started) / 1_000_000
    cache = output.past_key_values
    token = output.logits[:, -1].argmax(dim=-1, keepdim=True)

    intervals = []
    for _ in range(3):
        started = perf_counter_ns()
        output = model(input_ids=token, past_key_values=cache, use_cache=True, logits_to_keep=1)
        intervals.append((perf_counter_ns() - started) / 1_000_000)
        token = output.logits[:, -1].argmax(dim=-1, keepdim=True)
        cache = output.past_key_values

    kv = sum(t.numel() * t.element_size()
             for layer in cache.layers for t in (layer.keys, layer.values))
    assert cache.get_seq_length() == input_ids.shape[1] + 3
    return prefill_ms, median(intervals), kv


def main():
    if not sys.platform.startswith("linux"):
        raise SystemExit("this lab reports Linux ru_maxrss units")
    tokenizer, model, _ = setup()
    model.eval()
    weight_bytes = sum(p.numel() * p.element_size() for p in model.parameters())
    model_tokens = tokenizer.encode(
        "The Site A handbook describes how to route a visitor review. " * 96,
        add_special_tokens=False,
    )
    prompts = [torch.tensor([model_tokens[:length]]) for length in (64, 512)]
    print(platform.machine(), torch.__version__, f"threads={torch.get_num_threads()}")
    print(f"parameter tensors={weight_bytes / MIB:.1f} MiB")
    for inputs in prompts:
        measure(model, inputs)
        measurements = [measure(model, inputs) for _ in range(3)]
        prefill = median(first for first, _, _ in measurements)
        decode = median(following for _, following, _ in measurements)
        _, _, kv = measurements[-1]
        length = inputs.shape[1]
        config = model.config
        expected = 2 * config.num_hidden_layers * config.num_key_value_heads * (
            config.hidden_size // config.num_attention_heads
        ) * (length + 3) * 4
        assert kv == expected
        print(f"prompt={length}: median prefill={prefill:.2f} ms, "
              f"median decode forward={decode:.2f} ms, KV={kv / MIB:.2f} MiB")

    peak_mib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1_024
    print(f"process peak RSS before profiling={peak_mib:.1f} MiB")
    with profile(activities=[ProfilerActivity.CPU]) as profiler:
        measure(model, prompts[0])
    hottest = sorted(profiler.key_averages(), key=lambda op: op.self_cpu_time_total, reverse=True)
    print("largest self CPU totals:", ", ".join(op.key for op in hottest[:3]))


if __name__ == "__main__":
    main()
```

| Prompt length | Median prefill | Median of decode-forward medians | KV tensor size after three decode forwards |
| --- | ---: | ---: | ---: |
| 64 tokens | 215.79 ms | 60.98 ms | 2.94 MiB |
| 512 tokens | 1,358.23 ms | 69.29 ms | 22.63 MiB |

The run measured 513.1 MiB of parameter tensors and 1,126.9 MiB of process peak RSS before profiling. The operator pass reported matrix multiplication, CPU scaled dot-product attention, and elementwise multiplication among the largest self CPU totals. **Self CPU time** assigns time to the operator itself, excluding nested operator calls. It serves to locate computation. Wall time still includes waiting and other runtime effects.

Changing the prompt from 64 to 512 tokens increased observed prefill time much more than decode-forward time in this small run. Cache bytes grew in proportion to the cached lengths, as expected. These measurements are from a warm batch of one on this host and build. They do not characterize concurrent serving, GPU performance, or end-to-end first-token latency.

## 8.12.10.3 Try a longer decode

How would you investigate a slowdown that appears only after 200 generated tokens?

**Worked answer.** Keep prompt length, model, and hardware fixed. Extend the decode and report per-step times grouped by position, with cache sizes at the same checkpoints. Include loading or queueing only in separately labeled totals. When a measured service time has to fit under a request deadline, Guide also needs a consistent way to pass the remaining time to its model provider.

## Sources

- PyTorch 2.9 documents CPU activities, profiler aggregation, and the operator measurements used here. [Profiler](https://docs.pytorch.org/docs/2.9/profiler.html)
- Transformers 4.57.3 explains KV cache strategies. [KV cache strategies](https://huggingface.co/docs/transformers/v4.57.3/en/kv_cache)
- Linux documents the units and semantics of peak RSS. [getrusage](https://man7.org/linux/man-pages/man2/getrusage.2.html)

Verified on: 2026-12-29
