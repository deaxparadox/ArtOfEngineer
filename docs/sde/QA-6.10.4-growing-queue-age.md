<a id="topic-6-10-4"></a>
# 6.10.4 Growing queue age

Guide's draft-review endpoint acknowledges Acme's Saturday requests quickly. An operator opens the queue dashboard and sees the same depth, 120, as a minute ago. The oldest job has gone from three minutes old to four. The endpoint accepted the work, and no worker has finished the oldest batch.

## 6.10.4.1 Follow a job from acceptance to its effect

This drill uses an asynchronous draft path. Guide gives the caller a tracking ID and HTTP 202, which means the request has been accepted for processing. The ticket is complete only when the writer commits the correct draft and Guide reports its verified ID. **Queue depth** counts outstanding messages at a defined boundary. **Oldest age** measures how long the oldest item at that boundary has been waiting. **In-flight** jobs have been picked up and have yet to be settled. Keep separate counts for ready work, in-flight work, delayed retries, and jobs sent aside for inspection. The oldest visible message can be young while old jobs are stuck with workers or waiting for their next attempt.

Join the accepted intent to its original enqueue time, first worker start, each try, and final draft state. Keep the original timestamp across retries so rescheduling cannot reset the age seen by a user. Use three views of the same incident. Compare incoming unique jobs and useful terminal completions. Inspect enqueue-to-start age and start-to-finish duration to see whether the queue or the worker is slow. Then break the results down by work class, tenant, or partition where that distinction helps find a blocked share. With balanced arrivals and completions, aggregate depth can be steady while a subset gets no service. An empty ready queue may mean workers grabbed the messages, as the notification case in [6.3.1](QA-6.3.1-emails-queued-but-not-delivered.md#topic-6-3-1) illustrates.

If using Amazon Simple Queue Service (SQS), check the definition of its reported oldest-message age. For standard queues, repeatedly received and undeleted messages can move to the back, and problematic messages may be excluded from that age metric. Use the broker's age as a signal and corroborate it with the application ledger. Also count hints such as redeliveries separately from unique committed tasks. Removing or moving a message can lower a broker counter even if the user has yet to get a usable result.

## 6.10.4.2 Make room to drain the backlog

Suppose the dependency's slowdown leaves workers with capacity for 50 completed jobs per minute while 60 new ones are admitted. Each minute adds ten jobs to the pending count. If completion capacity later increases to 80 and the original 60 keep arriving, only 20 completions per minute are available to reduce the old backlog. With 150 pending, the idealized drain time is 7.5 minutes in a continuous model. If you also admit just 50 per minute, the spare capacity becomes 30 and the estimate is five minutes. Measure effective distinct completions. Adding workers can overload the model dependency, making even the original 50 harder to sustain.

Act on the boundary that owns the limit. **Backpressure** signals upstream to slow or defer work when the system is at capacity. Pause eligible background work or bound admission with explicit statuses. Protect already accepted requests by honoring their recorded deadlines and permissions before executing a draft. Confirm which work can expire or move to a **dead-letter queue**, a place to inspect messages that cannot complete through normal processing. Record the user's terminal failure or equivalent status under the workflow contract. A false success, backward timestamp adjustment, or silently removed job can improve a dashboard while leaving the original obligation unresolved.

When interactive requests and background jobs share capacity, protect both a reserved share for fresh requests and a drain share for already accepted work. Otherwise a successful boost for new requests may starve old work. Restore processing capacity gradually and track the oldest pending intent and outstanding mutations. Use the model below to reason about rates before moving work in a real queue.

## 6.10.4.3 Inspect a queue with an explicit clock

The fixture is a first-in, first-out queue, which serves the oldest enqueued item first. A `deque`, a double-ended queue, keeps each job's minute of arrival. Its first value is the oldest timestamp. In this partial fragment `pending.extend([now] * arrivals)` adds `arrivals` jobs all stamped with `now`. `popleft` removes the oldest one for each completion. The `min` call prevents the loop from removing more work than is waiting.

```python
pending.extend([now] * arrivals)
completions = min(completed_capacity, len(pending))
for _ in range(completions):
    pending.popleft()
```

Start with 120 jobs enqueued at minute 2. At minute 5 they are three minutes old. During the next minute, zero arrivals and zero completions leave the depth at 120, and oldest age becomes four. After three minutes of 60 arrivals and 50 completions per minute, depth has risen to 150. The age has dropped to three because the older cohort was finally served and the oldest remaining cohort was enqueued at minute 6. An age improvement under these conditions does not mean the system is draining.

Run `python code/6.10.4/queue_age.py` with Python 3.13. Arrivals are batched at the start of each minute, all modeled completions happen within that minute, and the measurement is taken at the end. The fixture has no redeliveries, leases, or concurrent worker effects. [queue_age.py](code/6.10.4/queue_age.py)

```python file=queue_age.py
"""Follow queue age and depth in a synthetic FIFO worker exercise."""

from collections import deque


def snapshot(pending, now):
    oldest_age = now - pending[0] if pending else None
    return len(pending), oldest_age


def advance_minute(pending, now, *, arrivals, completed_capacity):
    pending.extend([now] * arrivals)
    completions = min(completed_capacity, len(pending))
    for _ in range(completions):
        pending.popleft()
    return snapshot(pending, now + 1)


def main():
    pending = deque([2] * 120)
    assert snapshot(pending, 5) == (120, 3)
    stalled = advance_minute(pending, 5, arrivals=0, completed_capacity=0)
    assert stalled == (120, 4)

    for minute in range(6, 9):
        strained = advance_minute(pending, minute, arrivals=60, completed_capacity=50)
    assert strained == (150, 3)

    recovery = []
    for minute in range(9, 14):
        depth, age = advance_minute(pending, minute, arrivals=50, completed_capacity=80)
        recovery.append(depth)
    assert recovery == [120, 90, 60, 30, 0]
    assert age is None
    print(f"Stalled (depth, oldest age in minutes): {stalled}")
    print(f"Under load (depth, oldest age in minutes): {strained}")
    print(f"Drain depth per minute: {recovery}")


if __name__ == "__main__":
    main()
```

With admission at 50 and capacity at 80, the run measured synthetic depths of 120, 90, 60, 30, and zero. An empty simulated queue returns `None` for oldest age. On a real dashboard distinguish an observed empty queue from missing telemetry. Before declaring recovery, verify age and unique terminal completions under normal load and reconcile accepted intents against completed, failed, and still-pending jobs.

## 6.10.4.4 Try it when jobs disappear from the ready count

After raising worker concurrency, visible depth falls to ten and oldest visible age falls to one minute. In-flight jobs spike and the number of committed drafts stays flat. Is the queue recovering?

**Worked answer.** The workers have taken leases on more jobs, with a lease granting one worker temporary processing rights. No corresponding rise in useful completions has been observed. Inspect age since original acceptance, worker-to-dependency latency, and redelivery after lease expiry. Pause the concurrency increase if the shared dependency is saturated. Restore the legitimate drain path and verify the dispositions in the ledger. When the backlog includes access-sensitive work, the worker must also check whether the policy and permissions are still valid at execution time.

## Sources

- [Avoiding insurmountable queue backlogs](https://aws.amazon.com/builders-library/avoiding-insurmountable-queue-backlogs/). David Yanacek, 2019. Discusses measuring message age and using backpressure, isolation, and prioritization to make backlogs drainable.
- [Available CloudWatch metrics for Amazon SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html#sqs-metrics). Describes visible, delayed, and in-flight messages and the limits of the standard-queue oldest-message metric.
- [RFC 9110 HTTP Semantics, section 15.3.3](https://www.rfc-editor.org/rfc/rfc9110.html#name-202-accepted). Defines HTTP 202 as acceptance for processing with completion still pending.

Verified on: 2026-12-28
