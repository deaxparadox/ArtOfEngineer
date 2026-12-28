<a id="topic-6-3-28"></a>
# 6.3.28 Stale vector index

Acme publishes revision 42 of a manual. Guide still quotes revision 41. A **vector index** helps find passages by similarity between numerical representations of the query and documents. If the old passage is highly similar to the query, what stops it being used after the approved revision moves on?

## 6.3.28.1 Compare authoritative and served revision identities

Trace the source revision, durable index-work obligation, indexing job outcome, index generation used by serving, retrieved revision, final citation, and any answer cache. In this fixture the source points to 42 and the answer cache is cold. Revision 42's index update failed and the vector query still returns 41. Another possible cause would be a serving process still using an older index alias after 42 was built. Check the actual index generation per attempted question. Managed index operations may be asynchronous. OpenAI's retrieval documentation also describes a period after removal when deleted content can still appear in results.

## 6.3.28.2 Gate eligibility before relying on freshness

Keep only currently authorized, eligible source revisions in the model context. Validate candidates against authority at serving time. If the expected published revision has no eligible match, respond with an honest insufficient-evidence or temporary-unavailable outcome under Guide's rules, or use an authorized source lookup that has been verified. Replay missing index work using the immutable revision key. Use an atomic, version-aware publication pointer or equivalent guard so a late revision-41 index update cannot make 41 current again. Invalidate or revalidate answer-cache entries against the revision and authorization state as well.

Verify the current revision and expected facts with a question that distinguishes 42 from 41. Also test deletion, revocation, stale results on one serving replica, and out-of-order index completions. Measure time from accepted publication to authorized searchable availability. [5.11.4](QA-5.11.4-migration-path-when-constraints-change.md#topic-5-11-4) illustrates why backfill and live writes need explicit version rules.

## 6.3.28.3 Try it with the right index result

The search trace shows 42 but the cache serves an older answer citing 41. Is a full rebuild helpful?

**Worked answer.** Check cache reuse and invalidate the affected entries. Then ensure that responses are revalidated by current revision and access. Rebuilding retrieval data leaves the stale response entry available.

## Sources

- OpenAI. Asynchronous indexing operations and eventual consistency of file removal. [Retrieval](https://developers.openai.com/api/docs/guides/retrieval#vector-store-file-operations)
- AWS Prescriptive Guidance. Reliable recording of source changes and handling repeated publication work. [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

Verified on: 2026-12-28
