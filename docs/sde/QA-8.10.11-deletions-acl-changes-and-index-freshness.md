<a id="topic-8-10-11"></a>
# 8.10.11 Deletions, ACL changes, and index freshness

At 10:00, Acme removes the Saturday approval notice from a contractor's allowed evidence. The document stays published for site managers. Guide’s vector index still holds a copy with yesterday’s access metadata, and the contractor's last conversation contains a citation to the notice. Removing the vector alone would also remove valid results for site managers. Guide needs to change who can see the evidence even before every search representation catches up.

## 8.10.11.1 Resolve authority before releasing evidence

An **access control list**, or **ACL**, defines identities or groups allowed to use a resource. It can change without a change in document text. Guide should derive the caller’s identity and tenant from authenticated server-side context. The retrieval request can carry a restrictive tenant and ACL filter so the ranking pool is useful. Before fetching or passing evidence onward, it checks membership and active revision against current authority, so stale index metadata cannot silently grant access.

```text
Source authority -> current revision and ACL
       |
       v
Candidate ID -> eligibility check -> text -> rerank/context
                         |
                       deny -> omit
```

At 10:00 the document can have the same text and embedding as at 09:59. The eligibility lookup now denies the contractor, so Guide does not send W10 to the reranker or return the citation. If sufficient evidence is absent, Guide can search again within the current scope or say that it has no accessible evidence. The check also applies to old citation links and cached candidate IDs. If a cached final answer includes an excerpt, Guide needs its evidence dependencies to reauthorize safely or a cache boundary that invalidates it before reuse. Previously displayed text is already outside that boundary.

A deletion changes the source record as a whole. Mark the active revision deleted, reject it on reads, and schedule removals from lexical and vector stores, caches, citation storage, and retained copies according to their policy. Retain ordering information long enough to prevent late updates from resurrecting the source. Physical removal and maintenance may take more time than removing a result from the authorized read path. In PostgreSQL, for example, a deleted row version becomes reclaimable under vacuum’s visibility rules. That mechanism is specific to storage and does not decide who may view a citation.

## 8.10.11.2 Measure freshness from the event that matters

Use separate clocks for “new approved evidence can be found” and “revoked evidence stops being served.” For an addition, the interval runs from source commit through publish to the first verified searchable view on the serving path. For a revocation, test from the effective access change to the last point that can release text. A worker's acknowledgement may merely mean it wrote to an index API. In Elasticsearch, a refresh is what makes recent changes visible to search.

Suppose the source is at event 105 and the serving index has made every change through 103 searchable. The **watermark** is the largest contiguous event position fully applied and visible, 103. A success for event 105 cannot raise it until 104’s state is also accounted for. If event 104 revokes the contractor’s access, the independent read check still needs to see that change. In a deployment that promises immediate revocation, define how authorization reads avoid stale replicas and how concurrent or in-flight responses are handled at the evidence release boundary. When the service cannot verify access, it should withhold evidence. For softer freshness promises, specify the maximum allowed propagation delay and test it explicitly.

## 8.10.11.3 Try a stale citation and a newer notice

A contractor’s cached shortlist contains W10. A site manager's search also needs revision W11, which was approved just seconds ago and is not yet searchable. Which problem can an authorization check solve?

**Worked answer.** It can deny the contractor’s W10 wherever the old candidate or citation reappears. It cannot create the missing W11 vector. A manager can see W11 only after the index catches up, or through a fresh source lookup for queries that require immediate publication visibility. Keeping these failure modes separate also helps when Guide has two serving indexes during an embedding migration.

## Sources

- Microsoft describes document-level permissions and permission-aware filtering at query time. [Document-Level Access Control](https://learn.microsoft.com/en-us/azure/search/search-document-level-access-overview)
- Elastic explains the difference between index writes and visibility after refresh. [Near real-time search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search)
- PostgreSQL 16 documents obsolete row versions and vacuum’s reclamation role. [Routine Vacuuming](https://www.postgresql.org/docs/16/routine-vacuuming.html)
- OWASP describes deny-by-default and validating permissions on each request. [Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)

Verified on: 2026-12-29
