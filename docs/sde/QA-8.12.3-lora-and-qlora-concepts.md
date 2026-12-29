<a id="topic-8-12-3"></a>
# 8.12.3 LoRA and QLoRA concepts

Guide wants to learn three routing labels from 36 examples. Updating every parameter in a language model would give the optimizer a great deal of freedom for such a small task. It also creates gradients and optimizer bookkeeping for many weights unrelated to routing. The lab changes selected parts of the network through small trainable matrices.

## 8.12.3.1 Add a small update to an existing projection

A **projection** is a learned linear transformation. Let an existing weight matrix `W` map an input vector `x` of width `d_in` to an output vector of width `d_out`. Full fine-tuning can change all `d_in × d_out` entries. **Low-Rank Adaptation**, or **LoRA**, freezes `W` and trains two new matrices that together add an update. For a chosen width `r`, matrix `A` maps the input down to `r` coordinates and matrix `B` maps those coordinates up to the original output width.

```text
x -> W -----------------> base output
x -> A -> r values -> B -> scaled adjustment
                           add to base output
```

In the usual construction the output is `W x + (alpha / r) B A x`. The scale `alpha / r` controls how much that learned update contributes. The width `r` bounds the rank, the maximum number of independent directions the update can introduce. Changing the full matrix could express a richer update. LoRA bets a lower-rank change is enough for the job. With the common initialization of nonzero A and zero B, the adjustment is initially zero. Gradients can still reach B because its input `A x` can already be nonzero.

## 8.12.3.2 Count what Guide will train

SmolLM2-135M-Instruct has 30 transformer layers. Its query projection in the lab maps width 576 to width 576. A rank-4 update uses `4 × (576 + 576) = 4,608` trainable entries per layer for that projection. Its value projection maps 576 to 192 and adds another `4 × (576 + 192) = 3,072` per layer. Applying adapters to both projections in every layer yields 230,400 trainable entries. The base parameters remain frozen. Gradients still travel through the forward computation, so activation memory and base model storage still matter.

One can serve an adapter alongside the base and choose which one to activate by task. An ordinary unquantized LoRA update can also be merged into compatible weights for a single-model route. Compare any exported or merged artifact with the trained version on the same inputs. Keep the base revision, target layers, and adapter together because the added matrices assume specific shapes and a specific starting point.

## 8.12.3.3 Reduce frozen storage with QLoRA

**QLoRA** backpropagates through a frozen model stored with low-bit quantization and learns LoRA adapters. The original paper uses a four-bit representation called NormalFloat 4, or **NF4**, and describes quantizing some quantization metadata itself to save more memory. Kernels can dequantize blocked weights to a compute dtype as needed. The trainable adapter values and arithmetic have their own precision. The paper also describes paged optimizers for managing memory spikes. These choices depend on support in the selected library and device.

The lesson’s actual CPU run uses float32 base weights and conventional LoRA. The QLoRA mechanism gives a way to approach a larger model when supported hardware or memory is the constraint. For a fair comparison, verify both the quality effect of the changed weight representation and the resource effect of the adapter.

## 8.12.3.4 Try widening the update

Set rank to 8 for the same projections. What changes before you train?

**Worked answer.** The adapter parameter count doubles to 460,800. The frozen base stays the same size. With `alpha` fixed, the original LoRA scaling factor halves, so comparing only parameter count misses a second changed assumption. Choose both settings deliberately and evaluate them on development cases. The next lesson examines the numerical approximation that lets a frozen model occupy less memory.

## Sources

- Hu et al., 2021, define low-rank updates and their scaling and initialization. [LoRA](https://arxiv.org/abs/2106.09685)
- Dettmers et al., 2023, describe the frozen quantized base, NF4, double quantization, and paged optimizers. [QLoRA](https://arxiv.org/abs/2305.14314)
- The pinned SmolLM2 configuration supplies the tested layer count and attention dimensions. [SmolLM2 model configuration](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/12fd25f77366fa6b3b4b768ec3050bf629380bac/config.json)

Verified on: 2026-12-29
