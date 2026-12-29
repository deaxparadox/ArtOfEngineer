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
