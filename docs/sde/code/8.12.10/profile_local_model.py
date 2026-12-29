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
