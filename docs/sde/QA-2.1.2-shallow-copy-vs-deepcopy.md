<a id="topic-2-1-2"></a>

# 2.1.2 Shallow copy vs deepcopy

A request builder now creates a new dictionary for every request. The previous alias bug appears fixed—until editing one request's first message changes the template. The outer dictionaries are different, but both still reach the same message list and the same message dictionary.

Copying must answer an ownership question: which objects should become independent, and which relationships should remain shared? A shallow copy changes one level of the object graph. A deep copy follows the graph according to copy protocols, preserving relationships that a naive recursive duplication can destroy.

**Scope:** only [study unit 2.1.2](README.md#topic-2-1-2): assignment versus shallow and deep copy, nested containers, shared children, cycles, the per-copy memo, selective reconstruction, custom `__deepcopy__`, and practical limits. We use hypothetical request/message data and a small job-specification class. This is not an implementation of arbitrary-object cloning, serialization, a consistent concurrent snapshot, or resource duplication.

**Prerequisite:** [2.1.1 Mutability, immutability, and references](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1). That lesson introduced identity, aliases, object graphs, and mutation versus rebinding. We assume basic functions, classes, dictionaries, lists, and `assert`; the copy protocol and its recursion rules are introduced below.

**Setup:** CPython 3.13, standard library only; implementation observations are checked against CPython v3.13.11 `Lib/copy.py`, and verification records the executable version. Small Python experiments are independently runnable. The complete final reference consolidates the custom-copy example and focused ownership checks. Inputs remain stable during copying, calls are sequential, and examples use ordinary built-in containers and the explicitly defined class. No external service, UI, persistence, or synchronization mechanism is involved.

## 2.1.2.1 Ask what changed besides the outer identity

Assignment is not a copy. `alias = original` binds another name to the same object, as established in 2.1.1. A **shallow copy** of a built-in dictionary creates a different dictionary whose entries initially refer to the original keys and values. The new dictionary owns new entry storage, not new versions of everything those entries reach.

```python
original = {"messages": [{"content": "base"}], "labels": []}
alias = original
shallow = original.copy()
assert alias is original
assert shallow is not original
assert shallow["messages"] is original["messages"]
assert shallow["labels"] is original["labels"]

shallow["owner"] = "request-A"
assert "owner" not in original
shallow["labels"].append("urgent")
assert original["labels"] == ["urgent"]
```

Adding `owner` changes only the new dictionary's entries. Appending a label follows an existing entry to the shared list and mutates that list. These two statements affect different objects even though both begin with `shallow`.

```text
original --> dictionary O -- messages --+
                                       +--> list M --> message
shallow ---> dictionary S -- messages --+

O and S are distinct; both reach M and its message.
```

Python offers several shallow-copy spellings for ordinary containers. `dict.copy()` and `copy.copy(dictionary)` create a shallow dictionary copy. `list.copy()`, `list(existing_list)`, and a full list slice create shallow lists. Their result-type behavior can differ for subclasses; the examples here deliberately use ordinary built-ins. Do not infer recursive copying from the name of a constructor.

**Try it:** after a shallow dictionary copy, assign a fresh empty list to `shallow["labels"]`. Does that replace the original dictionary's label entry too?

**Answer:** no. The dictionaries own separate entries. Replacing one entry redirects only that dictionary; mutating their formerly shared list would be visible through both. Draw the assignment target before predicting the effect.

## 2.1.2.2 Copying the message list still leaves its messages shared

Suppose we fix the first shared edge by constructing a new message list. Its message elements remain the original dictionaries:

```python
original = {"messages": [{"role": "user", "content": "base"}]}
request = original.copy()
request["messages"] = list(original["messages"])
assert request["messages"] is not original["messages"]
assert request["messages"][0] is original["messages"][0]
request["messages"][0]["content"] = "changed"
assert original["messages"][0]["content"] == "changed"
```

There are now two distinct outer dictionaries and two distinct message lists, but one message dictionary. Replacing that shared dictionary's `content` entry changes the object both lists reach. The amount of independence achieved is determined by which nodes became new, not by how many times the word `copy` appears.

This is why equality alone is a weak ownership check. Before mutation, independently copied data and shared data can compare equal. Assert the identity relationships promised by the API, then mutate the specific descendant whose independence matters.

A shallow copy is not defective. It is sufficient when only the outer mapping changes, when shared descendants are immutable, or when sharing is intentional. The earlier job factory accepted label strings, so a fresh list of those immutable strings met its narrow contract. Introducing message dictionaries changes that contract's reachable mutable state.

## 2.1.2.3 Deep copying follows the nested mutable graph

A **deep copy** recursively applies copy behavior to objects reached from a root. For these ordinary dictionaries and lists, `copy.deepcopy` creates independent mutable containers throughout the copied graph. It is not restricted to a fixed number of nesting levels.

```python
from copy import deepcopy

original = {"messages": [{"content": "base"}], "labels": []}
request = deepcopy(original)
assert request is not original
assert request["messages"] is not original["messages"]
assert request["messages"][0] is not original["messages"][0]
assert request["labels"] is not original["labels"]
request["messages"][0]["content"] = "request-A"
request["labels"].append("urgent")
assert original == {"messages": [{"content": "base"}], "labels": []}
```

Each mutable container whose identity the assertions check is independent of its original counterpart. Changing the cloned message or labels therefore leaves the template unchanged. The strings do not need new mutable ownership; their values cannot be changed in place.

```text
original --> dict O --> list M --> message D

request ---> dict C --> list N --> message E

O != C by identity; M != N; D != E.
```

The diagram's inequality labels refer to identity, not necessarily unequal values. Immediately after copying, the corresponding container contents compare equal. Independence concerns what later operations can change.

This is a useful solution for a suitable data graph, not a universal promise that every reachable Python object receives a fresh identity. Functions, resource handles, immutable values, and custom copy policies require separate reasoning later in this page.

## 2.1.2.4 Preserve sharing inside the clone when the original shared a child

Now two fields intentionally refer to one child list. A deep copy should ordinarily preserve that relationship *within* the copied graph while separating that graph from its source:

```python
from copy import deepcopy

shared = ["base"]
original = {"primary": shared, "secondary": shared}
cloned = deepcopy(original)
assert cloned["primary"] is cloned["secondary"]
assert cloned["primary"] is not shared
cloned["primary"].append("clone-only")
assert cloned["secondary"] == ["base", "clone-only"]
assert shared == ["base"]
```

The important property is not “no sharing anywhere.” It is that the two original references to one copied mutable object become two references to one corresponding cloned object.

```text
original primary ---+
original secondary -+--> source list

cloned primary -----+
cloned secondary ---+--> cloned list
```

A naive recursive function that independently constructs a list for every encounter could turn the two fields into two different lists. Their initial values would match, but the original alias relationship would be lost. If those fields are supposed to be two views of one collection, that is a semantic change.

The standard module uses a **memo**: a per-copy record of objects already copied. When it encounters the same source object again, it can reuse the corresponding copied object rather than duplicate it again. In the pinned implementation, source object identities index that bookkeeping; user code should not interpret or modify unrelated memo entries.

**Try it:** if the application actually wants two independent editable collections, is default deep copying the shared root enough?

**Answer:** no. The original graph says the fields share one child, and the copy preserves that relationship for these containers. Build the desired independent collections explicitly under the application schema. “Independent from the source” and “independent from every other field” are different requirements.

## 2.1.2.5 Register the destination before following a cycle

A **cycle** is a path of references that reaches an object already on that path. A list can contain itself. Treating its contents as an ordinary tree would cause an endless recursive attempt to make another list.

```python
from copy import copy, deepcopy

original = []
original.append(original)
shallow = copy(original)
assert shallow is not original
assert shallow[0] is original

cloned = deepcopy(original)
assert cloned is not original
assert cloned[0] is cloned
```

The shallow copy has a new outer list, but its element still points to the original self-referential list. The deep copy instead has its own self-reference. Identity assertions express this graph relationship without asking recursive container equality to establish it.

To copy the original list, the deep-copy mechanism first allocates an empty destination and records the source-to-destination association in its memo. Only then does it copy the source elements. When the source element leads back to the source list, memo lookup returns the already allocated destination. Appending that destination creates the correct cycle without another recursive expansion.

```text
source list -- element 0 --> source list

cloned list -- element 0 --> cloned list
```

This ordering—allocate, register, then populate—is the central mechanism, not merely a cache optimization. Registering only after copying children would be too late to resolve a self-reference. The same ordering will appear in a custom protocol implementation below.

Memoization handles repeated references and cycles in supported graphs. It does not remove Python recursion depth from a long chain of distinct nested containers. A sufficiently deep acyclic input can still exceed recursion limits. Cycle support and arbitrary-depth support are different guarantees.

## 2.1.2.6 Keep the memo scoped to one logical copying pass

By default each top-level `deepcopy` call starts with fresh bookkeeping. Explicitly passing the same memo to unrelated later calls can return a previously copied object instead of capturing the source's new state:

```python
from copy import deepcopy

original = ["before"]
memo = {}
first = deepcopy(original, memo)
original.append("after")
second = deepcopy(original, memo)
assert second is first
assert second == ["before"]
assert original == ["before", "after"]
fresh = deepcopy(original)
assert fresh == ["before", "after"]
assert fresh is not first
```

The memo is not a long-lived “make the next copy faster” cache. In this experiment it identifies a copy from an earlier logical pass, so reusing it preserves stale state by design of the lookup. Pass the same memo down recursive calls within one pass; use a new logical pass when requesting another snapshot.

There is a related multi-root decision. Two separate `deepcopy` calls normally do not coordinate their cloned children across roots. If two roots belong to one graph whose shared children must remain shared in the output, copy a containing structure holding both roots in a single call. Define whether those outputs represent one graph or two independent copies before choosing the call boundary.

## 2.1.2.7 Rebuild only a changed path when that is the actual contract

Deep-copying every mutable branch may be unnecessary. Suppose a request changes only the first message's string content. We can construct new containers along that path and deliberately reuse other branches:

```python
original = {"messages": [{"content": "base"}, {"content": "shared"}],
            "metadata": {"labels": []}}
request = original.copy()
request["messages"] = original["messages"].copy()
request["messages"][0] = original["messages"][0].copy()
request["messages"][0]["content"] = "request-A"
assert original["messages"][0]["content"] == "base"
assert request["messages"][1] is original["messages"][1]
assert request["metadata"] is original["metadata"]
```

This **path rebuilding** creates a new outer dictionary, message list, and first message dictionary. The second message and metadata remain shared. The contract is therefore “independent edits along this prepared path,” not “all future request mutations are isolated.” Appending through the shared metadata labels would still affect the original.

This approach works when the schema and intended changes are known. It can become fragile when a later field introduces a mutable descendant or callers start mutating an unreconstructed branch. Make the ownership policy explicit and test it at the mutation boundary. If callers need broad independent mutation, a suitably supported deep copy or a fresh schema-based reconstruction may be clearer.

**Try it:** after this path rebuild, can the request safely replace its whole `metadata` entry with a new dictionary? Can it safely append to `request["metadata"]["labels"]` while promising the template is unchanged?

**Answer:** replacing the request's outer entry is independent because the outer dictionaries differ. Appending follows a still-shared metadata dictionary to its shared list, so it violates that promise. The changed statement's target determines which ownership boundary matters.

## 2.1.2.8 Deepcopy does not duplicate every kind of Python object

The copy module returns ordinary functions and classes unchanged rather than creating independent versions. In particular, copying a callback does not clone the state it can access:

```python
from copy import deepcopy

state = []
def record(value):
    state.append(value)

copied_callback = deepcopy(record)
assert copied_callback is record
copied_callback("seen")
assert state == ["seen"]
```

The function remains the same callable, and its access to module-level `state` is unchanged. This is a counterexample to the claim that deep copying automatically isolates everything reachable through arbitrary program behavior. The copy protocol is not a walk through all possible future effects of an object.

Immutable values can also be reused, and immutable containers do not necessarily receive fresh identities. Do not use “deep copy means every `is` comparison becomes false” as a test specification. Assert the independent mutable nodes and preserved relationships that the application's contract actually requires.

Live resources such as files and sockets are not generally duplicated by this module. A connection, lock, cache, or external client needs a deliberate policy: share it under a defined interface, recreate it through its supported setup procedure, omit it from the copied data, or reject copying. Duplicating an object wrapper is not evidence that an external resource was independently established.

User-defined classes can supply `__copy__` or `__deepcopy__`, and other reconstruction protocols can participate. Copying can therefore execute user code, perform arbitrary work, or raise an exception. It is not a transactional rollback mechanism for hooks that mutate their source or cause external effects. Nor does it establish an atomic snapshot while another caller changes the source graph.

## 2.1.2.9 Construct a cycle-aware custom copy hook

A **copy hook** is a method the copy machinery calls to let a class define its own copying behavior. Here `__deepcopy__(self, memo)` receives the current memo and must return the chosen copied object. Special method names with surrounding double underscores are protocol entry points; we introduce only this one here, ahead of the broader special-method unit.

Use a teaching class `JobSpec` with a string `name` and a mutable list `steps`. The list may contain nested built-in data, repeated references, and references back to the specification itself. Instances use this stated schema; the constructor simply stores the supplied references and has no external effects. Subclassing and resource fields are outside this example.

The ordinary module could already copy this simple class without a custom hook. We define one to make allocation and memo ordering visible, not because every class should implement one. A real hook is justified when the class has a copy policy the default mechanism does not express.

First create a destination with the immutable name and an empty placeholder list. Register it before descending into steps:

```text
cloned = JobSpec(self.name, [])
memo[id(self)] = cloned
cloned.steps = deepcopy(self.steps, memo)
return cloned
```

The placeholder permits a valid object to exist before its children are copied. Registration lets a reference from steps back to the source specification resolve to this destination. Passing the same memo to the nested `deepcopy` also preserves repeated children. Creating a fresh memo for that nested call would discard the very relationship needed to resolve the cycle.

This is the identity-registration pattern used by the pinned implementation and exercised below. Apart from registering its own destination and passing the memo onward, the hook does not inspect unrelated memo contents or retain the memo after copying.

Here is the complete self-contained reference. Save it as `copy_ownership.py` and run `python3 copy_ownership.py`. Six focused tests check shallow boundaries, shared-child preservation, cycles, the custom hook, memo lifetime, and function identity. The tests use `is` where relationship structure matters, not just initial value equality.

```python
from copy import copy, deepcopy
import unittest


class JobSpec:
    def __init__(self, name, steps):
        self.name = name
        self.steps = steps

    def __deepcopy__(self, memo):
        cloned = JobSpec(self.name, [])
        memo[id(self)] = cloned
        cloned.steps = deepcopy(self.steps, memo)
        return cloned


class CopyOwnershipTests(unittest.TestCase):
    def test_shallow_container_boundary(self):
        original = {"labels": []}
        cloned = copy(original)
        self.assertIsNot(cloned, original)
        self.assertIs(cloned["labels"], original["labels"])
        cloned["owner"] = "A"
        self.assertNotIn("owner", original)
        cloned["labels"].append("shared")
        self.assertEqual(original["labels"], ["shared"])

    def test_deep_copy_preserves_internal_aliases(self):
        shared = {"labels": []}
        original = [shared, shared]
        cloned = deepcopy(original)
        self.assertIsNot(cloned, original)
        self.assertIs(cloned[0], cloned[1])
        self.assertIsNot(cloned[0], shared)
        self.assertIsNot(cloned[0]["labels"], shared["labels"])
        cloned[0]["labels"].append("clone-only")
        self.assertEqual(cloned[1]["labels"], ["clone-only"])
        self.assertEqual(shared["labels"], [])

    def test_list_cycles_are_retargeted_to_the_clone(self):
        original = []
        original.append(original)
        shallow = copy(original)
        self.assertIs(shallow[0], original)
        cloned = deepcopy(original)
        self.assertIsNot(cloned, original)
        self.assertIs(cloned[0], cloned)

    def test_custom_hook_preserves_cycles_and_nested_sharing(self):
        shared_step = {"labels": []}
        original = JobSpec("draft", [shared_step, shared_step])
        original.steps.append(original)
        shallow = copy(original)
        self.assertIs(shallow.steps, original.steps)
        cloned = deepcopy(original)
        self.assertIsNot(cloned, original)
        self.assertIs(cloned.name, original.name)
        self.assertIsNot(cloned.steps, original.steps)
        self.assertIs(cloned.steps[0], cloned.steps[1])
        self.assertIs(cloned.steps[2], cloned)
        cloned.steps[0]["labels"].append("clone-only")
        self.assertEqual(shared_step["labels"], [])
        self.assertEqual(cloned.steps[1]["labels"], ["clone-only"])

    def test_memo_is_not_a_persistent_snapshot_cache(self):
        original = ["before"]
        memo = {}
        first = deepcopy(original, memo)
        original.append("after")
        stale = deepcopy(original, memo)
        self.assertIs(stale, first)
        self.assertEqual(stale, ["before"])
        fresh = deepcopy(original)
        self.assertEqual(fresh, ["before", "after"])
        self.assertIsNot(fresh, first)

    def test_functions_are_retained_by_identity(self):
        def callback(value):
            return value
        self.assertIs(copy(callback), callback)
        self.assertIs(deepcopy(callback), callback)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports six tests and `OK`; timings and formatting may vary. `JobSpec` intentionally stores references on ordinary construction. Deep-copy behavior comes from its hook; constructing or shallow-copying a specification does not silently establish independent steps. The name assignment shares the immutable string deliberately.

## 2.1.2.10 Choose the copy policy from the required mutations

| Required ownership | Suitable starting operation | What remains shared |
| --- | --- | --- |
| Another name for the same object | Assignment | The entire original object |
| Independent outer list or dictionary entries | Shallow copy | Existing descendants |
| Independent mutation along one known path | Rebuild the containers on that path | Untouched branches by design |
| Independent supported mutable graph with internal aliases preserved | One deep-copy pass | Immutable/reused objects and anything custom policy intentionally shares |
| Recreate a live service/resource | Its supported construction procedure | Whatever that API explicitly shares |

For a flat container with n entries, shallow copying uses O(n) entry work and O(n) new container slots under the ordinary allocation and bounded-cost mapping model. It does not recursively allocate storage for every payload. That is why it can be both sufficient and cheaper for a narrow outer-container change.

For a graph consisting of ordinary lists and string-keyed dictionaries with immutable atomic leaves, let V count distinct mutable containers and E count their contained references/entries. Under bounded-cost arithmetic and ordinary expected dictionary costs, one deep-copy pass visits each memoized mutable container once and processes its entries, giving O(V + E) work and corresponding cloned-container storage. The memo adds O(V) associations and recursive frames depend on nesting depth. This qualified model is not a universal complexity guarantee for arbitrary classes, expensive hashing, custom hooks, or every immutable container layout.

A small root can reach a very large graph. Copying it repeatedly in a request path may dominate time and memory even though the call appears on one short line. Conversely, always cloning everything can erase intentional shared state, duplicate expensive data, or invoke policies whose side effects were never intended. Measure the actual workload after choosing correct ownership; no timing or memory benchmark is claimed here.

For a hypothetical GenAI conversation template, ordinary message dictionaries and lists may need independent edits, while immutable strings can remain shared. A client object or callable attached to the same request is a different kind of state. Separate the data to be copied from resources to be shared or explicitly recreated, and test the graph relationships at that boundary. A deep copy does not verify tenant authority or establish a consistent snapshot of a changing external conversation store.

**Try it:** two roots each reach the same list. You call `deepcopy` separately on the roots, then discover their output lists are distinct. Was the standard module required to coordinate those independent calls?

**Answer:** no. They were separate logical passes with separate memos. If preserving that cross-root alias is required, copy a bundle containing both roots in one call. If the roots represent independent requests, the separation may be exactly the intended result.

For independent practice, extend `JobSpec` with an external resource field. **Solution direction:** first choose whether that field is shared, recreated, omitted, or makes copying invalid. Define whether the steps graph is allowed to refer to that resource too; a field-by-field policy must remain coherent when the same object is reachable by several paths. Then update the hook and identity/failure tests. Do not call `deepcopy` on a live handle simply because the other fields are copied recursively. This resource variation is not implemented in the reference.

Copy depth is not a measure of how safe a program is. It is a policy for constructing a new object graph while preserving or changing particular relationships. Draw those relationships first, and the right copy operation becomes a consequence of the intended ownership.

## Sources

- Python Software Foundation, [Python 3.13: `copy` — Shallow and deep copy operations](https://docs.python.org/3.13/library/copy.html). Supports shallow/deep semantics, per-pass memoization, recursive structures, custom hooks, function/class reuse, resource limitations, and subclass distinctions. The examples and explicit ownership policies are developed for this lesson.
- CPython contributors, [v3.13.11 `Lib/copy.py`](https://github.com/python/cpython/blob/v3.13.11/Lib/copy.py), `deepcopy`, `_deepcopy_list`, dictionary copying, atomic dispatch, and reconstruction. Primary implementation evidence for identity-based memo lookup, registering list destinations before children, retained atomic objects, and how custom hooks receive the same memo. Version-specific observations are not presented as a general promise for every Python implementation.
- Python Software Foundation, [Python 3.13: Built-in Types, `dict.copy`](https://docs.python.org/3.13/library/stdtypes.html#dict.copy), with sequence-copy and list discussions. Supports shallow built-in container copying and the distinction between new outer storage and referenced elements.

Verification: all eight guided Python experiments were executed independently with assertions enabled on CPython 3.13.11 and passed. The complete custom-copy reference was extracted into a standalone program; all six unittest tests passed. Checks cover separate outer containers with shared descendants, nested message ownership, independent mutable deep copies, preserved internal aliases, list self-cycles, stale versus fresh memo passes, selective path rebuilding, unchanged function identity, shallow custom-object state, and a custom hook preserving a cycle back to its owner and repeated nested steps. The official copy documentation, built-in copy documentation, and pinned CPython source were inspected; documentation URLs returned HTTP 200 and the dict-copy anchor was checked. The pinned raw source also returned HTTP 200 and was used for detailed memo/dispatch inspection. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty-five QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No arbitrary-object clone, external-resource copy variation, concurrent snapshot, memory/time benchmark, application service, or UI was implemented or tested; those discussions identify boundaries rather than claiming such guarantees.

Verified on: 2026-12-09
