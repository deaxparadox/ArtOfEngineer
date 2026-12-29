<a id="topic-8-6-7"></a>
# 8.6.7 Agent payments flow (concept)

An Acme coordinator tells Guide, “Register our contractor for Saturday safety training.” Guide finds an eligible session and learns that registration costs USD 24. It can explain the fee and prepare a checkout proposal. The coordinator's request identifies a task and a session, but the application still needs to establish who can spend from the Acme account and on what terms. Those decisions belong to a payment boundary, even when conversation makes registration feel like one step.

## 8.6.7.1 Separate shopping intent, approval, and dispatch

Start with an authoritative quote. Guide reads a specific merchant, item or service, date, quantity, final total, currency, and expiry. The merchant holds the quote or checkout it issued. The payment application resolves the authenticated payer, approved payee, and funding choice. For an exact approval, a trusted review surface shows the same checkout terms that the application will later submit. Approval is retained against those terms and a stable purchase identity. A model summary, even an accurate one, does not grant funds by itself.

A **mandate** in this context is a verifiable record specifying what a user or organization has authorized an agent or service to do. One architecture requires the human to approve the actual checkout. Another permits bounded delegation, for example one training registration with a named merchant, a stated budget and currency, an expiry, and a permitted product category. Verify those constraints against the selected quote and check for revocation before dispatch. A new merchant, wider scope, expired approval, or a checkout that exceeds the cap requires renewed authorization under the application's policy. The Agent Payments Protocol (AP2) documents examples of directly approved and delegated checkout and payment mandates. That is one protocol approach. The application's purchase, accounting, and fulfillment states still need their own records.

```text
User request -> quote -> verified approval or mandate
                              |
                       trusted payment adapter
                              |
                  provider evidence -> local status
                              |
                      fulfillment and receipt
```

The payment adapter uses the PSP, or payment service provider, through a narrow operation. A **payment token** is a provider-issued reference to a payment method or credential. Its permitted use depends on the integration, and it still needs protection. Use provider-managed collection and credential handling for card data. The model can work from a checkout reference and an allowed payment status. It need not receive card numbers, verification values, or payment service credentials. Apply the separation in [8.4.6](QA-8.4.6-isolate-privileged-tools.md#topic-8-4-6) so search and product descriptions cannot acquire a spending capability.

## 8.6.7.2 Track acceptance and settlement at their actual boundaries

Suppose the coordinator confirms USD 24 for registration `R-17`. Store the accepted payment attempt with an **idempotency key**, a stable identity under which retrying the same operation has the contract described in [5.4.1](QA-5.4.1-idempotent-consumers-and-idempotency-keys.md#topic-5-4-1). In a provider call, retain the provider's payment object reference once it is available, and connect it to the internal order. A transport timeout can hide an accepted payment. Query the provider or reconcile the known attempt before trying again. When replay is appropriate, follow the provider's documented idempotency scope, parameter rules, and retention. Changing the amount or creating a new key just because the reply disappeared is a new decision with new effects.

**Authorization** in card payments can mean the issuer approves and may reserve funds. **Capture** asks the processor to collect funds against that authorization. **Settlement** is the subsequent movement of funds between participants under the payment system. This payment vocabulary is separate from application authorization to spend. In Stripe's PaymentIntent lifecycle, for example, `requires_action` can require a user step, `requires_capture` can describe a separately authorized payment, and `processing` can be pending. A verified provider success can satisfy the merchant's documented fulfillment rule, while payout reconciliation and later refunds or disputes remain separate. A model-written receipt should reflect the state actually confirmed.

| Observation | What Guide can report or do |
| --- | --- |
| Quote approved, payment not yet sent | Display the approved checkout and pending status |
| Provider needs user action | Route the caller to the provider's trusted confirmation flow |
| Provider reply lost | Preserve the original attempt and check status |
| Verified successful provider state | Record the payment and allow fulfillment under the order contract |
| Refund or dispute later recorded | Reflect that state and its accounting consequences |

A **webhook** is a notification sent by a provider to an application endpoint. Validate the provider's signature using its documented library and verify the event belongs to the expected account and payment object. Events can be duplicated or arrive in a different order from generation. Persist receipt and deduplicate deliveries, enforce valid state transitions, and retrieve authoritative object state when needed. A received event may confirm one state change. The local order, seat allocation, and ledger still need consistent updates. [5.5.7](QA-5.5.7-payments-wallet-and-fund-transfer.md#topic-5-5-7) explains the separate accounting and provider boundaries.

## 8.6.7.3 Try it after the approved amount changes

The approved checkout for `R-17` was USD 24. Before dispatch the merchant refreshes the quote to USD 26. A prior payment attempt at USD 24 may already have reached the provider. What is the next valid transition?

**Worked answer.** Reconcile the earlier USD 24 attempt under its original identity. The exact USD 24 approval does not cover a USD 26 charge. If the earlier charge succeeded, follow the merchant's order and refund rules before proposing additional payment. If it never succeeded and a new checkout is needed, show and authorize the USD 26 terms through the trusted surface. The assistant can carry the user's intent through the workflow. The approval record and payment system settle what may be attempted and what actually happened.

## Sources

- Illustrates direct user approval and bounded delegation for checkout and payment mandates. [AP2, Flow Examples](https://ap2-protocol.org/ap2/flows/)
- Documents provider payment states, including additional action, capture, processing, and success. [Stripe, How Payment Intents and Setup Intents work](https://docs.stripe.com/payments/paymentintents/lifecycle)
- Documents Stripe's idempotent request behavior and parameter compatibility. [Stripe, Idempotent requests](https://docs.stripe.com/api/idempotent_requests)
- Describes signature verification, duplicate events, and event ordering. [Stripe, Receive events in your webhook endpoint](https://docs.stripe.com/webhooks)

Verified on: 2026-12-28
