<a id="topic-6-3-5"></a>
# 6.3.5 Webhook retries

Guide’s billing provider lists repeated deliveries of a paid-invoice webhook. The account is active, but its internal billing history contains two payment entries. A **webhook** is an HTTP callback carrying a provider event. Which record would tell you whether the duplicate starts at the provider, the receiver, or the worker?

## 6.3.5.1 Join transport delivery to business meaning

Compare the provider’s event identity and delivery attempts with the receiver’s response status, durable receipt, and business mutation. Use trusted account scope alongside the event ID. If the same event gets a timeout after the mutation committed, the provider can retry an already applied event. If the event IDs differ, ask whether they refer to the same business action or to legitimate separate changes. Stripe documents delivery retries and does not promise arrival order. A later arrival therefore cannot be assumed to represent newer account state.

For the supplied event, Guide finds one provider event ID and three attempts. The first two inserted a payment entry before the HTTP deadline and then timed out waiting for an unrelated notification call. The duplicate entries have the same invoice and provider payment ID.

## 6.3.5.2 Accept durably and make application repeat-safe

Stop automatic application of ambiguous duplicate billing changes while preserving inbound records. Use the provider library to verify the inbound event, then record its receipt and durable work obligation before returning a success status. If the receipt is already durable, acknowledge that repeat and let existing work proceed. The worker applies the mutation and its business-level identity guard in one transaction. Use the provider’s authoritative object when event order leaves the effective state ambiguous. Reconcile historical duplicates against the provider before correcting billing history, since deleting a ledger row can itself corrupt accounting.

Verify by repeating one signed test event through the approved provider tooling and by simulating a lost response after receipt. The callback can repeat, while the invoice receives one business effect. [5.4.2](QA-5.4.2-deduplication-and-webhook-duplicate-handling.md#topic-5-4-2) develops the two identities and their different lifetimes.

## 6.3.5.3 Try it with different event IDs

Two events with distinct IDs both describe the same invoice’s successful payment. Is a unique event receipt sufficient?

**Worked answer.** It only deduplicates repeat deliveries of each event. Reconcile the payment identity and apply the local effect using the invariant that this provider payment appears once for the correct account. A genuinely different payment needs a separate entry.

## Sources

- Stripe. Verification, retries, duplicate events, and event order for webhook endpoints. [Webhooks](https://docs.stripe.com/webhooks)
- AWS Prescriptive Guidance. Durable work intent and repeat-safe processing across an asynchronous handoff. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

Verified on: 2026-12-28
