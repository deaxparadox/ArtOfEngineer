# Freight capacity lab

This local experiment measures one invoice task through a verifier and renderer with Python 3.13 on Linux. The measured runs used Python 3.13.11 on Linux 7.0.0-44-generic x86_64. The fixture runs in one process with no network, database, model, or external invoices. Dependency work is represented by asynchronous sleeps and the result by deterministic integer arithmetic. The driver and service share an event loop, so the report includes intended-arrival scheduling lag.

## Reproduce the experiment

From `docs/sde`, run three alternating pairs, each in a fresh process.

```sh
for trial in 1 2 3
do
    python code/15.6.1/freight_capacity.py baseline --rate 125 --seconds 6
    python code/15.6.1/freight_capacity.py split --rate 125 --seconds 6
done
```

Then repeat the higher-rate sweep and dependency slowdown.

```sh
for rate in 90 145 170 205
do
    python code/15.6.1/freight_capacity.py split --rate "$rate" --seconds 5
done
python code/15.6.1/freight_capacity.py split --verify-ms 50
```

The fixture primes the event loop at 40 offers/s for one second and drains. In the measured window it uses a fixed 3:1 mix of small invoices (10 ms nominal renderer work) and large invoices (30 ms). It holds at most 32 queued jobs and 32 workers. The verifier has three 20 ms slots by default, and the renderer has four slots. In baseline mode the renderer permit is held across both stages. In split mode the renderer permit is acquired after verification.

## Read the observations

Open the [raw results](results.json) from the recorded trial or run the [benchmark script](freight_capacity.py) yourself. The [comparison lesson](../../QA-15.6.1-publish-a-reproducible-baseline-and-compare-one-change.md#topic-15-6-1) summarizes the three paired runs. The [saturation lesson](../../QA-15.6.2-identify-the-next-saturation-point.md#topic-15-6-2) gives the rate sweep.

- Completion throughput counts results inside the measurement window. Completion, quality and cost counts after the drain account for all admitted jobs.
- Response p95/p99 use nearest rank on successful responses, including jobs completed during the drain. The time starts at the intended submission. Rejected offers have their own p95 timing and fraction.
- The service objective for the exercise is at least 99% of all offered jobs returning a correct total within 200 ms. Late completions can be correct and still miss the objective. The script enforces accounting invariants and leaves the comparison to the reader.
- Stage utilization clips permit holds to the offer window and divides by available permit-seconds. Stage wait and mean hold include admitted work completed after the offer window.
- CPU time includes the combined driver and service plus drain, after warm-up. Peak RSS is the process high-water mark in KiB on Linux, including warm-up and startup.
- Modeled cost uses $0.0001 per verifier call and $0.0004 per renderer call. Every admitted task accounts for both, including late results. Cost per timely correct result summarizes wasted time relative to the objective under this cost model. These values come from fixture prices.
- Scheduler lag shows when local dispatch missed its intended time. Report it beside the service metrics to identify interference from the combined producer and service loop. Results depend on OS scheduling and host load.
