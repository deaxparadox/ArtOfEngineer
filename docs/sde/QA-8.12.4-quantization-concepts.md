<a id="topic-8-12-4"></a>
# 8.12.4 Quantization concepts

The Guide router has two close scores for a terse request. An engineer replaces its weights with a smaller representation and sees the winning route flip. Compression saved memory. To decide whether the swap is acceptable, she needs to see what changed inside one dot product.

## 8.12.4.1 Give each stored code a scale

**Quantization** maps numerical values to a finite set of representative values. In this teaching example an eight-bit signed code `q` represents each weight. We use a symmetric range from −127 to 127 and let zero represent zero. The **scale** is the real-valued step between adjacent codes. For a range chosen to include ±1.5, the scale is `1.5 / 127`, about 0.0118. To store 0.12, divide by the scale and round to code 10. Reconstruct it as `10 × scale`, about 0.1181.

A narrower range makes each step smaller. It also **clips** values outside the range, mapping them to the nearest endpoint. In the toy weights `[-0.5, 0.12, 0.5, 1.5]`, changing the calibration maximum to 0.5 reduces the reconstruction of 1.5 all the way to 0.5. If the corresponding input coordinate is active, the score changes far more from clipping that one value than from rounding the small ones.

## 8.12.4.2 Watch rounding and clipping in a projection

The code multiplies those weights by `[1, 1, 0, 1]` and adds the products. The third coordinate has zero activity. The original score is 1.1200. The wide calibration reconstructs it as 1.1220, while the narrow calibration yields 0.1181. The example computes in ordinary Python floats after reconstruction to expose the arithmetic.

```python
scale = calibration_max / 127
codes = [max(-127, min(127, round(value / scale))) for value in weights]
```

Run [quantize_router_weights.py](code/8.12.4/quantize_router_weights.py) with Python 3.13. Its assertions cover the close approximation and the clipped outlier.

```python file=quantize_router_weights.py
from math import isclose


def symmetric_int8(weights, calibration_max):
    if calibration_max <= 0:
        raise ValueError("calibration maximum must be positive")
    scale = calibration_max / 127
    codes = [max(-127, min(127, round(value / scale))) for value in weights]
    return codes, [scale * code for code in codes]


def main():
    weights = [-0.5, 0.12, 0.5, 1.5]
    activity = [1.0, 1.0, 0.0, 1.0]
    original = sum(weight * value for weight, value in zip(weights, activity))
    for calibration in (1.5, 0.5):
        codes, approximate = symmetric_int8(weights, calibration)
        projected = sum(weight * value for weight, value in zip(approximate, activity))
        print(f"calibration={calibration}: codes={codes}; score={projected:.4f}")
        if calibration == 1.5:
            assert abs(projected - original) < 0.02
        else:
            assert codes[-1] == 127 and isclose(approximate[-1], 0.5)
    print(f"original score={original:.4f}")


if __name__ == "__main__":
    main()
```

Real model formats can use scales per tensor, channel, or smaller block. Using more scales can fit different local ranges and adds metadata and decoding work. Some formats quantize weight storage alone. Others also quantize intermediate activations and require calibration data or training techniques to manage their ranges. A four-bit weight format can still use wider arithmetic, wider accumulators, and a separate cache dtype. Packed weights reduce bytes read when supported kernels can consume them efficiently. Quantization overhead or an unsupported kernel path can erase a latency gain. Measure loaded memory, kernel behavior, and route quality for the actual artifact and device.

## 8.12.4.3 Try a close competitor

Suppose another route scores 1.1210 and stays unchanged. Which quantization range in the example can flip the decision even though its score error is small?

**Worked answer.** With the original weight, 1.1200 loses. The wide-range reconstruction is 1.1220 and wins. One small error matters because the margin was small. Include close calls and errors by category when judging whether to deploy a compressed model. The training experiment starts with a full-precision CPU base to isolate adaptation.

## Sources

- Jacob et al., 2017, describe scaled integer representations and the computation needed for integer inference. [Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference](https://arxiv.org/abs/1712.05877)
- Dettmers et al., 2023, describe low-bit storage alongside higher-precision computation and blockwise scaling. [QLoRA](https://arxiv.org/abs/2305.14314)

Verified on: 2026-12-29
