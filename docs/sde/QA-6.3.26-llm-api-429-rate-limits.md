<a id="topic-6-3-26"></a>
# 6.3.26 Model API returns HTTP 429

Guide has sent fewer than 60 model requests this minute, yet the provider starts returning HTTP 429. A teammate suggests retrying with more workers. HTTP 429 means Too Many Requests at the protocol level, but a provider can attach more specific error information. Find the dimension and scope of the actual rejection before adding traffic.

## 6.3.26.1 Read the provider's error details and effective budget

Record the response code and error details, request ID, limit or reset headers when present, and the provider account, project, and model used. Check requests per minute, tokens per minute, and other limits the provider applies to that scope. OpenAI's documentation distinguishes rate throttling from billing and usage-limit errors that can also return 429. Waiting and retrying can help some throttled requests. It cannot replenish exhausted credits or change an assigned usage limit.

For this hypothetical configured budget, Guide is allowed 60 requests and 60,000 tokens per minute. It sends 50 requests with a counted demand of 1,500 tokens each, for 75,000 tokens. A low request count leaves room in one budget but exceeds the other. Provider metering can differ from completed output usage, so confirm how the service counts attempted requests and reserved tokens.

## 6.3.26.2 Admit only what the limiting resource can support

Reduce demand on the constrained account. Pace queued work against both budgets and keep interactive work from being starved by batch work. If the service provides a `Retry-After` value for a rate limit, honor it within the deadline and attempt cap. Otherwise follow the provider's reset and backoff guidance, using jitter so waiting callers do not all restart together. Keep retries out of multiple layers. For a confirmed credit or usage limit, escalate to the owner of the affected account and offer a supported degraded response while it is resolved.

Verify recovery with the exact account and model. Track attempted versus completed work, throttles, queue age, and tokens per question. A lower 429 count during a period in which every request is held behind the admission gate does not establish improved user outcomes.

## 6.3.26.3 Try it with a credit-balance error

The provider returns 429 even at one test request per minute. Its error specifically reports exhausted credit. What changes?

**Worked answer.** Stop automated retries for that error and check which account is billed for the requests. Resume only once the confirmed billing problem is resolved and a controlled request succeeds. The same HTTP status led to a different recovery action.

## Sources

- IETF, RFC 6585 (2012), section 4. HTTP 429 and optional Retry-After guidance. [Additional HTTP Status Codes](https://www.rfc-editor.org/rfc/rfc6585.html#section-4)
- OpenAI. Request and token limits and their organization, project, and model scope. [Rate limits](https://developers.openai.com/api/docs/guides/rate-limits)
- OpenAI. Separating throttling from billing and usage-related 429 errors. [Error codes](https://developers.openai.com/api/docs/guides/error-codes)

Verified on: 2026-12-28
