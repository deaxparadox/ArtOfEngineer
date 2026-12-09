<a id="topic-2-1-1"></a>

# 2.1.1 Mutability, immutability, and references

A worker starts two jobs from the same configuration template. Adding `urgent` to the first job's labels also changes the second job. The dictionary values look ordinary, and no code explicitly updates the second job. The missing explanation is that the two job names lead to the same objects.

Python assignments connect names and containers to objects. Some operations change those objects; others change which object a name refers to. Once those two effects are visible, shared configuration, function arguments, mutable defaults, and several surprising failures become predictable.

**Scope:** only [study unit 2.1.1](README.md#topic-2-1-1): object identity, bindings, aliases, mutation versus rebinding, nested mutability, function argument sharing, augmented assignment, default-argument lifetime, and explicit ownership. Detailed shallow-copy and deep-copy strategies belong to [2.1.2](README.md#topic-2-1-2); broad list/tuple comparisons and hash-key rules have their own following study units. We introduce only what is necessary to reason about references here.

**Prerequisites:** basic Python literals, dictionary/list indexing, functions, and `assert`. The earlier [container lesson](QA-1.1-foundations.md#topic-1-1-3) introduced mutable lists and dictionaries, and [sorting](QA-1.1-foundations.md#topic-1-1-5) showed that a new outer container can retain existing record objects. This page builds the object model behind those observations; it does not assume the copying lesson has already been read. All worker and GenAI examples are hypothetical.

**Setup:** CPython 3.13, standard library only; verification records the actual interpreter patch version. The small Python experiments are independently runnable. The final complete reference consolidates the job-ownership solution and its tests without depending on earlier blocks. Execution is sequential with ordinary built-in values. No external service, UI, persistence, thread-safety guarantee, or resource-finalization policy is implemented.

## 2.1.1.1 Draw the shared object before changing it

An **object** is a piece of Python data with an identity, a type, and a value. A **name binding** associates a name with an object. A **reference** is a way for a name or another object to refer to that object. An **alias** is another way to reach the same object, rather than an independently created equal object.

Start with one dictionary containing one list:

```python
template = {"labels": []}
first = template
second = template
first["labels"].append("urgent")
assert second["labels"] == ["urgent"]
assert first is second is template
```

The dictionary literal creates a dictionary, and the list literal creates a separate list object referenced by its `labels` entry. Both later assignments bind another name to the existing dictionary. They do not construct two job dictionaries.

```text
template --+
first -----+--> dictionary -- labels --> list [urgent]
second ----+
```

The brackets in the diagram show list contents, not another outer object. `first["labels"]` first follows the name to the dictionary, then follows the dictionary's entry to the list. `append` changes that list. Reading through `second` reaches the same dictionary and the same list, so it sees the change.

This collection of objects and references is an **object graph**. Its nodes are objects; its arrows are references. A bug involving shared state is often easier to locate by drawing this graph than by inspecting printed values alone.

**Try it:** after the experiment, what does `template["labels"]` contain?

**Answer:** `['urgent']`. All three names still reach the same dictionary. The word “template” gives the object no special protection against mutation.

## 2.1.1.2 Distinguish changing an object from changing a binding

A **mutable** object allows changes to its contents or state while retaining its identity. Lists and dictionaries are familiar examples. An **immutable** object does not support that kind of change under its type's contract; ordinary integers and strings are examples.

Rebinding is different from mutation. Assigning a new value to a plain name changes that name's association; it does not rewrite every alias of its previous object.

```python
original = {"labels": ["urgent"]}
first = original
second = original
first = {"labels": ["local"]}
assert first is not second
assert second is original
assert second["labels"] == ["urgent"]
assert first["labels"] == ["local"]

count = 4
previous = count
count = count + 1
assert count == 5
assert previous == 4
```

In the dictionary example, the final assignment creates a new dictionary and list, then redirects only `first`. In the integer example, addition produces the result value five and `count` is bound to that result. The integer four did not turn into five; `previous` still refers to four. We do not need to assume anything about integer caching or allocation to establish these values.

```text
before rebinding: first ----+
                  second ---+--> old dictionary

after rebinding:  first --------> new dictionary
                  second ------> old dictionary
```

The target of assignment matters. `name = value` binds a name. `job["labels"] = value` updates an entry in the dictionary named by `job`. Both use `=`, but the latter can be visible through every alias of that dictionary. A function that promises not to mutate an input must examine the targets it writes, not merely avoid calling methods named `append` or `update`.

## 2.1.1.3 Ask identity and equality the right questions

`is` asks whether two expressions identify the same object. `==` asks whether their objects compare equal according to their types. For ordinary lists, equal element values do not imply shared identity.

```python
left = ["queued"]
right = ["queued"]
alias = left
assert left == right
assert left is not right
assert alias is left
alias.append("running")
assert left == ["queued", "running"]
assert right == ["queued"]
```

The first assertion says the two separately constructed lists initially have equal contents. The identity assertions explain why only one changes. Inspecting `==` before mutation cannot tell you whether another reference will observe later mutation.

Python also supplies `id(obj)`, an integer identifying an object during its lifetime. The diagrams deliberately use descriptive labels instead of raw identity numbers: a number is less useful than a clear account of which live references reach which object. Do not treat an interpreter identity as a durable job ID or infer language guarantees from the numerical appearance of an address.

Use equality for value comparisons. For the singleton `None`, `value is None` deliberately tests that distinguished object. Numeric or string identities can depend on reuse and runtime optimizations; an application comparing their values should not replace `==` with `is`.

**Try it:** two dictionaries print the same labels. What check directly determines whether changing an entry through one changes that same dictionary through the other?

**Answer:** `first is second`. Equality checks content, not shared identity. For nested changes, also inspect the identity of the nested object being changed: distinct outer dictionaries can still refer to the same inner list.

## 2.1.1.4 An immutable container can reach mutable contents

A tuple fixes its element references. It does not recursively make every reachable object immutable. A one-element tuple needs a comma, as in `(labels,)`; parentheses alone would merely group the expression.

```python
labels = ["base"]
record = (labels,)
record[0].append("extra")
assert record[0] is labels
assert record == (["base", "extra"],)

try:
    record[0] = ["replacement"]
except TypeError:
    pass
else:
    raise AssertionError("tuple item replacement unexpectedly succeeded")
assert record[0] is labels
```

The successful statement follows the tuple's first reference to a list and mutates that list. The failed statement attempts to replace the tuple slot itself. The list can change while the tuple continues to refer to exactly the same list object.

```text
record --> tuple -- slot 0 --> list [base, extra]
                              ^
labels -----------------------+
```

This distinction matters when a returned “immutable record” contains a list or dictionary. Its fixed outer shape does not guarantee an unchanging view of its nested data. Earlier cache lessons retained values by reference; placing those values in a tuple would not automatically change their ownership.

Immutability also should not be used as a synonym for hashability. A tuple containing a list is still an immutable tuple, but cannot serve as an ordinary dictionary key because that element is unhashable. Detailed key rules belong to [2.1.4](README.md#topic-2-1-4). Here the practical point is narrower: inspect the reachable objects and the operation being attempted, not just the outer type's label.

## 2.1.1.5 Function parameters introduce another binding

Calling a function binds each parameter name to the supplied argument object. It does not automatically clone that object, and it does not make the parameter an alias for the caller's *variable name*. The distinction predicts both mutation and rebinding behavior.

```python
def label_then_replace(job):
    job["labels"].append("visited")
    job = {"labels": ["local replacement"]}
    return job

caller_job = {"labels": []}
returned_job = label_then_replace(caller_job)
assert caller_job == {"labels": ["visited"]}
assert returned_job == {"labels": ["local replacement"]}
assert returned_job is not caller_job
```

At function entry, local `job` and caller `caller_job` refer to the same dictionary. Appending through local `job` changes the shared inner list. The later plain-name assignment redirects the local binding to a new dictionary; it does not redirect `caller_job`. Returning the new dictionary lets the caller choose whether to bind a name to it.

```text
entry:
caller_job --+
local job ---+--> original dictionary --> labels list

before return:
caller_job -----> original dictionary --> [visited]
local job ------> replacement dictionary --> [local replacement]
```

The informal statement “Python passes by reference” often hides this distinction. The precise rule needed here is that the parameter is a new binding to the same argument object. Mutation through a shared object can be observed; rebinding the parameter does not rebind the caller's name.

A mutating helper should document its effect. A function that returns a replacement should make that return meaningful and expect the caller to use it. Returning a new object and assuming it replaces the caller's argument without assignment is a different bug from accidentally mutating the original.

**Try it:** call `label_then_replace(caller_job)` but ignore the return. Does the append still happen? Does the caller receive the replacement automatically?

**Answer:** the append still happens through the shared original. The replacement is returned but is not assigned to `caller_job`, so that caller binding continues to reach the original dictionary.

## 2.1.1.6 Augmented assignment can mutate and then assign

`+=` is **augmented assignment**: it performs an addition-like operation and stores its result back to the assignment target. Depending on the type, the operation may update the existing object in place. It is not universally equivalent in behavior to constructing a new value with `+` and binding a name to it.

```python
labels = ["base"]
alias = labels
labels += ["extra"]
assert labels is alias
assert alias == ["base", "extra"]

labels = ["base"]
alias = labels
labels = labels + ["extra"]
assert labels is not alias
assert alias == ["base"]
assert labels == ["base", "extra"]
```

For a built-in list, `+=` extends the list in place and stores that same list back to the name. Every alias observes the extension. List `+` constructs a new concatenated list, after which the assignment redirects only `labels`. For an ordinary integer, `count += 1` computes an integer result and rebinds the name rather than mutating the original integer.

A consequential edge case combines this rule with a tuple slot:

```python
box = (["base"],)
try:
    box[0] += ["extra"]
except TypeError:
    pass
else:
    raise AssertionError("tuple item write unexpectedly succeeded")
assert box == (["base", "extra"],)
```

First Python retrieves the list in slot zero. The list's in-place addition extends it. Augmented assignment then attempts to store its result back into tuple slot zero, which raises `TypeError`. The earlier list mutation has already happened. An exception is not a general rollback guarantee for a compound operation.

This behavior follows the sequence of operations; it does not require guessing interpreter bytecode. For application code, express the intended mutation plainly as `box[0].extend(...)` when that is truly the contract, or build an appropriate replacement instead of relying on a failing tuple assignment to undo earlier work.

## 2.1.1.7 Default values can outlive a single call

A default-argument expression is evaluated when its function definition executes. The resulting default object is reused for calls that omit that argument. It is not reconstructed simply because another call begins.

```python
def collect_bad(label, labels=[]):
    labels.append(label)
    return labels

first = collect_bad("A")
assert first == ["A"]
second = collect_bad("B")
assert second is first
assert first == ["A", "B"]
```

The default list is shared across those calls. `first` refers to it after the first return, so the later append changes what the earlier caller sees too. No global variable is necessary for this lifetime problem; the function retains the default object.

If omission should allocate a fresh list, use an explicit marker and construct inside the call:

```python
def collect(label, labels=None):
    if labels is None:
        labels = []
    labels.append(label)
    return labels

first = collect("A")
second = collect("B")
assert first == ["A"] and second == ["B"]
assert first is not second
provided = []
assert collect("C", provided) is provided
assert provided == ["C"]
```

Here `None` means “allocate when omitted or explicitly passed as None.” Passing an actual list deliberately asks the helper to mutate that supplied list. The fix changes default ownership, not every possible sharing relationship. If `None` is meaningful input data that must be distinguished from omission, use a separate sentinel object and define that contract explicitly.

An immutable default such as an empty tuple can also be appropriate when the function reads that default and builds its own mutable result. Merely replacing `[]` with `()` while retaining `append` would fail; the operations and ownership policy must change together.

## 2.1.1.8 Build a job with explicitly owned mutable fields

Return to the worker. We want each new job to have its own dictionary and label list. A caller may provide label strings, but neither later mutation of the caller's list nor tagging one job should alter another job's labels.

Use a narrow schema: owner is a nonempty ordinary string; labels are a list or tuple of ordinary strings. The labels may be empty, and individual label strings are accepted as supplied. These strings are immutable, so creating a fresh label list provides the ownership boundary this schema needs. Supporting arbitrary nested mutable payloads would require another contract; detailed copying strategies follow in 2.1.2.

The key construction is:

```text
return {"owner": owner, "labels": list(labels)}
```

`list(labels)` builds a new outer label sequence for this call. Its entries refer to the supplied string objects, which is intentional. The dictionary literal is also new. Using a tuple default lets an omitted labels argument supply a shared immutable source while every returned job receives a fresh mutable list.

The second helper, `tag_job`, deliberately mutates a job's label list and returns `None`. It assumes an unmodified job schema produced by the factory and validates the incoming label before appending. This is an in-process ownership example, not an authentication system: an owner string does not prove the caller has authority over a real tenant or resource.

Here is the complete runnable reference. Save it as `job_ownership.py` and run `python3 job_ownership.py`. The `unittest` class contains four focused public-behavior tests; its assertion methods check equality, shared identity, and specific validation failures.

```python
import unittest


def make_job(owner, labels=()):
    if type(owner) is not str:
        raise TypeError("owner must be a string")
    if not owner:
        raise ValueError("owner must not be empty")
    if type(labels) not in (list, tuple):
        raise TypeError("labels must be a list or tuple")
    if any(type(label) is not str for label in labels):
        raise TypeError("labels must contain strings")
    return {"owner": owner, "labels": list(labels)}


def tag_job(job, label):
    if type(label) is not str:
        raise TypeError("label must be a string")
    job["labels"].append(label)


class JobOwnershipTests(unittest.TestCase):
    def test_omitted_labels_are_owned_per_job(self):
        first = make_job("A")
        second = make_job("B")
        self.assertIsNot(first, second)
        self.assertIsNot(first["labels"], second["labels"])
        self.assertIsNone(tag_job(first, "urgent"))
        self.assertEqual(first["labels"], ["urgent"])
        self.assertEqual(second["labels"], [])

    def test_input_label_container_is_independent(self):
        supplied = ["base"]
        job = make_job("A", supplied)
        self.assertIsNot(job["labels"], supplied)
        tag_job(job, "urgent")
        self.assertEqual(supplied, ["base"])
        supplied.append("later")
        self.assertEqual(job["labels"], ["base", "urgent"])

    def test_alias_of_a_returned_job_observes_deliberate_mutation(self):
        job = make_job("A", ("base",))
        alias = job
        tag_job(alias, "urgent")
        self.assertIs(alias, job)
        self.assertEqual(job["labels"], ["base", "urgent"])
        with self.assertRaises(TypeError):
            tag_job(job, None)
        self.assertEqual(job["labels"], ["base", "urgent"])

    def test_invalid_factory_inputs(self):
        cases = [(None, (), TypeError), ("", (), ValueError),
                 ("A", None, TypeError), ("A", "base", TypeError),
                 ("A", [["nested"]], TypeError), ("A", [1], TypeError)]
        for owner, labels, error in cases:
            with self.subTest(owner=owner, labels=labels):
                with self.assertRaises(error):
                    make_job(owner, labels)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports four tests and `OK`; timings and formatting may vary. Notice the limits of the guarantee: two separate factory calls own separate mutable fields, but assigning `alias = job` afterward deliberately creates a shared reference to the returned job. A factory cannot prevent callers from introducing aliases to mutable results.

For k supplied labels, validation and construction use O(k) element work and O(k) new list entries, plus a fixed-size dictionary, under bounded-cost element handling. Label text is not recursively copied. This is an ownership argument and an analytical storage count, not a memory benchmark or a universal copying policy.

## 2.1.1.9 Trace the operation, then choose an ownership policy

When investigating a surprising change, first identify the exact target. Does the statement bind a name, replace a container entry, mutate a reachable object, or combine several of those effects? Then draw all references that can reach that target. Printed equality alone cannot answer the ownership question.

A hypothetical backend can share immutable configuration values and construct fresh request-owned mutable fields. If callers are allowed to share a mutable object, document which operations mutate it and who coordinates those operations. Sequential alias bugs already matter; adding threads or asynchronous interleaving introduces further coordination questions that the reference does not solve.

In a hypothetical GenAI conversation builder, accidentally sharing one message list between requests can mix histories. A new outer record does not establish isolation if it still reaches a shared mutable message list. Conversely, rebinding a local parameter to a fresh list does not repair a caller's already-shared object. Trace the actual graph and state which boundary creates independent mutable state. Do not treat an owner label or an outer tuple as enforcement of isolation.

**Try it:** `shared = []; left = {"items": shared}; right = {"items": shared}`. Predict the effects of `left["items"].append(1)` and then `left["items"] = []` on `right`.

**Answer:** the append changes the common list, so right sees `[1]`. Replacing left's dictionary entry then redirects only that entry to a new list. Right continues to reach the old list containing one. The dictionaries were distinct throughout; the first shared object was their list value.

For independent practice, add a reset operation and choose its contract before writing it. Should `reset_labels(job)` clear the existing list so observers of that list see emptiness, or replace `job["labels"]` so existing observers retain the old list? **Solution direction:** the first contract uses `job["labels"].clear()`, while the second assigns a fresh empty list to the dictionary entry. Save `observed = job["labels"]` before resetting and test its identity and contents afterward. Both can be valid policies, but they are observably different. This reset variation is not implemented in the reference.

Names tell you how to reach objects; they do not make those objects private. Mutation changes a shared destination, while rebinding redirects one route to it. Make that distinction visible, and ownership becomes something you can explain and test instead of something variable names merely suggest.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: Data model — Objects, values and types](https://docs.python.org/3.13/reference/datamodel.html#objects-values-and-types). Supports object identity, mutability, type-dependent behavior, immutable containers referencing mutable objects, and distinctions between language behavior and implementation identity details.
- Python Software Foundation, [Python 3.13 Language Reference: Simple statements — Augmented assignment statements](https://docs.python.org/3.13/reference/simple_stmts.html#augmented-assignment-statements), with the preceding assignment section. Supports name rebinding versus item/attribute assignment, in-place augmented behavior, evaluation followed by assignment, and the tuple/list partial-effect explanation.
- Python Software Foundation, [Python 3.13 Tutorial: More Control Flow Tools — Default Argument Values](https://docs.python.org/3.13/tutorial/controlflow.html#default-argument-values), with Defining Functions. Supports local parameter bindings, argument-object sharing, definition-time default evaluation, and allocating mutable defaults within a call.
- Python Software Foundation, [Python 3.13: Built-in Types, Sequence Types](https://docs.python.org/3.13/library/stdtypes.html#typesseq), with mutable-sequence and tuple discussions. Supports list mutation, concatenation, tuple element restrictions, singleton None, and mutating methods returning None when they do not return a distinct result.

Verification: all nine guided Python experiments were executed independently with assertions enabled on CPython 3.13.11 and passed. The final job-ownership reference was extracted into a standalone program; all four unittest tests passed. Checks covered aliases, mutation and rebinding, equality versus identity, nested tuple/list behavior, parameter sharing and local replacement, list addition versus augmented assignment, mutation preceding a failed tuple write, shared default lifetime and per-call allocation, owned job label containers, deliberate result aliases, and invalid inputs. All four official sources were inspected and returned HTTP 200; their fragment anchors were checked. Relative links, roadmap numbering, ASCII diagram widths, whitespace, and README links to all thirty-four QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No deep-copy implementation, reset variation, runtime-address assumption, memory benchmark, synchronization mechanism, external service, or UI was implemented or tested; their discussion identifies scope and ownership boundaries rather than claiming those guarantees.

Verified on: 2026-12-09
