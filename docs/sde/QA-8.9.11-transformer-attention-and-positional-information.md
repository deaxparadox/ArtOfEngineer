<a id="topic-8-9-11"></a>
# 8.9.11 Transformer attention and positional information

Guide receives “At Site A, Site B's exception does not apply.” A counter of words can detect both site names and the exception. It cannot say which location the request is about or where “not” attaches. A sequence model needs to let one position draw information from other positions, and it needs a way to distinguish their order.

## 8.9.11.1 Let a position decide what information it takes in

A **Transformer** processes a sequence using repeated layers that include attention and position-wise transformations. Start with token representations in rows of a matrix `X`. In **self-attention**, queries, keys, and values all come from that same sequence. Three learned linear projections create `Q = X W_Q`, `K = X W_K`, and `V = X W_V`. The query expresses what a position can match, the key supplies the features for matching another position, and the value supplies the information that is combined. These roles arise from learned parameters, so there need not be a human-readable meaning for each coordinate.

```text
input rows -> queries and keys -> scores for each pair
                                -> row-wise weights
value rows ---------------------> weighted sums
```

For one head, there are `n` token positions, and the query and key rows each have width `d_k`. Their matrix product `Q Kᵀ` has shape `(n, n)`. Row `i`, column `j` contains the dot product of the query at position `i` and key at position `j`. With roughly independent unit-variance components, a dot product's variance can grow with its width. Scaling by `sqrt(d_k)` keeps the inputs to softmax on a more comparable scale as width changes. **Softmax** converts each allowed row to nonnegative weights that sum to one by exponentiating its scores and dividing by their sum. With value width `d_v`, the weighted sum yields one row of width `d_v` for each query position.

For a tiny worked case, take three token positions from “Site A Saturday.” At the second position, use query `[1,0]` and keys `[1,0], [0,1], [1,1]`. The dot products are `[1,0,1]`. A **causal mask** permits only the current and earlier positions, so the third score is excluded before softmax. The remaining scores are `[1/sqrt(2), 0]`. Their weights are approximately `[0.670, 0.330]`. If their value rows are `[2,0]` and `[0,2]`, the output is about `[1.340, 0.660]`. The future value contributes nothing. [8.9.14](QA-8.9.14-implement-cosine-and-attention.md#topic-8-9-14) implements that calculation with fixed values and checks the mask.

## 8.9.11.2 Distinguish visibility from positional information

A decoder for next-token generation uses causal attention so the representation predicting the next token cannot use a future token from the training sequence. A bidirectional encoder can allow access to both earlier and later valid inputs. A **padding mask** is a separate constraint that hides filler positions added to make examples the same length in a batch. A large masking error can make training look excellent if the position generating a prediction gets to see the correct answer ahead of time.

With full attention and no position-dependent information, permuting input rows permutes the outputs in the same way. The correspondence of query, key, and value rows changes together. That makes it difficult to use order beyond what is encoded elsewhere. A causal mask imposes order on which positions are visible. Models commonly also supply distinct positional information so they can express how distant or ordered visible tokens are.

Absolute position embeddings add a position-dependent vector to each token representation. The original Transformer used a sinusoidal option, where coordinates follow sine and cosine waves at different frequencies. **Rotary position embedding** (RoPE) instead rotates query and key coordinate pairs by angles dependent on their positions, so their dot product depends on relative position within each rotated pair. A **relative bias** is another option that changes scores using the distance or relation between positions. These are architectural choices, and changing a pretrained model's positional convention can invalidate its learned behavior and cache assumptions.

## 8.9.11.3 Follow the representation to the next layer

**Multi-head attention** runs several learned sets of projections, combines the resulting head outputs, and projects back to the layer's output width. This gives the layer more than one way to combine information at a position. A **residual connection** adds an earlier representation back to the output of a transformation. It keeps a path for information through a stack of layers. A **feed-forward network** then transforms each position's representation separately. Normalization and the exact order of sublayers depend on the model. An individual attention weight is one contribution to a layer's output. It provides no guarantee about which evidence ultimately caused a generated claim.

## 8.9.11.4 Try it with an impossible decoder prediction

Training loss drops sharply after a mask change. Inspection shows that the query used to predict token three can now mix its representation with token three's own value. What should you check?

**Worked answer.** Trace how inputs and labels are shifted, then verify the mask for the actual query position that predicts token three. Make a test that changes only a future token and checks that earlier representations or logits remain unchanged. With a correct causal path, earlier key and value states can be reused when generation advances. That gives the next lesson its main optimization.

## Sources

- Vaswani et al., 2017. Defines scaled dot-product and multi-head attention, causal masking, and positional encodings. [Attention Is All You Need, §3](https://arxiv.org/html/1706.03762v7#S3)
- Su et al., revised 2023. Derives position-dependent rotations and their relative effect on query-key scores. [RoFormer: Enhanced Transformer with Rotary Position Embedding](https://arxiv.org/abs/2104.09864)

Verified on: 2026-12-29
