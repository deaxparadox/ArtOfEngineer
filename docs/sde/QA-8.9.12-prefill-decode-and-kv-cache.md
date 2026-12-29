<a id="topic-8-9-12"></a>
# 8.9.12 Prefill vs decode and KV cache

Guide attaches several handbook passages to a prompt. The first response token arrives late, and serving becomes memory-constrained when many long threads stay active. A tuning change that speeds up a single generated token might help one symptom while leaving the initial wait and memory pressure untouched. Follow the first three generated tokens to see why.

## 8.9.12.1 Separate the prompt pass from token-by-token generation

In a causal decoder, **prefill** processes the prompt positions to construct the state and logits needed for the first generated token. It can process the prompt positions in parallel within layers while a causal mask controls which positions each representation sees. The time from request to first token also includes other work such as queuing, retrieval, tokenization, and delivery. After emitting the first token, the model feeds it in to compute the next set of logits. **Decode** refers here to these subsequent steps. A single ordinary autoregressive sequence depends on the previous generated token at each step, even when the server batches many users' next steps together.

The [attention lesson](QA-8.9.11-transformer-attention-and-positional-information.md#topic-8-9-11) explains why earlier positions cannot depend on future inputs. Once an earlier token's key and value rows have been computed, a later token can attend to the same rows. A **key-value cache**, or **KV cache**, stores those rows at each attention layer. Decode computes the new position's query, key, and value, appends the new key and value, and uses them with the past cache for attention. It still has to read prior states and perform the other computations for the new position.

```text
Prompt tokens -> prefill -> first token, stored K/V
First token + cached K/V -> next logits, append K/V
Next token  + cached K/V -> repeat
```

With four prompt tokens, a dense causal prefill has `1+2+3+4=10` logically eligible query-key pairs in one head of one layer. To emit three new tokens total, prefill emits the first and two decode steps attend over lengths five and six. The count with cached states is `10+5+6=21`. Recomputing the entire causal prefix at each step would use `10+15+21=46` logical pairs. These counts abstract away loops, memory transfers, and the attention kernel's tiling. Real implementations can carry out extra work for masks or optimize around it.

## 8.9.12.2 Count the bytes that remain in memory

For a uniform full-context cache, each stored token keeps one key and one value vector per KV head per layer. If the model has `L` layers, `H_kv` KV heads, head width `d`, `s` bytes per scalar, `T` stored tokens per sequence, and `B` equal-length sequences, the raw size is `2 × L × H_kv × d × s × T × B`. The two counts keys and values. The KV-head count can differ from the query-head count. **Grouped-query attention** lets several query heads share one KV head, cutting raw state relative to using distinct key and value heads for every query head.

In the fixture, 32 layers, eight KV heads, width 128, and two bytes per scalar give 131,072 bytes per stored token. At 4,096 tokens, one sequence occupies 512 MiB of raw KV data. A **mebibyte** (MiB) is `2²⁰` bytes. Changing only the KV-head count to 32 makes the same sequence use 2,048 MiB. Sixteen equal sequences with eight KV heads give 8,192 MiB before other costs. Model weights, activations, fragmentation, and allocator overhead are additional. A paged cache, sliding-window layers, sharding, quantized state, and prefix sharing can all change actual allocation and traffic. Account for the engine's policies as well as total tokens.

```python
per_token = 2 * layout.layers * layout.kv_heads * layout.head_width * layout.bytes_per_scalar
return per_token * tokens * sequences
```

Run `python code/8.9.12/size_kv_cache.py` with Python 3.13. It calculates memory estimates and logical pair counts from supplied dimensions. It does not run inference or measure device memory. [size_kv_cache.py](code/8.9.12/size_kv_cache.py)

```python file=size_kv_cache.py
"""Count logical attention pairs and raw key/value storage."""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class CacheLayout:
    layers: int
    kv_heads: int
    head_width: int
    bytes_per_scalar: int


def kv_bytes(layout, tokens, sequences=1):
    per_token = 2 * layout.layers * layout.kv_heads * layout.head_width * layout.bytes_per_scalar
    return per_token * tokens * sequences


def pairs_with_and_without_cache(prompt_tokens, new_tokens):
    lengths = range(prompt_tokens, prompt_tokens + new_tokens)
    prefix_pairs = prompt_tokens * (prompt_tokens + 1) // 2
    cached = prefix_pairs + sum(lengths[1:])
    recomputed = sum(length * (length + 1) // 2 for length in lengths)
    return cached, recomputed


def main():
    layout = CacheLayout(layers=32, kv_heads=8, head_width=128, bytes_per_scalar=2)
    mib = 2 ** 20
    assert pairs_with_and_without_cache(4, 3) == (21, 46)
    assert kv_bytes(layout, tokens=4096) == 512 * mib
    assert kv_bytes(replace(layout, kv_heads=32), tokens=4096) == 2048 * mib
    assert kv_bytes(layout, tokens=4096, sequences=16) == 8192 * mib
    print("Logical pairs with cache and recomputation:", pairs_with_and_without_cache(4, 3))
    print("One 4096-token sequence:", kv_bytes(layout, tokens=4096) // mib, "MiB")
    print("16 equal sequences:", kv_bytes(layout, tokens=4096, sequences=16) // mib, "MiB")


if __name__ == "__main__":
    main()
```

The estimates and counts matched the examples above. In production, measure time to first token, inter-token latency, queue time, and actual cache occupancy separately. A prefix cache can reuse eligible work across requests with exactly compatible input and engine state, as in [6.7.4](QA-6.7.4-prompt-caching.md#topic-6-7-4). The within-sequence cache described here supports autoregressive decode. Protect any cross-request sharing domain and invalidate state when the model, tokens, or other relevant inputs change.

## 8.9.12.3 Try it when no one is typing

The GPU has room for several short requests. Why can a few long, still-active conversations exhaust it even when each is decoding slowly?

**Worked answer.** Each conversation retains its token states until the serving policy frees or evicts them. Slow generation can hold that memory for longer, and per-step attention still uses the permitted past keys and values. Inspect active lengths and actual allocation. First-token time, per-token time, and active cache occupancy expose different bottlenecks.

## Sources

- Explains how causal decoding caches keys and values. [Hugging Face Transformers, How caching works](https://huggingface.co/docs/transformers/main/en/cache_explanation)
- Describes grouping query heads around shared key and value heads. [Ainslie et al., GQA](https://arxiv.org/abs/2305.13245)
- Describes KV allocation, fragmentation, and paged memory management in a serving engine. [Kwon et al., Efficient Memory Management for Large Language Model Serving with PagedAttention](https://arxiv.org/abs/2309.06180)

Verified on: 2026-12-29
