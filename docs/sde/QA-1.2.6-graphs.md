<a id="topic-1-2-6"></a>

# 1.2.6 Graphs: BFS/DFS, components, topological sort

A document pipeline branches after parsing: one branch creates embeddings, while another audits the document. Both feed the same indexing stage. A tree traversal follows each branch and reaches indexing twice. A scheduler makes a different mistake: it starts indexing as soon as either branch arrives, although both are required.

The structure has shared paths, so the unique-parent assumption from the tree lesson no longer holds. We need to record which work has been discovered, which exploration is complete, and which prerequisites remain unmet. Those are different questions. This lesson develops the state required for each one.

**Scope:** only [study unit 1.2.6](README.md#topic-1-2-6). Prerequisites are [1.2.3 Queues and BFS discovery](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), [1.2.5 Tree traversal and recursion](QA-1.2.5-trees.md#topic-1-2-5), and [1.2.2 Hash-based state](QA-1.2.2-hashing.md#topic-1-2-2). We extend those mechanisms rather than assume knowledge of later graph topics. All pipeline and operations scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. Guided Python blocks build on preceding blocks; run them in order with assertions enabled. The **Complete runnable reference** later is self-contained. The optional verification appendix runs after that reference. Inputs are finite dictionaries with immutable string or integer vertex labels and finite neighbor lists or tuples. Every neighbor must also be a dictionary key, and inputs must remain stable during each operation. A later validation helper checks referenced vertices and optional undirected symmetry. Expected-time bounds assume bounded-cost hashing and equality with well-distributed hashes, as qualified in 1.1.3. Auxiliary space excludes input and returned output.

## Represent the relationships before choosing the search

A **graph** consists of vertices, the entities being represented, and edges, the relationships between them. An edge `parse -> embed` is **directed**: it permits moving from parsing to embedding, without implying a reverse move. A **path** follows a sequence of edges. A vertex is **reachable** from a start when some path leads there, including the zero-edge path from the start to itself.

For our main pipeline, use producer-to-consumer edges. Parsing provides input to embedding and auditing; both provide input to indexing. When interpreting these edges as execution dependencies later, each edge will mean a required prerequisite, not merely a possible call.

```text
fetch -> parse -> embed -> index -> serve
           \----> audit ----^

metrics                  separate vertex, no edges
```

The repeated arrow into `index` names the same vertex, not two copies. `metrics` is included even though no edge reaches it. An **adjacency list** stores each vertex's outgoing neighbors:

```python
graph = {
    "fetch": ("parse",),
    "parse": ("embed", "audit"),
    "embed": ("index",),
    "audit": ("index",),
    "index": ("serve",),
    "serve": (),
    "metrics": (),
}
assert graph["parse"] == ("embed", "audit")
assert graph["serve"] == ()
```

`graph['parse']` lists where an outgoing edge can take us. `()` means no outgoing neighbors. The comma in `('parse',)` makes a one-element tuple; parentheses around a string alone would not make a neighbor collection. Keeping every vertex as a key makes terminal and isolated vertices explicit.

An **undirected** edge represents a two-way relationship. With this representation, include both directions: if `a` lists `b`, then `b` must list `a`. Direction cannot be dropped casually: “can send to” and “can communicate in both directions” need not describe the same system. We will state explicitly when a later example uses undirected relationships.

A **cycle** is a nonempty route that returns to its starting vertex. A self-edge is already a directed cycle of length one. Repeated adjacency entries are permitted by the implementations; they do not create extra vertex objects. The cost discussion counts every stored neighbor entry that is scanned.

## BFS: add a route witness to the distance already understood

[1.2.3](QA-1.2.3-stacks-and-queues.md#topic-1-2-3) established why a FIFO queue explores in increasing edge-count distance and why discovery must be recorded before enqueueing. Apply that mechanism to `fetch`. The expected distances are `fetch=0`, `parse=1`, `embed=2`, `audit=2`, `index=3`, and `serve=4`. There is no distance entry for unreachable `metrics`.

Now suppose the caller also needs one actual route from `fetch` to `serve`. A distance says how far away a vertex is, but not how to get there. Whenever a vertex is first discovered, save the vertex that discovered it. This **predecessor** is the previous step on the selected search route, not a list of all incoming prerequisites.

```text
processed   queue after processing     new predecessor
fetch       [parse]                    parse <- fetch
parse       [embed, audit]              embed/audit <- parse
embed       [audit, index]              index <- embed
audit       [index]                     none: index known
index       [serve]                     serve <- index
serve       []                          none
```

The audit branch encounters an already discovered `index`, so it neither enqueues it again nor overwrites its predecessor. Both branches yield equally short routes here; input neighbor order selects the embedding route. We promise one shortest route, not every shortest route.

The new part is small. This is a partial Python fragment, not a standalone program:

```text
distance[neighbor] = distance[node] + 1
parent[neighbor] = node
pending.append(neighbor)
```

The distance records discovery, the parent records its witness, and the queue schedules its later expansion. The complete function extends the earlier BFS by returning both maps. Give the start itself as its parent; reconstruction can stop at the known start without reserving a special vertex label.

```python
from collections import deque


def bfs(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    distance = {start: 0}
    parent = {start: start}
    pending = deque([start])
    while pending:
        node = pending.popleft()
        for neighbor in graph[node]:
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                parent[neighbor] = node
                pending.append(neighbor)
    return distance, parent


distance, parent = bfs(graph, "fetch")
assert distance == {"fetch": 0, "parse": 1, "embed": 2, "audit": 2,
                    "index": 3, "serve": 4}
assert parent["index"] == "embed"
assert "metrics" not in distance
```

Reconstruct the route backward: `serve`, then its parent `index`, then `embed`, `parse`, and `fetch`. Each parent step decreases the recorded distance by one, so the sequence cannot cycle and must reach the start. Reverse that collected sequence to return start-to-goal order.

```python
def shortest_path(graph, start, goal):
    if goal not in graph:
        raise ValueError("goal must be a graph vertex")
    distance, parent = bfs(graph, start)
    if goal not in distance:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


assert shortest_path(graph, "fetch", "serve") == [
    "fetch", "parse", "embed", "index", "serve"
]
assert shortest_path(graph, "fetch", "fetch") == ["fetch"]
assert shortest_path(graph, "metrics", "serve") is None
```

This implementation searches the whole reachable region before reconstructing, rather than stopping at first discovery of the goal. An early-exit variant can save exploration when only one goal matters, but must preserve the discovery and predecessor rules. A missing endpoint is invalid input; an existing but unreachable goal returns `None`. Those conditions are deliberately different.

First discovery gives a shortest path because all potentially shorter predecessor levels were processed earlier. The added parent map records the edge that established that distance. This guarantee concerns edge count. If edges represent different durations or monetary costs, the fewest edges may not be the cheapest route; weighted shortest-path algorithms have additional requirements outside this unit.

**Small check.** Reverse the two neighbors of `parse`. The distances remain unchanged, but the selected shortest route now passes through `audit`. Equal shortest distances do not establish a unique route or an application-level preference between branches.

## DFS: distinguish entering a branch from finishing it

For a different question, follow one route until it has no unexplored outgoing edge, then return to the most recent unfinished vertex. This is depth-first search, or DFS, extending the return-journey reasoning in [1.2.5](QA-1.2.5-trees.md#topic-1-2-5).

On the main graph, a left-to-right recursive walk enters `fetch`, `parse`, `embed`, `index`, then `serve`. `serve` has no outgoing edges, so it finishes first. Returning through `index` and `embed` completes them. Only then does `parse` explore `audit`; its neighbor `index` is already known, so that branch also finishes.

```text
discovery: fetch parse embed index serve audit
finish:    serve index embed audit parse fetch
```

A **discovery order** records first entry. A **finish order** records when every outgoing neighbor has been considered and the call can return. Mark a vertex discovered before exploring its neighbors; otherwise a cycle can recursively re-enter it forever.

The recursive function below makes the return journey visible. The nested `visit` function shares its enclosing set and output lists; modifying those containers does not require rebinding the enclosing variable names.

```python
def dfs_recursive(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    seen = set()
    discovery = []
    finished = []

    def visit(node):
        seen.add(node)
        discovery.append(node)
        for neighbor in graph[node]:
            if neighbor not in seen:
                visit(neighbor)
        finished.append(node)

    visit(start)
    return discovery, finished


discovery, finished = dfs_recursive(graph, "fetch")
assert discovery == ["fetch", "parse", "embed", "index", "serve", "audit"]
assert finished == ["serve", "index", "embed", "audit", "parse", "fetch"]
```

The `finished.append` is after the neighbor loop because completion describes the whole outgoing exploration, not merely entering the vertex. A shared downstream vertex such as `index` is visited once. The `seen` set prevents repeated work, but it does not by itself explain whether an edge closes a cycle.

### An already-seen neighbor can mean two different things

While exploring `audit -> index`, `index` is finished. That edge reaches an earlier completed branch and creates no directed cycle in this graph. Now add an edge `index -> parse`. During the embedding branch, `parse` is still waiting for that branch to return. The route `parse -> embed -> index -> parse` closes a directed cycle.

To distinguish them, track three states:

| State | Meaning during this DFS |
| --- | --- |
| Undiscovered | No call or frame has entered the vertex |
| Active | Entered, but still waiting for outgoing exploration to finish |
| Done | Every outgoing neighbor has been considered |

Active vertices are exactly the ancestors on the current DFS call chain, including the current vertex. An outgoing edge to an active vertex therefore completes a directed route back to an ancestor. An edge to a done vertex does not make that argument. The one-bit `seen` state merges these two cases and cannot serve as this cycle test.

**Try the distinction.** What does a self-edge mean? Its target is the current vertex, which is active; it is immediately a directed cycle. What about the reverse parent edge in an undirected graph? That representation includes the edge used to arrive, so this directed-cycle test must not be reused as an undirected-cycle detector without accounting for that parent edge.

### Replace call frames with explicit resumable frames

Recursion can fail on a sufficiently deep graph because Python bounds call depth, as discussed in 1.2.5. To keep exact DFS entry and finish behavior with an explicit stack, each frame must remember where its neighbor loop should resume.

An **iterator** provides that resumable position. `iter(neighbors)` creates one; `next(iterator)` returns its next item and advances it. The two-argument form `next(iterator, marker)` returns `marker` after exhaustion. A fresh object used as the marker cannot be mistaken by identity for a graph label.

```python
neighbors = iter(graph["parse"])
assert next(neighbors) == "embed"
assert next(neighbors) == "audit"
end = object()
assert next(neighbors, end) is end
```

Store `(vertex, neighbor_iterator)` on the pending stack. Looking at `pending[-1]` examines the current frame without removing it. When a new neighbor is entered, push its frame; when its iterator is exhausted, mark it done and pop. The old frame then resumes with its next unexamined edge, exactly like the recursive call returning.

```text
active frame stack, bottom -> top
fetch -> parse -> embed -> index -> serve

serve exhausted: finish and pop serve
index resumes: finish after its remaining edges
...
parse resumes: enter audit; index is already done
```

Now add those state transitions to the same traversal. The boolean result reports whether a directed cycle was found in the region reachable from this start.

```python
def dfs(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    state = {start: "active"}
    discovery = [start]
    finished = []
    has_cycle = False
    end = object()
    pending = [(start, iter(graph[start]))]
    while pending:
        node, neighbors = pending[-1]
        neighbor = next(neighbors, end)
        if neighbor is end:
            pending.pop()
            state[node] = "done"
            finished.append(node)
        else:
            status = state.get(neighbor)
            if status is None:
                state[neighbor] = "active"
                discovery.append(neighbor)
                pending.append((neighbor, iter(graph[neighbor])))
            elif status == "active":
                has_cycle = True
    return discovery, finished, has_cycle


assert dfs(graph, "fetch") == (discovery, finished, False)
cyclic = dict(graph)
cyclic["index"] = ("serve", "parse")
assert dfs(cyclic, "fetch")[2]
assert dfs({"x": ("x",)}, "x")[2]
```

`state.get` returns `None` only for an undiscovered vertex because stored states are the strings `active` and `done`. A done neighbor needs no further action. Finding a cycle does not stop this function: recording discovery before descent still bounds the traversal, so it can return complete orders for the reachable region and a cycle flag together.

Do not replace this frame logic with “push every neighbor and later pop vertices” while promising the same finish behavior. Bulk-pushing and marking siblings can reserve a vertex before the deeper branch that would encounter it recursively. A stack-based walk may still find the reachable set, but recursive-equivalent exploration and active-ancestor cycle reasoning require preserving the suspended neighbor loops.

The cycle test also has a converse. If no edge targets an active vertex, every edge's target finishes before its source: a newly explored child finishes before returning, and a done target already finished. A directed cycle would require these finish times to decrease strictly all the way around a closed loop, which is impossible. Thus a reachable directed cycle cannot evade this test. This argument uses the precise DFS finish behavior developed above.

## Components: restart exploration where no previous search reached

A **connected component** of an undirected graph is a maximal group of vertices connected by paths. Maximal means no outside vertex can be added while preserving that property. A single isolated vertex is a component too; a component does not require an edge.

For this section, explicitly interpret the pipeline links as two-way connections. The resulting undirected network has one six-vertex component and the isolated `metrics` component. It is a connectivity model, not a prerequisite model:

```python
network = {
    "fetch": ("parse",),
    "parse": ("fetch", "embed", "audit"),
    "embed": ("parse", "index"),
    "audit": ("parse", "index"),
    "index": ("embed", "audit", "serve"),
    "serve": ("index",),
    "metrics": (),
}
```

Starting at `fetch` eventually marks six vertices. Scanning dictionary keys afterward skips each of those because it is already assigned. At `metrics`, a new search finds one vertex and no neighbors, completing the second group. We need a visited set shared across all these searches, not a fresh global search state for every key.

The component's membership is the result; recursive-equivalent finish order is irrelevant here. A simple stack-based reachability walk therefore suffices. Mark on push, as before, and add the same newly discovered vertex to its component set.

```python
def components(graph):
    seen = set()
    groups = []
    for start in graph:
        if start in seen:
            continue
        seen.add(start)
        group = {start}
        pending = [start]
        while pending:
            node = pending.pop()
            for neighbor in graph[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    group.add(neighbor)
                    pending.append(neighbor)
        groups.append(group)
    return groups


groups = components(network)
assert len(groups) == 2
assert groups[0] == {"fetch", "parse", "embed", "audit", "index", "serve"}
assert groups[1] == {"metrics"}
assert components({}) == []
```

After one walk finishes, every vertex reachable from its start has been included. In an undirected graph, an edge from that group to an excluded vertex would make the excluded vertex reachable, contradicting completion. The group is therefore a whole component. Repeating from unassigned vertices partitions the graph: each vertex belongs to exactly one returned set.

Group order follows the first unassigned key encountered in dictionary order. Within a group, a set promises no presentation order. If the user interface requires sorted labels, add that output transformation and its sorting cost explicitly rather than inferring an order from these sets.

**Small counterexample.** Apply this procedure to directed edges `a -> b` with no return edge. Starting at `a` groups both together; visiting `b` first in the outer loop could instead group `b` separately. That is not a stable definition of directed components. Ignoring direction gives **weak connectivity**; requiring reachability both ways gives **strong connectivity**. The function above promises ordinary undirected components and requires symmetric adjacency. It is not an implementation of strongly connected components.

## Topological sorting: release work only after every prerequisite

Return to the directed prerequisite interpretation. Both `embed` and `audit` must precede `index`. A BFS predecessor records one discovery route and intentionally discards alternative arrivals. That is useful for one shortest path, but inadequate for deciding whether all prerequisites are complete.

The difference becomes unavoidable if auditing needs another stage, `review`, before indexing:

```text
parse -> embed ---------> index
parse -> audit -> review -> index
```

Both lines refer to the same `parse` and `index` vertices. BFS can reach `index` through `embed` before expanding `review`. That is correct for shortest edge-count distance and wrong as evidence that indexing is ready to execute.

A **topological ordering** lists every vertex once with the source of each directed edge before its target. It exists exactly when there is no directed cycle. Such a graph is a **directed acyclic graph**, abbreviated DAG. We need an order satisfying every edge, including edges in regions unreachable from `fetch`.

### Count unmet incoming edges, then remove them systematically

A vertex's **indegree** is the number of incoming edges. In the original pipeline, `index` has indegree two, one from each required branch. `fetch` and `metrics` have indegree zero. Those can be emitted first because they have no preceding requirements.

Keep a queue of zero-indegree vertices. Emitting one vertex conceptually removes its outgoing edges from the remaining graph. Decrement each target's incoming count; enqueue a target only when that count becomes zero. Here “emit” is a step in constructing an order, not an actual execution of the task.

```text
initial ready: [fetch, metrics]

emit fetch   -> parse: 1 to 0; append parse
emit metrics -> no outgoing edge
emit parse   -> embed: 1 to 0; audit: 1 to 0
emit embed   -> index: 2 to 1; not ready
emit audit   -> index: 1 to 0; append index
emit index   -> serve: 1 to 0; append serve
emit serve   -> finished
```

The original graph stays unchanged; only local counts change. The critical step is the transition to zero, not merely seeing a neighbor for the first time. These partial Python statements belong inside the neighbor loop of the completed function below:

```text
indegree[neighbor] -= 1
if indegree[neighbor] == 0:
    ready.append(neighbor)
```

Compute initial counts by scanning every outgoing adjacency entry. Then apply those removals, accumulating the order. This zero-indegree procedure is commonly called Kahn's algorithm.

```python
def topological_order(graph):
    indegree = {node: 0 for node in graph}
    for neighbors in graph.values():
        for neighbor in neighbors:
            indegree[neighbor] += 1
    ready = deque(node for node in graph if indegree[node] == 0)
    order = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for neighbor in graph[node]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                ready.append(neighbor)
    if len(order) != len(graph):
        raise ValueError("directed cycle prevents a complete ordering")
    return order


assert topological_order(graph) == [
    "fetch", "metrics", "parse", "embed", "audit", "index", "serve"
]
assert topological_order({}) == []
try:
    topological_order(cyclic)
except ValueError:
    pass
else:
    raise AssertionError("a cyclic graph has no complete topological order")
```

A zero remaining count means every predecessor has already been emitted. Adding that vertex to the order therefore violates no edge constraint. Counts cannot skip prerequisites: every adjacency entry was counted once and is removed when its source is emitted. Repeated adjacency entries are counted and removed separately, so they do not strand a vertex or make it appear twice in the order.

If the queue becomes empty while some vertices remain, every remaining vertex has an incoming edge from another remaining vertex. Follow those predecessors backward. In a finite graph, one must repeat, proving a cycle. Conversely, a directed cycle cannot be the first to lose an incoming cycle edge, so its vertices cannot all be released. These two directions justify rejecting the incomplete result.

For `index -> parse`, emitting `fetch` removes only one incoming edge to `parse`; the other remains from `index`. The independent `metrics` can also be emitted, but the cycle blocks further progress. `serve` is blocked too, although it has no outgoing edge and is not itself on a cycle. Remaining blocked vertices are not automatically a list of cycle members. This function reports the existence of a cycle, not its exact participants or a repair.

Topological order need not be unique. The queue and input iteration order choose one valid ordering among independent vertices. Alphabetically choosing the next ready vertex would be another policy, typically requiring an ordered ready structure and additional cost. A complete DFS over all vertices can alternatively produce a DAG ordering by reversing finish order. Reversing a single start's finish list is insufficient when it omitted vertices such as `metrics`.

## Try it yourself: a cycle outside the search region

Copy the original directed pipeline and add a self-edge on `metrics`. Before running anything, predict the distance map from `fetch`, the cycle flag from `dfs(..., 'fetch')`, and the behavior of `topological_order`. Explain whether the answers contradict one another.

Then predict the DFS result starting at `metrics`. State precisely which scope each result describes, rather than using “the graph has a cycle” without a qualification.

### Solution and explanation

Neither BFS nor the DFS from `fetch` reaches `metrics`, so its new edge changes neither the distance map nor that DFS cycle flag. The whole-graph topological procedure must reject the graph. Starting DFS at `metrics` immediately encounters its own active vertex and reports a reachable cycle.

```python
disconnected_cycle = dict(graph)
disconnected_cycle["metrics"] = ("metrics",)
assert bfs(disconnected_cycle, "fetch")[0] == bfs(graph, "fetch")[0]
assert not dfs(disconnected_cycle, "fetch")[2]
assert dfs(disconnected_cycle, "metrics")[2]
try:
    topological_order(disconnected_cycle)
except ValueError:
    pass
else:
    raise AssertionError("whole-graph ordering must include disconnected cycles")
```

The algorithms answer different questions correctly. A whole-graph DFS cycle test would need to restart at each undiscovered vertex while retaining global state, just as component discovery restarts its searches. One clean source traversal cannot certify unrelated parts of the input.

## Deeper: validate the representation and state the operational limits

### Take a reusable checked snapshot when input comes from elsewhere

The algorithms have assumed every listed neighbor is also a vertex. A missing key is not automatically a leaf; it may be a misspelled stage or incomplete input. Likewise, ordinary component detection assumes reverse edges exist. Validate those requirements before relying on the results.

A snapshot can also convert neighbor lists to tuples so repeated traversals see a reusable sequence. This helper makes a new dictionary, checks referenced keys, and optionally checks undirected symmetry. It preserves neighbor order and duplicate entries. It assumes the documented dictionary/neighbor types and finite input; it does not implement a general schema validator.

```python
def checked_snapshot(graph, *, undirected=False):
    snapshot = {node: tuple(neighbors) for node, neighbors in graph.items()}
    for neighbors in snapshot.values():
        for neighbor in neighbors:
            if neighbor not in snapshot:
                raise ValueError("every neighbor must also be a graph key")
    if undirected:
        neighbor_sets = {node: set(neighbors) for node, neighbors in snapshot.items()}
        for node, neighbors in neighbor_sets.items():
            for neighbor in neighbors:
                if node not in neighbor_sets[neighbor]:
                    raise ValueError("undirected adjacency must be symmetric")
    return snapshot


assert checked_snapshot(graph) == graph
assert checked_snapshot(network, undirected=True) == network
for invalid, undirected in (({"a": ["missing"]}, False),
                            ({"a": ["b"], "b": []}, True)):
    try:
        checked_snapshot(invalid, undirected=undirected)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid graph representation must be rejected")
```

The `*` makes `undirected` a keyword-only argument, so the call states what the validation means. Temporary neighbor sets check the existence of reverse relationships without repeatedly scanning whole lists. Symmetry here concerns the relationship, not matching duplicate counts: multiple listings of the same neighbor do not create different component membership.

This copy does not make a concurrently changing input atomically consistent. The input must remain stable while the snapshot is constructed; synchronization or a storage-level snapshot is a separate requirement. It also retains labels by reference and does not authenticate their tenant or document scope.

### Python's standard topological interface uses the opposite map direction

`graphlib.TopologicalSorter` is a standard-library alternative to writing the ordering procedure. Its input maps a node to its **predecessors**, not to its outgoing successors as our adjacency lists do. For our `embed -> index` edge, `embed` belongs in the prerequisite collection for `index`.

Build that reversed representation explicitly before calling the library:

```python
from graphlib import TopologicalSorter

predecessors = {node: [] for node in graph}
for node, neighbors in graph.items():
    for neighbor in neighbors:
        predecessors[neighbor].append(node)
library_order = list(TopologicalSorter(predecessors).static_order())
position = {node: index for index, node in enumerate(library_order)}
assert set(library_order) == set(graph)
assert all(position[node] < position[neighbor]
           for node, neighbors in graph.items() for neighbor in neighbors)
```

`position` turns each returned label into its position so the assertion can check every original edge. We compare validity, not exact equality with our earlier order, because independent tasks can appear in different valid positions. Passing our outgoing map directly to this API reverses the dependency meaning. The library raises `CycleError` for a cycle; our teaching function uses `ValueError`, so callers must handle the selected interface's error contract.

For staged execution, the library also separates ready tasks from tasks marked done. A runtime should mark a prerequisite done according to its actual success policy, not merely because it was handed to a worker. Neither a static order nor an in-memory completion call establishes durable task success, retry safety, or exactly-once external effects. Those require application and storage guarantees beyond graph ordering.

### Costs and boundaries depend on what you actually traverse

Let `V` be the number of graph keys and `E` the number of stored adjacency entries. In an undirected representation, an ordinary two-way edge contributes two entries. For a source traversal, use `V_r` and `E_r` for the corresponding reachable counts. Naming the scope avoids claiming that one source search examines isolated regions.

| Operation | Expected time | Auxiliary space beyond output |
| --- | --- | --- |
| `bfs`, `shortest_path` | `O(V_r + E_r)` | `O(V_r)` |
| Recursive or frame-based DFS | `O(V_r + E_r)` | `O(V_r)` |
| Undirected components | `O(V + E)` | `O(V)` |
| Topological order | `O(V + E)` | `O(V)` |
| Checked snapshot | `O(V + E)` | Up to `O(V + E)` during symmetry checking |

Distance, predecessor, discovery, finish, component, and ordering outputs can retain storage proportional to the visited vertices. The snapshot itself retains `O(V + E)` output storage. If validation scans the whole graph before a source search, include that whole-graph preprocessing cost instead of reporting only reachable-region work. Empty inputs or absent-start checks require constant overhead.

Each traversal processes a vertex's adjacency once, while discovery membership prevents repeated expansion. Frame-based DFS retains one resumable frame per active vertex and a state entry per discovered vertex. The recursive version has the same visit count but may raise `RecursionError` on a sufficiently deep route; the frame-based version avoids depending on Python call depth. Keeping a visited set does not bound memory independently of graph size.

Adjacency lists suit graphs with relatively few edges. An **adjacency matrix** stores a slot for every ordered vertex pair, using `O(V**2)` storage even when most pairs have no edge. It can make individual edge lookup direct, but a traversal that scans a whole matrix row per vertex pays for those absent edges too. Representation costs are part of the algorithm, not a separate concern to ignore.

A live crawler or dependency service also pays for fetching neighbors, permissions, and version consistency. The functions here operate on a fixed in-memory graph; they do not measure network latency or coordinate updates across workers. Bound externally supplied graph size and discovery work according to the service's requirements. Reachability does not confer permission to traverse or disclose a vertex, and a failed topological check does not identify which dependency an operator is allowed to remove.

## Complete runnable reference

The following block collects the seven functions developed above. It is self-contained: copy it into `graphs.py` and run `python3 graphs.py` with assertions enabled. It validates the example representation once, then reuses it for separate graph questions. The earlier `TopologicalSorter` example is an alternative library interface, not a dependency of these functions.

```python
from collections import deque


def bfs(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    distance = {start: 0}
    parent = {start: start}
    pending = deque([start])
    while pending:
        node = pending.popleft()
        for neighbor in graph[node]:
            if neighbor not in distance:
                distance[neighbor] = distance[node] + 1
                parent[neighbor] = node
                pending.append(neighbor)
    return distance, parent


def shortest_path(graph, start, goal):
    if goal not in graph:
        raise ValueError("goal must be a graph vertex")
    distance, parent = bfs(graph, start)
    if goal not in distance:
        return None
    path = [goal]
    while path[-1] != start:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def dfs_recursive(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    seen = set()
    discovery = []
    finished = []

    def visit(node):
        seen.add(node)
        discovery.append(node)
        for neighbor in graph[node]:
            if neighbor not in seen:
                visit(neighbor)
        finished.append(node)

    visit(start)
    return discovery, finished


def dfs(graph, start):
    if start not in graph:
        raise ValueError("start must be a graph vertex")
    state = {start: "active"}
    discovery = [start]
    finished = []
    has_cycle = False
    end = object()
    pending = [(start, iter(graph[start]))]
    while pending:
        node, neighbors = pending[-1]
        neighbor = next(neighbors, end)
        if neighbor is end:
            pending.pop()
            state[node] = "done"
            finished.append(node)
        else:
            status = state.get(neighbor)
            if status is None:
                state[neighbor] = "active"
                discovery.append(neighbor)
                pending.append((neighbor, iter(graph[neighbor])))
            elif status == "active":
                has_cycle = True
    return discovery, finished, has_cycle


def components(graph):
    seen = set()
    groups = []
    for start in graph:
        if start in seen:
            continue
        seen.add(start)
        group = {start}
        pending = [start]
        while pending:
            node = pending.pop()
            for neighbor in graph[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    group.add(neighbor)
                    pending.append(neighbor)
        groups.append(group)
    return groups


def topological_order(graph):
    indegree = {node: 0 for node in graph}
    for neighbors in graph.values():
        for neighbor in neighbors:
            indegree[neighbor] += 1
    ready = deque(node for node in graph if indegree[node] == 0)
    order = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for neighbor in graph[node]:
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                ready.append(neighbor)
    if len(order) != len(graph):
        raise ValueError("directed cycle prevents a complete ordering")
    return order


def checked_snapshot(graph, *, undirected=False):
    snapshot = {node: tuple(neighbors) for node, neighbors in graph.items()}
    for neighbors in snapshot.values():
        for neighbor in neighbors:
            if neighbor not in snapshot:
                raise ValueError("every neighbor must also be a graph key")
    if undirected:
        neighbor_sets = {node: set(neighbors) for node, neighbors in snapshot.items()}
        for node, neighbors in neighbor_sets.items():
            for neighbor in neighbors:
                if node not in neighbor_sets[neighbor]:
                    raise ValueError("undirected adjacency must be symmetric")
    return snapshot


graph = checked_snapshot({
    "fetch": ("parse",),
    "parse": ("embed", "audit"),
    "embed": ("index",),
    "audit": ("index",),
    "index": ("serve",),
    "serve": (),
    "metrics": (),
})
assert shortest_path(graph, "fetch", "serve") == [
    "fetch", "parse", "embed", "index", "serve"
]
assert shortest_path(graph, "metrics", "serve") is None
assert dfs(graph, "fetch")[:2] == dfs_recursive(graph, "fetch")
assert not dfs(graph, "fetch")[2]
order = topological_order(graph)
position = {node: index for index, node in enumerate(order)}
assert set(order) == set(graph)
assert all(position[node] < position[neighbor]
           for node, neighbors in graph.items() for neighbor in neighbors)
network = checked_snapshot({"a": ("b",), "b": ("a",), "c": ()}, undirected=True)
assert components(network) == [{"a", "b"}, {"c"}]
assert topological_order({}) == []
```

## Closing thought

A graph algorithm's state should match the question: discovery prevents duplicate exploration, active frames reveal directed cycles, and unmet counts protect prerequisites. Before trusting an answer, name both its relationship model and its scope; a correct result for one reachable region is not automatically a guarantee about the whole system.

## Appendix: exhaustive and structural verification

Run this optional appendix after the complete reference block. It tests the implementation beyond the guided examples; none of the larger checks is required to follow the main explanation. A **test oracle** is an independent way to compute an expected answer. The oracles here deliberately use different mechanisms from the implementations under test.

Reachability is computed by repeatedly connecting known routes through each possible intermediate vertex. Distances are computed by a bounded number of whole-graph path-extension rounds, not a FIFO queue. Topological feasibility is checked by trying all vertex permutations on small inputs. Recursive and explicit-frame DFS must agree on discovery and finish order for the same neighbor order, while cycle flags are compared with nonempty self-reachability.

The directed cases include every three-vertex graph with self-edges allowed, plus every four-vertex graph without self-edges. Undirected cases cover every simple graph through five vertices; a simple graph here has no repeated edges or self-edges. Separate checks exercise self-edges, duplicates, malformed representations, and missing start vertices. The final 2,000-vertex chain uses iterative operations only.

```python
from graphlib import CycleError, TopologicalSorter
from itertools import permutations, product


def reachability_oracle(graph):
    reachable = {node: set(neighbors) for node, neighbors in graph.items()}
    for middle in graph:
        for node in graph:
            if middle in reachable[node]:
                reachable[node].update(reachable[middle])
    return reachable


def distance_oracle(graph, start):
    distance = {start: 0}
    for _ in range(len(graph) - 1):
        previous = dict(distance)
        for node, value in previous.items():
            for neighbor in graph[node]:
                distance[neighbor] = min(
                    distance.get(neighbor, len(graph) + 1), value + 1
                )
    return distance


def valid_order(graph, order):
    if len(order) != len(graph) or set(order) != set(graph):
        return False
    position = {node: index for index, node in enumerate(order)}
    return all(position[node] < position[neighbor]
               for node, neighbors in graph.items() for neighbor in neighbors)


def predecessor_map(graph):
    result = {node: [] for node in graph}
    for node, neighbors in graph.items():
        for neighbor in neighbors:
            result[neighbor].append(node)
    return result


directed_cases = 0
source_cases = 0
for size, include_self_edges in ((3, True), (4, False)):
    nodes = tuple(range(size))
    possible_edges = [(u, v) for u in nodes for v in nodes
                      if include_self_edges or u != v]
    possible_orders = list(permutations(nodes))
    for enabled in product((False, True), repeat=len(possible_edges)):
        raw = {node: [] for node in nodes}
        for present, (u, v) in zip(enabled, possible_edges):
            if present:
                raw[u].append(v)
        candidate = checked_snapshot(raw)
        before = dict(candidate)
        reachable = reachability_oracle(candidate)
        for start in nodes:
            expected = distance_oracle(candidate, start)
            distance, parent = bfs(candidate, start)
            assert distance == expected
            assert set(distance) == ({start} | reachable[start])
            assert set(parent) == set(distance)
            assert parent[start] == start
            for node in distance:
                if node != start:
                    assert node in candidate[parent[node]]
                    assert distance[node] == distance[parent[node]] + 1
            discovery, finished, cycle = dfs(candidate, start)
            assert (discovery, finished) == dfs_recursive(candidate, start)
            assert len(discovery) == len(set(discovery)) == len(expected)
            assert len(finished) == len(set(finished)) == len(expected)
            assert set(discovery) == set(finished) == set(expected)
            assert cycle == any(node in reachable[node] for node in expected)
            for goal in nodes:
                path = shortest_path(candidate, start, goal)
                if goal not in expected:
                    assert path is None
                else:
                    assert path[0] == start and path[-1] == goal
                    assert len(path) - 1 == expected[goal]
                    assert len(set(path)) == len(path)
                    assert all(v in candidate[u] for u, v in zip(path, path[1:]))
            source_cases += 1
        feasible = any(valid_order(candidate, order) for order in possible_orders)
        try:
            order = topological_order(candidate)
        except ValueError:
            assert not feasible
        else:
            assert feasible and valid_order(candidate, order)
        try:
            library = list(TopologicalSorter(predecessor_map(candidate)).static_order())
        except CycleError:
            assert not feasible
        else:
            assert feasible and valid_order(candidate, library)
        assert candidate == before
        directed_cases += 1
assert directed_cases == 4608
assert source_cases == 17920

undirected_cases = 0
for size in range(6):
    nodes = tuple(range(size))
    possible_edges = [(u, v) for u in nodes for v in nodes if u < v]
    for enabled in product((False, True), repeat=len(possible_edges)):
        raw = {node: [] for node in nodes}
        for present, (u, v) in zip(enabled, possible_edges):
            if present:
                raw[u].append(v)
                raw[v].append(u)
        candidate = checked_snapshot(raw, undirected=True)
        reachable = reachability_oracle(candidate)
        expected = {frozenset({node} | reachable[node]) for node in nodes}
        result = components(candidate)
        assert {frozenset(group) for group in result} == expected
        assert sum(len(group) for group in result) == size
        undirected_cases += 1
assert undirected_cases == 1100

assert topological_order({}) == []
assert components({}) == []
assert components(checked_snapshot({"x": ("x",), "y": ()}, undirected=True)) == [
    {"x"}, {"y"}
]
repeated = checked_snapshot({"a": ("b", "b"), "b": ()})
assert bfs(repeated, "a")[0] == {"a": 0, "b": 1}
assert dfs(repeated, "a")[2] is False
assert topological_order(repeated) == ["a", "b"]
for operation in (bfs, dfs, dfs_recursive):
    try:
        operation({"a": ()}, "missing")
    except ValueError:
        pass
    else:
        raise AssertionError("missing start must be rejected")
try:
    shortest_path({"a": ()}, "a", "missing")
except ValueError:
    pass
else:
    raise AssertionError("missing goal must be rejected")
for raw, undirected in (({"a": ("b",)}, False),
                        ({"a": ("b",), "b": ()}, True)):
    try:
        checked_snapshot(raw, undirected=undirected)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid representation must be rejected")

# Stable snapshots do not share mutable neighbor-list containers.
raw = {"a": ["b"], "b": []}
snapshot = checked_snapshot(raw)
raw["a"].clear()
assert snapshot["a"] == ("b",)

# Do not invoke the recursive baseline on this deep chain.
deep = checked_snapshot({node: (node + 1,) if node < 1999 else ()
                         for node in range(2000)})
assert bfs(deep, 0)[0][1999] == 1999
assert shortest_path(deep, 0, 1999) == list(range(2000))
assert dfs(deep, 0) == (list(range(2000)), list(range(1999, -1, -1)), False)
assert topological_order(deep) == list(range(2000))
```

These checks test correctness under the stated representation, not performance at production scale. Snapshot isolation here concerns copying neighbor containers after a stable read; the final mutation check is not evidence of atomic snapshots during concurrent writes. The recursive comparison is limited to small graphs, while the explicit-frame implementation is separately checked on a deep input without changing Python's recursion limit.

## Sources

- [MIT 6.006, Lecture 13: Breadth-First Search](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/1208e162775f6f5cedfbb9f2b694ede0_MIT6_006F11_lec13.pdf) — Fall 2011 notes, especially adjacency representations, levels, predecessor paths, and edge-count shortest-path guarantees.
- [MIT 6.006, Lecture 14: Depth-First Search and Topological Sorting](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/e59f8a55929028498953691891229a17_MIT6_006F11_lec14.pdf) — Fall 2011 notes supporting discovery/finish state, active-ancestor cycle detection, restarting traversals, and DAG ordering. The zero-indegree implementation in this lesson is derived separately from the prerequisite-count example.
- [Python 3.13: graphlib — Functionality to Operate with Graph-like Structures](https://docs.python.org/3.13/library/graphlib.html) — predecessor-map input, topological-order definition, `CycleError`, `static_order`, and the distinction between ready and completed work. Its linked implementation was also inspected at CPython v3.13.11.
- [Python 3.13: Built-in Functions, iter and next](https://docs.python.org/3.13/library/functions.html#iter) — resumable iteration, exhaustion defaults, and `object` used for the private end marker in explicit DFS frames.

Verification evidence: all 12 guided Python blocks passed in order on CPython 3.13.11 with assertions enabled. The complete reference passed independently in a fresh namespace, followed by the appendix: 4,608 directed graphs, 17,920 graph/start cases, 1,100 undirected graphs, and iterative operations on a 2,000-vertex chain. Checks covered distances and route witnesses, DFS discovery/finish equivalence, reachable-cycle flags, complete-order feasibility, component partitions, unchanged inputs, malformed references, duplicates, and snapshot-container isolation. Source documents, relative links, roadmap IDs, and ASCII diagram widths were checked. The README link was added without changing anchors or study checkbox states. No timing, memory, concurrency, or durable-execution benchmark is claimed; no unresolved factual verification gap was identified within the stated assumptions.

Verified on: 2026-12-08
