<a id="topic-8-12-8"></a>
# 8.12.8 Precision and batching

Guide receives a short badge lookup and a longer question that includes a policy packet. The inference worker groups requests into a batch. Both rows suddenly occupy the width of the longest prompt. The runtime has a second lever as well. Some of the work can use numerically narrower types if the hardware and kernels support them.

## 8.12.8.1 Separate storage from calculation

A **dtype** is the representation of a tensor’s elements. Float32 uses four bytes. Float16 and bfloat16 each use two bytes, with different allocations between the bits that provide range and precision. Bfloat16 retains the exponent range of float32 and has fewer significant bits. An engine may load weights in one dtype, compute particular operations in another, and accumulate sums in wider precision. Mixed precision assigns types by operation, allowing faster suitable kernels while keeping sensitive operations in wider formats. Torch autocast uses device- and operation-specific rules.

Check the actual backend before expecting speedups. Reading fewer bytes can help where memory bandwidth limits performance. The required kernel may be slower, unavailable, or need conversions on the target CPU or GPU. Check numerical results on the prompt distribution, including long contexts and close route scores. Measure latency, memory, and quality together when changing precision. The adaptation run in [8.12.5](QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5) keeps float32 fixed for the comparison.

## 8.12.8.2 Count padding before guessing at a faster batch

**Batching** processes several requests in one call. A dense batch of unequal sequences commonly pads each row to the same width. Its attention mask identifies the padding. An engine can still allocate and do some work for padded positions, depending on the operations. Four example lengths arrive as 35, 120, 39, and 128 tokens. If they pair in arrival order and each width rounds up to a multiple of eight, both wide requests force the short ones into wide rows.

```python
width = ((longest + multiple - 1) // multiple) * multiple
allocated += len(batch) * width
```

Pairing by length uses widths 40 and 128 instead of 120 and 128. The four useful lengths still sum to 322 tokens. The [count_batch_padding.py](code/8.12.8/count_batch_padding.py) lab runs on Python 3.13 and compares these layout counts. It measures no model work. Real runtimes can pack sequences or manage requests at different steps of decoding, and some avoid padding overhead in particular kernels.

```python file=count_batch_padding.py
def capacity(batches, multiple=1):
    useful = allocated = 0
    for batch in batches:
        longest = max(batch)
        width = ((longest + multiple - 1) // multiple) * multiple
        useful += sum(batch)
        allocated += len(batch) * width
    return useful, allocated


def main():
    arrival_order = [[35, 120], [39, 128]]
    length_order = [[35, 39], [120, 128]]
    first = capacity(arrival_order, multiple=8)
    second = capacity(length_order, multiple=8)
    assert first == (322, 496)
    assert second == (322, 336)
    for label, (useful, allocated) in (("arrival order", first), ("length order", second)):
        print(f"{label}: {useful}/{allocated} positions used; padding={allocated - useful}")


if __name__ == "__main__":
    main()
```

The run counted 174 padded positions in arrival order and 14 with length pairing. Test the accuracy of the batch mask and position handling as well as the layout. Compare each example alone and in a mixed batch, as in [8.12.15](QA-8.12.15-verify-provider-and-runtime-assumptions.md#topic-8-12-15).

## 8.12.8.3 Try a batch that fills too slowly

It takes 80 ms to find a second short request to pair with the first. The caller’s first-token budget is 100 ms. What change deserves a test?

**Worked answer.** Compare dispatching the first request alone or using a bounded collection window. Saving input padding is useful only if the scheduling delay and compute still fit the target. Track queuing separately from inference so the next experiment can reveal which part is actually slower.

## Sources

- Google describes bfloat16 representation and how wider accumulation can be paired with narrower operands. [BFloat16 on Cloud TPUs](https://cloud.google.com/blog/products/ai-machine-learning/bfloat16-the-secret-to-high-performance-on-cloud-tpus)
- PyTorch 2.9 documents device-specific automatic mixed precision and operation policies. [Automatic Mixed Precision](https://docs.pytorch.org/docs/2.9/amp.html)
- Transformers 4.57.3 documents batch padding, truncation, and alignment to a multiple. [Padding and truncation](https://huggingface.co/docs/transformers/v4.57.3/en/pad_truncation)

Verified on: 2026-12-29
