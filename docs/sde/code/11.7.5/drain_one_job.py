import signal
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def worker(path):
    draining = False

    def stop(signum, frame):
        nonlocal draining
        draining = True

    signal.signal(signal.SIGTERM, stop)
    with closing(sqlite3.connect(path)) as db:
        for job in ("F-1042", "F-1043"):
            if draining:
                break
            print(f"claimed {job}", flush=True)
            # The test controls when this synthetic in-flight operation finishes.
            if sys.stdin.readline().strip() != "finish":
                raise RuntimeError("expected finish from the test driver")
            with db:
                db.execute("INSERT INTO completed VALUES (?)", (job,))
            print(f"ack {job}", flush=True)


def main():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "drill.sqlite"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE completed (job TEXT PRIMARY KEY)")
        with subprocess.Popen(
            [sys.executable, "-B", __file__, str(path)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        ) as child:
            try:
                assert child.stdout.readline().strip() == "claimed F-1042"
                child.terminate()
                output, _ = child.communicate("finish\n", timeout=5)
                assert child.returncode == 0 and output.strip() == "ack F-1042", output
            finally:
                if child.poll() is None:
                    child.kill()
        with closing(sqlite3.connect(path)) as db:
            assert db.execute("SELECT job FROM completed").fetchall() == [("F-1042",)]
    print("SIGTERM drained F-1042 and left F-1043 unclaimed.")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        worker(sys.argv[1])
    else:
        main()
