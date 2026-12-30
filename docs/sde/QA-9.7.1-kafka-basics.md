<a id="topic-9-7-1"></a>
# 9.7.1 Kafka basics

Acme's live reporting worker reads dispatch events during the shift. The audit team needs to replay the same history after the shift, even if the reporting worker has finished. Acme needs a shared record of arrivals and an independent place for each team to record how far it has read.

## 9.7.1.1 Keep the arrivals in a partitioned log

Apache Kafka stores records in named streams called **topics**. A topic is divided into **partitions**, each an ordered log. A Kafka server that stores and serves those logs is a **broker**. A **producer** appends records and a **consumer** reads them. Readers can revisit records for as long as the topic's retention policy keeps them available. The same model was introduced through document changes in [4.4.5 Kafka concepts](QA-4.4.5-kafka-concepts.md#topic-4-4-5). Here we use a real broker to observe the positions that dispatch workers actually resume from.

The lab uses the four canonical dispatches from [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1). It sends Site A records to partition 0 and Site B records to partition 1, with each record carrying the site as its key. An **offset** identifies a position in a particular topic partition. Kafka assigns the position when the record is appended.

```text
Topic: Acme dispatch lab
  Partition 0: offset 0 e1 (A) -> offset 1 e3 (A)
  Partition 1: offset 0 e2 (B) -> offset 1 e8 (B)
```

Both partitions contain offset 0. Consumers can see `e2` before `e1` even though the producer submitted `e1` first. Inside partition 0, `e3` follows `e1` in the broker's log. If a scanner reconnects late, its event can still arrive after another event with a later scan time. Use the event timestamp for window assignment, as in [9.6.1 Late-arriving data](QA-9.6.1-late-arriving-data.md#topic-9-6-1).

This fragment from the producer uses an explicit site-to-partition map so the experiment is easy to follow. A production producer can use a **partitioner**, the client logic that maps keys to partitions. For a fixed partitioner and partition count, a stable key keeps related records together.

```python
producer.produce(
    topic,
    key=site.encode(),
    value=json.dumps(event).encode(),
    partition=PARTITION[site],
    on_delivery=delivered,
)
```

The producer encodes the key and the JSON payload into bytes. This client queues each call locally, and the delivery callback reports whether sending succeeded. The example calls `flush` before reading and checks for delivery failures. Choosing a key should follow the required ordering boundary, such as site or parcel ID. If Site A produces most of the traffic, a key of site alone can concentrate the workload in one partition. Changing the partition count or partitioner can also send future records for a key to a different partition.

## 9.7.1.2 Share the read work and keep progress per group

A conventional **consumer group** is a set of consumers that share a subscription and its committed positions. Kafka assigns each subscribed partition to at most one active member of a conventional group at a time. One consumer can read both of Acme's partitions. Two can share them. A third leaves at least one consumer without a partition for this topic. When membership changes, a **rebalance** can assign the partitions to different members.

Acme's report and audit consumers use different group IDs. Each group can therefore read all four records and keep its own progress. Using the same group ID for both applications would divide the partitions between them instead.

A consumer can fetch a record before completing its work. The **committed offset** records the position the group should resume from, separately for each partition. This fragment advances the group after the application has finished the work through that message.

```python
(position,) = consumer.commit(message=message, asynchronous=False)
if position.error is not None:
    raise KafkaException(position.error)
assert position.offset == message.offset() + 1
```

The lab uses a synchronous commit so the example can inspect the response. If the completed message is `e2` at partition 1 offset 0, the committed position is 1 for partition 1. On restart, the group can read `e8` at partition 1 offset 1. Partition 0 has its own resume point. If the group has no valid stored position there, the `earliest` reset policy starts at the earliest retained offset. It leaves ordinary valid committed positions in effect.

The check belongs after the durable result in a real pipeline. If concurrent work finishes offset 1 before offset 0 on the same partition, committing position 2 would skip offset 0 on restart. Commit only through the safely completed prefix of records. If a worker finishes the destination write and fails before the commit, use the stable event ID and destination policy from [9.6.2](QA-9.6.2-exactly-once-vs-at-least-once-processing.md#topic-9-6-2) to handle replay.

## 9.7.1.3 Observe a restart on a real broker

Run [replay_kafka_dispatches.py](code/9.7.1/replay_kafka_dispatches.py) with the [local Kafka setup](code/README.md#run-9-7). It was tested with Kafka 4.1.1, Python 3.13.11, and confluent-kafka 2.16.1. The program creates a fresh topic with two partitions. The first report consumer treats its first message as complete and commits it. It fetches a second message, then closes before committing that one's position. The replacement consumer rejoins with the same group ID.

In one run the first consumer committed `e2` and left `e8` uncommitted. The replacement replayed `e8` and read the two Site A records. It advanced both partition checkpoints to 2. The audit group then read all four records from the start of the same topic. The order in which the consumer fetches across partitions can vary, so the tests compare identities and per-partition offsets.

The fixture uses one loopback broker and replication factor 1, meaning one stored replica per partition. Multi-broker durability depends on replica placement, producer acknowledgements, and the minimum number of replicas required to be in sync for writes. This lab measures actual append, offset commit, and replay behavior. Failure tolerance and sustained throughput require separate experiments. In a deployment, retaining records also matters for recovery. If Acme keeps six hours of Kafka history and a worker falls twelve hours behind, a new group can only replay what remains in the log. The archived events and sealed manifests from [9.5.3 Backfills](QA-9.5.3-backfills.md#topic-9-5-3) give the team a separate recovery path.

## 9.7.1.4 Try it yourself

The reporting group has committed next positions 2 and 2. Audit starts under its own group ID with the `earliest` reset setting. Which dispatches can audit see? What would change if it joined the reporting group instead?

<details>
<summary>Worked answer</summary>

With fresh group progress and all events still retained, audit reads `e1`, `e3`, `e2`, and `e8`. It sees each partition in its append order, with no required interleaving across partitions. In the reporting group, the committed position is already 2 in each partition, so the four earlier records are behind the resume point. If report workers are active, the audit reader would also participate in their group assignment. A distinct group gives audit its own starting position and progress.

</details>

Those group and replay contracts are the first details to compare when Acme chooses a managed event service. [9.7.2 Cloud data stack equivalents across AWS, Azure, and GCP](QA-9.7.2-cloud-data-stack-equivalents-across-aws-azure-and-gcp.md#topic-9-7-2)

## 9.7.1.5 Complete runnable example

```python file=replay_kafka_dispatches.py
import json
import os
from contextlib import closing
from time import monotonic, sleep
from uuid import uuid4

from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

EVENTS = [
    {"event_id": "e1", "site": "A", "occurred_minute": 2},
    {"event_id": "e2", "site": "B", "occurred_minute": 4},
    {"event_id": "e3", "site": "A", "occurred_minute": 7},
    {"event_id": "e8", "site": "B", "occurred_minute": 9},
]
PARTITION = {"A": 0, "B": 1}


def wait_for_broker(admin):
    deadline = monotonic() + 15
    while monotonic() < deadline:
        try:
            admin.list_topics(timeout=1)
            return
        except KafkaException:
            sleep(0.25)
    raise TimeoutError("The private Kafka broker did not become ready")


def produce(bootstrap, topic):
    producer = Producer({"bootstrap.servers": bootstrap, "enable.idempotence": True})
    errors = []

    def delivered(error, _message):
        if error is not None:
            errors.append(str(error))

    for event in EVENTS:
        site = event["site"]
        producer.produce(
            topic,
            key=site.encode(),
            value=json.dumps(event).encode(),
            partition=PARTITION[site],
            on_delivery=delivered,
        )
    if producer.flush(10) or errors:
        raise RuntimeError(f"Some records were not delivered: {errors}")


def subscribe(bootstrap, group, topic):
    consumer = Consumer({
        "bootstrap.servers": bootstrap,
        "group.id": group,
        "enable.auto.commit": False,
        "auto.offset.reset": "earliest",
    })
    consumer.subscribe([topic])
    return closing(consumer)


def next_message(consumer):
    deadline = monotonic() + 10
    while monotonic() < deadline:
        message = consumer.poll(0.5)
        if message is not None:
            if message.error() is not None:
                raise KafkaException(message.error())
            return message
    raise TimeoutError("Expected another dispatch record")


def position_and_event(message):
    event = json.loads(message.value())
    assert message.key().decode() == event["site"]
    return message.partition(), message.offset(), event["event_id"]


def commit(consumer, message):
    (position,) = consumer.commit(message=message, asynchronous=False)
    if position.error is not None:
        raise KafkaException(position.error)
    assert position.offset == message.offset() + 1


def main():
    bootstrap = os.environ["ACME_KAFKA_BOOTSTRAP"]
    topic = "acme-dispatch-lab-" + uuid4().hex
    admin = AdminClient({"bootstrap.servers": bootstrap})
    wait_for_broker(admin)
    future = admin.create_topics(
        [NewTopic(topic, num_partitions=2, replication_factor=1)],
        operation_timeout=8,
        request_timeout=10,
    )[topic]
    future.result()
    produce(bootstrap, topic)

    expected = [(0, 0, "e1"), (0, 1, "e3"), (1, 0, "e2"), (1, 1, "e8")]
    report_group = topic + "-report"
    with subscribe(bootstrap, report_group, topic) as consumer:
        first = next_message(consumer)
        committed = position_and_event(first)
        commit(consumer, first)
        uncommitted = position_and_event(next_message(consumer))

    with subscribe(bootstrap, report_group, topic) as consumer:
        resumed = []
        for _ in range(3):
            message = next_message(consumer)
            resumed.append(position_and_event(message))
            commit(consumer, message)
        checkpoints = consumer.committed(
            [TopicPartition(topic, 0), TopicPartition(topic, 1)], timeout=5
        )

    with subscribe(bootstrap, topic + "-audit", topic) as consumer:
        audited = sorted(position_and_event(next_message(consumer)) for _ in EVENTS)

    assert sorted(resumed) == [record for record in expected if record != committed]
    assert uncommitted in resumed
    assert [checkpoint.offset for checkpoint in checkpoints] == [2, 2]
    assert audited == expected
    print("Committed before restart:", committed, "| Replayed:", uncommitted)
    print("Report group next offsets:", [checkpoint.offset for checkpoint in checkpoints])
    print("Audit group's independent read:", audited)


if __name__ == "__main__":
    main()
```

## Sources

- [Apache Kafka 4.1 Quick Start](https://kafka.apache.org/41/getting-started/quickstart/). Documents the official image and basic topic creation, production, and consumption.
- [Apache Kafka 4.1 Design](https://kafka.apache.org/41/design/design/). Describes retained logs, consumer offsets, partition assignment, and delivery semantics.
- [confluent-kafka Python Client API](https://docs.confluent.io/platform/current/clients/confluent-kafka-python/html/index.html). Documents producing and flushing records, subscription polling, and committing a message's next offset.

Verified on: 2026-12-30
