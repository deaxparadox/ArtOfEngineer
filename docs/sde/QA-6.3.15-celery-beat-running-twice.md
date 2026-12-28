<a id="topic-6-3-15"></a>
# 6.3.15 Celery beat running twice

Guide's daily digest appears twice at 08:00, even though the queue operations team finds no worker retry for it. **Celery beat** schedules periodic tasks by publishing them for workers. How do you tell two scheduled publications from one publication being processed twice?

## 6.3.15.1 Find the producers of one scheduled occurrence

Pick one tenant and intended schedule occurrence. Compare the occurrence identity, task publication records and producer instance IDs, then check worker attempts and the external send record. In the exercise, two task IDs were published for Acme's 08:00 occurrence by two beat instances. During a rolling deploy, an older scheduler and its replacement both considered themselves active. If one publication had two worker deliveries, investigate acknowledgement or retry instead. If different scheduled occurrences overlapped, that would be a runtime or scheduling-interval problem.

## 6.3.15.2 Restore a single owner and make the task tolerate repeats

Stop the extra scheduler after verifying which instance will retain the schedule. Check that a single publication occurs at the next boundary, and use a controlled notification destination to verify the user-visible result. A restart or failover can still produce uncertainty about what was published. Give work a stable identity such as `(schedule_name, tenant, intended_utc_slot)` and enforce uniqueness for its durable local effect. The slot identifies the scheduled time, unlike the actual time at which a worker eventually runs. Keep the external send reconciliation described in [6.3.2](QA-6.3.2-same-email-twice.md#topic-6-3-2) for mail.

Use a deployment strategy or election mechanism with an explicit one-owner guarantee across replacement. Test the switch while a schedule is due, and check both duplicate and skipped occurrences.

## 6.3.15.3 Try it when both tasks ran after the hour

Two workers receive digests at 08:10. One was scheduled for 07:00 and the other for 08:00. Can they share the single 08:10 identity?

**Worked answer.** That would merge distinct obligations. Use each intended occurrence, then apply the product's policy for stale digests. The backlog's delivery time tells you when work ran, not which schedule it belongs to.

## Sources

- Celery 5.7 documentation. Single scheduler per schedule, task publishing, and possible overlap between periodic runs. [Periodic Tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html)
- RabbitMQ. Broker redelivery and consumer acknowledgements at a different boundary from publication. [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)

Verified on: 2026-12-28
