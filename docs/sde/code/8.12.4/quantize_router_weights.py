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
