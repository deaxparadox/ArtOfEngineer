# Policy lookup unavailable

## Impact

One synthetic request returned HTTP 503 with the message “Policy lookup unavailable.” The app recorded exactly one `unavailable` terminal outcome. The fixture did not return policy text for that attempt.

## Sequence

1. The normal lookup returned 200 for the weekend question.
2. A substitute dependency raised the lab's modeled lookup exception on the same request.
3. The lookup span ended in error. The handler span and terminal counter both recorded `unavailable`.
4. The original lookup was restored. The next request returned 200. The run's counter retained one unavailable outcome alongside three successful outcomes, counting the baseline and the slow lookup trial.

## Cause and recovery

The dependency explicitly failed and supplied no policy evidence. The handler translated that failure into a temporary service error. This kept the unavailable case distinguishable from an unknown question. Restoring the normal dependency recovered the fixture path. The exercise uses a single process and a modeled exception, so retry behavior and external dependency recovery remain unevaluated.

## Follow-up

| Proposed action | Example owner | Completion evidence |
| --- | --- | --- |
| Retain the outage-path regression in the API suite | API team | A modeled dependency failure produces 503 and one matching terminal outcome |
| Rehearse dependency recovery under representative load | Reliability team | Record recovery time and compare terminal failure fraction before and after restoration |
