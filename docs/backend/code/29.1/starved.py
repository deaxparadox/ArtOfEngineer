import time

from miniloop import MiniLoop


def lateness(render_seconds):
    loop = MiniLoop()
    start = time.monotonic()
    fired = []
    loop.call_later(0.05, lambda: fired.append(time.monotonic() - start))

    def render():
        end = time.monotonic() + render_seconds
        while time.monotonic() < end:     # computing, never returns
            pass

    loop.call_soon(render)
    loop.run()
    return fired[0]


if __name__ == "__main__":
    for seconds in (0.0, 0.5):
        print(f"render {seconds}s: 0.05s timer fired at "
              f"{lateness(seconds):.2f}s")
