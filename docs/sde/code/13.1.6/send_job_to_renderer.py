import json
import subprocess
import sys

PROGRAM = """
import json
import sys

request = json.load(sys.stdin)
print(json.dumps({"job_id": request["job_id"], "pages": 3}))
"""


def count_pages(job_id):
    exchange = subprocess.run(
        [sys.executable, "-c", PROGRAM],
        input=json.dumps({"job_id": job_id}),
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    return json.loads(exchange.stdout)


report = count_pages("job-1042")
assert report == {"job_id": "job-1042", "pages": 3}
print(report)
