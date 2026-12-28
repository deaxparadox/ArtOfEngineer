<a id="topic-6-3-4"></a>
# 6.3.4 Enqueue before commit

A Guide retry worker logs “revision 52 missing,” yet the editor later sees revision 52 as published. Some misses persist even after waiting. The release changed the publisher to send an indexing job from inside the code that updates the revision. Which ordering would produce both observations?

## 6.3.4.1 Put the worker read on the transaction timeline

Ask for the database commit outcome, broker acceptance, and worker read for one revision, using correlated IDs rather than comparing uncorrected clocks across machines. In the first trace, the producer has written revision 52 inside its transaction and the broker accepts its job at step 1. A worker on a separate database connection reads at step 2. The producer commits at step 3. The worker’s read occurs before the row is visible. In a second trace, a failed validation rolls the transaction back after the job was accepted. Waiting can fix the visibility race in the first case. The second has no committed row to wait for. If commit preceded the read, check whether a lagging replica or a wrong tenant or revision key explains the miss.

## 6.3.4.2 Preserve committed obligations and reconcile the backlog

Pause the premature publisher. Compare orphan-like jobs against authoritative committed revisions, requeue eligible missing work with its original business identity, and retain or quarantine unmatched jobs until their disposition is clear. Publish release information from a **transactional outbox**, a durable row written in the same transaction as the revision. A relay publishes committed outbox rows. That coupling makes the commit preserve the obligation and the rollback remove it. A relay crash after broker acceptance can still cause a repeat publication, so the indexer should handle the same revision more than once safely.

The runnable experiment in [5.4.3](QA-5.4.3-outbox-pattern-and-enqueue-before-commit-race.md#topic-5-4-3) develops the transaction and publication failure boundaries. For this incident, verify it by stopping the producer before commit, after commit, and after broker acceptance in a controlled fixture. Measure unmatched jobs and oldest outstanding committed revision after rollout.

## 6.3.4.3 Try it with an after-commit callback

The publisher now runs in an in-process callback after commit. What gap remains?

**Worked answer.** A process exit after commit and before the callback sends the job leaves a published revision with no queued work. Retaining the obligation in the transaction gives another process something durable to discover and publish.

## Sources

- AWS Prescriptive Guidance. The dual-write failure and transactional publication intent. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)
- RabbitMQ. Publisher confirms establish broker-side acceptance under their documented conditions. [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)

Verified on: 2026-12-28
