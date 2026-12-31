# Freight backend recovery lab

This lab extends the [Chapter 14 fixture](../14.2.1/README.md). PostgreSQL holds orders, the publication outbox, and worker results. RabbitMQ carries order IDs. A synthetic provider keeps its own effect and attempt records in a second PostgreSQL schema and commits separately from the application. The fixture uses local demo identities and never sends a real notification.

## Run

From `docs/sde` on a Linux Docker host, use the two dependencies in the [pinned requirements](requirements.txt). The verified stack was Python 3.13.11, psycopg2-binary 2.9.12, Pika 1.3.2, PostgreSQL 17.11 and RabbitMQ 4.4.1. The launcher pins the two container images by digest and starts two database containers and a broker on randomly selected loopback ports.

```sh
freight_env=$(mktemp -d)
python -m venv "$freight_env"
"$freight_env/bin/python" -m pip install -r code/17.1.2/requirements.txt
FREIGHT_PYTHON="$freight_env/bin/python" sh code/17.1.2/run_lab.sh
```

Append a test name such as `RecoveryLab.test_clean_restore_reconciles_snapshot` to run one of the new cases. Running without a selection exercises five recovery cases and the five original PostgreSQL/RabbitMQ cases. The shell removes only its disposable containers on exit.

## What to inspect

- [Worker and reconciliation](recovery.py) owns the attempt budget, result check, provider receipt recovery and consumer acknowledgement. Its one-worker fixture requeues known pre-effect failures up to three attempts without a delayed retry scheduler. Exhausted work is recorded for review; replay does not reset the budget.
- [Recovery tests](test_recovery.py) include controlled child exits, a slow synthetic call, duplicate delivery, scoped reads, a queued schema change and a clean destination restore.
- [Run measurements](results.json) record a twelve-order HTTP batch and the three-order backup run. The batch used four closed-loop client threads and drained its work through one relay and one worker. These figures describe one local run.
- The [recovery procedure and postmortem](RECOVERY.md) describe the attempted failure boundaries and the evidence to retain.

The archived provider schema is part of the fixture. A real external provider would supply its own receipt lookup and idempotency window. The runner uses one RabbitMQ server and a fresh queue for restored work. It does not impersonate or recover a remote broker or provider.
