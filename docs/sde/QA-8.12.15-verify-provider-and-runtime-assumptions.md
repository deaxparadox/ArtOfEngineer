<a id="topic-8-12-15"></a>
# 8.12.15 Verify assumptions for the chosen provider and runtime

Guide’s deployment form has a line for context length, a line for structured outputs, and a line for GPU use. It is easy to fill them with the model card’s nominal limits. The team needs to know what the chosen execution path actually accepts and which claims it has only read in documentation.

## 8.12.15.1 Record the versions and define probes

For the local route, pin the checkpoint and tokenizer, package versions, device, dtype, and prompt template. The SmolLM2 checkpoint’s configuration lists 8,192 positions. That is a configured model property. The exercise profiled through 512 input tokens plus three decode forwards and did not attempt to serve the maximum. An application cap must account for template and evidence tokens, reserved generation, memory headroom, and measured latency at the chosen concurrency.

For a hosted route, record endpoint, model ID or snapshot, SDK, region or quota scope where applicable, feature support, retry policy, and timeout behavior. Read the exact endpoint documentation and test the actual deployment under a dedicated quota. Run small, authorized probes that cover success, incomplete output, explicit refusal, cancellation after a stream starts, and an annotated throttle response where available. Record whether the conclusion comes from a live response, a fixture, or documentation.

## 8.12.15.2 Verify the chosen local runtime directly

The conformance script checks CPU float32, model dimensions, and A/B/C token IDs. It encodes two prompts of different lengths. One call scores them in a padded batch, and two calls score them separately. Comparing the three route scores for each prompt helps detect changes in mask, position, or padding behavior after an upgrade.

```python
together = scores(model, mixed).index_select(1, label_ids)
alone = torch.cat([
    scores(model, encode(tokenizer, [case])).index_select(1, label_ids)
    for case in selected
])
torch.testing.assert_close(together, alone, rtol=2e-4, atol=2e-4)
```

Run [check_local_runtime_contract.py](code/8.12.15/check_local_runtime_contract.py) with the same pinned environment as [8.12.5](QA-8.12.5-small-accessible-fine-tuning-experiment.md#topic-8-12-5). The check uses tolerance because floating-point execution can vary with batch shape. It verifies two prompts at the tested configuration. The requested model revision is displayed, and a local path override must point to the same pinned artifacts. For the recorded run, the downloaded weight file’s SHA-256 digest, a fingerprint of its bytes, matched the digest published for that revision.

```python file=check_local_runtime_contract.py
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
```

| Assumption | Evidence from this section | Limit of the evidence |
| --- | --- | --- |
| Local runtime executes float32 on CPU | PyTorch 2.9.1+cpu, Transformers 4.57.3, PEFT 0.18.0 verified in the run | Device and dtype choices apply to this local path. |
| A, B, and C are single tokens | IDs 49, 50, and 51 observed in the pinned tokenizer | A template or tokenizer replacement needs a new check. |
| Mixed batch matches individual route scores | Two differently sized prompts passed the tolerance check | Additional lengths and close decision boundaries deserve separate tests. |
| Configured context has 8,192 positions | Pinned config and model object agree | Capacity and latency at that length remain unmeasured. |
| A degraded request can respect deadlines, schema, and fallback quality | Provider behavior modeled in fixtures, with contracts checked against sources | No hosted provider endpoint, live quota, or cancellation behavior was exercised. |

The local application enforces a three-choice route by scoring those token IDs and selecting its own typed result. It does not depend on a hosted JSON Schema mode or arbitrary tool calling. Keep that runtime guarantee and its task quality evidence separate. The held-out results show that a syntactically valid route can still be the wrong choice.

## 8.12.15.3 Try a model alias with the same name

The provider moves the model alias to a different build overnight. The schema probe still passes. What can Guide claim?

**Worked answer.** The tested response shape still passes. Quality, token accounting, latency, and cancellation behavior need the corresponding checks against the revised build. Use recorded model and endpoint identifiers to distinguish the observations and compare to the earlier baseline before promoting the new route.

Guide can change its model, precision, or provider without guessing which guarantees survived. Each deployment earns its claims through measured behavior within a named runtime, workload, and request contract.

## Sources

- The pinned model configuration provides architectural limits and head counts. [SmolLM2 configuration](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/12fd25f77366fa6b3b4b768ec3050bf629380bac/config.json)
- Transformers 4.57.3 documents padding behavior and chat template boundaries. [Padding and truncation](https://huggingface.co/docs/transformers/v4.57.3/en/pad_truncation), [Chat templates](https://huggingface.co/docs/transformers/v4.57.3/en/chat_templating)
- OpenAI documents feature-specific response conditions and usage limits for its API. [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs), [Rate limits](https://developers.openai.com/api/docs/guides/rate-limits)

Verified on: 2026-12-29
