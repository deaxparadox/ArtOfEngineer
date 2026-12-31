def account(ready_ms, *, disconnect_ms, upstream_stops_ms):
    delivered = sum(stamp < disconnect_ms for stamp in ready_ms)
    produced = sum(stamp < upstream_stops_ms for stamp in ready_ms)
    return delivered, produced, produced - delivered


schedule_ms = [10, 20, 30, 40, 50, 60, 70, 80]
immediate = account(schedule_ms, disconnect_ms=35, upstream_stops_ms=35)
delayed = account(schedule_ms, disconnect_ms=35, upstream_stops_ms=65)
assert immediate == (3, 3, 0)
assert delayed == (3, 6, 3)
print(f"Immediate stop: {immediate}; delayed stop: {delayed} (delivered, produced, waste)")
