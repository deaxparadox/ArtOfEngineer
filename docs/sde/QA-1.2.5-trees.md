<a id="topic-1-2-5"></a>

# 1.2.5 Trees: DFS/BFS, BST operations, depth/diameter

You know how to follow a chain: process one node, then move to its successor. Now a node has two children. If you follow the left child, how will you remember to return for the right one? If you want every node at the current distance before going deeper, which child should you process next?

Branching makes the order of unfinished work part of the solution. We will build one small tree, walk through it in different orders, add an ordering rule that makes search selective, and then ask its branches to explain the tree's shape. The same nodes will make each new decision visible.

**Scope:** only [study unit 1.2.5](README.md#topic-1-2-5). Prerequisites are [1.2.4 Nodes, references, and mutation](QA-1.2.4-linked-lists.md#topic-1-2-4), [1.2.3 Stacks and queues](QA-1.2.3-stacks-and-queues.md#topic-1-2-3), and [1.1.1 Complexity](QA-1.1-foundations.md#topic-1-1-1). Basic Python functions, classes, loops, and tuple unpacking are assumed. Recursion is introduced here before use; the later backtracking lesson is not a prerequisite. The operational scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only. The guided Python blocks build on preceding blocks; run them in order with assertions enabled. A separate **Complete runnable reference** section later collects the implementations into one self-contained block. The optional verification appendix runs after that reference. Keys are integers; reference operations and key comparisons are treated as constant-time under [1.1.1's cost model](QA-1.1-foundations.md#topic-1-1-1).

## Start with one branch, then add the second

A **rooted tree** has one starting node, its root. Each non-root node has exactly one parent, and repeatedly moving from parent to child never returns to a previous node. A node without children is a **leaf**. A **binary tree** permits at most two children per node, named `left` and `right`; either can be absent. Those names identify positions, not value comparisons yet.

The node extends the linked-list representation from 1.2.4 by replacing one successor with two possible children. The default `None` means a child is absent.

```python
class Node:
    def __init__(self, key, left=None, right=None):
        self.key = key
        self.left = left
        self.right = right


root = Node(8)
root.left = Node(3)
root.right = Node(12)
assert root.left.key == 3
assert root.right.key == 12
```

`root` refers to the node holding `8`. Evaluating `root.left` follows one link to the node holding `3`; it does not copy that node. We can now attach four leaves to those existing children:

```python
root.left.left = Node(1)
root.left.right = Node(6)
root.right.left = Node(10)
root.right.right = Node(14)
assert root.left.right.key == 6
```

The resulting tree will be our main example:

```text
          8
        /   \
       3     12
      / \   /  \
     1   6 10  14
```

A node's **subtree** consists of that node and every node reachable below it. The subtree rooted at `3` contains `3`, `1`, and `6`. An **ancestor** lies on the route from the root to a node; `8` and `3` are ancestors of `6`. A **path** follows adjacent links; for shape questions we may follow them upward or downward, even though this representation stores only downward references.

All algorithms below assume an actual finite tree: no cycles, and exactly one child reference leading to each non-root object. This also excludes putting the same object in both child fields of one parent. Shared nodes form a more general graph, for which counting subtrees and revisiting nodes have different meanings. The code does not validate that structural precondition automatically. The `Node` class stores no parent links or cached sizes, so later updates have no hidden metadata to repair.

**Small check.** If both `root.left` and `root.right` refer to the same `Node(3)` object, have you built a valid tree with two equal keys? No. You have made one object reachable through two parent links. Two separate objects can hold equal keys in a binary tree, but one shared object violates the representation's unique-parent requirement. The stricter search-tree key rule comes later.

## Depth-first traversal: remember the branch you postponed

An obvious workable traversal follows one child at a time. Starting at `8`, go left to `3`, then left to `1`. At `1`, there is nowhere farther to go, but work remains at `6` and in the subtree rooted at `12`. A stack can retain those postponed roots.

To visit each node before its children, process the node immediately, then arrange to explore left before right. Because a stack removes the latest item first, push the right child first and the left child second. The last push becomes the next visit.

```text
stack, bottom -> top     visit next
[8]                     8; then push 12, then 3
[12, 3]                 3; then push 6, then 1
[12, 6, 1]              1
[12, 6]                 6
[12]                    12; then push 14, then 10
[14, 10]                10
[14]                    14
[]                      stop
```

The expected output is `[8, 3, 1, 6, 12, 10, 14]`. This is **depth-first search**, or DFS: explore a branch before completing its postponed siblings. Visiting the parent before its children is called **preorder**.

The following core statements express one step. This is a partial Python fragment shown as text, not a standalone program; the guards and loop follow next.

```text
node = pending.pop()
result.append(node.key)
pending.append(node.right)  # only when this child exists
pending.append(node.left)   # only when this child exists
```

`node` is the root of the next unfinished subtree. `result` records visits; `pending` holds roots whose subtrees still require work. We must not push `None`, and an absent root should produce an empty result. Adding those decisions gives the runnable function:

```python
def preorder(root):
    if root is None:
        return []
    pending = [root]
    result = []
    while pending:
        node = pending.pop()
        result.append(node.key)
        if node.right is not None:
            pending.append(node.right)
        if node.left is not None:
            pending.append(node.left)
    return result


assert preorder(root) == [8, 3, 1, 6, 12, 10, 14]
assert preorder(None) == []
```

Why does this visit every node once? Each non-root node is pushed when its unique parent is processed, and no other parent can push it. Its subtree eventually reaches the stack top and is expanded. Since the tree is finite, processing all pushed nodes terminates with no unfinished subtree. The stack's ordering gives the left-first visit order we traced.

**Try one change.** Predict the result if the two child-push blocks are swapped. The answer is `[8, 12, 14, 10, 3, 6, 1]`: right is now pushed last and explored first. It is still a traversal, but it no longer satisfies the specified left-before-right order. Container choice alone does not define traversal order; push order matters too.

### Recursion stores the return journey for you

A function can also remember postponed work through unfinished function calls. **Recursion** means a function calls itself on a smaller version of the problem. For a tree, the smaller problems are the two child subtrees. An absent node is the **base case**, where there is no further work and the call returns immediately.

Consider this small runnable visitor. It depends only on `Node` and the already-built `root`; it passes one shared output list to all calls rather than copying subtree result lists.

```python
def collect_preorder(node, output):
    if node is None:
        return
    output.append(node.key)
    collect_preorder(node.left, output)
    collect_preorder(node.right, output)


visits = []
collect_preorder(root, visits)
assert visits == preorder(root)
```

The call on `8` records `8`, then calls on `3`. The call on `3` records `3`, then calls on `1`. After `1` records its key, its two absent-child calls return immediately. Control returns to the unfinished call on `3`, which still has its right-child call on `6` to perform. Only after the entire `3` call finishes does the original `8` call proceed to `12`.

A **call frame** holds the local state and return position of an unfinished call. Those frames form the call stack, carrying the postponed work that the explicit `pending` list held earlier. Neither approach avoids remembering the return journey; one makes it explicit and the other asks the runtime to store it.

## Breadth-first traversal: finish one level before the next

Now change the requirement: return nodes grouped by their distance from the root. The expected output for the same tree is `[[8], [3, 12], [1, 6, 10, 14]]`. Going down the left branch first no longer matches the requested grouping.

Use a FIFO queue as in [1.2.3](QA-1.2.3-stacks-and-queues.md#topic-1-2-3). Processing `8` enqueues `3` then `12`. Processing `3` appends `1` and `6` behind the still-pending `12`; processing `12` appends `10` and `14`. Thus both parents are processed before any of their children.

```text
queue, front -> back    current level
[8]                    [8]
[3, 12]                [3, 12]
[1, 6, 10, 14]         [1, 6, 10, 14]
[]                     stop
```

To form one output row, capture the queue's size before processing that row. Exactly those many nodes belong to the current level. Newly appended children must wait for the next row. Python evaluates `range(len(pending))` when the `for` loop begins, so this loop count does not grow as children are appended.

```python
from collections import deque


def levels(root):
    if root is None:
        return []
    pending = deque([root])
    result = []
    while pending:
        row = []
        for _ in range(len(pending)):
            node = pending.popleft()
            row.append(node.key)
            if node.left is not None:
                pending.append(node.left)
            if node.right is not None:
                pending.append(node.right)
        result.append(row)
    return result


assert levels(root) == [[8], [3, 12], [1, 6, 10, 14]]
assert levels(Node(5)) == [[5]]
assert levels(None) == []
```

The underscore variable `_` signals that only the repetition count matters, not the current loop number. Appending `row` after processing the saved count separates this level from the next. Unlike a general graph search, this valid-tree traversal does not need a discovery set because no node has two routes from the root.

**Small check.** If you drain the queue with an inner `while pending` instead of processing its saved size, the first row consumes newly appended children too. The result becomes one long row, `[8, 3, 12, 1, 6, 10, 14]`, rather than three levels. It can still visit each node once while answering the wrong output question.

## Binary search trees: add an ordering rule before skipping branches

So far, the algorithms would traverse the same shape even if every key were `7`. To find an arbitrary key in such a tree, a full traversal is a valid baseline and can require examining every node. We can avoid that work only after imposing additional information on where values are allowed to be.

A **binary search tree**, or BST, requires every key in a node's left subtree to be smaller than that node's key and every key in its right subtree to be larger. This lesson stores distinct keys: inserting an existing key leaves the tree unchanged. Other duplicate policies are possible, but would change the ordering and update rules.

Our seven-node example satisfies the BST rule. To search for `6`, compare with `8`: `6 < 8`, so no key in the right subtree can match. Move to `3`. Now `6 > 3`, so move right and find `6`. Searching for `5` follows `8 -> 3 -> 6 -> None`; that last missing left child proves the key is absent under the ordering rule.

```python
def bst_find(root, key):
    current = root
    while current is not None:
        if key == current.key:
            return current
        if key < current.key:
            current = current.left
        else:
            current = current.right
    return None


assert bst_find(root, 6) is root.left.right
assert bst_find(root, 5) is None
```

The return value is the matching node object, not a copy of its key. After each unsuccessful comparison, a possible match can exist only in the chosen child subtree. Repeating until a match or an absent child therefore makes a selective search correct. Running the same code on an unordered binary tree has no such guarantee.

### Inorder: let left, node, right reveal the sorted sequence

For a BST, visiting the entire left subtree before the node, then the right subtree, produces sorted keys. This order is called **inorder**. On our example, the three-node subtree at `3` contributes `[1, 3, 6]`; then visit `8`; then the subtree at `12` contributes `[10, 12, 14]`.

A stack can remember nodes whose left subtree is still being explored. First push `8`, then `3`, then `1`. The next left reference is `None`, so pop `1` and visit it. Its right child is absent; pop `3`, visit it, then start following the left side of its right subtree at `6`. Eventually the retained `8` is ready to visit.

```text
action                  stack, bottom -> top    output
follow left edges       [8, 3, 1]                []
pop and visit 1         [8, 3]                   [1]
pop and visit 3         [8]                      [1, 3]
enter right subtree 6   [8, 6]                   [1, 3]
pop and visit 6         [8]                      [1, 3, 6]
pop and visit 8         []                       [1, 3, 6, 8]
```

The loop has two kinds of unfinished work: a `current` subtree to descend into and ancestors retained on `pending`. Continue while either exists.

```python
def inorder(root):
    current = root
    pending = []
    result = []
    while current is not None or pending:
        while current is not None:
            pending.append(current)
            current = current.left
        current = pending.pop()
        result.append(current.key)
        current = current.right
    return result


assert inorder(root) == [1, 3, 6, 8, 10, 12, 14]
assert inorder(None) == []
```

After the inner loop reaches an absent child, the top node has no unvisited left subtree, so visiting it is safe. Moving to its right child then schedules exactly the next region in left-node-right order. Inorder is defined for any binary tree; it is sorted only when the BST ordering invariant holds.

### Insert: search until the missing child becomes the attachment point

Insert key `4` into the same BST. Search takes `8 -> 3 -> 6 -> None`, because `4 < 8`, `4 > 3`, and `4 < 6`. The missing position is the left child of `6`. Every choice along that route records a constraint on the new key: it must lie between `3` and `6`, and therefore also below `8`. Attaching `4` there respects all ancestors, not just its immediate parent.

```text
before: subtree at 6     after inserting 4
        6                       6
       /                       /
     None                     4
```

We can reuse search's comparison decisions, but when the chosen child is absent, assign it a new node instead of returning a failed search. If the whole tree is absent, the new node becomes the root.

```python
def bst_insert(root, key):
    if root is None:
        return Node(key)
    current = root
    while True:
        if key == current.key:
            return root
        if key < current.key:
            if current.left is None:
                current.left = Node(key)
                return root
            current = current.left
        else:
            if current.right is None:
                current.right = Node(key)
                return root
            current = current.right


root = bst_insert(root, 4)
assert root.left.right.left.key == 4
assert inorder(root) == [1, 3, 4, 6, 8, 10, 12, 14]
old_six = bst_find(root, 6)
root = bst_insert(root, 6)
assert bst_find(root, 6) is old_six
assert len(inorder(root)) == 8
```

`while True` means the loop itself has no condition; each path ends by finding the key or attaching a new node and returning. Finite tree structure ensures continued descent eventually reaches one of those cases. Always retain the returned root, especially when inserting into an empty tree. Finding a duplicate returns before allocating another node, implementing the chosen distinct-key policy.

### Delete: return the root that should replace this subtree

Deletion must preserve both reachability and ordering. Begin with the eight-node tree after inserting `4`, and remove `1`, then `6`, then `8`. These requests expose three different cases.

Removing leaf `1` means its parent `3` should have `left = None`. Removing `6` afterward leaves its child `4` with no parent unless we reconnect it: `3.right`, formerly pointing at `6`, must point at `4`. In both cases, deletion computes a replacement root for the affected subtree, either `None` or its remaining child.

Recursion gives that replacement back to the parent. The partial Python fragment below is the left-descending case, not a standalone function:

```text
root.left = bst_delete(root.left, key)
```

The recursive call answers, “What should my left-child reference point to after this deletion?” Assigning its return value performs the reconnection. Omitting that assignment loses the replacement when deleting a subtree root. At the top level the caller must likewise assign `root = bst_delete(root, key)`.

Removing `8` is harder because both children remain. We cannot simply choose one child and abandon the other. Instead choose the **inorder successor**, the smallest key greater than `8`. Because a right subtree exists, that successor is its leftmost node: start at `12`, move left to `10`, and stop when there is no further left child.

Copy key `10` into the original root, then delete the original `10` node from the right subtree. The successor has no left child, so its removal reduces to one of the simpler cases. All keys on the root's left remain smaller than `10`, and every remaining right key is greater than `10`.

```text
before: root.key = 8;  root.right.key = 12
        root.right.left.key = 10

after:  root.key = 10; root.right.key = 12
        root.right.left = None

left subtree remains rooted at 3, with right child 4
```

Now assemble search direction, replacement cases, and successor removal. The first return handles a missing key by leaving the empty subtree empty. The next two branches follow the same search comparisons already understood. Only the matching-key branch changes structure.

```python
def bst_delete(root, key):
    if root is None:
        return None
    if key < root.key:
        root.left = bst_delete(root.left, key)
    elif key > root.key:
        root.right = bst_delete(root.right, key)
    else:
        if root.left is None:
            return root.right
        if root.right is None:
            return root.left
        successor = root.right
        while successor.left is not None:
            successor = successor.left
        root.key = successor.key
        root.right = bst_delete(root.right, successor.key)
    return root


root = bst_delete(root, 1)
assert inorder(root) == [3, 4, 6, 8, 10, 12, 14]
root = bst_delete(root, 6)
assert root.left.right.key == 4
old_root = root
old_successor = bst_find(root, 10)
root = bst_delete(root, 8)
assert inorder(root) == [3, 4, 10, 12, 14]
assert root is old_root
assert root.key == 10
assert bst_find(root, 10) is root and root is not old_successor
root = bst_delete(root, 99)
assert inorder(root) == [3, 4, 10, 12, 14]
```

A leaf satisfies `root.left is None`, so returning its absent right child handles the leaf case without a separate condition. A node with only a right child is handled by the same return; the next check handles a node with only a left child. A two-child replacement copies a key before removing its old occurrence, so duplicate keys exist briefly inside the operation. Concurrent observers are outside this implementation's contract.

The identity checks expose another consequence: the old root object survives but now holds `10`, while the old successor object is no longer reachable from the tree root. Removing a node from the tree does not invalidate every external reference to that object or necessarily clear its old child fields. If nodes hold records beyond a key, copying only the key could separate it from the corresponding payload. This teaching implementation has keys only; a record-bearing design must move the appropriate record together or use a different deletion strategy.

## Depth, height, and diameter ask different shape questions

Restore the original seven-node example so the following measurements describe one known shape. Now that insertion has been taught, a helper can rebuild it by replaying those insertions:

```python
def example_tree():
    root = None
    for key in (8, 3, 12, 1, 6, 10, 14):
        root = bst_insert(root, key)
    return root


root = example_tree()
assert levels(root) == [[8], [3, 12], [1, 6, 10, 14]]
```

A node's **depth** counts edges from the root: root `8` has depth zero, `3` has depth one, and `6` has depth two. The tree's maximum node depth is therefore two. BFS rows already expose this measurement: row index is depth, starting at zero.

For the next algorithm, define **subtree height in nodes** as the number of nodes on its longest downward path. An empty subtree has height zero; a leaf has height one; our root has height three. The earlier heap discussion in [1.1.4](QA-1.1-foundations.md#topic-1-1-4) counted height in edges. Both conventions are common, so function results here explicitly use node height. In a nonempty tree, node height is maximum node depth plus one. For an empty tree there is no node depth; code that needs an integer may choose `-1` as an explicit empty-depth convention.

The **diameter in edges** is the greatest number of edges along a path between any two nodes, allowing upward and downward movement without revisiting a node. In the example, `1 -> 3 -> 8 -> 12 -> 14` has four edges. Several paths tie; the diameter value is four regardless of which longest path is chosen. A one-node tree and the empty tree both have diameter zero by this lesson's convention.

### Ask each child for information before combining it

A workable height algorithm asks both children for their heights, chooses the larger, then adds one for the current node. For a leaf, both absent children answer zero, so its height is `1 + max(0, 0) = 1`. At node `3`, leaves `1` and `6` each answer one, giving height two. At root `8`, both child subtrees answer two, giving height three.

Diameter introduces a second question. At `8`, the longest path passing through it takes a deepest path from the left and a deepest path from the right. The left height of two nodes corresponds to two edges from `8` down that side: `8 -> 3 -> 1`. The right side contributes two more edges. Adding child heights therefore gives four edges through the current node; do not add another edge for the current node.

That calculation alone does not finish the problem. The longest path might lie entirely inside a child subtree. Each child must therefore return two values: its node height and its best diameter in edges. At the parent, choose the largest of the left diameter, right diameter, and path through the parent.

| Current node | Left height | Right height | Returned height | Best diameter |
| --- | --- | --- | --- | --- |
| Any leaf in the example | 0 | 0 | 1 | 0 |
| `3` or `12` | 1 | 1 | 2 | 2 |
| `8` | 2 | 2 | 3 | 4 |

We have described **postorder** evaluation: process both child subtrees before combining their answers at the parent. Compare it with preorder's node-left-right visit and inorder's left-node-right visit. The order is chosen by which information the parent operation needs.

A return value such as `(3, 4)` packages the two answers in a tuple. Unpacking it into `height_nodes, diameter_edges` keeps their different units visible. The base case for an absent subtree must return both values, `(0, 0)`, so every caller receives the same-shaped answer.

```python
def tree_metrics(node):
    if node is None:
        return 0, 0
    left_height, left_diameter = tree_metrics(node.left)
    right_height, right_diameter = tree_metrics(node.right)
    height_nodes = 1 + max(left_height, right_height)
    through_node = left_height + right_height
    diameter_edges = max(left_diameter, right_diameter, through_node)
    return height_nodes, diameter_edges


assert tree_metrics(root) == (3, 4)
assert tree_metrics(None) == (0, 0)
assert tree_metrics(Node(5)) == (1, 0)
root = bst_insert(root, 4)
assert tree_metrics(root) == (4, 5)
```

After inserting `4` under `6`, trace the changed branch before trusting that final assertion. Node `4` returns `(1, 0)`. Node `6`, with no right child, returns `(2, 1)`. At `3`, the left height is one and the right height is two, so the return becomes `(3, 3)`. The unchanged subtree at `12` returns `(2, 2)`. Finally, root `8` combines child heights three and two: node height four, and diameter five through the root.

Now the general reasoning has a concrete meaning. Every path inside a subtree either stays entirely inside one child subtree or passes through the current root. The two child diameters cover the first possibilities; the sum of child heights covers the last. Taking their maximum is exhaustive. The child-height calculation is correct for the same reason: every downward path chooses one child. Starting from the empty and leaf cases, these combinations justify the returned answers for the whole tree.

A tempting alternative computes child heights from scratch at every node while separately exploring all possible diameter roots. On a chain, it scans nearly the whole remaining chain repeatedly, yielding quadratic total work. Returning height and diameter together lets each node's work be completed once.

## Try it yourself: a longest path that avoids the root

The previous examples' diameters passed through the root. That coincidence can hide an incomplete algorithm. For the tree below, predict its node height, maximum node depth, and diameter in edges. Then compute only the child-height sum at the overall root and explain why that is not the diameter.

```text
        0
       /
      1
     / \
    2   3
   /     \
  4       5
 /         \
6           7
```

### Solution and explanation

A deepest downward path is `0 -> 1 -> 2 -> 4 -> 6`: five nodes and four edges. Height in nodes is five, and maximum node depth is four. The longest complete path is `6 -> 4 -> 2 -> 1 -> 3 -> 5 -> 7`, which has six edges and never reaches `0`.

The child-height sum at `0` is only four, from its left subtree height four and absent right subtree height zero. At node `1`, both child heights are three, producing diameter six; returning that child diameter upward preserves the better answer. This is why `tree_metrics` compares all three candidates.

```python
branching = Node(
    0,
    Node(1, Node(2, Node(4, Node(6))), Node(3, None, Node(5, None, Node(7))))
)
assert tree_metrics(branching) == (5, 6)
```

This compact constructor is a check after the diagram, not a new way you must learn to discover the shape. Its nested calls create leaves first, then pass those child objects into their parents. The tree is deliberately not a BST: shape measurements need tree structure, not key ordering.

## Deeper: ancestor constraints and shape determine the guarantees

### A BST check must carry the ancestors' restrictions

Consider root `8`, left child `3`, and `3`'s right child `9`. The immediate child comparisons look plausible: `3 < 8` and `9 > 3`. Nevertheless, `9` belongs to the left subtree of `8`, where all keys must be smaller than `8`.

A proper ordering check carries an allowed interval down the tree. Root `8` starts with no bounds. Its left child receives an exclusive upper bound of `8`; going right from `3` also introduces an exclusive lower bound of `3`. Key `9` fails the required interval `3 < key < 8`.

To make those restrictions explicit, store pending triples `(node, lower, upper)`. `None` means that side is unbounded; it is not a numeric key. Left children inherit the lower bound and receive the parent's key as upper bound. Right children receive the parent's key as lower bound and inherit the upper bound.

```python
def is_bst(root):
    pending = [(root, None, None)]
    while pending:
        node, lower, upper = pending.pop()
        if node is None:
            continue
        if lower is not None and node.key <= lower:
            return False
        if upper is not None and node.key >= upper:
            return False
        pending.append((node.right, node.key, upper))
        pending.append((node.left, lower, node.key))
    return True


assert is_bst(example_tree())
assert not is_bst(Node(8, Node(3, None, Node(9))))
assert not is_bst(Node(8, Node(8)))
assert is_bst(None)
```

This checks ordering on a genuine finite tree. It does not detect cycles or shared children. For an external node structure, structural validation and resource limits are separate requirements; a function named `is_bst` cannot be assumed to establish guarantees outside its stated contract.

### Cost follows the actual shape

Let `n` be the node count, `h` the height in nodes, and `w` the largest number of nodes on a level. On a nonempty tree, one search path visits at most `h` nodes. Search and updates are therefore `O(h)`, not automatically `O(log n)`.

Inserting `1, 2, 3, 4` into an empty tree attaches every new key as the last right child. Height becomes four; inserting `n` sorted distinct keys this way takes `1 + 2 + ... + (n-1)` comparison-path work, or `Theta(n**2)` in total. Merely calling the structure a BST does not balance it. A balanced search tree maintains additional structural rules to keep height logarithmic; this implementation performs no such maintenance.

| Operation | Time on the supplied shape | Auxiliary space |
| --- | --- | --- |
| `bst_find`, `bst_insert` | `O(h)` | `O(1)` |
| Recursive `bst_delete` | `O(h)` | `O(h)` call stack |
| `preorder`, `inorder` | `O(n)` | `O(h)` explicit stack |
| `levels` | `O(n)` | `O(w)` queue |
| `tree_metrics`, `collect_preorder` | `O(n)` | `O(h)` call stack |
| `is_bst` | `O(n)` | `O(h)` pending stack |

Empty inputs require constant overhead. Traversal result lists take `O(n)` output storage in addition to the auxiliary bounds. The BFS queue may temporarily contain part of one level plus part of the next; that is still `O(w)`. A wide tree and a deep chain therefore stress different resources. If only maximum depth is needed, count BFS rows rather than retaining every returned row, avoiding the `O(n)` output list while retaining queue storage.

Python limits interpreter recursion depth. `bst_delete`, `collect_preorder`, and `tree_metrics` may raise `RecursionError` on a sufficiently deep chain, even though their mathematical running-time bounds are linear or path-length based. The exact safe depth depends on the current call stack and runtime. Raising the recursion limit is not a guarantee of safety and can be platform-sensitive; explicit traversal stacks avoid dependence on Python recursion depth while still consuming memory proportional to pending work. An iterative postorder version of `tree_metrics` must remember which child results are ready; simply switching to preorder would combine answers before they exist.

### Choose operations and ownership before choosing a tree

In a hypothetical service holding ordered integer thresholds, the BST rule permits searching toward smaller or larger keys and finding ordered neighbors. A dictionary remains useful for exact-key lookup, and a sorted sequence can suit mostly static data. The unbalanced tree here is a teaching implementation whose costs depend on input order; choosing it for live workloads requires a reason to accept that risk or a design that controls height.

Mutating a stored key without repositioning its node can invalidate all later selective searches. Deletion's key-copy strategy also changes what aliases observe. Treat search results as references to mutable internal objects, not immutable snapshots. Caller ownership or synchronization must cover the whole structural update, and persistent storage, authorization, crash recovery, and cross-process coordination remain outside these local algorithms' guarantees.

## Complete runnable reference

The following block is self-contained. It collects the code already developed, includes a fresh example, and can be copied into `trees.py` and run with `python3 trees.py`. The compact checks confirm the main path through construction, traversal, insertion, measurement, and deletion. No preceding teaching block is required.

```python
from collections import deque


class Node:
    def __init__(self, key, left=None, right=None):
        self.key = key
        self.left = left
        self.right = right


def preorder(root):
    if root is None:
        return []
    pending = [root]
    result = []
    while pending:
        node = pending.pop()
        result.append(node.key)
        if node.right is not None:
            pending.append(node.right)
        if node.left is not None:
            pending.append(node.left)
    return result


def collect_preorder(node, output):
    if node is None:
        return
    output.append(node.key)
    collect_preorder(node.left, output)
    collect_preorder(node.right, output)


def levels(root):
    if root is None:
        return []
    pending = deque([root])
    result = []
    while pending:
        row = []
        for _ in range(len(pending)):
            node = pending.popleft()
            row.append(node.key)
            if node.left is not None:
                pending.append(node.left)
            if node.right is not None:
                pending.append(node.right)
        result.append(row)
    return result


def bst_find(root, key):
    current = root
    while current is not None:
        if key == current.key:
            return current
        if key < current.key:
            current = current.left
        else:
            current = current.right
    return None


def inorder(root):
    current = root
    pending = []
    result = []
    while current is not None or pending:
        while current is not None:
            pending.append(current)
            current = current.left
        current = pending.pop()
        result.append(current.key)
        current = current.right
    return result


def bst_insert(root, key):
    if root is None:
        return Node(key)
    current = root
    while True:
        if key == current.key:
            return root
        if key < current.key:
            if current.left is None:
                current.left = Node(key)
                return root
            current = current.left
        else:
            if current.right is None:
                current.right = Node(key)
                return root
            current = current.right


def bst_delete(root, key):
    if root is None:
        return None
    if key < root.key:
        root.left = bst_delete(root.left, key)
    elif key > root.key:
        root.right = bst_delete(root.right, key)
    else:
        if root.left is None:
            return root.right
        if root.right is None:
            return root.left
        successor = root.right
        while successor.left is not None:
            successor = successor.left
        root.key = successor.key
        root.right = bst_delete(root.right, successor.key)
    return root


def example_tree():
    root = None
    for key in (8, 3, 12, 1, 6, 10, 14):
        root = bst_insert(root, key)
    return root


def tree_metrics(node):
    if node is None:
        return 0, 0
    left_height, left_diameter = tree_metrics(node.left)
    right_height, right_diameter = tree_metrics(node.right)
    height_nodes = 1 + max(left_height, right_height)
    through_node = left_height + right_height
    diameter_edges = max(left_diameter, right_diameter, through_node)
    return height_nodes, diameter_edges


def is_bst(root):
    pending = [(root, None, None)]
    while pending:
        node, lower, upper = pending.pop()
        if node is None:
            continue
        if lower is not None and node.key <= lower:
            return False
        if upper is not None and node.key >= upper:
            return False
        pending.append((node.right, node.key, upper))
        pending.append((node.left, lower, node.key))
    return True


root = example_tree()
assert preorder(root) == [8, 3, 1, 6, 12, 10, 14]
assert inorder(root) == [1, 3, 6, 8, 10, 12, 14]
assert levels(root) == [[8], [3, 12], [1, 6, 10, 14]]
assert tree_metrics(root) == (3, 4)
root = bst_insert(root, 4)
assert bst_find(root, 4) is root.left.right.left
assert tree_metrics(root) == (4, 5)
for key in (1, 6, 8):
    root = bst_delete(root, key)
assert inorder(root) == [3, 4, 10, 12, 14]
assert is_bst(root)
assert bst_delete(None, 1) is None
```

## Closing thought

A tree makes branching explicit, but its guarantees come from the rules attached to those branches. Choose the order that makes the next answer available, preserve ancestor constraints when searching or updating, and let a subtree return exactly the information its parent needs.

## Appendix: structural and exhaustive verification

This optional appendix runs after the self-contained reference block. It verifies the implementation beyond the small guided cases; it is not part of discovering the algorithms. Node identities are used to check that traversals leave links unchanged and that updates retain a genuine tree.

For shape measurements, the oracle builds an undirected adjacency map solely for testing and searches from every node to find the largest distance. This uses the BFS mechanism already taught in 1.2.3 and is independent of `tree_metrics`' child-height formula. An **oracle** is a separate method for computing the expected answer. Its extra time and storage are test costs, not costs of the implementation under test.

Every binary-tree shape with at most seven nodes is generated by choosing a left-subtree size and a right-subtree size totaling one less than the whole size. Each shape is then populated with fresh node objects. The small recursive test helpers are safe at these explicitly bounded sizes.

```python
from itertools import count, permutations


def inspect_tree(root):
    nodes, depths, neighbors = [], {}, {}
    pending = [] if root is None else [(root, 0)]
    while pending:
        node, depth = pending.pop()
        if node in depths:
            raise AssertionError("cycle or shared child detected")
        nodes.append(node)
        depths[node] = depth
        neighbors.setdefault(node, [])
        for child in (node.right, node.left):
            if child is not None:
                neighbors[node].append(child)
                neighbors.setdefault(child, []).append(node)
                pending.append((child, depth + 1))
    return nodes, depths, neighbors


def expected_diameter(nodes, neighbors):
    best = 0
    for start in nodes:
        distance = {start: 0}
        pending = deque([start])
        while pending:
            node = pending.popleft()
            for neighbor in neighbors[node]:
                if neighbor not in distance:
                    distance[neighbor] = distance[node] + 1
                    pending.append(neighbor)
        best = max(best, max(distance.values()))
    return best


def recursive_orders(node):
    if node is None:
        return [], []
    left_pre, left_in = recursive_orders(node.left)
    right_pre, right_in = recursive_orders(node.right)
    return ([node.key] + left_pre + right_pre,
            left_in + [node.key] + right_in)


def materialize(shape, labels):
    if shape is None:
        return None
    left, right = shape
    node = Node(next(labels))
    node.left = materialize(left, labels)
    node.right = materialize(right, labels)
    return node


shapes = {0: [None]}
shape_cases = 0
for size in range(8):
    if size:
        shapes[size] = []
        for left_size in range(size):
            right_size = size - 1 - left_size
            for left in shapes[left_size]:
                for right in shapes[right_size]:
                    shapes[size].append((left, right))
    for shape in shapes[size]:
        tree = materialize(shape, count())
        nodes, depths, neighbors = inspect_tree(tree)
        before = [(node, node.key, node.left, node.right) for node in nodes]
        expected_pre, expected_in = recursive_orders(tree)
        assert preorder(tree) == expected_pre
        assert inorder(tree) == expected_in
        collected = []
        collect_preorder(tree, collected)
        assert collected == expected_pre
        expected_levels = []
        for node in nodes:  # left-first traversal preserves level ordering
            depth = depths[node]
            while len(expected_levels) <= depth:
                expected_levels.append([])
            expected_levels[depth].append(node.key)
        assert levels(tree) == expected_levels
        expected_height = 1 + max(depths.values()) if nodes else 0
        assert tree_metrics(tree) == (
            expected_height, expected_diameter(nodes, neighbors)
        )
        assert all(node.key == key and node.left is left and node.right is right
                   for node, key, left, right in before)
        shape_cases += 1
assert shape_cases == 626

# Every insertion order paired with every complete deletion order.
keys = (0, 1, 2, 3, 4)
orders = list(permutations(keys))
update_cases = 0
for insertion_order in orders:
    for deletion_order in orders:
        tree = None
        for key in insertion_order:
            tree = bst_insert(tree, key)
        for key in keys:
            original = bst_find(tree, key)
            tree = bst_insert(tree, key)
            assert bst_find(tree, key) is original
        nodes, _, _ = inspect_tree(tree)
        before = [(node, node.key, node.left, node.right) for node in nodes]
        tree = bst_delete(tree, -1)
        assert all(node.key == key and node.left is left and node.right is right
                   for node, key, left, right in before)
        remaining = set(keys)
        for key in deletion_order:
            tree = bst_delete(tree, key)
            remaining.remove(key)
            nodes, _, _ = inspect_tree(tree)
            assert len(nodes) == len(remaining)
            assert inorder(tree) == sorted(remaining)
            assert is_bst(tree)
            assert bst_find(tree, key) is None
            assert all(bst_find(tree, present).key == present for present in remaining)
        assert tree is None
        update_cases += 1
assert update_cases == 14400

# Ordering checks must include ancestors and the distinct-key policy.
assert not is_bst(Node(8, Node(3, None, Node(9))))
assert not is_bst(Node(8, None, Node(12, Node(7))))
assert not is_bst(Node(8, Node(8)))
assert is_bst(Node(-10, Node(-20), Node(0)))

# Deliberately deep input: test iterative operations only.
deep = tail = Node(0)
for key in range(1, 2000):
    tail.right = Node(key)
    tail = tail.right
assert preorder(deep) == list(range(2000))
assert inorder(deep) == list(range(2000))
assert len(levels(deep)) == 2000
assert bst_find(deep, 1999) is tail
assert is_bst(deep)
deep = bst_insert(deep, 2000)
assert tail.right.key == 2000
```

The shape cases include empty trees, chains, balanced shapes, and longest paths wholly below the root. The update cases exercise root replacement, missing-key deletion, duplicate insertion, both one-child directions, and successors that themselves have a right child. Deep-input checks demonstrate that the explicit-stack/queue and iterative search operations do not require one Python call frame per tree level. They do not test a new safe recursion limit or establish production throughput.

## Sources

- [Open Data Structures: 6.1 BinaryTree — A Basic Binary Tree](https://opendatastructures.org/ods-python/6_1_BinaryTree_Basic_Binary.html) — tree links, depth, recursive child-subtree computations, and breadth-first traversal. This lesson states its node-height convention explicitly; the source's height convention counts edges.
- [Open Data Structures: 6.2 BinarySearchTree — An Unbalanced Binary Search Tree](https://opendatastructures.org/ods-python/6_2_BinarySearchTree_Unbala.html) — subtree-wide key ordering, selective search, insertion, deletion by successor replacement, and height-dependent operation costs.
- [Python 3.13: collections.deque](https://docs.python.org/3.13/library/collections.html#collections.deque) — endpoint operations used by the BFS queue and their documented performance characteristics.
- [Python 3.13: sys.setrecursionlimit](https://docs.python.org/3.13/library/sys.html#sys.setrecursionlimit) — interpreter recursion-depth limits, platform dependence, and the risk of raising the limit too far.

Verification evidence: all 13 guided Python blocks passed in sequence on CPython 3.13.11 with assertions enabled. The complete reference also passed independently in a fresh namespace, followed by the appendix checks: all 626 binary-tree shapes through seven nodes, 14,400 insertion/deletion-order combinations on five keys, and iterative operations on a 2,000-node chain followed by one further insertion. Source documents, relative links, roadmap numbering, and ASCII diagram widths were checked. The README lesson link was added without changing anchors or study checkbox states. No timing, memory, or concurrency benchmark is claimed; no unresolved factual verification gap was identified within the stated assumptions.

Verified on: 2026-12-08
