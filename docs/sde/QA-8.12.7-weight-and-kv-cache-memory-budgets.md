<a id="topic-8-12-7"></a>
# 8.12.7 GPU/CPU memory budgets: weights vs KV-cache memory

One copy of Guide’s small model fits in memory. Then eight callers bring long policy packets at the same time. The model weights stay where they were, but each request is building up its own history for attention. A budget based only on the parameter file will miss the growing allocation.

## 8.12.7.1 Count what is shared and what grows per request

**Weights** are the learned parameters loaded for inference. One copy of 134,515,008 parameters at four bytes each occupies about 513.1 MiB as raw parameter tensors in this lab. A MiB is 1,048,576 bytes. A bfloat16 representation uses two bytes per weight if the load and serving path keep that dtype. Raw parameter size excludes allocator overhead, temporary buffers, and the Python runtime. Separate worker processes may hold separate copies; sharing inside one worker is a different deployment.

During **prefill**, the model processes a prompt. The **KV cache** retains keys and values so later tokens can attend to previous positions without recomputing those projections. A request’s cached length grows with its prompt and generated context. Grouped-query attention lets multiple query heads share each key-value head, so the KV head count determines the stored width. See [8.9.12](QA-8.9.12-prefill-decode-and-kv-cache.md#topic-8-9-12).

## 8.12.7.2 Derive the raw cache size from the pinned model

SmolLM2 has 30 layers, three KV heads, and head width 64. The factor of two below accounts for keys and values. At four bytes per float32 value, each cached token uses `2 × 30 × 3 × 64 × 4 = 46,080` bytes. One sequence with 2,048 cached positions uses 90 MiB. Eight use 720 MiB before allocator overhead and any temporary computation.

```python
return 2 * layers * kv_heads * head_width * bytes_per_number * sum(lengths)
```

The local calculator [estimate_serving_memory.py](code/8.12.7/estimate_serving_memory.py) uses Python 3.13 and tests both equal and mixed lengths. It counts logical positions. Dense padding, block allocation, and reserved capacity may produce a different number of allocated positions.

```python file=estimate_serving_memory.py
MIB = 2 ** 20


def raw_kv_bytes(layers, kv_heads, head_width, bytes_per_number, lengths):
    return 2 * layers * kv_heads * head_width * bytes_per_number * sum(lengths)


def main():
    layers, kv_heads, head_width = 30, 3, 64
    single = raw_kv_bytes(layers, kv_heads, head_width, 4, [2_048])
    many = raw_kv_bytes(layers, kv_heads, head_width, 4, [2_048] * 8)
    mixed = raw_kv_bytes(layers, kv_heads, head_width, 4, [2_048, 512])
    assert single == 90 * MIB
    assert many == 8 * single
    assert mixed == int(112.5 * MIB)
    for label, amount in (("one request", single), ("eight requests", many),
                          ("two mixed-length requests", mixed)):
        print(f"{label}: {amount / MIB:.1f} MiB raw KV")


if __name__ == "__main__":
    main()
```

In deployment, budget separately for weights, active sequence caches, temporary activations and kernel workspace, and allocator or runtime headroom. GPU offload or CPU caches can reduce device memory at the cost of transfer and host memory. A model with compressed weights can still use wider KV values. A runtime may support cache quantization or offloading separately. The actual device and data movement determine whether the resulting service is fast enough.

## 8.12.7.3 Try a limit that looks safe on requests alone

Guide allows up to eight requests at once. Two prompts are 2,048 tokens and six are 512 tokens before decoding. How does raw cache size compare with setting aside 2,048 for all eight?

**Worked answer.** The logical positions total `2 × 2,048 + 6 × 512 = 7,168`, or 315 MiB in float32. Reserving 2,048 for all eight corresponds to 720 MiB. The difference matters when considering token-aware admission. It also leaves open how a particular batching strategy pads the inputs or reserves blocks. That is the next serving choice.

## Sources

- The pinned model configuration specifies attention head counts, layers, and hidden size. [SmolLM2 configuration](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/12fd25f77366fa6b3b4b768ec3050bf629380bac/config.json)
- Transformers 4.57.3 documents dynamic, static, quantized, and offloaded cache strategies. [KV cache strategies](https://huggingface.co/docs/transformers/v4.57.3/en/kv_cache)
- Kwon et al., 2023, describe cache storage costs and block allocation for serving. [Efficient Memory Management with PagedAttention](https://arxiv.org/abs/2309.06180)

Verified on: 2026-12-29
