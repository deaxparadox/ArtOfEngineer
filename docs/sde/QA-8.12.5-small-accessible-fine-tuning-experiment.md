<a id="topic-8-12-5"></a>
# 8.12.5 Run a small fine-tuning experiment on a suitable accessible model

Guide has labeled examples of requests for a draft, requests for policy, and requests that need clarification or decline. We want to see whether a small model can learn that boundary from examples. The experiment uses the publicly available SmolLM2-135M-Instruct checkpoint and trains a LoRA adapter on CPU. The task is choosing a route. Guide’s policy and write authority stay in the application.

## 8.12.5.1 Turn one route into a supervised target

For “How long is a C42 badge valid?”, the target is B, the policy lookup route. The tokenizer applies the model’s **chat template**, which serializes role markers and messages into the input the model expects. It includes the marker that begins the assistant’s response. The script verifies each of A, B, and C is a single token in the pinned tokenizer. They have IDs 49, 50, and 51. The assistant’s first prediction for this example should favor token 50.

The model produces **logits**, the unnormalized scores for candidate tokens. Transformers’ `logits_to_keep=1` keeps logits only from the last input position in this forward pass. Because the batch is left-padded, the real end of each prompt occupies that same position. The attention mask excludes padding and the position IDs count real tokens, preserving the position of each request relative to its own start. The loss compares the last-position distribution over the full vocabulary against the known route token, without supervising text earlier in the prompt. See [8.9.3 Entropy and cross-entropy](QA-8.9.3-entropy-and-cross-entropy.md#topic-8-9-3).

## 8.12.5.2 Add the adapter and update only its weights

The lab trains rank-4 adapters on the query and value projections, as derived in [8.12.3](QA-8.12.3-lora-and-qlora-concepts.md#topic-8-12-3). With one batch of four requests, the labels map to four token IDs. The loss averages how poorly the model predicts those four labels. Calling `zero_grad` clears accumulated gradients, `backward` computes the new gradients, and `step` updates the adapter parameters. See [8.9.15](QA-8.9.15-tensor-shapes-gradients-and-training-loop.md#topic-8-9-15) for the mechanics of a complete training step.

```python
targets = label_ids[[LABELS.index(case.expected) for case in batch]]
optimizer.zero_grad(set_to_none=True)
loss = torch.nn.functional.cross_entropy(scores(model, encode(tokenizer, batch)), targets)
loss.backward()
optimizer.step()
```

The run performs two passes through the 36 training examples with a batch size of four, for 18 optimizer steps. Validation and test examples never enter those batches. Disabling the trained adapter restores the saved base route predictions on the validation inputs. The code checks that only adapter parameters are trainable and uses a separate seeded generator to shuffle examples.

Run [train_router.py](code/8.12.5/train_router.py) in a Python 3.13 environment with PyTorch 2.9.1 CPU, Transformers 4.57.3, and PEFT 0.18.0. The checkpoint weights are about 257 MiB on disk. The script loads them as float32. It defaults to the pinned public revision and accepts a local checkout of that same revision in `GUIDE_MODEL_PATH`. The fixture in [8.12.2](QA-8.12.2-dataset-quality-task-fit-and-maintenance.md#topic-8-12-2) is the only training data used here. [Setup and run commands](code/README.md)

```python file=train_router.py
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
```

## 8.12.5.3 Interpret the actual run

On the two-thread CPU run, the lab trained 230,400 adapter parameters in 31.80 seconds, excluding model load. Average training loss fell from 3.9624 to 1.5624 nats per target token across the two epochs. On the six validation cases both the base and adapted model routed two correctly. Lower training loss shows progress on the observed targets. Validation gives no evidence of an accuracy gain here. Keep the result, even though it makes a weaker story than the training curve. The next lesson evaluates the frozen recipe on the final 18 cases.

## 8.12.5.4 Try a changed prompt format

Suppose you train with the chat template and switch to a single concatenated string at inference. Why could the evaluation change even with identical adapter weights?

**Worked answer.** The chat role markers and assistant boundary affect the sequence the model sees and the position from which it predicts the answer. The model and its training targets were adapted under a specific prompt contract. Keep that contract fixed in the base-versus-adapter comparison, then test a change to the template separately if you need it.

## Sources

- Hugging Face identifies the accessible model, checkpoint, and instruction-tuning context. [SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac)
- PEFT 0.18.0 documents the LoRA model configuration used in this run. [LoRA reference](https://github.com/huggingface/peft/blob/v0.18.0/docs/source/package_reference/lora.md)
- Transformers 4.57.3 documents the chat template and generation prompt and the Llama forward option used for limited logits. [Chat templates](https://huggingface.co/docs/transformers/v4.57.3/en/chat_templating), [Llama model](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/llama)

Verified on: 2026-12-29
