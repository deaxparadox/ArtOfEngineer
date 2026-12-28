# Slow policy lookup

## Impact

One synthetic request for the weekend approver returned HTTP 200 with the expected answer. Its policy lookup span lasted 60.3 milliseconds in the recorded run on December 28, 2026. The handler histogram bucket for requests at or below 50 milliseconds received no observation from this request. The timing applies to this local run.

## Sequence

1. A baseline request returned 200. The runner retained the existing 50-millisecond bucket count.
2. The runner changed the lookup adapter to wait 60 milliseconds before performing the same read.
3. The caller still received a correct response. Its terminal log and the outer span shared a trace ID, and the nested lookup span contained the delay.
4. The runner later restored the original lookup adapter and verified a successful response on the same route.

## Cause and recovery

The artificial wait ran inside the lookup span. A status-only view missed the change because the lookup still finished successfully. Matching the terminal log to the trace exposed the stage affected by the delay. Restoring the original adapter removed the injected wait. This exercise measured one delayed request and verified the restored response, so it leaves fleet-wide tail latency unmeasured.

## Follow-up

| Proposed action | Example owner | Completion evidence |
| --- | --- | --- |
| Add a representative load exercise for slow but successful lookups | API team | Compare baseline and injected handler percentiles at the same arrival rates |
| Add latency evidence to the lookup runbook | On-call lead | A responder can locate a representative slow child span from the terminal event |
