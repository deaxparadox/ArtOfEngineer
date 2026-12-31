import json
import os
import subprocess
import sys
from threading import Thread, get_native_id


def main():
    records = []
    parent_pid = os.getpid()
    main_tid = get_native_id()
    lookup = Thread(target=lambda: records.append((os.getpid(), get_native_id())))
    lookup.start()
    lookup.join()
    assert len(records) == 1
    thread_pid, thread_tid = records[0]
    assert thread_pid == parent_pid and thread_tid != main_tid

    script = "import json, os; print(json.dumps([os.getpid(), os.getppid()]))"
    with subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE,
                          text=True) as worker:
        output, _ = worker.communicate(timeout=5)
        child_pid, observed_parent = json.loads(output)
        assert worker.returncode == 0 and worker.pid == child_pid
        assert child_pid != parent_pid and observed_parent == parent_pid

    print("Lookup thread shared the process ID and had its own thread ID.")
    print("Renderer had a separate process ID; the parent collected exit status 0.")


if __name__ == "__main__":
    main()
