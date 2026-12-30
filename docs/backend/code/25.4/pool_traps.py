from concurrent.futures import ThreadPoolExecutor, TimeoutError


def bad_job():
    raise ValueError("bad address")


def swallowed():
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(bad_job)
    print("block ended with no error")
    error = future.exception()
    print(f"the future kept: {type(error).__name__}: {error}")


def nested():
    with ThreadPoolExecutor(max_workers=1) as pool:

        def outer():
            inner = pool.submit(str, "receipt")
            try:
                return inner.result(timeout=1)
            except TimeoutError:
                return "outer waited 1 s: inner had not started"

        print(pool.submit(outer).result())


if __name__ == "__main__":
    swallowed()
    nested()
