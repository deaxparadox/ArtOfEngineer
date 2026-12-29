<a id="topic-8-10-6"></a>
# 8.10.6 HNSW and IVF concepts

Guide’s enlarged corpus has clusters of similar material. Maps tend to have building names and access points. Weekend policy notices often contain dates, approvers, and badge conditions. For the approver question, the index wants to get close to the weekend policies quickly, then look closely enough to find W10. Two common index families make “get close” concrete in different ways.

## 8.10.6.1 Travel along links between vectors

**Hierarchical Navigable Small World**, or **HNSW**, connects stored vectors with graph edges. An edge lets a search jump from one stored item to a neighbor without checking all the items in between. Every item is at the bottom graph layer. Smaller subsets also appear in higher layers, where edges can move the search across larger regions.

Follow one illustrative walk. Guide starts from an entry point near the halls and maps. At the top layer it compares the query with the entry point’s neighbors and finds a notice closer to the query. When local movement at that layer stops, it descends with that notice as a starting point. Near the bottom, it explores a pool of promising candidates and compares them with the query. In that denser graph it can find W10 behind a more generic weekend notice.

```text
Upper layer    MAP-region -> weekend notices
                                  |
                                descend
                                  v
Bottom layer   general notice -> W10 -> W9
```

The diagram gives one route. Real graphs can have many neighbors and keep multiple candidates. A basic greedy walk can get stuck at a point whose immediate neighbors all look worse, even though further moves could reach a much better item. A broader candidate pool increases the search's opportunities to follow another promising route. Common controls are `M`, which influences the graph’s link budget, `efConstruction`, which controls exploration during insertion, and `efSearch`, which controls breadth at query time. More links usually cost more storage and work to build. Query breadth can be tuned on an existing graph.

## 8.10.6.2 Find promising buckets of vectors

An **inverted file**, or **IVF**, first divides the vector space into regions, represented by **centroids**, which are representative vectors learned from training data in a common IVF design. During insertion the index assigns a stored vector to a list for its nearest centroid. During search it scores the query against centroids, chooses a few nearby lists, and searches their contents. The word “inverted” here refers to the mapping from a region to the IDs assigned to it. BM25’s postings map terms to IDs.

Suppose the closest centroid is for weekend logistics. Its list contains generic access instructions and several notices. W10 sits across the boundary in a contractor policy list whose centroid ranks second. At `nprobe = 1`, Guide scans the logistics list and misses W10. At `nprobe = 2`, it also searches contractor policies. In Faiss, `nlist` is the number of lists and `nprobe` is how many are searched. IVF-Flat keeps full vectors within lists. If it examines every list and scores all vectors with the same metric, its search is exhaustive. IVF with compressed codes can still have approximate scores unless candidates are rescored using the original vectors.

| Design question | HNSW | IVF-Flat |
| --- | --- | --- |
| How does a query skip work? | Visits part of a graph | Probes a subset of lists |
| What gets prepared? | Neighbor links during insertion | Centroids, then list assignments |
| What can go wrong with motion in the data? | New distribution can change how well routes work | Old centroids can produce imbalanced, poorly placed lists |
| First query knob to test | Candidate breadth | Number of lists probed |

Neither set of knobs predicts recall from the name of the algorithm alone. Train IVF with a sample representative of the searchable corpus. For either index, evaluate mixed deployments as well as single-tenant or single-site slices where the neighbors a user is allowed to see may be sparse.

## 8.10.6.3 Try a boundary case

A new contractor policy moves the top relevant document from the closest IVF list into the second-closest. Can Guide change the query alone to recover it? Which change would require rebuilding the list assignments?

**Worked answer.** Increasing `nprobe` from one to two makes the second list searchable with the existing index. Changing the learned centroids, for instance by training with a different number of lists, changes which centroid each vector is assigned to and requires new assignments. HNSW’s analogous low-disruption experiment is to change query breadth on the same graph. Guide still needs to test what happens when only a small fraction of the visited candidates satisfy a site filter.

## Sources

- Malkov and Yashunin. Describes HNSW layers, graph traversal, and neighbor selection. [Efficient and robust approximate nearest neighbor search using HNSW graphs](https://arxiv.org/abs/1603.09320)
- Faiss describes its IVF and HNSW implementations and their tuning variables. [Faiss indexes](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes)

Verified on: 2026-12-29
