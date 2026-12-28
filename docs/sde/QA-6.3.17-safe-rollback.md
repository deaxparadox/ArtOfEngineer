<a id="topic-6-3-17"></a>
# 6.3.17 Safe rollback

Guide's newest search binary is failing for some tenants. The previous binary boots in staging, and the incident lead wants to send user traffic back to it. In [6.2.4](QA-6.2.4-no-rollback-possible.md#topic-6-2-4), the old route had lost its index. Here both routes still exist. What evidence would show that the old binary can serve the state accepted since the deployment?

## 6.3.17.1 Check compatibility on the data and the queued work

Ask which representations the new writer changed and whether the old reader, writer, and workers can interpret current rows, messages, and configurations. Follow one manual published during the rollout and one revocation that occurred during it. Then sample queued messages that may outlive the rollout. An old instance answering a pre-rollout search only proves that old data is readable.

In the exercise, the schema change added an optional projection while the writer kept the original authoritative fields current in the same commit. Message contracts remain readable by both workers, with unknown optional fields ignored. A previous binary reading current data can find the post-cutover manual and respect the latest revocation. If the new writer already stopped maintaining the old projection or advanced the queue to an incompatible message version, the rollback assessment changes.

## 6.3.17.2 Reverse serving in a bounded cohort

Pause new rollout changes and record current versions, feature flags, and ownership. Route a limited affected cohort to the old build once read and write compatibility have been verified on representative current data. Check successful completions, latest revisions, permissions, and backlog behaviour while old and new workers overlap. Wait long enough to observe delayed or retried work. Expand only if those checks hold, and keep the new writes in the current database. Reverting application traffic does not require restoring a stale database copy.

For prevention, make mixed-version tests exercise post-cutover writes, queued work, and cleanup with old workers still present. Keep the rollback route supported until the migration's explicit compatibility window expires. [5.11.4](QA-5.11.4-migration-path-when-constraints-change.md#topic-5-11-4) develops the expand-and-contract sequence that makes this feasible.

## 6.3.17.3 Try it after a required message change

A new job type was queued that the old worker would reject. The old API can still read and write current rows safely. Can you route any traffic back?

**Worked answer.** You can consider reverting API traffic if the dependency on the new worker is kept explicit, tested, and within capacity. Keep incompatible jobs away from the old consumer or supply a verified compatibility path. An API rollback and a worker rollback have different prerequisites.

## Sources

- AWS Builders' Library. Compatibility and verification across deployment and rollback. [Ensuring rollback safety during deployments](https://builder.aws.com/content/3F04j2yRAAMBuPSPs50xwXZqg01/ensuring-rollback-safety-during-deployments)
- Google. Limited release exposure and meaningful evaluation of a rollout group. [Canarying Releases](https://sre.google/workbook/canarying-releases/)

Verified on: 2026-12-28
