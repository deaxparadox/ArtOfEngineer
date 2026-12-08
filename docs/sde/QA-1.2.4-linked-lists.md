<a id="topic-1-2-4"></a>

# 1.2.4 Linked lists: reverse, cycle, merge

A programmer reverses a chain of jobs by redirecting each job's next reference. After the first assignment, the remaining jobs seem to disappear. Another routine merges two sorted chains and unexpectedly creates a loop. Neither failure comes from comparing the wrong values: both come from changing the relationships that make the data reachable.

Linked-list problems make those relationships explicit. A correct implementation must preserve access to unfinished work, distinguish node identity from stored value, and state whether it consumes or preserves its inputs. This lesson develops those obligations through reversal, cycle detection, and sorted merging.

**Scope:** only [study unit 1.2.4](README.md#topic-1-2-4). Prerequisites are [1.1.1 Time and space complexity](QA-1.1-foundations.md#topic-1-1-1), [1.1.3 Python list and deque representations](QA-1.1-foundations.md#topic-1-1-3), and [1.2.3 Pending work and invariants](QA-1.2.3-stacks-and-queues.md#topic-1-2-3). Python classes, attributes, loops, and functions are assumed; no later lesson on recursion is required. All job-processing examples are hypothetical.

**Setup:** CPython 3.13, standard library only. Copy the Python blocks in order into one file and run `python3 filename.py`, keeping assertions enabled. Core algorithms are iterative. Numeric examples use integer values and bounded-cost comparisons; reference reads, writes, and identity tests are counted as constant-time operations. Inputs must contain the `Node` objects defined below, with `next` referring to another such node or `None`. There must be no concurrent mutation during an operation. Auxiliary-space claims exclude existing input nodes and test-helper allocations.

## A chain is a structure of references, not a Python list

A **singly linked list** consists of nodes, each holding a value and a reference to the next node. The **head** is the reference from which traversal begins; the **tail** is the final node when the chain terminates. `None` marks an absent head or the end of a terminating chain. A reference to `head` is not a container holding a separate copy of the whole list.

```text
head -> A(value=1) -> B(value=2) -> C(value=3) -> None
```

The labels `A`, `B`, and `C` name node identities. Two separate nodes can both hold value `7` without being the same node. Python's `is` checks identity; `==` uses equality behavior, which classes can customize. Structural algorithms should compare node identity, so adding value-based equality later cannot turn repeated values into false evidence of a cycle.

```python
class Node:
    def __init__(self, value, next_node=None):
        self.value = value
        self.next = next_node


def chain(values):
    dummy = tail = Node(None)
    for value in values:
        tail.next = Node(value)
        tail = tail.next
    return dummy.next


def nodes_of(head):
    # Test helper: reject cycles rather than hang while inspecting output.
    result, seen = [], set()
    while head is not None:
        if head in seen:
            raise ValueError("inspection requires an acyclic chain")
        seen.add(head)
        result.append(head)
        head = head.next
    return result


def values_of(head):
    return [node.value for node in nodes_of(head)]


a, b = Node(7), Node(7)
assert a.value == b.value
assert a is not b
assert values_of(chain([1, 2, 3])) == [1, 2, 3]
assert chain([]) is None
```

The plain `Node` class does not override equality or hashing, so `nodes_of` can use a set to track node identities. It retains both a list and a set, using `O(n)` extra storage; it is a defensive inspection helper, not evidence that the core algorithms need that storage. `chain` builds fresh nodes from a finite iterable using a temporary **dummy node**, an extra node whose value is not part of the result and whose successor identifies the first real node.

The representation trades indexed access for explicit links. Reaching position `i` requires following `i` references and takes `O(i)` time. Given a known node, insertion immediately after it changes a constant number of references. Deleting a node usually requires its predecessor so that the predecessor can bypass it; merely holding the node is not enough to remove an arbitrary tail node. A **doubly linked list** additionally stores a previous-node reference, changing those update options but also adding storage and consistency requirements.

Python's built-in `list` is an array of references, not this chain. A deque is usually the better Python tool for ordinary endpoint queues, as established in 1.1.3. A custom chain is useful when its node identities and link operations are part of the requirement. Following object references and allocating a Python object per node have costs; this lesson establishes operation counts, not a measured speed advantage over built-in containers.

## Reverse: keep access to the suffix before changing its link

For an acyclic input chain, maintain two regions: a prefix already reversed and a suffix not yet processed. `previous` refers to the reversed prefix's head, and `current` to the first untouched node. Initially the prefix is empty and the suffix is the entire input.

At each step, save `current.next`, redirect that link toward `previous`, then advance both references. Saving the old successor comes first because the redirected link no longer leads to the untouched suffix.

```text
before:
previous -> B -> A -> None
current  -> C -> D -> None

save D; set C.next to B; advance:
previous -> C -> B -> A -> None
current  -> D -> None
```

The invariant is that the two regions contain every original node exactly once, and the processed region is in reverse original order. Each step moves one node from the suffix to the prefix without losing the rest. When the suffix is empty, the reversed prefix contains the whole result.

```python
def reverse(head):
    previous = None
    current = head
    while current is not None:
        following = current.next
        current.next = previous
        previous = current
        current = following
    return previous


assert reverse(None) is None
single = Node(9)
assert reverse(single) is single
assert single.next is None

head = chain([1, 2, 3])
original_head = head
new_head = reverse(head)
assert values_of(new_head) == [3, 2, 1]
assert original_head.next is None
assert head is original_head  # rebinding inside reverse did not rebind head
assert reverse(new_head) is original_head
assert values_of(original_head) == [1, 2, 3]
```

Reversal takes `O(n)` time and `O(1)` auxiliary space for `n` nodes. It allocates no replacement nodes and does not modify payload values. The returned head must be retained: a caller normally writes `head = reverse(head)`. Python reassignments to the function's local variables do not rebind the caller's variable; assignments to shared node attributes do change the underlying objects.

An **alias** is another reference to the same object. After reversal, an alias to the old head now refers to the tail, and an alias into the middle sees changed successors. Reversal is therefore an in-place structural mutation, not a harmless new view of the same order. If another owner needs the old chain intact, copy nodes or choose a different ownership model before changing links.

The function requires a terminating acyclic chain. It does not validate that condition, and its contract provides no correct reversal result for cyclic input. Repeatedly following `next` until `None` is a valid stopping rule only when termination is an established property. We need a separate way to investigate that property.

## Cycles: repeated nodes, not repeated values

A **cycle** occurs when following successors returns to an already visited node. There may be an ordinary prefix before the cycle, so watching only for a return to the head is insufficient. If a reachable chain has a cycle, call its first cyclic node the **entry**. Let `mu` be the number of links from the head to the entry and `lam` the number of nodes in the cycle.

```text
head -> A -> B -> C -> D
             ^         |
             +---------+

entry B; prefix length mu=1; cycle length lam=3
```

An identity set can detect the first repeated node in expected `O(n)` time with `O(n)` storage; that is the strategy used by the inspection helper. Floyd's tortoise-and-hare algorithm replaces that history with two traversals. Start `slow` and `fast` at the head, advance slow by one link and fast by two, then test whether they are the same node. Test after moving: they started at the same node even when the chain is not cyclic.

If the chain terminates, fast eventually reaches `None` or a node whose successor is `None`. The guard checks both cases before reading `fast.next.next`. If a cycle exists, fast is already in it by the time slow enters. Within the cycle, fast gains one position relative to slow per iteration. Modulo `lam`, every relative offset reaches zero within at most `lam` iterations, so the two references must meet. Here **modulo** means taking the remainder after division, which models positions wrapping around a ring.

The meeting node need not be the entry. In the diagram, their positions after successive iterations are `(B, C)`, `(C, B)`, and `(D, D)`. They meet at `D`, while entry is `B`.

### Recover the entry after the meeting

Suppose the meeting occurs after `t` slow steps. Fast has taken `2*t` steps, and both are at the same cycle position, so their step difference `t` is a multiple of `lam`. Put one reference back at the head and leave the other at the meeting node. Advance both by one link until they meet.

After `mu` steps the first reference reaches the entry. The meeting reference's initial offset from the entry is `(t - mu) modulo lam`; after another `mu` steps it is at `t modulo lam`, which is zero. They therefore meet at the entry. Before that point, the first reference is still in the noncyclic prefix and cannot equal a node in the cycle. If `mu` is zero, the meeting is already at the entry and no second-phase movement is needed.

```python
def cycle_entry(head):
    slow = fast = head
    while fast is not None and fast.next is not None:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            seeker = head
            while seeker is not slow:
                seeker = seeker.next
                slow = slow.next
            return seeker
    return None


def has_cycle(head):
    return cycle_entry(head) is not None


assert cycle_entry(None) is None
assert not has_cycle(chain([7, 7, 7]))
self_loop = Node(7)
self_loop.next = self_loop
assert cycle_entry(self_loop) is self_loop

nodes = [Node(value) for value in (1, 2, 3, 4)]
for left, right in zip(nodes, nodes[1:]):
    left.next = right
nodes[-1].next = nodes[1]
assert cycle_entry(nodes[0]) is nodes[1]
assert has_cycle(nodes[0])
assert nodes[-1].next is nodes[1]  # detection did not modify links
```

Detection and entry recovery take `O(mu + lam)` time and `O(1)` auxiliary space for a cyclic reachable chain; acyclic input takes `O(n)` time and the same auxiliary space. The boolean wrapper computes the entry even when existence alone would suffice, but preserves those bounds. Malformed successor types and simultaneous link changes are outside the contract.

A slow traversal cannot encounter the end before the faster traversal on the same stable terminating chain, which is why the loop guard need not separately test `slow.next`. The exact movement rates matter to the entry proof: do not change fast from two steps to some other speed and assume the same second phase remains justified.

A cycle can be intentional, for example in a circular structure that has a different stopping convention. Detecting one does not automatically authorize breaking it. For a structure whose invariant requires a `None` terminator, detection can justify rejecting input or performing a deliberately defined repair after ownership has been established.

## Merge: select the smallest remaining head without copying nodes

Two terminating chains are sorted in nondecreasing value order. Their smallest remaining values must be at their current heads. Select the smaller head, append that node to the result, and advance only the selected input. If one input becomes empty, the other remainder is already sorted and can be attached directly.

A dummy node gives the result a tail reference even before its first real node is selected. Its payload never participates in comparisons. The result prefix through `tail` is sorted, contains exactly the nodes selected so far, and precedes the still-unconsumed portions. Selecting their smallest head preserves that invariant. Each loop iteration consumes one input node, so finite inputs eventually reach the remainder-attachment case.

```text
left:   1 -> 3 -> None
right:  1 -> 2 -> 4 -> None

select: left 1, right 1, right 2, left 3
attach: remaining right 4
result: 1 -> 1 -> 2 -> 3 -> 4 -> None
```

Choose the left node on equal values. This preserves the order within each input and places left-side equal-valued nodes before right-side equal-valued nodes. That tie policy is the merge's **stability** contract, analogous to the stable sorting behavior taught in [1.1.5](QA-1.1-foundations.md#topic-1-1-5).

```python
def merge(left, right):
    dummy = tail = Node(None)
    while left is not None and right is not None:
        if left.value <= right.value:
            tail.next = left
            left = left.next
        else:
            tail.next = right
            right = right.next
        tail = tail.next
    tail.next = left if left is not None else right
    return dummy.next


left = chain([1, 3])
right = chain([1, 2, 4])
left_first, right_first = left, right
merged = merge(left, right)
assert values_of(merged) == [1, 1, 2, 3, 4]
assert merged is left_first
assert merged.next is right_first
assert merge(None, None) is None
single_chain = chain([2, 4])
assert merge(None, single_chain) is single_chain
```

For input lengths `m` and `n`, merging takes `O(m+n)` time and `O(1)` auxiliary space, including the dummy node. The returned structure reuses all input nodes; no `O(m+n)` replacement-node allocation is needed. This does not mean zero output size: the result still contains `m+n` existing nodes. The input chains are consumed structurally, and aliases to their nodes observe the rewritten links.

The function requires sorted, acyclic, **disjoint** inputs, meaning no node is reachable from both heads. Equal values do not violate disjointness; shared node objects do. If both references eventually identify the same node, the basic merge can append that node after itself and create a cycle. Passing the same nonempty chain twice is the simplest instance. This is a precondition failure, not a duplicate-value case to fix with `<=` versus `<`.

### Check structural preconditions before mutating

For finite acyclic singly linked chains, sharing any node means sharing the entire suffix after that node, including the final tail. Conversely, having the same non-`None` tail proves the inputs share a node. This gives an `O(1)`-space overlap check once acyclicity has been established. Two empty chains both have no tail and must not be rejected as overlapping.

The wrapper below checks cycle absence and ordering, finds both tails, then rejects overlap. All validation occurs before calling the mutating merge. It still assumes well-typed nodes and integer payloads; it is not a validator for arbitrary Python objects.

```python
def checked_merge(left, right):
    def checked_tail(head):
        if cycle_entry(head) is not None:
            raise ValueError("merge requires acyclic inputs")
        tail = None
        while head is not None:
            if head.next is not None and head.value > head.next.value:
                raise ValueError("merge requires nondecreasing input values")
            tail = head
            head = head.next
        return tail

    left_tail = checked_tail(left)
    right_tail = checked_tail(right)
    if left_tail is not None and left_tail is right_tail:
        raise ValueError("merge inputs must not share nodes")
    return merge(left, right)


assert values_of(checked_merge(chain([1, 3]), chain([2, 4]))) == [1, 2, 3, 4]
assert checked_merge(None, None) is None

shared = chain([3, 5])
left, right = Node(1, shared), Node(2, shared)
before = (left.next, right.next, shared.next)
try:
    checked_merge(left, right)
except ValueError:
    pass
else:
    raise AssertionError("shared suffix must be rejected")
assert left.next is before[0]
assert right.next is before[1]
assert shared.next is before[2]

cyclic = Node(1)
cyclic.next = cyclic
for invalid in (chain([2, 1]), cyclic):
    try:
        checked_merge(invalid, None)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid structure must fail before merge")
```

The extra passes preserve `O(m+n)` time and `O(1)` auxiliary space under the stated assumptions. The trade-off is more traversal work in exchange for detecting structural errors before mutation. In a tightly controlled internal routine whose caller already guarantees these invariants, the unchecked core may be sufficient; at a boundary accepting unfamiliar chains, the validation can make failure behavior much easier to investigate.

A preflight check cannot protect against another thread rewiring nodes afterward. A caller needs exclusive mutation rights or an appropriate synchronization design over the whole operation, not merely individual assignments. Likewise, these in-memory routines provide no rollback record if the process stops during mutation. If separate consumers must retain separate chains, build fresh nodes instead of transferring ownership silently. Copying node objects is also distinct from deeply copying any mutable payload objects they reference.

## Try it yourself: remove an accidental cycle without dropping nodes

A chain is required to terminate, but a bug has linked its final reachable node back into an earlier one. Write `remove_cycle(head)` so that it returns whether a cycle was removed, retains the same head, and preserves every distinct reachable node in its original traversal order. Use `O(1)` auxiliary space. Assume you have exclusive permission to repair these links.

Before reading the solution, explain why setting the entry node's `next` to `None` is wrong for the earlier `A -> B -> C -> D -> B` example. Which reference should change instead? Include an empty chain, a self-loop, and a cycle beginning at the head in your reasoning.

### Solution and reasoning

Find the entry with `cycle_entry`. If no entry exists, return `False` without mutation. Otherwise traverse around the ring until finding the node whose successor is the entry, then set that final ring link to `None`. Cutting at `B.next` would discard `C` and `D` from the head's reachable chain; cutting `D.next` preserves all four nodes.

```python
def remove_cycle(head):
    entry = cycle_entry(head)
    if entry is None:
        return False
    last = entry
    while last.next is not entry:
        last = last.next
    last.next = None
    return True


assert not remove_cycle(None)
head = chain([1, 2, 3, 4])
original_nodes = nodes_of(head)
original_nodes[-1].next = original_nodes[1]
assert remove_cycle(head)
assert values_of(head) == [1, 2, 3, 4]
assert all(a is b for a, b in zip(nodes_of(head), original_nodes))
assert not remove_cycle(head)
self_loop = Node(9)
self_loop.next = self_loop
assert remove_cycle(self_loop)
assert self_loop.next is None
```

Finding the ring's last node costs `O(lam)` after entry recovery, so total time stays `O(mu + lam)` and auxiliary space stays `O(1)`. Only one `next` field changes. This is a repair for the exercise's terminating-chain requirement, not a generic operation to run on intentionally circular data structures. It does not restore a former ordering or lost nodes that are already unreachable; that information would require separate evidence.

## Verify links and identities, not just printed values

Values alone cannot prove structural correctness. A routine might return copied nodes, omit one of several equal-valued nodes, break stability, or leave a cycle after a correct-looking prefix. The checks below retain the original node references and inspect the full terminating result. The cycle oracle records identities until the first repeat; it does not use Floyd's movement rules.

```python
from itertools import combinations_with_replacement, product

# Reversal: every node survives, in reverse identity order.
for length in range(7):
    for values in product((-1, 0, 1), repeat=length):
        head = chain(values)
        before = nodes_of(head)
        original_next = [node.next for node in before]
        reversed_head = reverse(head)
        after = nodes_of(reversed_head)
        assert len(after) == len(before)
        assert all(a is b for a, b in zip(after, reversed(before)))
        assert values_of(reversed_head) == list(reversed(values))
        restored = reverse(reversed_head)
        assert restored is head
        assert all(node.next is old for node, old in zip(before, original_next))

# Merge: compare with a stable sort of the original node references.
sequences = [
    values
    for length in range(5)
    for values in combinations_with_replacement((-1, 0, 1), length)
]
for left_values in sequences:
    for right_values in sequences:
        left, right = chain(left_values), chain(right_values)
        originals = nodes_of(left) + nodes_of(right)
        expected = sorted(originals, key=lambda node: node.value)
        result = checked_merge(left, right)
        actual = nodes_of(result)
        assert len(actual) == len(expected)
        assert all(a is b for a, b in zip(actual, expected))
        assert values_of(result) == sorted(left_values + right_values)

# Every successor assignment on up to four nodes, from every start.
for size in range(5):
    for links in product(range(-1, size), repeat=size):
        for start in range(-1, size):
            nodes = [Node(7) for _ in range(size)]
            for node, target in zip(nodes, links):
                node.next = None if target == -1 else nodes[target]
            head = None if start == -1 else nodes[start]
            unique_order, seen = [], set()
            current = head
            while current is not None and current not in seen:
                seen.add(current)
                unique_order.append(current)
                current = current.next
            expected_entry = current
            before = [node.next for node in nodes]
            assert cycle_entry(head) is expected_entry
            assert has_cycle(head) == (expected_entry is not None)
            assert all(node.next is old for node, old in zip(nodes, before))
            assert remove_cycle(head) == (expected_entry is not None)
            actual = nodes_of(head)
            assert len(actual) == len(unique_order)
            assert all(a is b for a, b in zip(actual, unique_order))
            assert cycle_entry(head) is None

# Same-chain aliasing is rejected without changing any successor.
head = chain([1, 1, 2])
originals = nodes_of(head)
before = [node.next for node in originals]
try:
    checked_merge(head, head)
except ValueError:
    pass
else:
    raise AssertionError("same nonempty chain cannot be merged with itself")
assert all(node.next is old for node, old in zip(originals, before))
```

The reversal cases include empty chains and duplicate values. Merge cases check input-side tie stability through identity, not just sorted output. Enumerating successor assignments covers acyclic chains, self-loops, rings, noncyclic prefixes, and nodes unreachable from a selected head. All values in those cycle cases deliberately equal `7`, so value comparisons cannot stand in for identity. These finite checks complement the invariants and cycle proof; helper storage is not included in the core algorithms' constant-space claims.

## Closing thought

A linked structure is correct only when the right objects remain connected in the right order. Preserve the next reference before rewriting it, compare identities when structure is the question, and treat ownership as part of the algorithm's contract.

## Sources

- [Open Data Structures: 3.1 SLList — A Singly-Linked List](https://opendatastructures.org/ods-python/3_1_SLList_Singly_Linked_Li.html) — node/value/next representation, head and tail bookkeeping, and the scope of constant-time endpoint updates.
- [Python 3.13 Language Reference: Identity Comparisons](https://docs.python.org/3.13/reference/expressions.html#is-not) — `is` and `is not` compare object identity, distinct from customizable equality; the same chapter describes names evaluating to their bound objects.
- [Carnegie Mellon 15-122: Lecture 10, Linked Lists](https://www.cs.cmu.edu/~15122-archive/s26/handouts/lectures/10-linkedlist.pdf) — Spring 2026 notes, especially section 3 on circularity, supporting guarded fast/slow traversal and structural invariants. Entry recovery and repair are derived explicitly in this lesson.
- [Stanford CS106B: Section 6, Pointers and Linked Lists](https://web.stanford.edu/class/archive/cs/cs106b/cs106b.1218/section/section6/) — Summer 2021 archived exercises, especially Recursive Merge and pointer tracing, supporting node-reusing sorted merge and the distinction between rebinding a local reference and mutating a shared node. The Python implementation here is iterative and uses a dummy node.

Verification evidence: all seven Python blocks were executed in order with assertions enabled on CPython 3.13.11. They passed, including 1,093 reversal cases, 1,225 sorted-merge cases, and 3,413 successor-layout/start combinations for cycle detection, entry recovery, and repair. Checks verified node identity order, merge stability, preservation of links during detection and rejected shared-input validation, and repair without lost reachable nodes. Relative links, roadmap ID, ASCII diagram widths, and all four source documents were checked. No concurrency, timing, or memory benchmark is claimed; no unresolved factual verification gap was identified within the stated scope.

Verified on: 2026-12-08
