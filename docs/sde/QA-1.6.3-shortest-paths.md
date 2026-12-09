<a id="topic-1-6-3"></a>

# 1.6.3 Shortest paths

A transfer service can reach a destination through two expensive links or three cheap ones. Its breadth-first search returns the two-link route and calls it shortest. The search is correct about the number of links. It is answering the wrong question about their total cost.

Once edges carry different costs, discovering a vertex no longer settles its best route. A later arrival may be cheaper. The central operation becomes comparing a new candidate with the best cost found so far; the algorithm's job is to decide when and how often those comparisons must happen.

**Scope:** only [study unit 1.6.3](README.md#topic-1-6-3): weighted single-source shortest paths, relaxation, heap-based Dijkstra, Bellman–Ford, reachable negative cycles, and one route witness. We connect these to the existing BFS lesson and explain when other shortest-path methods become preferable. All service and GenAI scenarios are hypothetical; edge costs in worked examples are illustrative units, not measurements.

**Prerequisites:** [1.2.6 Graphs, BFS, and predecessor paths](QA-1.2.6-graphs.md#topic-1-2-6), [1.2.8 Heaps and comparison tie-breakers](QA-1.2.8-heaps-and-top-k.md#topic-1-2-8), and [1.4.3 Correctness and complexity](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3). We assume Python dictionaries, loops, tuples, and exceptions; weighted relaxation and its correctness conditions are developed here.

**Setup:** CPython 3.13, standard library only. Partial fragments use `text` fences. The complete reference is self-contained; its appendix uses the reference definitions. Inputs are fixed finite directed graphs with ordinary string or integer vertex labels, including mixed label types. Every vertex, including sinks and isolated vertices, must be a dictionary key. Each adjacency list or tuple contains `(neighbor, weight)` pairs. Weights are ordinary integers; Booleans, floats, infinities, and NaN are rejected. Parallel edges, self-loops, and zero weights are permitted. The graph must not change during a call. No external service or UI calls this lesson code.

## 1.6.3.1 Change the quantity being minimized

A **weighted edge** carries a cost. A route's total cost is the sum of its edge weights, rather than its edge count. For this lesson a route follows directed edges; it may revisit vertices when discussing negative cycles. When a finite minimum exists, the algorithms return its cost and a predecessor map for one minimum-cost route.

Use this graph, with edge weights shown in parentheses:

```text
S --(8)--> A --(2)--> T
|
+--(2)--> B --(1)--> A
           |
           +--(9)--> T

Z: isolated vertex
```

The two-edge route `S,A,T` costs ten. The three-edge route `S,B,A,T` costs five and is cheaper. BFS minimizes edge count, so its first-discovery rule cannot be reused unchanged for this objective. A direct `S,B,T` route exists too, but costs eleven.

We store the graph as:

```text
graph = {
    "S": [("A", 8), ("B", 2)],
    "A": [("T", 2)],
    "B": [("A", 1), ("T", 9)],
    "T": [],
    "Z": [],
}
```

For an undirected relationship, supply both directed adjacency entries. Do not silently make a one-way edge bidirectional. In particular, a negative undirected edge represented in both directions creates a negative closed walk, changing whether a finite route minimum exists under the repeat-allowed objective.

Our result maps contain only reachable vertices. The source has distance zero and is its own predecessor. An absent distance entry means unreachable, not cost zero. `path_to(parent, source, target)` returns the corresponding vertex list, `[source]` for the source itself, or `None` for an unreachable target. It assumes the unmodified predecessor map returned for that same source.

Equal-cost routes need not produce the same witness under different adjacency orders. We promise one valid minimum-cost route, without a lexical or fewest-hops tie rule. With parallel edges, the witness identifies vertices rather than a particular edge ID; applications needing the exact selected action must retain that edge identity too.

## 1.6.3.2 Improve an estimate through relaxation

A **tentative distance** is the cost of the best route discovered so far. It is backed by an actual route, but might still be improved. Initially only the empty route from S to itself is known, at cost zero.

When processing an edge from `u` to `v` of weight `w`, a known route to `u` offers candidate cost `distance[u] + w`. **Relaxation** means accepting that candidate if v is undiscovered or the candidate is strictly smaller than its recorded cost. When accepting it, remember u as v's predecessor.

The partial update is:

```text
candidate = distance[u] + weight
if v not in distance or candidate < distance[v]:
    distance[v] = candidate
    parent[v] = u
```

From S we first record A at eight and B at two. Processing B then offers A at three and T at eleven. A's predecessor changes from S to B because three improves eight. Processing A at its improved cost offers T at five, changing T's predecessor from B to A.

Every accepted estimate corresponds to a real route. Relaxation therefore does not invent a cost smaller than the true minimum: it only discovers better route witnesses. That fact alone does not tell us which estimate can be considered final. Different algorithms choose different schedules for these updates.

Strict improvement also matters. If two zero-cost edges form a cycle, replacing predecessors on every equal candidate can needlessly churn state and destroy a clean source-rooted witness. Our implementations change predecessors only for a smaller cost. The source remains its own predecessor when no reachable negative cycle exists.

**Try it:** a vertex is first reached at cost eleven, then offered cost five. Should it be rejected because it was already “visited”?

**Answer:** no. First discovery was final only under the BFS edge-count argument. For weighted search, the new candidate improves the tentative distance. Rejecting it would preserve the wrong answer.

## 1.6.3.3 Settle the smallest tentative distance when weights cannot be negative

Dijkstra's algorithm repeatedly processes the smallest current tentative distance. Its essential assumption is nonnegative edge weights. A minimum heap supplies the next candidate without scanning all tentative vertices.

For the graph above, use this processing trace. Old candidates can remain in the heap after an improvement:

```text
pop       action                       current improvement
S:0       relax S's edges               A:8, B:2
B:2       relax B's edges               A:3, T:11
A:3       relax A's edge                T:5
T:5       no outgoing edges             none
A:8       old candidate; skip           none
T:11      old candidate; skip           none
```

When A is improved from eight to three, we push a new heap entry instead of searching inside the heap to change the old one. On popping `(8,A)`, compare eight with A's current recorded distance three. They differ, so that entry is **stale**, meaning it no longer describes the current candidate. Skip it before scanning outgoing edges.

A heap item is `(cost, sequence_number, vertex)`. The increasing sequence number breaks equal-cost ties without comparing vertex labels, as taught in 1.2.8. A graph containing integer vertex zero and string vertex `"A"` must not fail merely because their tentative costs tie.

Why is the smallest current candidate final? Suppose the next vertex u has a cheaper route than its tentative cost. Along that supposed route, consider the first vertex not yet processed. Its preceding vertex was already processed, so relaxing that crossing edge supplied a candidate no greater than the total cost of the supposed route: all remaining edges are nonnegative. That candidate would be smaller than u's supposedly minimum tentative distance, a contradiction. The argument applies when the popped item is current, after stale entries are rejected.

For one target, stopping on first discovery is wrong: T is first discovered at eleven but later improves to five. Under nonnegative weights, a target-only variant may stop when that target is popped with its current distance. Our reference computes all reachable distances, avoiding the need to label a partially explored result map.

**Try it:** allow `S -> A` at four, `S -> B` at five, and `B -> A` at minus three. What breaks in the finalization argument?

**Answer:** A could be processed at four before B at five, but B later offers A at two. The remaining negative edge can reduce the route cost, so the crossing candidate no longer bounds the completed route in the required direction. The reference Dijkstra rejects negative weights instead of relying on that invalid argument.

## 1.6.3.4 Admit negative edges by giving improvements more passes

A negative weight can represent a modeled credit or adjustment; it is not a negative physical duration. Negative edges do not by themselves prevent a finite answer. The three-edge example just discussed has minimum distance two to A and no cycle at all.

Bellman–Ford avoids finalizing a vertex after one minimum extraction. It scans every edge repeatedly, relaxing from any vertex currently known to be reachable. Flatten adjacency into `(source, destination, weight)` triples so each pass is an edge scan rather than a scan across every isolated vertex.

For `S -> A:4`, `S -> B:5`, `B -> A:-3`, process those edges in that order:

```text
stage             S       A       B
initial           0       absent  absent
after first pass  0       2       5
after next pass   0       2       5   no change; stop
```

The first pass records A at four, B at five, then improves A to two. Updates are applied immediately, so one pass can propagate through several edges if their order allows it. A reversed order might require another pass. Do not interpret pass i as allowing *only* i-edge routes in this in-place implementation.

The useful guarantee is that after i complete passes, every shortest route needing at most i edges has had enough opportunities to propagate. If a finite shortest route exists, there is a minimum-cost route without repeated vertices: a repeated nonnegative-cost cycle can be removed without increasing its cost. Such a route uses at most `V - 1` edges, where V is the number of vertices. Therefore `V - 1` passes suffice when no reachable negative cycle exists.

A pass with no strict improvement can stop early. It means all reachable-edge relaxation inequalities already hold. Another identical pass cannot create a new improvement from the unchanged distances. This stopping rule is based on observed convergence, not a fixed guess about typical graph diameter.

**Try it:** does Bellman–Ford need topological order?

**Answer:** no. Its repeated passes handle arbitrary edge order and cycles. A directed acyclic graph can use a faster one-pass topological method instead, but that additional acyclicity condition is not required here.

## 1.6.3.5 Detect when there is no finite minimum to report

A **negative cycle** is a directed cycle whose edge weights sum to a negative value. If reachable from the source, repeating it makes the cost smaller on every lap. Vertices reachable onward from that cycle have no finite minimum under the repeat-allowed route objective.

Consider `S -> A:1`, `A -> B:-2`, and `B -> A:1`. The A/B cycle costs minus one. With edges scanned in that order:

```text
pass      distance A   distance B
initial   absent       absent
1         0            -1
2         -1           -2
extra     another improvement is possible
```

After `V - 1` passes, Bellman–Ford performs one additional improvement check. A reachable edge that can still improve a distance reveals a reachable negative cycle. Without such a cycle, the simple-route bound already supplied enough passes.

Our API raises `NegativeCycleError` when *any* source-reachable negative cycle is detected. It returns no partial distance map in that case. This is a deliberately conservative all-destinations interface: some other target might have a finite answer if the cycle cannot reach it, but identifying those unaffected targets is an additional contract not implemented here. An unreachable negative cycle does not invalidate the source's reachable answers.

A negative self-loop must be caught too, including in a one-vertex graph where the main relaxation loop runs zero passes. The final check is still necessary. Merely stopping after `V - 1` passes and returning the current numbers would present arbitrary transient values as minima.

## 1.6.3.6 Run validated implementations and reconstruct one route

The shared validator checks the complete graph, including unreachable regions. Dijkstra rejects a negative edge anywhere in that input; Bellman–Ford permits signed integer weights. Both reject unknown neighbors, malformed adjacency, and a missing source before search. Validation and search leave the input graph unchanged.

The Dijkstra loop uses `heapq` and `itertools.count` for ordered candidates with unique tie numbers. Bellman–Ford builds its flat edge list, records whether a pass changed anything, and performs the extra cycle check. `path_to` follows the returned predecessors backward until reaching the source, then reverses that list. It assumes a successful result and its matching source; it is not a validator for caller-modified or arbitrary cyclic predecessor maps.

Save this self-contained program as `shortest_paths.py`, then run `python3 shortest_paths.py`.

```python
from heapq import heappop, heappush
from itertools import count
import unittest


class NegativeCycleError(ValueError):
    pass


def _validate(graph, source, nonnegative):
    if type(graph) is not dict:
        raise TypeError("graph must be a dictionary")
    for vertex, neighbors in graph.items():
        if type(vertex) not in (int, str):
            raise TypeError("vertex labels must be integers or strings")
        if type(neighbors) not in (list, tuple):
            raise TypeError("adjacency must be a list or tuple")
        for edge in neighbors:
            if type(edge) not in (list, tuple) or len(edge) != 2:
                raise ValueError("edge must contain neighbor and weight")
            neighbor, weight = edge
            if type(neighbor) not in (int, str):
                raise TypeError("invalid neighbor label")
            if neighbor not in graph:
                raise ValueError("neighbor is not a graph vertex")
            if type(weight) is not int:
                raise TypeError("weight must be an integer")
            if nonnegative and weight < 0:
                raise ValueError("Dijkstra requires nonnegative weights")
    if type(source) not in (int, str):
        raise TypeError("invalid source label")
    if source not in graph:
        raise ValueError("source must be a graph vertex")


def dijkstra(graph, source):
    _validate(graph, source, nonnegative=True)
    distance = {source: 0}
    parent = {source: source}
    serial = count()
    pending = [(0, next(serial), source)]
    while pending:
        current, _, vertex = heappop(pending)
        if current != distance[vertex]:
            continue
        for neighbor, weight in graph[vertex]:
            candidate = current + weight
            if neighbor not in distance or candidate < distance[neighbor]:
                distance[neighbor] = candidate
                parent[neighbor] = vertex
                heappush(pending, (candidate, next(serial), neighbor))
    return distance, parent


def bellman_ford(graph, source):
    _validate(graph, source, nonnegative=False)
    edges = [(vertex, neighbor, weight)
             for vertex, neighbors in graph.items()
             for neighbor, weight in neighbors]
    distance = {source: 0}
    parent = {source: source}
    for _ in range(len(graph) - 1):
        changed = False
        for vertex, neighbor, weight in edges:
            if vertex not in distance:
                continue
            candidate = distance[vertex] + weight
            if neighbor not in distance or candidate < distance[neighbor]:
                distance[neighbor] = candidate
                parent[neighbor] = vertex
                changed = True
        if not changed:
            break
    for vertex, neighbor, weight in edges:
        if vertex in distance:
            candidate = distance[vertex] + weight
            if neighbor not in distance or candidate < distance[neighbor]:
                raise NegativeCycleError("source-reachable negative cycle")
    return distance, parent


def path_to(parent, source, target):
    if target not in parent:
        return None
    path = [target]
    while path[-1] != source:
        path.append(parent[path[-1]])
    path.reverse()
    return path


class ShortestPathTests(unittest.TestCase):
    def test_worked_nonnegative_graph_and_input_preservation(self):
        graph = {"S": [("A", 8), ("B", 2)], "A": [("T", 2)],
                 "B": [("A", 1), ("T", 9)], "T": [], "Z": []}
        before = {vertex: edges[:] for vertex, edges in graph.items()}
        for algorithm in (dijkstra, bellman_ford):
            distance, parent = algorithm(graph, "S")
            self.assertEqual(distance, {"S": 0, "B": 2, "A": 3, "T": 5})
            self.assertEqual(path_to(parent, "S", "T"),
                             ["S", "B", "A", "T"])
            self.assertIsNone(path_to(parent, "S", "Z"))
            self.assertEqual(graph, before)

    def test_zero_cycle_ties_and_mixed_labels(self):
        graph = {"S": [(0, 0), ("A", 0)],
                 0: [("A", 0), ("T", 1)],
                 "A": [(0, 0), ("T", 1)], "T": []}
        for algorithm in (dijkstra, bellman_ford):
            distance, parent = algorithm(graph, "S")
            self.assertEqual(distance, {"S": 0, 0: 0, "A": 0, "T": 1})
            path = path_to(parent, "S", "T")
            self.assertIn(path, [["S", 0, "T"], ["S", "A", "T"]])

    def test_parallel_edges_and_unreachable_vertex(self):
        graph = {0: [(1, 9), (1, 2)], 1: [], 2: []}
        for algorithm in (dijkstra, bellman_ford):
            distance, parent = algorithm(graph, 0)
            self.assertEqual(distance, {0: 0, 1: 2})
            self.assertEqual(path_to(parent, 0, 1), [0, 1])
            self.assertIsNone(path_to(parent, 0, 2))

    def test_negative_edge_improves_a_route(self):
        graph = {"S": [("A", 4), ("B", 5)],
                 "A": [], "B": [("A", -3)]}
        distance, parent = bellman_ford(graph, "S")
        self.assertEqual(distance, {"S": 0, "A": 2, "B": 5})
        self.assertEqual(path_to(parent, "S", "A"), ["S", "B", "A"])
        with self.assertRaises(ValueError):
            dijkstra(graph, "S")

    def test_reachable_negative_cycle_and_singleton_loop(self):
        graphs = [{"S": [("A", 1)], "A": [("B", -2)],
                   "B": [("A", 1)]}, {"S": [("S", -1)]}]
        for graph in graphs:
            with self.subTest(graph=graph):
                with self.assertRaises(NegativeCycleError):
                    bellman_ford(graph, "S")

    def test_unreachable_negative_cycle_is_ignored_by_bellman_ford(self):
        graph = {"S": [], "X": [("Y", -2)], "Y": [("X", 1)]}
        self.assertEqual(bellman_ford(graph, "S"),
                         ({"S": 0}, {"S": "S"}))
        with self.assertRaises(ValueError):
            dijkstra(graph, "S")

    def test_invalid_graphs_and_weights(self):
        cases = [({0: [(1, 2)]}, 0, ValueError),
                 ({0: [(0, True)]}, 0, TypeError),
                 ({0: [(0, 1.0)]}, 0, TypeError),
                 ({0: [(0, float("nan"))]}, 0, TypeError),
                 ({0: [(0,)]}, 0, ValueError),
                 ({0: None}, 0, TypeError),
                 ({True: []}, True, TypeError),
                 ({0: []}, 1, ValueError), ({}, 0, ValueError)]
        for algorithm in (dijkstra, bellman_ford):
            for graph, source, error in cases:
                with self.subTest(algorithm=algorithm.__name__, graph=graph):
                    with self.assertRaises(error):
                        algorithm(graph, source)

    def test_source_path_and_zero_self_loop(self):
        graph = {0: [(0, 0)]}
        for algorithm in (dijkstra, bellman_ford):
            distance, parent = algorithm(graph, 0)
            self.assertEqual(distance, {0: 0})
            self.assertEqual(path_to(parent, 0, 0), [0])


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`; timings and formatting may vary. Neither algorithm mutates the graph. Equal-cost witnesses are tested as allowed alternatives rather than imposing an unpromised tie rule.

## 1.6.3.7 Match the complexity claim to the actual heap

Let V be the number of vertices and E the number of supplied directed adjacency entries, counting parallel edges separately. Validation costs O(V + E) under bounded-cost label hashing and adjacency operations.

Our Dijkstra implementation retains old heap entries. At most one improvement occurs per scanned edge, so the heap can hold O(E + 1) entries over its evolution, with logarithmic heap work per push or pop. A suitable bound is O(V + E + (E + 1) log(E + 2)) time and O(V + E) auxiliary entries, including returned maps. We do not silently claim a heap with exactly one entry per vertex. In simple graphs, familiar log-V formulations follow from the edge-count bound; parallel-edge inputs make keeping E explicit safer.

Bellman–Ford performs at most `V - 1` complete edge passes plus a final check, after validation and flattening. Its worst-case bound is O(V + E + VE) time and O(V + E) auxiliary entries for the flat edge list and maps. A no-change pass can improve observed work without changing this worst-case bound. Path reconstruction takes time and result space proportional to the number of vertices on the chosen route.

These are analytical bounds in a model where integer addition and comparison and label operations have bounded cost. Python integers can grow beyond machine-word size; large weights and long labels add costs. No timing results are inferred from this analysis.

## 1.6.3.8 Select the algorithm from the cost model

| Graph/cost condition | Starting method | Why its schedule fits |
| --- | --- | --- |
| Every edge has the same positive cost | BFS | Edge count orders total cost |
| Weights are only zero or one | 0–1 BFS | A deque can prioritize zero-cost improvements |
| All weights are nonnegative | Dijkstra | The smallest current estimate can be finalized |
| Directed graph is acyclic | Topological relaxation | Every predecessor is processed before its outgoing consequences |
| Signed weights, possible cycles | Bellman–Ford | Repeated relaxation permits later improvements and detects reachable negative cycles |
| Distances between every pair are needed | An all-pairs design | Repeating a single-source algorithm or a matrix method has different costs |

A **deque** supports adding or removing at both ends. In 0–1 BFS, an improved zero-weight neighbor goes to the front, while a weight-one neighbor goes to the back. The distance update still matters; copying ordinary BFS's first-discovery rule is insufficient. That specialized implementation is not part of the reference.

For a directed acyclic graph, a topological order places every edge's source before its destination. Relax edges in that order, skipping unreachable vertices. Negative edges are safe because there is no cycle and no predecessor can arrive after its destination is processed. This takes O(V + E) work under the graph lesson's model, including constructing the order.

For all pairs, Floyd–Warshall is a matrix method that successively allows another vertex as an intermediate point on routes. It has O(V cubed) time and O(V squared) distance storage in the usual model. A negative diagonal after processing reveals a negative cycle; which source-target answers it invalidates still depends on reachability. The appendix uses a small independent version as an oracle, not as another production implementation being proposed for every graph size.

## 1.6.3.9 Verify that the modeled route means what the application needs

Shortest-path correctness assumes edge weights describe one fixed additive objective. A hypothetical backend selecting a sequence of data transformations may assign each edge an estimated processing cost. If the real latency depends on queue load, parallel execution, a shared bottleneck, or a previous transformation's hidden state, summing fixed edge labels may not represent the actual objective.

A hypothetical GenAI workflow may also have quality, permissions, rate limits, and cost budgets. A cheap route through an unauthorized data source is not an acceptable answer. Filter invalid actions or include the necessary state in the model before optimizing. This algorithm does not establish that an external tool will succeed or that estimated token usage equals billed cost.

Adding together latency units and currency units requires an explicit policy assigning relative value; it is not automatically meaningful because both are numbers. A constraint such as “minimum cost with at most three transformations” also changes the state: arriving at the same vertex with a different number of steps used can matter. Discarding all but the cheapest arrival per vertex may then lose a feasible solution. The ordinary reference solves the unconstrained additive problem stated above.

**Try it:** in the positive worked graph, a target-only implementation returns immediately when relaxing B's edge to T. What answer does it return, and where should its stopping check move?

**Answer:** it returns eleven, missing the later cost-five route through A. Move the stop to a current, non-stale heap pop of T, after enforcing the nonnegative-weight precondition. If returning maps from this early-stop variant, identify them as partial rather than implying every tentative entry is final.

For a larger variation, ask Bellman–Ford to mark only destinations affected by negative cycles instead of rejecting every result. **Solution direction:** after the normal passes, identify vertices reachable by further improving edges whose sources are reachable; then traverse forward from those affected vertices. Any destination reachable from such a seed can be made arbitrarily cheaper by looping first. Keep those “no finite minimum” answers distinct from unreachable vertices and finite distances, and test a reachable cycle that cannot reach a separate finite target. This behavior is not implemented in the reference.

Shortest-path algorithms differ in when they can trust an improvement to be final. Nonnegative costs justify Dijkstra's choice; repeated passes let Bellman–Ford accept a broader model and expose its failure boundary. Preserve the objective and its assumptions, and a small distance map can carry a defensible argument.

## Verification appendix: compare against all-pairs relaxation

Run this after loading the complete reference definitions, with assertions enabled. It enumerates 729 three-vertex directed graphs with each non-self edge absent, minus one, or two. An independent Floyd–Warshall matrix identifies finite distances and source-reachable negative cycles. The check compares 2,187 Bellman–Ford source cases and 192 Dijkstra cases on the nonnegative subset, and validates every returned vertex-path cost. Focused tests separately cover zero edges, parallel edges, self-loops, mixed labels, and input validation.

```python
from itertools import product
from math import inf


def matrix_oracle(graph):
    n = len(graph)
    distance = [[inf] * n for _ in range(n)]
    for vertex in range(n):
        distance[vertex][vertex] = 0
        for neighbor, weight in graph[vertex]:
            distance[vertex][neighbor] = min(
                distance[vertex][neighbor], weight
            )
    for middle in range(n):
        for source in range(n):
            for target in range(n):
                if (distance[source][middle] != inf
                        and distance[middle][target] != inf):
                    candidate = (distance[source][middle]
                                 + distance[middle][target])
                    distance[source][target] = min(
                        distance[source][target], candidate
                    )
    return distance


def check_result(graph, source, result, matrix):
    distance, parent = result
    expected = {target: value for target, value in enumerate(matrix[source])
                if value != inf}
    assert distance == expected
    for target in graph:
        path = path_to(parent, source, target)
        if target not in expected:
            assert path is None
            continue
        assert path[0] == source and path[-1] == target
        assert len(path) == len(set(path)) <= len(graph)
        cost = 0
        for left, right in zip(path, path[1:]):
            cost += min(w for neighbor, w in graph[left] if neighbor == right)
        assert cost == distance[target]


pairs = [(a, b) for a in range(3) for b in range(3) if a != b]
graphs = bellman_cases = dijkstra_cases = 0
for choices in product((None, -1, 2), repeat=len(pairs)):
    graphs += 1
    graph = {vertex: [] for vertex in range(3)}
    for (source, target), weight in zip(pairs, choices):
        if weight is not None:
            graph[source].append((target, weight))
    matrix = matrix_oracle(graph)
    nonnegative = all(weight != -1 for weight in choices)
    for source in range(3):
        bellman_cases += 1
        negative = any(matrix[source][v] != inf and matrix[v][v] < 0
                       for v in range(3))
        if negative:
            try:
                bellman_ford(graph, source)
            except NegativeCycleError:
                pass
            else:
                raise AssertionError("negative cycle not reported")
        else:
            check_result(graph, source, bellman_ford(graph, source), matrix)
        if nonnegative:
            dijkstra_cases += 1
            check_result(graph, source, dijkstra(graph, source), matrix)

assert (graphs, bellman_cases, dijkstra_cases) == (729, 2187, 192)
print(f"{graphs} graphs; {bellman_cases} Bellman-Ford cases; "
      f"{dijkstra_cases} Dijkstra cases passed")
```

The small matrix oracle uses infinity for absence and guards addition from unreachable entries. It is verification code for the stated tiny integer domain. Passing the finite set is supporting evidence, not a replacement for the nonnegative-edge argument or negative-cycle reasoning.

## Sources

- MIT OpenCourseWare, [6.006 Fall 2011, Lecture 16: Shortest Paths II — Dijkstra](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/6277a1f06100c26a7ff21031af6757b5_MIT6_006F11_lec16.pdf). Supports relaxation, predecessors, nonnegative-weight Dijkstra, and topological shortest paths in directed acyclic graphs. The lazy-heap Python implementation and its edge-count-based cost accounting are developed here.
- MIT OpenCourseWare, [6.006 Fall 2011, Lecture 17: Shortest Paths III — Bellman–Ford](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/5edb13fb34cbe7f4cdccc13d131772e7_MIT6_006F11_lec17.pdf). Supports repeated edge passes, the simple-path edge bound, and further relaxation as evidence of a reachable negative cycle.
- Robert Sedgewick and Kevin Wayne, [Algorithms, 4th Edition: 4.4 Shortest Paths](https://algs4.cs.princeton.edu/44sp/). Supports weighted-path objectives, reachability and negative-cycle boundaries, and the distinctions among nonnegative, acyclic, and general signed-weight cases; includes discussion of all-pairs methods and specialized integer-weight problems.
- Python Software Foundation, [Python 3.13: `heapq`, Priority Queue Implementation Notes](https://docs.python.org/3.13/library/heapq.html#priority-queue-implementation-notes). Supports priority entries with a unique counter tie-breaker and retaining obsolete entries for later skipping rather than changing arbitrary heap positions.

- CP-Algorithms contributors, [0–1 BFS](https://cp-algorithms.com/graph/01_bfs.html), Algorithm section. Supports the specialized two-distance-level schedule, strict relaxation, and deque front/back placement discussed as an alternative. Its separate benchmark claims are not used here.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all eight unittest tests passed. The appendix checked 729 directed graphs, 2,187 Bellman–Ford source cases, and 192 Dijkstra source cases against an independent all-pairs matrix oracle, including reachable negative-cycle reporting and returned vertex-path costs. Focused tests cover the worked routes, input preservation, zero-cost cycles, tied heap entries with mixed labels, parallel edges, unreachable vertices and cycles, negative self-loops, invalid graph structure and weights, and source-only paths. All five listed sources were inspected. The MIT PDFs were read through the browser tool; a separate direct retrieval attempt timed out. Princeton content was retrieved directly, and the heap documentation and 0–1 BFS page returned HTTP 200; the documentation anchor was checked. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No benchmark, target-only early exit, affected-destination marking variant, specialized 0–1 BFS or DAG implementation, concurrent execution, external-service workflow, or UI was implemented or tested; the text does not claim those guarantees.

Verified on: 2026-12-09
