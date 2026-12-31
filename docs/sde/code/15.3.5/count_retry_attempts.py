def calls_at_leaf(originals, attempts_per_layer):
    calls = originals
    for attempts in attempts_per_layer:
        calls *= attempts
    return calls


originals = 100
all_layers_retry = calls_at_leaf(originals, (3, 3, 3))
one_layer_retries = calls_at_leaf(originals, (1, 3, 1))
assert all_layers_retry == 2_700
assert one_layer_retries == 300
print(f"{originals} initial orders give worst-case counts of "
      f"{all_layers_retry} or {one_layer_retries} leaf attempts.")
