<a id="topic-6-5-10"></a>
# 6.5.10 Burn-rate alerts

Guide's 30-day availability still meets its target when the on-call engineer opens the dashboard. During the last hour, though, 2% of eligible questions have failed. The month-long ratio moves slowly because it includes weeks of good service. Waiting for the monthly target to fail would give away much of the time available to mitigate the incident.

## 6.5.10.1 Express urgency in units of the objective

The **burn rate** is the observed bad fraction divided by the bad fraction allowed by the objective. For the 99.9% terminal-availability objective in [6.5.9](QA-6.5.9-sli-slo-and-error-budget.md#topic-6-5-9), the allowed fraction is `0.001`. A recent 2% failure fraction consumes budget at 20 times the permitted fraction. The same 2% can have a different meaning under a different objective, such as the 5% allowance for slow or unsuccessful attempts.

Here is how Guide chooses two alert thresholds. A 30-day period contains 720 hours. With uniform attempt volume, one hour accounts for 1/720 of all attempts. Burning at 14.4 times the allowed fraction for that hour spends `14.4 / 720 = 2%` of the 30-day allowance. Sustaining a burn of six over six hours spends `6 × 6 / 720 = 5%`. If traffic is uneven, compute actual share spent from bad attempts in the alert window divided by the allowance based on the 30-day count. A burn rate still describes recent performance relative to the target, but the time-based budget percentages depend on volume.

## 6.5.10.2 Require sustained impact and recent evidence

An on-call **page** is an urgent notification. It should prompt action while the incident is active. A one-hour burn can stay elevated after a rollback, so Guide pairs it with a five-minute check that the symptom continues. A second pair detects less severe issues that persist long enough to matter.

| Page branch | Long window | Short window | Required burn in both |
| --- | --- | --- | ---: |
| Fast | 1 hour | 5 minutes | Greater than 14.4 |
| Sustained | 6 hours | 30 minutes | Greater than 6 |

In Prometheus, a **recording rule** evaluates an expression periodically and stores the result under a new time-series name. Each of four rules computes the burn for one window. Take `rate` for each counter before summing across replicas so the calculation handles their resets independently. Divide the rate of bad terminal outcomes by the rate of all eligible terminal outcomes, then divide by the allowed fraction. The alert uses `and` inside each pair and `or` between the pairs. Here each recording rule sums over all instances and emits the same empty set of grouping labels, so the comparisons match in PromQL. A regional version would retain the same region label in all four recordings.

## 6.5.10.3 Evaluate the rules against a concrete incident

The single-service example expects one counter family, `guide_eligible_terminal_attempts_total`, with bounded `result` values `good` and `bad`, initialized for each reporting replica. Only eligible attempts count, recorded once at terminal classification. Treat these short counter windows as a live approximation of recent terminal outcomes. An official arrival-cohort SLI must still reconcile attempts whose terminal outcome never reached the metric.

The test changes the counters every minute. In its first case, for 299 minutes all 100 attempts per minute succeed. For the next 30 minutes, four per minute fail, so the short window exceeds the fast threshold and the long window sees enough failures to agree. By six hours the past 30 minutes are good. The test asserts that the one-hour burn is still above 14.4 and that the page has cleared. Other fixtures cover a sustained 1% failure fraction that pages through the second branch and zero traffic that raises neither branch.

Place both files in the same directory and use `promtool` from Prometheus 3.8.1. From `docs/sde`, validate and test them with:

```bash
promtool check rules code/6.5.10/availability_burn.rules.yml
promtool test rules code/6.5.10/availability_burn.test.yml
```

The test verifies Prometheus evaluation against synthetic counters. In a deployment, map the runbook key to the actual response procedure and route the page through your notification system. Check telemetry freshness separately. When no attempts occur, the ratio has a zero denominator. When collection fails, required series may disappear. An inactive burn alert in either case gives no evidence of healthy user traffic.

Rules file [availability_burn.rules.yml](code/6.5.10/availability_burn.rules.yml).

```yaml file=availability_burn.rules.yml
groups:
  - name: guide_availability
    interval: 1m
    rules:
      - record: guide:availability_burn:ratio_5m
        expr: |
          sum(rate(guide_eligible_terminal_attempts_total{result="bad"}[5m]))
          / sum(rate(guide_eligible_terminal_attempts_total[5m])) / 0.001
      - record: guide:availability_burn:ratio_30m
        expr: |
          sum(rate(guide_eligible_terminal_attempts_total{result="bad"}[30m]))
          / sum(rate(guide_eligible_terminal_attempts_total[30m])) / 0.001
      - record: guide:availability_burn:ratio_1h
        expr: |
          sum(rate(guide_eligible_terminal_attempts_total{result="bad"}[1h]))
          / sum(rate(guide_eligible_terminal_attempts_total[1h])) / 0.001
      - record: guide:availability_burn:ratio_6h
        expr: |
          sum(rate(guide_eligible_terminal_attempts_total{result="bad"}[6h]))
          / sum(rate(guide_eligible_terminal_attempts_total[6h])) / 0.001
      - alert: GuideAvailabilityBudgetBurn
        expr: |
          (guide:availability_burn:ratio_1h > 14.4
           and guide:availability_burn:ratio_5m > 14.4)
          or
          (guide:availability_burn:ratio_6h > 6
           and guide:availability_burn:ratio_30m > 6)
        labels:
          service: guide
          severity: page
        annotations:
          summary: Guide terminal failures are burning the availability budget
          runbook: guide-availability-burn
```

Test file [availability_burn.test.yml](code/6.5.10/availability_burn.test.yml).

```yaml file=availability_burn.test.yml
rule_files: [availability_burn.rules.yml]
evaluation_interval: 1m
tests:
  - name: fast burn pages and clears after recovery
    interval: 1m
    input_series:
      - series: 'guide_eligible_terminal_attempts_total{result="good"}'
        values: '0+100x299 29996+96x29 32880+100x30'
      - series: 'guide_eligible_terminal_attempts_total{result="bad"}'
        values: '0+0x299 4+4x29 120+0x30'
    alert_rule_test:
      - eval_time: 5h29m
        alertname: GuideAvailabilityBudgetBurn
        exp_alerts:
          - exp_labels: {service: guide, severity: page}
            exp_annotations:
              summary: Guide terminal failures are burning the availability budget
              runbook: guide-availability-burn
      - eval_time: 6h
        alertname: GuideAvailabilityBudgetBurn
        exp_alerts: []
    promql_expr_test:
      - expr: guide:availability_burn:ratio_1h > bool 14.4
        eval_time: 6h
        exp_samples:
          - labels: '{}'
            value: 1

  - name: sustained moderate burn pages
    interval: 1m
    input_series:
      - series: 'guide_eligible_terminal_attempts_total{result="good"}'
        values: '0+99x360'
      - series: 'guide_eligible_terminal_attempts_total{result="bad"}'
        values: '0+1x360'
    alert_rule_test:
      - eval_time: 6h
        alertname: GuideAvailabilityBudgetBurn
        exp_alerts:
          - exp_labels: {service: guide, severity: page}
            exp_annotations:
              summary: Guide terminal failures are burning the availability budget
              runbook: guide-availability-burn

  - name: no traffic is not healthy evidence
    interval: 1m
    input_series:
      - series: 'guide_eligible_terminal_attempts_total{result="good"}'
        values: '0+0x360'
      - series: 'guide_eligible_terminal_attempts_total{result="bad"}'
        values: '0+0x360'
    alert_rule_test:
      - eval_time: 6h
        alertname: GuideAvailabilityBudgetBurn
        exp_alerts: []
```

## 6.5.10.4 Try it during quiet traffic

Guide sees ten eligible attempts on a weekend shift and one failure. Both the one-hour and five-minute windows contain those same ten attempts. What does the fast branch do, and what question should Guide ask before applying it to this workload?

The burn is `(1 / 10) / 0.001 = 100` in both windows, so the branch pages. The short-window check confirms recency, but both windows depend on the same single failure. Decide whether one failed access question during a shift warrants immediate response. A full-stream probe or a separate alert policy for this low-volume cohort can help, provided synthetic results stay visible on their own and never hide missing user outcomes. Once a page is justified, [6.5.11](QA-6.5.11-runbooks.md#topic-6-5-11) gives the responder a procedure for confirming and reducing the impact.

## Sources

- [Google SRE Workbook, Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/#6-multiwindow-multi-burn-rate-alerts) develops paired thresholds and discusses low-volume behavior.
- [Prometheus Query Functions](https://prometheus.io/docs/prometheus/latest/querying/functions/#rate) explains per-counter rate, resets, and extrapolation.
- [Prometheus Query Operators](https://prometheus.io/docs/prometheus/latest/querying/operators/#logicalset-binary-operators) explains filtering and label matching for logical operators.
- [Prometheus Unit Testing for Rules](https://prometheus.io/docs/prometheus/latest/configuration/unit_testing_rules/) documents synthetic counter inputs and rule assertions.

Verified on: 2026-12-28
