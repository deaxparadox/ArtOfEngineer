<a id="topic-6-3-2"></a>
# 6.3.2 Same email twice

Alice receives two identical completion emails for Guide import 43. She requested one import. The provider lists two message identifiers for the same recipient. Follow the evidence before choosing where to deduplicate.

## 6.3.2.1 Find the first identity that split

Start with Acme’s import event, then compare notification intent IDs, broker deliveries, outbound attempts, and provider IDs. If there are two intent IDs for the same intended notification, investigate event replay or duplicate job creation. If there is one intent and two provider IDs, look at send retries and competing workers. A repeat delivery status for a single provider ID can instead be duplicate callback telemetry, so check actual mailbox evidence as well.

The supplied traces show one intent. Attempt A made the provider call, which the provider accepted, but Guide timed out before recording the reply. Attempt B used a fresh request key and got a second provider ID. The local intent uniqueness guard worked. The retry had a new identity at the boundary where the external side effect occurred.

## 6.3.2.2 Contain retries at the external boundary

Pause automatic resends of ambiguous notifications and reconcile provider outcomes against the original intent. Keep the rest of the dispatcher working where the outcome is known. Use **idempotency**, the property that repeating the same intended operation does not cause a second effect, within the exact contract of the selected provider. When supported, persist a stable provider key before the first send and reuse it for the same payload on every eligible retry. Resend, for example, documents a 24-hour retention window. Outside the provider’s guarantee, keep an uncertain result as unknown until it can be reconciled or someone makes an explicit resend decision.

After the fix, run a controlled test that loses the first response after acceptance, and track intent, attempt, and provider IDs. Expect the same confirmed external operation within the tested provider contract. The local [job-acknowledgement lesson](QA-5.4.4-closing-the-gap-between-job-success-and-acknowledgement.md#topic-5-4-4) explains why committing a receipt and acknowledging a queue delivery do not make the provider call atomic with either step.

## 6.3.2.3 Try it after switching providers

Provider A timed out after the send began. The fallback would use the same key at provider B. Does that make the failover safe from duplicates?

**Worked answer.** Establish whether A accepted the send first. A and B do not share a deduplication record merely because Guide sends the same key. If A’s state stays unknown, the decision involves a trade-off between a possible duplicate and a possible missed notification. Have the notification owner make that trade-off and record its outcome.

## Sources

- Resend. Supported endpoints and the documented lifetime of a repeated request key. [Idempotency Keys](https://resend.com/docs/dashboard/emails/idempotency-keys)
- RabbitMQ. Redelivery after a delivery is left unacknowledged. [Consumer Acknowledgements and Publisher Confirms](https://www.rabbitmq.com/docs/confirms)

Verified on: 2026-12-28
