<a id="topic-6-3-13"></a>
# 6.3.13 Acknowledgement gap

Guide’s indexer finishes an import job. The worker disappears a moment later, and the broker delivers the same job again. A new processing receipt appears. An **acknowledgement**, or ack, tells the broker that a consumer has dealt with a delivery. Which success does the worker need to make durable before sending that signal?

## 6.3.13.1 Read the local receipt and the broker record separately

Match the logical event ID, consumer attempt, persistent effect, and acknowledgement history. If the worker committed before losing its connection, the broker can redeliver an event whose effect already exists. If the broker received an early ack and the worker then died before commit, the event may disappear before the effect exists. In the fixture, index planning commits at step 1, the connection closes at step 2, and another worker receives the job at step 3. The first plan still exists.

## 6.3.13.2 Make a repeated delivery return the existing effect

Store an inbox receipt keyed by logical event identity in the same transaction as the durable local result. An **inbox** here is the durable record of processed events, used to recognize a repeat. Acknowledge after commit. On a repeat, inspect the already committed result and send an ack for the new delivery. Monitor the count of deliveries and the count of distinct completed events rather than declaring every repeated attempt a duplicate effect. Reconcile the existing job records before removing plans because some may represent legitimate import revisions.

Replay the commit-before-ack failure with [5.10.11](QA-5.10.11-commit-publish-consume-ack-crash-boundaries.md#topic-5-10-11). Its local process-exit experiment exercises the same boundary. If the index itself is an external service, use a versioned, repeat-safe effect or retain an outstanding obligation and reconcile it. The local inbox transaction can only atomically cover its local state.

## 6.3.13.3 Try acknowledging first

The worker sends the ack before committing so the broker never retries an already started job. What behavior do you predict when it dies just after the ack?

**Worked answer.** The broker can retire the delivery while the transaction rolls back. A new worker has neither a broker obligation nor a committed local result to continue. The incident now looks like a missing job rather than a duplicated one.

## Sources

- RabbitMQ. Consumer acknowledgements and requeue of unacknowledged deliveries on connection loss. [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)
- AWS Prescriptive Guidance. Durable obligations and the need for repeat-safe consumers. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

Verified on: 2026-12-28
