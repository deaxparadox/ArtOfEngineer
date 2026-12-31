# Recovery procedure and rehearsal notes

## Decide what can safely resume

Identify the last durable facts for an affected order. A retained order and pending outbox row can be published. A broker delivery and an empty result table do not establish that the provider failed to act. Query the provider's receipt by the original effect identity. Record a known receipt locally before acknowledging. If the provider cannot supply a trustworthy result, retain the unknown outcome for review instead of assigning it a new identity.

The local worker grants at most three attempts for known pre-effect failures. A terminal review record is durable before its consumer acknowledgement. Explicit outbox replay uses the same order ID and leaves that budget intact. After recovery compare accepted IDs with completed or held IDs. Check that result receipts agree with persisted provider effects and that duplicate transport deliveries did not alter the logical result.

## Rehearse restore and roll forward

1. Build the controlled snapshot. One order has a committed result, one has a committed synthetic effect without a local result, and one is accepted with a pending outbox row.
2. Dump just the application and fake provider schemas using PostgreSQL custom archive format. Restore with `pg_restore --exit-on-error --no-owner` into a different empty PostgreSQL container. The archive represents the backup cutoff, not the latest possible state.
3. Compare sorted order IDs to the snapshot manifest. Start with a fresh queue. Reconcile the uncertain order with the provider receipt preserved in the fixture archive. Publish the still-pending row and drain it to a result.
4. Verify all three results, their matching receipts and exactly three effect rows and call records. Record the scoped loss and duplicate counts. Do not route real traffic as part of this exercise.

The [automated drill](test_recovery.py) exercises this entire procedure. The original database and broker remain available throughout. Restoring data into a clean destination and deriving remaining work is the recovery action exercised here.

## Postmortem of the simulated lost acknowledgement

The starting condition was one accepted synthetic freight order. The worker published the effect in an independent provider transaction and exited before writing its result or acknowledging the broker delivery. The result table was empty immediately after the crash; the provider had one receipt. Users of the simulated order would still have seen processing as outstanding at that point.

The queue kept the unacknowledged delivery. On restart the worker read the original receipt, stored it, and acknowledged the delivery. An explicit replay then took the already-ready path. The verified observation was one provider call, one effect, and one result for that order.

The drill exposed the distinction between unfinished local state and an external effect already recorded. The follow-up for a real service is to verify the provider's receipt lookup and deduplication retention against the maximum recovery time, and to alarm on old pending outbox rows and review items. Broker failover and writes after the backup cutoff need separate evidence.
