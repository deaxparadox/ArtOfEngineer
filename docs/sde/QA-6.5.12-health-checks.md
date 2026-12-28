<a id="topic-6-5-12"></a>
# 6.5.12 Health checks

Guide once checked model availability by asking the provider a question from every replica's health endpoint. When the provider stopped replying, the platform restarted every replica. The restart rebuilt local state, interrupted existing work, and repeated the same expensive check against the same unavailable provider. The fleet lost capacity while the cause stayed in place.

## 6.5.12.1 Ask each probe for the decision it controls

A **health check** tests a condition about a running service. A **probe** is the supervisor's periodic check of that condition. For a Guide container managed by Kubernetes, the kubelet, the node agent supervising its containers, can make three different decisions.

| Probe | Question for Guide | Reaction to sustained failure |
| --- | --- | --- |
| Startup | Has the process finished initializing its local resources? | The startup deadline is exceeded and restart policy applies |
| Liveness | Can this process still make the local progress the check requires? | Restart the affected container according to the platform configuration |
| Readiness | Can this instance receive new traffic safely now? | Stop routing normal Service traffic to this instance while it remains unready |

A startup probe suppresses liveness and readiness probes until it first succeeds. If loading local policy state takes 20 seconds, give startup enough margin for that work instead of weakening the liveness response once the service is running. After startup, an HTTP liveness endpoint served by the same request loop offers a cheap check of that loop's responsiveness. It is a weak probe for a worker that can silently stall behind a healthy HTTP adapter. In that design, a bounded local signal of essential worker progress may be appropriate when restarting the process would restore it.

## 6.5.12.2 Decide where a dependency failure should be visible

Guide keeps its instance ready during a shared model outage if it can still enforce access policy and safely serve supported cached results. Requests it cannot complete get an explicit temporary failure, and their outcomes stay in the eligible request population. A separate full-stream probe through ingress confirms when model-backed questions actually succeed. Kubernetes readiness is a routing decision for an instance. The end-to-end probe checks the path a customer uses.

If losing the local policy state makes one replica unable to serve safely, its readiness check should fail. If all replicas lose the same shared requirement and have no safe serving path, all may become unready or serve an explicit refusal, depending on the routing and failure handling you design. Plan for that fleet-wide effect. Keep readiness checks cheap, use bounded checks or locally maintained status, and avoid sending one expensive provider request per replica per probe interval. When voluntarily draining an instance, stop new work before terminating, allow eligible in-flight streams to finish up to a deadline, and account for route-update propagation and existing connections.

## 6.5.12.3 Exercise the three HTTP decisions

Our test server answers `/startupz`, `/readyz`, and `/livez`. HTTP 200 means the requested probe passes. HTTP 503 means the instance is temporarily unavailable for the condition being checked. The readiness boolean needs all three clauses in the partial fragment below. `initialized` remembers that startup completed. `can_enforce_policy` means the local state can support safe handling. `draining` blocks new work while an instance prepares to leave service.

```python
ready = health.initialized and health.can_enforce_policy and not health.draining
```

First the HTTP server can answer but has not loaded the policy, so startup and readiness both report 503. Once local initialization succeeds, both switch to 200. If the replica then loses policy enforcement, readiness returns to 503 and liveness stays 200. During a planned drain, readiness is 503 even with policy available. In a real deployment, wire these conditions to the application lifecycle and serve the liveness request in the process it is meant to check.

Run `python code/6.5.12/health_probes.py` from `docs/sde` with Python 3.13. It uses a standard-library HTTP server on loopback and lets the operating system pick a free port. The test driver replaces immutable state snapshots between requests. It checks HTTP responses, including 404 for an unknown path. The example uses simulated state and needs no Kubernetes cluster. It does not test restart timing, pod routing, or graceful shutdown of real streams.

Runnable file [health_probes.py](code/6.5.12/health_probes.py).

```python file=health_probes.py
"""Exercise three Guide health endpoints over local HTTP."""
from dataclasses import dataclass
from http import HTTPStatus
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread


@dataclass(frozen=True)
class HealthState:
    initialized: bool
    can_enforce_policy: bool
    draining: bool = False


def probe_status(path, health):
    if path == "/livez":
        return HTTPStatus.OK
    if path == "/startupz":
        ready = health.initialized
    elif path == "/readyz":
        ready = health.initialized and health.can_enforce_policy and not health.draining
    else:
        return HTTPStatus.NOT_FOUND
    return HTTPStatus.OK if ready else HTTPStatus.SERVICE_UNAVAILABLE


class ProbeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = probe_status(self.path, self.server.health)
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()


def status_at(port, path):
    connection = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        response.read()
        return response.status
    finally:
        connection.close()


def main():
    with HTTPServer(("127.0.0.1", 0), ProbeHandler) as server:
        server.health = HealthState(initialized=False, can_enforce_policy=False)
        worker = Thread(target=server.serve_forever)
        worker.start()
        port = server.server_port
        try:
            assert status_at(port, "/startupz") == 503
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/livez") == 200

            server.health = HealthState(initialized=True, can_enforce_policy=True)
            assert status_at(port, "/startupz") == 200
            assert status_at(port, "/readyz") == 200

            server.health = HealthState(initialized=True, can_enforce_policy=False)
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/livez") == 200

            server.health = HealthState(
                initialized=True, can_enforce_policy=True, draining=True
            )
            assert status_at(port, "/readyz") == 503
            assert status_at(port, "/startupz") == 200
            assert status_at(port, "/missing") == 404
        finally:
            server.shutdown()
            worker.join()
    print("Startup, readiness, liveness, drain, and unknown path checks passed.")


if __name__ == "__main__":
    main()
```

## 6.5.12.4 Try it when a load balancer reports green

Every replica is live and ready. A client probe can open the question stream and see headers but never receives `complete`. Should the process supervisor restart everything?

The evidence establishes a failure of end-to-end delivery. The probes have established that the processes answer and satisfy the configured local readiness checks. Inspect where content last moved and which replicas or paths were affected. A restart is appropriate only when evidence ties the failure to local state that restarting can recover. [6.5.13](QA-6.5.13-python-observability-stack.md#topic-6-5-13) connects the signals a responder would use to the tools that produce and store them.

## Sources

- [Kubernetes, Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/) documents probe timing, startup gating, HTTP outcomes, restarts, and readiness changes.
- [Kubernetes, Pod Termination Flow](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/#pod-termination) documents termination and EndpointSlice behavior.
- [Python 3.13 HTTP Servers](https://docs.python.org/3.13/library/http.server.html) documents the standard-library HTTP server used by the local exercise.
- [Google SRE, Black-Box Versus White-Box](https://sre.google/sre-book/monitoring-distributed-systems/#black-box-versus-white-box-q8sJuw) explains the distinction between an outside symptom and internal evidence.

Verified on: 2026-12-28
