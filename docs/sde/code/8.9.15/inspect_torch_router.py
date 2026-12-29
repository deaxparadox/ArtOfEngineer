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
