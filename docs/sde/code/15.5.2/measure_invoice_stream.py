from statistics import mean


def stream_intervals(sent_ms, frames):
    """frames are pairs of receipt time and new output tokens."""
    content = [(stamp, count) for stamp, count in frames if count > 0]
    if not content:
        return None, []
    first_ms = content[0][0]
    # Average arrival time per new token in each later frame.
    gaps = [(stamp - prev_stamp, count)
            for (prev_stamp, _), (stamp, count) in zip(content, content[1:])]
    return first_ms - sent_ms, gaps


ttft, gaps = stream_intervals(0, [(20, 0), (110, 1), (150, 2), (180, 1)])
assert ttft == 110 and gaps == [(40, 2), (30, 1)]
time_per_token = sum(ms for ms, _ in gaps) / sum(count for _, count in gaps)
assert round(time_per_token, 2) == 23.33
print(f"TTFT {ttft} ms, mean frame-normalized gap {mean(ms/n for ms, n in gaps):.0f} ms, "
      f"token-weighted gap {time_per_token:.2f} ms")
