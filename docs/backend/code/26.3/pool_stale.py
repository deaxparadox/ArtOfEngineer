from concurrent.futures import ThreadPoolExecutor

from jsonlog import request_id, setup
from pool_context import send_email

if __name__ == "__main__":
    setup()
    with ThreadPoolExecutor(max_workers=1) as pool:
        request_id.set("req-a")
        pool.submit(send_email).result()     # worker starts here
        request_id.set("req-b")
        pool.submit(send_email).result()     # same worker
