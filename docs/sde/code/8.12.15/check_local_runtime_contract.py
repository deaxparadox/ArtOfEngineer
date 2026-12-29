from pathlib import Path
import sys

import peft
import torch
import transformers

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.12.5"))
from train_router import REVISION, VALIDATION, encode, scores, setup


def main():
    tokenizer, model, label_ids = setup()
    model.eval()
    first = next(model.parameters())
    config = model.config
    assert (first.device.type, first.dtype) == ("cpu", torch.float32)
    assert (config.num_hidden_layers, config.num_attention_heads, config.num_key_value_heads) == (
        30, 9, 3,
    )
    assert config.max_position_embeddings == 8_192
    assert label_ids.unique().numel() == 3
    assert tokenizer.padding_side == "left"

    selected = [min(VALIDATION, key=lambda case: len(case.request)),
                max(VALIDATION, key=lambda case: len(case.request))]
    mixed = encode(tokenizer, selected)
    assert (mixed["attention_mask"] == 0).any()
    with torch.inference_mode():
        together = scores(model, mixed).index_select(1, label_ids)
        alone = torch.cat([
            scores(model, encode(tokenizer, [case])).index_select(1, label_ids)
            for case in selected
        ])
    torch.testing.assert_close(together, alone, rtol=2e-4, atol=2e-4)
    assert together.shape == (2, 3) and torch.isfinite(together).all()

    print(f"requested revision={REVISION}; torch={torch.__version__}; "
          f"transformers={transformers.__version__}; peft={peft.__version__}")
    print(f"device={first.device}, dtype={first.dtype}, label_ids={label_ids.tolist()}")
    print(f"config position limit={config.max_position_embeddings}; mixed batch agrees with individual scores")


if __name__ == "__main__":
    main()
