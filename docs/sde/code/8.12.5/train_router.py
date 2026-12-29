import argparse
import os
from pathlib import Path
import sys
from time import perf_counter

import torch
from peft import LoraConfig, TaskType, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "8.12.2"))
from routing_cases import TRAIN, VALIDATION, TEST, audit

MODEL = "HuggingFaceTB/SmolLM2-135M-Instruct"
REVISION = "12fd25f77366fa6b3b4b768ec3050bf629380bac"
LABELS = ("A", "B", "C")
SYSTEM = (
    "Route a Site A request. A = prepare a visit review draft for a human. "
    "B = look up the current access policy. "
    "C = clarify an unclear request or decline an unsupported action. "
    "Reply with A, B, or C."
)


def setup():
    torch.set_num_threads(2)
    torch.manual_seed(17)
    source = os.environ.get("GUIDE_MODEL_PATH", MODEL)
    kwargs = {} if source != MODEL else {"revision": REVISION}
    tokenizer = AutoTokenizer.from_pretrained(source, **kwargs)
    tokenizer.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(
        source, dtype=torch.float32, attn_implementation="sdpa", **kwargs,
    )
    token_ids = [tokenizer.encode(label, add_special_tokens=False) for label in LABELS]
    if any(len(tokens) != 1 for tokens in token_ids):
        raise ValueError("each route must be one token")
    return tokenizer, model, torch.tensor([tokens[0] for tokens in token_ids])


def encode(tokenizer, cases):
    messages = [[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": case.request},
    ] for case in cases]
    rows = tokenizer.apply_chat_template(
        messages, tokenize=True, add_generation_prompt=True,
        padding=True, return_dict=True, return_tensors="pt",
    )
    positions = (rows.attention_mask.cumsum(dim=1) - 1).clamp_min(0)
    return {**rows, "position_ids": positions}


def scores(model, inputs):
    return model(**inputs, use_cache=False, logits_to_keep=1).logits[:, -1, :]


def predict(model, inputs, label_ids):
    with torch.inference_mode():
        ranked = scores(model, inputs).index_select(1, label_ids)
        return [LABELS[index] for index in ranked.argmax(dim=1).tolist()]


def fit(tokenizer, base, label_ids):
    model = get_peft_model(base, LoraConfig(
        task_type=TaskType.CAUSAL_LM,
        r=4, lora_alpha=8, target_modules=["q_proj", "v_proj"],
    ))
    trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
    assert trainable and all(
        "lora_" in name for name, parameter in model.named_parameters()
        if parameter.requires_grad
    )
    optimizer = torch.optim.AdamW(trainable, lr=8e-4)
    started = perf_counter()
    losses = []
    model.train()
    random_order = torch.Generator().manual_seed(31)
    for _ in range(2):
        order = torch.randperm(len(TRAIN), generator=random_order).tolist()
        total = 0.0
        for offset in range(0, len(order), 4):
            batch = [TRAIN[index] for index in order[offset:offset + 4]]
            targets = label_ids[[LABELS.index(case.expected) for case in batch]]
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(scores(model, encode(tokenizer, batch)), targets)
            loss.backward()
            optimizer.step()
            total += loss.detach().item() * len(batch)
        losses.append(total / len(TRAIN))

    model.eval()
    return model, sum(parameter.numel() for parameter in trainable), losses, perf_counter() - started


def main():
    parser = argparse.ArgumentParser(description="Fit Guide's routing adapter on CPU.")
    parser.add_argument("--save-adapter", type=Path)
    args = parser.parse_args()

    audit({"train": TRAIN, "validation": VALIDATION, "test": TEST})
    tokenizer, base, label_ids = setup()
    held = encode(tokenizer, VALIDATION)
    base.eval()
    before = predict(base, held, label_ids)
    model, trainable, losses, duration = fit(tokenizer, base, label_ids)
    after = predict(model, held, label_ids)
    with model.disable_adapter():
        assert predict(model, held, label_ids) == before
    assert losses[-1] < losses[0]
    truth = [case.expected for case in VALIDATION]
    print(f"trainable parameters={trainable:,}; training seconds={duration:.2f}")
    print("training loss by epoch:", [round(value, 4) for value in losses])
    print("validation base/tuned:", sum(a == b for a, b in zip(before, truth)),
          sum(a == b for a, b in zip(after, truth)), "/", len(truth))
    if args.save_adapter is not None:
        model.save_pretrained(args.save_adapter)


if __name__ == "__main__":
    main()
