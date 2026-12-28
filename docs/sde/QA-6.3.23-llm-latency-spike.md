<a id="topic-6-3-23"></a>
# 6.3.23 LLM latency spike

Guide's streaming answers suddenly take eight seconds to show their first useful text, but once the answer begins, words arrive at their usual rate. A teammate suggests shortening all outputs. What would distinguish an input or queue problem from slow generation?

## 6.3.23.1 Time each boundary of one comparable request

An **LLM** is a large language model. Separate user-perceived time to first answer content from application queueing, retrieval, model request send to first text, and time from first to last answer text. A streamed event can contain several tokens, so event rate and token rate measure different things. Compare like-for-like requests by model, input length, output length, and workload. Include completed, timed-out, and canceled attempts in the outcome counts. A dashboard of successful model calls alone misses work that expired before sending or while waiting for the first text.

In this fixture, retrieval and app queueing together still take about one second. Provider request to first text grows from 0.8 seconds to seven, and steady visible output speed is unchanged on matched lengths. The new prompt includes many duplicate manual passages. A controlled comparison reuses the same model and workload, then varies only the amount of repeated context. If first-text time decreases, the evidence supports trimming that material. If both inputs are slow for the affected account, investigate provider settings, quota, queueing, and service health.

## 6.3.23.2 Target first-content delay and protect answer coverage

Stop rollout of the long prompt or cap redundant passages while preserving the selected source facts and their role labels. Verify first-content time, full-response time, timely successes, and supported-answer accuracy under comparable load. Avoid celebrating fast first text if the server merely emits a generic greeting earlier. Maintain a bounded prompt budget and record the distribution of input lengths alongside the relevant stage timings. [6.1.3](QA-6.1.3-measure-latency-percentiles.md#topic-6-1-3) gives the cohort and percentile checks.

## 6.3.23.3 Try it when the model starts normally

The first useful text arrives at its usual time, but full completion doubles and output tokens double while visible tokens per second stay close. What changes?

**Worked answer.** Look at which instruction or generation behavior produces the extra output. Reduce unnecessary detail and verify that required facts and citations still appear. Trimming retrieval context would need separate evidence in this variant.

## Sources

- OpenAI. Input length, visible output speed, end-to-end time, and first-text trade-offs. [Latency optimization](https://developers.openai.com/api/docs/guides/latency-optimization)
- Google. Choosing latency measurements that show the tail and user impact. [Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)

Verified on: 2026-12-28
