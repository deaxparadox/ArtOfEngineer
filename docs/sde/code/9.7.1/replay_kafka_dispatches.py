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
