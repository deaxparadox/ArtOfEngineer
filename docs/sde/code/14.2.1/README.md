# Acme freight correctness lab

A loopback API accepts synthetic processing orders. PostgreSQL stores an order and its outbox row in one transaction. RabbitMQ carries the work. A synthetic provider records calls and idempotent effects through an independent database transaction. The fixture uses synthetic tenant identities and performs no real notification, payment, or provider call.

## Run the lab

From `docs/sde`, run the following. The script starts fresh containers on randomly published loopback ports and removes its containers on exit. The verified versions were PostgreSQL 17.11, RabbitMQ 4.4.1, Python 3.13.11, psycopg2-binary 2.9.12 and Pika 1.3.2.

```sh
freight_env=$(mktemp -d)
python -m venv "$freight_env"
"$freight_env/bin/python" -m pip install 'psycopg2-binary==2.9.12' 'pika==1.3.2'
FREIGHT_PYTHON="$freight_env/bin/python" sh code/14.2.1/run_lab.sh
```

Append a test name such as `FreightLab.test_two_concurrent_http_retries_commit_one_order` to select a case. The example credentials belong only to the disposable fixture.

## What the tests observe

- An existing order survives migration. A later constraint error rolls back an earlier update.
- Rejecting an outbox write rolls back the order inserted in the same transaction.
- Two concurrent HTTP submissions receive one order ID and create one order and outbox row. Changing the invoice with the same key gives 409.
- Each tenant can read its own order. Cross-tenant and unauthenticated reads return the expected error.
- A relay exits after publication confirmation. Recovery republishes the pending record. A worker exits after the provider records its effect and before recording a local result or acknowledging. After recovery the observation is three provider calls, one effect, one worker result, and an empty queue.

The lab uses one broker on one host. Broker or host recovery, production capacity, and the semantics of a real external provider require their own evidence.
