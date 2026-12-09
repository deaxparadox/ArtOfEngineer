<a id="topic-1-6-1"></a>

# 1.6.1 Union-find

A service receives connections between machines: first zero connects to one, then two connects to three, then one connects to three. After every arrival, someone asks whether two machines belong to the same connected group. Running a complete graph search for each question works, but repeatedly rediscovers relationships that earlier searches already established.

The connections only accumulate. We do not need a route between machines, just whether a route exists. That narrower question lets us retain a compact summary: which group contains each machine, and how to merge two groups when another connection arrives.

**Scope:** only [study unit 1.6.1](README.md#topic-1-6-1): disjoint-set representation, union by size, iterative full path compression, connectivity and component-size queries, correctness, complexity, and insertion-only applications. A runnable Python implementation and focused tests follow the worked states. Scenarios are hypothetical; no company system or incident is being described.

**Prerequisites:** [1.2.6 Graphs and connected components](QA-1.2.6-graphs.md#topic-1-2-6), [1.2.5 Trees](QA-1.2.5-trees.md#topic-1-2-5), and [1.1.2 Amortized complexity](QA-1.1-foundations.md#topic-1-1-2). We assume Python lists, loops, classes, and basic graph traversal. The new parent representation and both optimizations are developed here before the full class.

**Setup:** CPython 3.13, standard library only. Partial fragments use `text` fences. The complete reference is self-contained; the verification appendix runs after its definitions. The universe is fixed at construction: integer elements zero through `n - 1`. Calls are sequential; callers do not modify private arrays. Ordinary invalid inputs are rejected before compression or merging. Concurrent access, process recovery, resource exhaustion, removing connections, and discovering actual network state are outside the implementation's guarantees.

## 1.6.1.1 Keep the answer to connectivity instead of every route

For an undirected graph, connectivity is an equivalence relation: every vertex is connected to itself; if A is connected to B, B is connected to A; and if A connects to B and B connects to C, A connects to C. These properties let us divide all vertices into **disjoint sets**. Disjoint means no element belongs to two different sets; together the sets cover the universe.

A **partition** is that complete division into non-overlapping groups. A **representative** is one chosen member used to identify a group. It need not be the smallest ID, earliest business record, or externally meaningful leader.

Union-find, also called the disjoint-set data structure, maintains a partition through two core operations. `find(x)` returns x's current representative. `union(a, b)` merges the groups containing a and b if they differ. Two elements are connected exactly when their representatives match.

For six elements, begin with six singleton sets, each containing one element:

```text
initial:       {0} {1} {2} {3} {4} {5}
union(0, 1):   {0, 1} {2} {3} {4} {5}
union(2, 3):   {0, 1} {2, 3} {4} {5}
union(1, 3):   {0, 1, 2, 3} {4} {5}
```

The final operation merges whole groups, not just the two named elements. Zero becomes connected to two even though no direct zero-to-two connection was supplied.

The interface we will implement is:

| Operation | Result | Logical effect |
| --- | --- | --- |
| `find(x)` | Current root representative | Partition unchanged; may shorten parent paths |
| `union(a, b)` | `True` if two different sets merged, otherwise `False` | At most one merge |
| `connected(a, b)` | Boolean | Partition unchanged; may shorten paths |
| `component_size(x)` | Number of elements in x's set | Partition unchanged; may shorten paths |
| `component_count()` | Current number of sets | No mutation |

The constructor accepts an ordinary nonnegative integer `n`; Booleans and other types raise `TypeError`, while negative values raise `ValueError`. Element IDs must be ordinary integers in range. Wrong types raise `TypeError`; negative and out-of-range IDs raise `IndexError`. A zero-element instance has zero components and no valid element IDs.

A same-set union returns false and leaves the partition and component count unchanged, although its searches may compress internal paths. The distinction between logical state and physical representation will matter shortly.

**Try it:** after `union(0,1)` and `union(1,2)`, should `union(0,2)` reduce the component count again?

**Answer:** no. Zero and two already belong to one set. Counting every union request as a successful merge would undercount components, even though the connectivity answers initially might look plausible.

## 1.6.1.2 Start with group labels, then expose the repeated work

An obvious representation gives every element a group label. Initially `label[x] = x`. Connectivity is a direct label comparison. To merge two groups, scan the whole label array and replace every occurrence of one group's label with the other.

For `[0,0,2,2,4,5]`, merging elements one and three changes every label two to zero, producing `[0,0,0,0,4,5]`. This approach is correct, but even a merge of two tiny groups may inspect all `n` entries. Many merges repeat that scanning work.

Instead of rewriting every member, let one group's representative point to the other group's representative. Members follow parent references until reaching a root, an element whose parent is itself. This collection of rooted trees is a **forest**. All elements that reach the same root belong to the same component.

```text
before merge:       after merge:
1 -> 0              1 -> 0
3 -> 2              3 -> 2 -> 0
```

The arrows point from an element to its parent. Roots zero and two initially point to themselves; those self-links are omitted in the picture. Setting `parent[2] = 0` merges both complete trees using one parent change.

A basic root search is a loop:

```text
root = x
while parent[root] != root:
    root = parent[root]
```

Starting at three after the merge visits three, then two, then zero, and stops because zero is its own parent. The representative is zero. Merely reading `parent[3]` would return two, which is not the current root.

Do not implement union as `parent[a] = b` on arbitrary inputs. Suppose one tree contains `1 -> 0` and `2 -> 0`, and three is separate. Assigning `parent[1] = 3` detaches one from its old group rather than merging the complete old group. Zero and two would stop being connected to one. Union must link roots.

This parent forest avoids whole-array relabeling, but arbitrary linking creates another cost. Attaching each existing root below the next singleton can produce `0 -> 1 -> 2 -> 3 -> ...`. A search from zero then traverses a chain whose length grows with the universe. We need to control which root becomes the child.

## 1.6.1.3 Attach the smaller component to the larger

Store a size at each root: the number of elements in its component. Initially every root has size one. After finding two different roots, attach the smaller component's root beneath the larger and add their sizes at the surviving root. This is **union by size**.

Start with `union(0,1)` and `union(2,3)`. Our deterministic tie rule keeps the first argument's current root when sizes match:

```text
parent: [0, 0, 2, 2]
root sizes: 0 -> 2 members; 2 -> 2 members

union(0, 2):
parent: [0, 0, 0, 2]
root sizes: 0 -> 4 members
```

Element three remains a child of two, and two now points to zero. That is valid: not every member must point directly to its root. The size stored at the old root two is no longer authoritative. Read component size through the current root, not through an arbitrary element's size slot.

The merge fragment, after computing distinct roots, is:

```text
if self._size[root_a] < self._size[root_b]:
    root_a, root_b = root_b, root_a
self._parent[root_b] = root_a
self._size[root_a] += self._size[root_b]
self._count -= 1
```

Swapping the root variables makes `root_a` the larger component's representative. It does not swap elements or rewrite either tree. The single parent assignment connects the smaller tree to the larger one. Only a successful merge decrements the count.

Why does this prevent a long chain? Whenever an element's depth increases because its component is attached elsewhere, the component containing it at least doubles in size. A component of size two cannot be attached to one under this rule; it can only be attached to a component of size at least two, making the combined size at least four.

Beginning at size one, an element can experience at most `log2(n)` such doublings before its component would exceed the entire universe. That bounds parent depth by O(log n) before the next optimization. This is a deterministic size argument, not an assumption that inputs arrive randomly.

**Try it:** a root of size two meets a root of size seven. How many component sizes should be updated, and does every node's depth increase?

**Answer:** update the surviving root's authoritative size to nine. Only nodes in the smaller tree gain one parent step; nodes already in the larger tree keep their depths. Non-root size slots need not be maintained.

## 1.6.1.4 Use a search to shorten the next search

Union by size still permits a path with several steps. Build a balanced eight-element component using these successful merges:

```text
(0,1), (2,3), (0,2), (4,5), (6,7), (4,6), (0,4)

parent before find(7): [0, 0, 0, 2, 0, 4, 4, 6]
path:                 7 -> 6 -> 4 -> 0
```

A search from seven already discovers that zero is the root. Keeping the old three-step path throws away useful information. **Path compression** redirects nodes visited by that search to the same root, shortening later searches without changing which set contains them.

We use two passes. First discover the root without changing the path. Then walk the original path again, saving each next parent before replacing it:

```text
root = x
while self._parent[root] != root:
    root = self._parent[root]

while x != root:
    next_x = self._parent[x]
    self._parent[x] = root
    x = next_x
return root
```

For `find(7)`, the second pass is:

```text
current x   saved next_x   assignment
7           6              parent[7] = 0
6           4              parent[6] = 0
4           0              parent[4] = 0
0                          stop: x is root
```

The new parent array is `[0,0,0,2,0,4,0,0]`. Seven, six, and four reach zero directly. Three still points to two, and five still points to four: neither was visited by this particular search. Full compression means compressing the entire visited path, not rewriting every element in the component.

Saving `next_x` is consequential. If we first assigned the new parent and then advanced through that new value, the walk would jump straight to the root after changing only seven. Connectivity would remain correct, but the implementation would not perform the full compression just promised.

Compression creates no new membership: every redirected node already reached that same root. Component size and count therefore stay unchanged. It also means a query such as `connected` can mutate the representation. The API is logically a read of connectivity, but not physically read-only.

**Try it:** after the compression above, does reading `_size[7]` give eight? What should `component_size(7)` do instead?

**Answer:** `_size[7]` is an obsolete non-root slot and need not contain eight. Find seven's current root, then read `_size[root]`. Only root size entries are authoritative.

## 1.6.1.5 Validate both inputs before a mutating search

Python permits negative list indices, but minus one is not an element ID in our contract. Explicit range checks prevent an invalid ID from silently naming the last element. Exact integer checks also reject `True`, which otherwise behaves like index one.

Two-element operations require a less obvious ordering decision. Calling `find(a)` before checking `b` could compress a's path and only then reject an invalid b. Connectivity would be unchanged, but the stated rejection policy preserves the internal arrays too. Validate both IDs first, then search.

The union opening is:

```text
self._check(a)
self._check(b)
root_a = self._find_root(a)
root_b = self._find_root(b)
if root_a == root_b:
    return False
```

`_find_root` is an internal search that assumes a valid ID. The public `find` validates one ID before invoking it. `connected` validates both IDs before searching, and `component_size` uses the public validated `find`. This division makes failure behavior deliberate without repeating range checks inside the compression loop.

## 1.6.1.6 Run the complete implementation

Save the following program as `union_find.py`, then run `python3 union_find.py`. It uses no third-party packages. The implementation combines the exact-size merge and two-pass compression just developed.

The tests first check observable connectivity and counts. A separate mechanism test checks the balanced example's actual parent changes; inspecting private arrays is justified there because the test specifically investigates full path compression. Another test supplies an invalid second argument while the first argument still has a compressible path, checking that rejection changes no internal state.

```python
import unittest


class UnionFind:
    def __init__(self, n):
        if type(n) is not int:
            raise TypeError("size must be an integer")
        if n < 0:
            raise ValueError("size must be nonnegative")
        self._parent = list(range(n))
        self._size = [1] * n
        self._count = n

    def _check(self, x):
        if type(x) is not int:
            raise TypeError("element must be an integer")
        if not 0 <= x < len(self._parent):
            raise IndexError("element out of range")

    def _find_root(self, x):
        root = x
        while self._parent[root] != root:
            root = self._parent[root]
        while x != root:
            next_x = self._parent[x]
            self._parent[x] = root
            x = next_x
        return root

    def find(self, x):
        self._check(x)
        return self._find_root(x)

    def union(self, a, b):
        self._check(a)
        self._check(b)
        root_a = self._find_root(a)
        root_b = self._find_root(b)
        if root_a == root_b:
            return False
        if self._size[root_a] < self._size[root_b]:
            root_a, root_b = root_b, root_a
        self._parent[root_b] = root_a
        self._size[root_a] += self._size[root_b]
        self._count -= 1
        return True

    def connected(self, a, b):
        self._check(a)
        self._check(b)
        return self._find_root(a) == self._find_root(b)

    def component_size(self, x):
        return self._size[self.find(x)]

    def component_count(self):
        return self._count


class UnionFindTests(unittest.TestCase):
    def test_initial_and_merged_components(self):
        uf = UnionFind(6)
        self.assertEqual(uf.component_count(), 6)
        self.assertTrue(uf.connected(5, 5))
        self.assertFalse(uf.connected(0, 5))
        for a, b in [(0, 1), (2, 3), (1, 3)]:
            self.assertTrue(uf.union(a, b))
        self.assertTrue(uf.connected(0, 2))
        self.assertFalse(uf.connected(0, 4))
        self.assertEqual(uf.component_size(3), 4)
        self.assertEqual(uf.component_count(), 3)

    def test_repeated_and_self_unions(self):
        uf = UnionFind(3)
        self.assertFalse(uf.union(1, 1))
        self.assertTrue(uf.union(0, 1))
        self.assertFalse(uf.union(1, 0))
        self.assertFalse(uf.union(0, 1))
        self.assertEqual(uf.component_count(), 2)
        self.assertEqual(uf.component_size(1), 2)

    def test_full_compression_on_balanced_tree(self):
        uf = UnionFind(8)
        edges = [(0, 1), (2, 3), (0, 2), (4, 5),
                 (6, 7), (4, 6), (0, 4)]
        for a, b in edges:
            uf.union(a, b)
        self.assertEqual(uf._parent, [0, 0, 0, 2, 0, 4, 4, 6])
        self.assertEqual(uf.find(7), 0)
        self.assertEqual(uf._parent, [0, 0, 0, 2, 0, 4, 0, 0])
        self.assertEqual(uf.component_size(7), 8)
        self.assertEqual(uf.component_count(), 1)

    def test_size_rule_can_replace_a_previous_representative(self):
        uf = UnionFind(4)
        old_root = uf.find(3)
        uf.union(0, 1)
        uf.union(3, 0)
        self.assertNotEqual(uf.find(3), old_root)
        self.assertEqual(uf.find(3), uf.find(1))
        self.assertEqual(uf.component_size(3), 3)

    def test_invalid_ids_before_any_compression(self):
        uf = UnionFind(4)
        uf.union(0, 1)
        uf.union(2, 3)
        uf.union(0, 2)
        before = (uf._parent[:], uf._size[:], uf.component_count())
        cases = [(True, TypeError), (1.0, TypeError),
                 ("1", TypeError), (-1, IndexError), (4, IndexError)]
        for bad, error in cases:
            calls = [lambda: uf.find(bad),
                     lambda: uf.component_size(bad),
                     lambda: uf.union(3, bad),
                     lambda: uf.union(bad, 3),
                     lambda: uf.connected(3, bad)]
            for call in calls:
                with self.subTest(bad=bad, call=call):
                    with self.assertRaises(error):
                        call()
                    after = (uf._parent[:], uf._size[:],
                             uf.component_count())
                    self.assertEqual(after, before)

    def test_empty_singleton_and_instance_independence(self):
        empty = UnionFind(0)
        self.assertEqual(empty.component_count(), 0)
        with self.assertRaises(IndexError):
            empty.find(0)
        single = UnionFind(1)
        self.assertEqual(single.find(0), 0)
        self.assertEqual(single.component_size(0), 1)
        self.assertFalse(single.union(0, 0))
        other = UnionFind(3)
        other.union(0, 1)
        self.assertEqual(UnionFind(3).component_count(), 3)

    def test_invalid_constructor(self):
        for n, error in [(True, TypeError), (2.5, TypeError),
                         ("3", TypeError), (-1, ValueError)]:
            with self.subTest(n=n):
                with self.assertRaises(error):
                    UnionFind(n)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports seven tests and `OK`; timings and formatting may vary. The balanced-tree test deliberately relies on the stated equal-size tie rule. General connectivity callers should compare representatives rather than assume a particular root number will survive a later merge.

## 1.6.1.7 Explain the guarantees without calling every search constant-time

The representation invariant has four parts. Parent references stay inside the universe and form rooted trees. Two elements belong to the same logical set exactly when they reach the same root. Each root's size equals the number of elements reaching it. The stored count equals the number of roots.

Initialization gives every element a self-parent, size one, and one component. Merging different roots connects two previously disjoint trees and cannot create a parent cycle; adding their sizes and decrementing the count accounts for exactly one combined component. A same-root union changes no membership. Compression redirects each visited element to its existing root, preserving membership, root sizes, and count. These arguments explain why the methods implement the partition contract.

For `n` elements, construction uses O(n) time and O(n) retained array entries. With union by size alone, the doubling argument bounds a root search by O(log n). Path compression can only shorten existing paths; a later successful merge can add a level only under the same size rule. An individual search can still traverse a logarithmic-length path before shortening it.

Together, union by size and full compression give the standard amortized bound O(alpha(n)) per operation over a sequence of unions and finds. Here `alpha` denotes an inverse Ackermann function: an inverse of an extremely rapidly growing mathematical function. It grows very slowly, but is not literally a constant for all possible inputs. Including initialization, a sequence of `m` operations on a positive-size universe has bound O(n + m alpha(n)) in the usual array-access model. `connected` and `component_size` perform only a constant number of those searches; counting components is O(1).

This is a documented theorem for the combined algorithm, not a full proof derived from the doubling paragraph. The latter establishes the simpler logarithmic height bound. We do not infer inverse-Ackermann behavior from a short benchmark, nor claim every individual call performs a fixed number of steps. The constant-time array-access model also abstracts away Python object overhead and unbounded-integer costs.

Union by rank is a related balancing rule. A rank is a root's maintained height bound, not necessarily its current height after compression. It is different from the exact component size we store. Recomputing actual heights after every compression would add work that this implementation neither needs nor performs.

## 1.6.1.8 Apply the partition to incoming connections

For a hypothetical stream of undirected edges on six vertices, process `(0,1), (1,2), (2,0), (3,4)`. The corresponding union results are `True, True, False, True`. Component counts are five, four, four, and three. Vertex five remains isolated, and the final groups are `{0,1,2}`, `{3,4}`, and `{5}`.

For the third edge, two and zero are already connected by the earlier path through one. Adding the new edge closes a triangle. For a simple undirected graph with no duplicate edges or self-loops, an edge whose endpoints are already connected establishes a cycle. If the input permits repeated edges, distinguish replaying the same connection from a genuinely new edge. A false union result alone reports existing connectivity, not an application's event-duplication policy. Self-loops and parallel edges also need a stated graph convention.

The parent forest is not a route through the original graph. In our earlier merges `(0,1), (2,3), (1,3)`, the structure can set `parent[2] = 0` even though no original zero-to-two edge exists. Compression can introduce still more such shortcuts. To return an actual connection path, retain graph edges and use a suitable traversal; do not expose internal parent links as the route witness.

This separation suggests when to choose each mechanism:

| Need | Suitable starting point |
| --- | --- |
| Components of one fixed graph | One BFS or DFS pass |
| Many connectivity checks while undirected edges accumulate | Union-find |
| Actual route or shortest unweighted route | Graph storage and BFS |
| Directed reachability or strong connectivity | An algorithm respecting edge direction |
| Remove edges and detect possible splits | Recompute or use a design for deletions |

A static breadth-first or depth-first component pass takes O(V + E), with `V` vertices and `E` scanned adjacency entries under the graph lesson's model. Union-find is useful because it maintains a particular answer as updates arrive; it is not a replacement for every graph algorithm.

## 1.6.1.9 Keep application meaning outside the representative

A hypothetical document system might merge records known to describe the same entity. Union-find can maintain the transitive groups once the application accepts those equivalence links. It cannot decide whether a matching model's similarity score justifies a merge. One mistaken bridge merges two entire groups, and ordinary union-find cannot later split them when the evidence is retracted.

Treat the root as an internal representative, not a durable external entity ID. A larger component can absorb its old root, as the representative-change test demonstrates. If the application requires a stable business identifier or a canonical minimum label, maintain that policy separately at roots and update it on successful merges. It does not follow from the arbitrary numerical value returned by `find`.

The same caution applies to permissions. Sharing a connectivity component or an entity-resolution group does not establish authority to read every member's data. Grouping evidence and access control answer different questions. A process-local parent array provides no tenant isolation, persistence, distributed agreement, or concurrency guarantee.

Deletion is especially revealing. If two groups were joined by one edge, removing that edge might split them; if another path exists, it might not. The partition has forgotten the routes that could distinguish those cases. Retain and recompute the graph when appropriate, or choose a specialized dynamic-connectivity design. Rollback techniques also require a deliberately reversible update strategy; silently combining arbitrary compression with a merge-only undo log is insufficient.

**Try it:** add `groups()` returning all member groups. Explain why returning the roots alone is insufficient, then estimate its work.

**Answer:** roots identify components but do not enumerate their members. Scan every element, find its root, and append the element to that root's output bucket. Under the same amortized model this uses O(n alpha(n)) search work and O(n) output space, in addition to bucket-management costs. If output order must be stable, define a member-order rule rather than relying on which root survived. This variation is not implemented in the reference.

A final reasoning exercise: the stream supplies `0 -> 1` and `2 -> 1` as directed edges. Should merging both pairs establish that zero can reach two? No. Union would erase direction and group all three, although there is no directed route from zero to two. Begin with the relationship's meaning, not the availability of a fast data structure.

Union-find gains its speed by remembering membership and forgetting routes. Balanced merging limits how far a search must travel, and compression saves what that search discovers. The same deliberate loss of information explains both the structure's efficiency and the questions it cannot answer.

## Verification appendix: compare with an independent graph

Run this after loading the complete reference, with assertions enabled. It checks every four-edge history over the six distinct undirected pairs on four vertices: 1,296 histories and 5,184 insertion steps. A fresh graph traversal independently establishes connectivity and component sizes after each step. Parent checks additionally reject out-of-range links, cycles, incorrect root sizes, and count disagreement. The alphabet includes repeated edges; the focused tests separately cover self-unions, invalid inputs, and the eight-element compression path.

```python
from itertools import combinations, product


def reachable(graph, start):
    seen = {start}
    pending = [start]
    while pending:
        node = pending.pop()
        for neighbor in graph[node]:
            if neighbor not in seen:
                seen.add(neighbor)
                pending.append(neighbor)
    return seen


def check_forest(uf, n):
    roots = []
    for start in range(n):
        node = start
        steps = 0
        while True:
            assert 0 <= node < n
            parent = uf._parent[node]
            if parent == node:
                roots.append(node)
                break
            steps += 1
            assert steps < n
            node = parent
    assert len(set(roots)) == uf.component_count()
    for root in set(roots):
        assert uf._size[root] == roots.count(root)


histories = steps = 0
edges = tuple(combinations(range(4), 2))
for history in product(edges, repeat=4):
    histories += 1
    uf = UnionFind(4)
    graph = [set() for _ in range(4)]
    for a, b in history:
        steps += 1
        should_merge = b not in reachable(graph, a)
        assert uf.union(a, b) == should_merge
        graph[a].add(b)
        graph[b].add(a)
        check_forest(uf, 4)
        groups = [reachable(graph, node) for node in range(4)]
        assert uf.component_count() == len({frozenset(g) for g in groups})
        for node in range(4):
            assert uf.component_size(node) == len(groups[node])
            for other in range(4):
                assert uf.connected(node, other) == (other in groups[node])
        check_forest(uf, 4)

assert (histories, steps) == (1296, 5184)
print(f"{histories} histories; {steps} insertions passed")
```

This finite check verifies the tested histories, not the asymptotic theorem or every possible graph. It complements the worked compression trace and invariant reasoning instead of replacing them.

## Sources

- Robert Sedgewick and Kevin Wayne, [Algorithms, 4th Edition: 1.5 Case Study — Union-Find](https://algs4.cs.princeton.edu/15uf/). Supports the partition interface, relabeling and parent-forest baselines, weighted merging, and path-compression motivation. The Python contract, worked scenarios, and exercises are developed for this lesson.
- Robert Sedgewick and Kevin Wayne, [WeightedQuickUnionPathCompressionUF.java](https://algs4.cs.princeton.edu/15uf/WeightedQuickUnionPathCompressionUF.java.html). Primary algorithm implementation and accompanying analysis for union by size with full two-pass compression, root-only size validity, logarithmic individual worst-case searches, and inverse-Ackermann amortized sequence cost. The Python implementation has its own validation and return conventions; the Java program was inspected, not executed.
- Python Software Foundation, [Python 3.13: Built-in Types, Common Sequence Operations](https://docs.python.org/3.13/library/stdtypes.html#common-sequence-operations), including the Boolean type discussion. Supports negative sequence indexing and the Boolean/integer relationship that motivate explicit element-ID validation.
- Python Software Foundation, [Python 3.13: `unittest` — Unit testing framework](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertRaises), including subtests. Supports the focused executable cases and checking specific invalid-input failures.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all seven unittest tests passed. The appendix passed 1,296 four-edge histories and 5,184 insertion steps, comparing connectivity and component sizes with independent graph traversals and checking parent bounds, acyclicity, root sizes, and component counts. Focused tests cover repeated/self-unions, the exact two-pass compression trace, representative replacement, empty and singleton universes, independent instances, invalid construction, and invalid IDs rejected before any compression. All four primary sources were inspected and returned HTTP 200; Python documentation fragments were checked. The Princeton pages were retrieved and inspected directly after the browser tool could not open them. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all twenty-eight QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. The Java source was inspected but not executed. No performance benchmark, deletion/rollback algorithm, groups variation, concurrency, external network, permission system, or entity-resolution model was implemented or tested; those discussions identify boundaries rather than claiming such guarantees.

Verified on: 2026-12-09
