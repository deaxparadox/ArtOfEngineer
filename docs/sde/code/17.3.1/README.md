# Integrated freight evidence

This chapter joins two teaching systems. The [backend lab](../17.1.2/README.md) uses PostgreSQL, RabbitMQ and a synthetic notification provider. The [assistant lab](../17.2.1/README.md) uses SQLite, a versioned synthetic corpus, local retrieval and a simulated effect ledger. The assistant is an adjacent exercise in the same freight domain. Its notification is never sent to the backend lab or to a real provider.

## Architecture and contracts

| Boundary | Contract | Deliberate limit |
| --- | --- | --- |
| Intake | Existing loopback API accepts a tenant-scoped key and invoice. Matching retries share the order ID. The outbox commits with the order. | Fixture identities stand in for verified principals. |
| Worker | Publish with confirmation, commit the result or review record before acknowledgement, preserve one effect key across retries. | One worker and one broker in each rehearsal. |
| Restore | Restore the backup snapshot, compare stable IDs, reconcile from the original receipt, replay pending work. | Restored provider records belong to the synthetic fixture only. |
| Retrieval | Authorize current tenant and actor before ranking source revisions. Abstain with no matching evidence. | Small corpus and hand-built vectors. |
| Action | Parse a typed proposal, scope it to one workflow and source revision, require approval, retain one effect receipt. | Reviewer is a trusted fixture role; ledgers share one local SQLite database. |

The primary database schema relates orders, publication, attempts and results by stable order identity. The assistant carries tenant, actor, document ID and source revision as its retrieval scope and stores a separate workflow ID. Systems use local names and ports, synthetic data, and a fixed run configuration.

## Threat model

Tenant data and ability to dispatch a notification are protected assets. HTTP input, retrieval text, provider-shaped output and old checkpoint IDs cross trust boundaries. Current identity and permission are established independently of those inputs. The core tests check scoped reads, same-ID different-tenant data, deletion and revocation with stale index data, invalid tool arguments and approvals, and preserved effect identity after replay. The synthetic marker for untrusted text represents its data-only role.

Production credential validation, external provider behavior, partition recovery and deployed load remain outside these local observations. Run environment provisioning and fault injection only on disposable fixtures.

## Evidence and checks

Run the commands in both guides, or use [check_labs.sh](../17.3.2/check_labs.sh) with a Python environment that has the two pinned backend packages installed. The [CI template](../17.3.2/ci.yml) runs the same commands on a disposable runner. The backend's [recovery notes](../17.1.2/RECOVERY.md) include a postmortem, and the recorded benchmark and quality fixtures can be rerun from their respective guides.
