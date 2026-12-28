<a id="topic-6-3-1"></a>
# 6.3.1 Emails queued but not delivered

Acme’s manual import completes in Guide, and Alice sees “email queued.” Twenty minutes later she still has no email. The queue dashboard has 300 ready messages. In this hypothetical incident, where would you look before restarting workers or resending the notifications?

## 6.3.1.1 Follow one notification to its last confirmed boundary

Find the notification’s durable intent ID and look up four facts in order. Was the intent committed? Is a corresponding job ready or already held by a worker? Did the email provider accept a send? Did the recipient’s mail server accept delivery? A **broker** holds jobs for workers. A **ready** message is available for a worker to receive. A message already delivered to a worker can instead be waiting for its acknowledgement, which tells the broker it can retire that delivery. Provider acceptance and mail-server delivery are later boundaries.

For Alice, the notification was committed at 09:02, the broker shows a matching ready job, and there is no worker claim or provider attempt. The same queue has zero active consumers after a worker deployment. That narrows the first investigation to worker startup, routing, and consumer registration. If jobs were held by workers and the provider showed temporary rejections, check provider allowance and retry scheduling. If the provider recorded delivery to the mail server, inspect recipient-side filtering and compare a test mailbox before concluding that the application failed to send.

## 6.3.1.2 Restore the missing stage and verify it drains

Guide’s worker startup records show the notification consumer was omitted from the new deployment. Restore that consumer configuration and verify a test notification before letting the workers drain the backlog within the provider’s send allowance. Keep already accepted or ambiguous sends out of a bulk resend. Recheck any notification that has expired or whose recipient is no longer eligible. Verify that Alice’s original intent advances through worker claim, provider acceptance, and mail-server delivery. Measure time from enqueue to first attempt, oldest ready-job age, and the number of accepted messages with unresolved delivery. A zero queue depth is weak recovery evidence by itself because jobs can have moved into the hands of blocked workers.

Add a deployment check for consumer registration and a periodic controlled-mailbox test. The [notification design in 5.5.3](QA-5.5.3-notification-service.md#topic-5-5-3) shows how Guide distinguishes provider evidence from intent and retry state.

## 6.3.1.3 Try it with an empty ready queue

The ready depth is zero, 300 deliveries are unacknowledged, and the last 20 worker attempts all reached the provider but received temporary rejections. What changes?

**Worked answer.** Investigate why workers are holding the deliveries and why the provider is temporarily rejecting new sends. Use delayed, bounded retries and reduce concurrent submission until the provider recovers. After mitigation, expect the oldest unacknowledged and pending jobs to move forward and mail-server delivery to resume at a sustainable rate. Resending all 300 would add load before identifying which attempts are safe to repeat.

## Sources

- RabbitMQ. Publisher confirms and consumer acknowledgements cover different boundaries. [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)
- Amazon SES. Send, delivery, delivery delay, and bounce describe distinct outcomes. [Monitoring your Amazon SES sending activity](https://docs.aws.amazon.com/ses/latest/dg/monitor-sending-activity.html)

Verified on: 2026-12-28
