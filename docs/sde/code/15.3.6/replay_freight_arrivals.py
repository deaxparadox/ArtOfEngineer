def finish(sent_at):
    # A dispatcher stalls until 50 ms, then each request takes 1 ms.
    return max(sent_at, 50) + 1


intended = [0, 10, 20, 30, 40, 50]
open_latencies = [finish(t) - t for t in intended]
closed_latencies = []
next_send = 0
while next_send <= intended[-1]:
    done = finish(next_send)
    closed_latencies.append(done - next_send)
    next_send = done + 10

assert open_latencies == [51, 41, 31, 21, 11, 1]
assert closed_latencies == [51]
print(f"Independent arrivals: {open_latencies} ms; wait-for-response: {closed_latencies} ms")
