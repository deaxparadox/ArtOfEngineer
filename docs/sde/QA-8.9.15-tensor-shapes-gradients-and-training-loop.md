<a id="topic-8-9-15"></a>
# 8.9.15 Inspect shapes, gradients, and a simple training loop with a tensor library

Guide moves the hand-written badge router to a tensor library so it can add features and inspect a larger model. The first loss now accepts a batch of rows. A flattened target or incomplete gradient reset can change what the loop computes even when the code looks plausible. Start with a batch small enough to know the gradient before running the library.

## 8.9.15.1 Label each dimension at the model boundary

Use two binary features for illustration: whether the text suggests a personal badge and whether the application has an exact visit context. The four fixture rows use the target one whenever at least one feature is set. This is a training problem with prepared labels. An actual badge read still needs the exact authorized visit and a meaningful request. The [supervised learning exercise](QA-8.9.8-supervised-learning-and-optimization.md#topic-8-9-8) builds the loss and gradient from these same kinds of logits.

PyTorch's `nn.Linear(2, 1)` holds a weight matrix of shape `(1, 2)` and a bias of shape `(1,)`. Applying it to input of shape `(4, 2)` computes `X Wᵀ + b`, yielding four predictions of shape `(4, 1)`. The bias is broadcast to each row. The targets are also `(4, 1)`, one binary label per logit. An output of `(4, 1)` and target of `(4,)` describe similar data with different dimensions. Some arithmetic would broadcast them into a `(4, 4)` grid of pairwise comparisons. `BCEWithLogitsLoss` expects the same input and target shape, and the exercise checks it directly.

```text
features (4, 2) -> linear -> logits (4, 1)
targets  (4, 1) -----------> binary log loss (scalar)
                              |
                        parameter gradients
```

**Autograd** records operations during a forward pass and uses the chain rule to propagate derivatives backward from the resulting loss. `BCEWithLogitsLoss` combines the sigmoid and binary cross-entropy in a numerically stable operation. It expects raw logits. Applying a sigmoid before this loss would change the objective by treating probabilities as logits.

## 8.9.15.2 Predict the first gradient before calling backward

Initialize weights and bias to zero, so each row predicts probability 0.5. The labels are `[0,1,1,1]`. Each logit's derivative of the mean loss is `(p-y)/4`, giving `[0.125,-0.125,-0.125,-0.125]`. Weight one receives contributions only from the two rows with feature one active. Both contribute `-0.125`, totaling `-0.25`. Weight two has the same gradient from its two active rows. The bias receives all four derivatives, totaling `-0.25`. With learning rate 0.4, the first update moves all three parameters to 0.1.

```python
optimizer.zero_grad(set_to_none=True)
logits = model(features)
loss = criterion(logits, targets)
loss.backward()
optimizer.step()
```

`zero_grad` clears previous parameter gradients. PyTorch accumulates gradients across backward calls unless you clear them, which is useful for deliberately combining mini-batches. Here one optimizer step represents one full batch, so each update starts fresh. `loss.backward()` populates gradients for the learnable weights. To inspect the intermediate logit gradients on the first step, the lab calls `retain_grad()`, since intermediate non-leaf tensors do not ordinarily retain their `.grad` field. `optimizer.step()` then applies the update. The next forward pass uses the new parameters and builds a new computation graph.

## 8.9.15.3 Compare the trace to the manual prediction

Run from `docs/sde` with Python 3.13. The example was checked with the CPU build of PyTorch 2.9.1. It runs one thread for the tiny workload, uses double-precision values, and needs no accelerator. [inspect_torch_router.py](code/8.9.15/inspect_torch_router.py)

```sh
python -m pip install 'torch==2.9.1+cpu' --extra-index-url https://download.pytorch.org/whl/cpu
python code/8.9.15/inspect_torch_router.py
```

```python file=inspect_torch_router.py
"""Inspect a CPU training step for a tiny binary router."""

import torch
from torch import nn


def main():
    torch.set_num_threads(1)
    dtype = torch.float64
    features = torch.tensor([[0, 0], [0, 1], [1, 0], [1, 1]], dtype=dtype)
    targets = torch.tensor([[0], [1], [1], [1]], dtype=dtype)
    model = nn.Linear(in_features=2, out_features=1, dtype=dtype)
    nn.init.zeros_(model.weight)
    nn.init.zeros_(model.bias)
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.4)

    for step in range(301):
        optimizer.zero_grad(set_to_none=True)
        logits = model(features)
        assert logits.shape == targets.shape == (4, 1)
        if step == 0:
            logits.retain_grad()
        loss = criterion(logits, targets)
        loss.backward()

        if step == 0:
            initial_loss = loss.item()
            torch.testing.assert_close(
                logits.grad, torch.tensor([[0.125], [-0.125], [-0.125], [-0.125]], dtype=dtype),
            )
            torch.testing.assert_close(model.weight.grad, torch.tensor([[-0.25, -0.25]], dtype=dtype))
            torch.testing.assert_close(model.bias.grad, torch.tensor([-0.25], dtype=dtype))
            print("Shapes X, W, logits:", tuple(features.shape), tuple(model.weight.shape), tuple(logits.shape))
            print("Weight gradient:", model.weight.grad.tolist())
        optimizer.step()
        if step == 0:
            torch.testing.assert_close(model.weight, torch.tensor([[0.1, 0.1]], dtype=dtype))
            torch.testing.assert_close(model.bias, torch.tensor([0.1], dtype=dtype))

    with torch.no_grad():
        final_logits = model(features)
        final_loss = criterion(final_logits, targets).item()
        predictions = (final_logits >= 0).to(dtype)
    assert final_loss < initial_loss
    torch.testing.assert_close(predictions, targets)
    print(f"Training loss: {initial_loss:.4f} -> {final_loss:.4f}")
    print("Training predictions:", predictions.flatten().tolist())


if __name__ == "__main__":
    main()
```

The run confirmed the three shapes, both weight gradients at -0.25, and the first parameter update. Training loss fell from 0.6931 to 0.0761 nats. A logit threshold of zero, equivalent to a sigmoid probability threshold of 0.5, produced the four expected training labels. `torch.no_grad()` disables gradient recording when inspecting the final result. The loss and predictions verify optimization on this fixture. To evaluate generalization, use real labeled cases in the independent partitions and at the operating points defined in [8.9.6](QA-8.9.6-train-validation-test-splits-and-leakage.md#topic-8-9-6) and [8.9.7](QA-8.9.7-overfitting-and-precision-recall.md#topic-8-9-7).

## 8.9.15.4 Try it after adding a third feature

Add a third column for a detected expiry date, and keep the router's one binary output. What must change, and what shape should the gradient have?

**Worked answer.** Change the input shape to `(batch, 3)` and the linear layer to `nn.Linear(3, 1)`. The weight gradients have shape `(1, 3)`, while targets and logits still have shape `(batch, 1)`. Use a fixture where the new feature varies and predict its first gradient. You can reason about a training loop at three levels: which objects the axes represent, which errors produce the loss, and which decision the resulting model must support on a new case.

## Sources

- Documents parameter and input/output shapes. [PyTorch 2.9, Linear](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Linear.html)
- Documents stable binary cross-entropy on logits. [PyTorch 2.9, BCEWithLogitsLoss](https://docs.pytorch.org/docs/2.9/generated/torch.nn.BCEWithLogitsLoss.html)
- Describes gradient recording, backpropagation, and no-grad operation. [PyTorch 2.9, Autograd mechanics](https://docs.pytorch.org/docs/2.9/notes/autograd.html)
- Describes clearing stored gradients before the next update. [PyTorch 2.9, Optimizer.zero_grad](https://docs.pytorch.org/docs/2.9/generated/torch.optim.Optimizer.zero_grad.html)

Verified on: 2026-12-29
