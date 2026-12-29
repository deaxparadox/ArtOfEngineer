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
