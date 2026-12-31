import re
import socket
import subprocess
from time import sleep


def query(port, name):
    return subprocess.run(
        ["dig", "@127.0.0.1", "-p", str(port), name, "A",
         "+noall", "+comments", "+answer", "+time=1", "+tries=1"],
        text=True, capture_output=True, timeout=3,
    )


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    with subprocess.Popen(
        ["dnsmasq", "--no-daemon", "--conf-file=/dev/null", "--no-resolv", "--no-hosts",
         "--bind-interfaces", "--listen-address=127.0.0.1", f"--port={port}",
         "--local=/freight.test/", "--host-record=api.freight.test,127.0.0.1,5"],
        stdout=subprocess.DEVNULL,
    ) as resolver:
        try:
            for _ in range(5):
                success = query(port, "api.freight.test.")
                if "status: NOERROR" in success.stdout:
                    break
                if resolver.poll() is not None:
                    raise RuntimeError(f"fixture dnsmasq exited {resolver.returncode}")
                sleep(0.1)
            assert re.search(r"api\.freight\.test\.\s+5\s+IN\s+A\s+127\.0\.0\.1", success.stdout)
            missing = query(port, "missing.freight.test.")
            assert "status: NXDOMAIN" in missing.stdout and missing.returncode == 0
        finally:
            if resolver.poll() is None:
                resolver.terminate()
                resolver.wait(timeout=3)
    print("Loopback DNS: A record with TTL 5; NXDOMAIN for the missing name.")


if __name__ == "__main__":
    main()
