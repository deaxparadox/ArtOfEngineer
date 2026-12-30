import threading


def claim(owners, seat, buyer):
    """One dictionary call that checks and writes together."""
    return owners.setdefault(seat, buyer) is buyer


if __name__ == "__main__":
    for _ in range(2_000):
        owners, go, wins = {}, threading.Barrier(8), []

        def buy():
            me = object()                # unique per buyer
            go.wait()
            if claim(owners, "A7", me):
                wins.append(me)

        threads = [threading.Thread(target=buy) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert len(wins) == 1 and owners["A7"] is wins[0]
    print("2000 rounds: exactly one winner")
