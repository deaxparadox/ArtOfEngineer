# Both invoices enter and leave within the four-second observation window.
invoices = [(0, 2), (1, 4)]
seconds = 4

# Integrate occupancy by slicing at every arrival and departure.
boundaries = sorted({0, seconds, *(time for span in invoices for time in span)})
area = sum(
    (right - left) * sum(arrived <= left < departed for arrived, departed in invoices)
    for left, right in zip(boundaries, boundaries[1:])
)
mean_population = area / seconds
rate = len(invoices) / seconds
mean_time = sum(end - start for start, end in invoices) / len(invoices)
assert mean_population == rate * mean_time == 1.25
print(f"Mean population {mean_population}; {rate} orders/s times {mean_time} s")
