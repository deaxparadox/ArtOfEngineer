# Acme freight troubleshooting lab

The chapter uses disposable loopback services, temporary files, and synthetic invoice identifiers. Run the commands from `docs/sde`. The verified environment used Linux 7.0.0, Python 3.13.11, Node.js 24.18.0, curl 8.5.0, dnsmasq 2.90, DiG 9.18, and Docker Engine 28.4.0.

## Run the examples

```sh
python code/check_examples.py --prefix 13 --run
```

The DNS example uses `dnsmasq` and `dig` on a temporary loopback port. The refused-connection and slow-renderer examples use `curl`. The refused-connection check also uses `ss`. The Python memory and resource examples require Linux and standard `/proc` access. The HTTP/2 example runs with Node.js and uses a local cleartext session.

The [Chapter 11 TLS fixture](../11.3.2/verify_freight_tls.py) runs independently with Python and OpenSSL. It generates a disposable trust fixture for hostname verification.

## Read evidence for a failed connection

```sh
freight_trace=$(mktemp)
strace -f -qq -e trace=connect,getsockopt -o "$freight_trace" \
    python -B code/13.5.1/refused_then_listening.py
rg 'ECONNREFUSED|SO_ERROR' "$freight_trace"
```

This traces the fixture and the client it launches. The same port first has no listener and then accepts a request. In the verified trace the first socket reported `SO_ERROR` with `ECONNREFUSED` and the second with zero.

## Compare inode exhaustion and full storage

Run these two commands with a local Docker daemon. The `/spool` mount is a disposable 1 MiB tmpfs in each container. The first operation creates small empty files until the inode cap is reached. The second attempts a 2 MiB file write against the low size cap.

```sh
docker run --rm --network none --tmpfs /spool:size=1m,nr_inodes=32 \
    python:3.13-slim python -c '
import errno, os
from pathlib import Path
spool = Path("/spool")
for number in range(40):
    try:
        (spool / str(number)).touch()
    except OSError as error:
        assert error.errno == errno.ENOSPC
        stats = os.statvfs(spool)
        assert stats.f_favail == 0 and stats.f_bavail > 0
        print(f"inodes exhausted; free blocks={stats.f_bavail}")
        break
else:
    raise AssertionError("expected inode exhaustion")
'

docker run --rm --network none --tmpfs /spool:size=1m,nr_inodes=128 \
    python:3.13-slim python -c '
import errno, os
from pathlib import Path
try:
    Path("/spool/render.bin").write_bytes(b"x" * (2 * 1024 * 1024))
except OSError as error:
    assert error.errno == errno.ENOSPC
    stats = os.statvfs("/spool")
    assert stats.f_bavail == 0 and stats.f_favail > 0
    print(f"blocks exhausted; free inodes={stats.f_favail}")
else:
    raise AssertionError("expected block exhaustion")
'
```

## Check the namespace and reproduce an OOM termination

The first command compares the host and workload PID namespace identifiers and prints the cgroup v2 quota and memory ceiling. The second exercise creates one memory-limited container and inspects its state after termination. It needs a Docker daemon enforcing the specified resource limits and a suitable cgroup v2 host.

```sh
readlink /proc/self/ns/pid
docker run --rm --network none --cpus=0.25 --memory=64m \
    python:3.13-slim python -c '
import os
from pathlib import Path
print("PID", os.getpid(), "namespace", os.readlink("/proc/self/ns/pid"))
for file in ("cpu.max", "memory.max"):
    print(file, Path("/sys/fs/cgroup", file).read_text().strip())
'

(
    set -eu
    oom_fixture=$(docker create --network none --memory=64m --memory-swap=64m \
        python:3.13-slim python -c 'bytearray(96 * 1024 * 1024)')
    trap 'docker rm "$oom_fixture" >/dev/null' EXIT
    docker start -a "$oom_fixture" || true
    result=$(docker inspect "$oom_fixture" --format '{{.State.OOMKilled}} {{.State.ExitCode}}')
    test "$result" = 'true 137'
    printf 'OOMKilled and exit: %s\n' "$result"
)
```

The verified process reported PID 1 in a different PID namespace, `cpu.max` of `25000 100000`, and `memory.max` of 67,108,864 bytes. The OOM fixture reported `true 137`. These are local container checks. They do not model the size or limits of a production renderer.
