<a id="topic-2-1-3"></a>

# 2.1.3 List vs tuple

A batch builder appends jobs as they arrive. A downstream component receives the batch and assumes its membership will stay fixed. Passing the builder's list lets a later append silently change what the consumer sees. Converting that list to a tuple fixes the sequence of entries—but if those entries are mutable dictionaries, it does not freeze the jobs themselves.

Choosing between list and tuple is therefore an API decision about allowed changes and the meaning of positions. Memory layout and performance can inform that decision, but they do not replace an ownership contract.

**Scope:** only [study unit 2.1.3](README.md#topic-2-1-3): shared sequence operations, list mutation, tuple packing and unpacking, conventional collection/record roles, conversion boundaries, conditional hashability, and CPython storage implications. A small batch-publication function demonstrates an immutable result under a narrow schema. Detailed hash/equality rules remain in [2.1.4](README.md#topic-2-1-4).

**Prerequisites:** [2.1.1 References and mutability](QA-2.1.1-mutability-immutability-and-references.md#topic-2-1-1) and [2.1.2 Copy depth and ownership](QA-2.1.2-shallow-copy-vs-deepcopy.md#topic-2-1-2). We apply those object-graph ideas to container choice rather than reteaching aliasing or deep copy. Basic literals, indexing, loops, and functions are assumed. All batch and service scenarios are hypothetical.

**Setup:** CPython 3.13, standard library only; storage observations are pinned to CPython v3.13.11 headers, and verification records the executable version. Small Python experiments are independently runnable. The complete reference later is self-contained. Inputs are ordinary built-ins and remain stable during each call. No external service, UI, concurrent snapshot, or persistence mechanism is implemented.

## 2.1.3.1 Begin with the operations both containers support

A **sequence** has an order and indexed positions. Lists and tuples both preserve element order, permit repeated values, support iteration, report their length, and provide indexing and slicing. Neither becomes a set merely because the elements happen to be unique.

```python
jobs = ["A", "B", "A"]
fixed = ("A", "B", "A")
assert len(jobs) == len(fixed) == 3
assert jobs[0] == fixed[0] == "A"
assert jobs[-1] == fixed[-1] == "A"
assert jobs[1:] == ["B", "A"]
assert fixed[1:] == ("B", "A")
assert "B" in jobs and "B" in fixed
assert jobs != fixed
```

Negative indexing counts from the end; minus one selects the final item. Slicing keeps the selected elements in a new sequence result of the corresponding built-in type. It is not a deep copy of nested objects, as 2.1.2 established. Empty lists and tuples are `[]` and `()`.

The final inequality is intentional: a list and tuple do not compare equal merely because their corresponding elements compare equal. Container type can therefore be observable even when an API only reads positions. If a caller is promised a tuple, returning a list is not automatically interchangeable.

The decisive behavioral difference is structural mutability. A list permits replacing, adding, removing, and rearranging its elements. A tuple's element references and length remain fixed through ordinary Python operations. Rebinding a name from one tuple to another is still allowed; it does not mutate the previous tuple.

## 2.1.3.2 Let list mutation describe a growing collection

For a builder collecting jobs, append and replacement can express the intended work directly:

```python
jobs = ["A"]
alias = jobs
jobs.append("B")
jobs[0] = "A-revised"
assert alias == ["A-revised", "B"]
removed = jobs.pop()
assert removed == "B"
assert jobs == ["A-revised"]

fixed = ("A",)
alias = fixed
fixed += ("B",)
assert fixed == ("A", "B")
assert alias == ("A",)
```

The list operations change the shared list. `pop` removes and returns an item; `append` changes the list and returns `None`. The tuple addition constructs a concatenated result and rebinds `fixed`, so its old alias retains the original one-element tuple. This is the augmented-assignment distinction from 2.1.1 applied to a different built-in type.

A common convention is to use a list for a collection whose members are processed in the same role: jobs, tokens, scores, or rows. A tuple often represents a fixed record whose positions have different meanings, such as `(job_id, priority)`. These are design conventions, not runtime rules. A tuple may contain a hundred homogeneous scores; a list may contain a string, integer, and dictionary. Python does not validate a record schema simply because parentheses are used.

Position-based records also have a readability limit. If callers repeatedly forget which of seven tuple positions is the timeout, a named record or class can express the contract more clearly. Later units cover named structures and data classes. Choose names when they help readers, rather than treating “use tuple for records” as an obligation to encode every domain object positionally.

**Try it:** a function computes two values and returns `result, elapsed`. Does Python return two separate objects through two return channels?

**Answer:** the comma packs a tuple containing references to those two result objects. The caller may bind one name to that tuple or unpack its two positions. There is one returned object.

## 2.1.3.3 Read the comma and the unpacking target

For a nonempty tuple expression, commas establish the tuple; parentheses normally group it and improve clarity. A one-element tuple needs a trailing comma.

```python
single = ("A",)
grouped = ("A")
record = "A", 3
assert type(single) is tuple and len(single) == 1
assert type(grouped) is str
assert record == ("A", 3)

job_id, priority = record
assert job_id == "A" and priority == 3
first, *rest = (10, 20, 30)
assert first == 10
assert rest == [20, 30]

try:
    left, right = (10,)
except ValueError:
    pass
else:
    raise AssertionError("wrong-length unpacking unexpectedly succeeded")
```

Plain unpacking assigns successive elements to its target names and requires the correct number of elements. The starred target collects the remaining elements into a **list**, even when the source is a tuple. That output type belongs to the unpacking rule; it is not evidence that the original tuple changed.

Unpacking works with other suitable iterables too, not just tuples. It does not enforce that `job_id` is a string or `priority` is an integer. A wrong count raises `ValueError`, while wrong field meanings need explicit validation.

Compare `("A",)` with `tuple("A")`: the former explicitly contains one string, while the constructor consumes its input's elements. For a longer string, `tuple("AB")` contains `"A"` and `"B"`, not one `"AB"` element. Do not use a constructor without asking whether its argument is one item or a source of items.

## 2.1.3.4 Decide what converting a list actually publishes

Suppose the consumer requires fixed membership while the builder continues collecting:

```python
draft = [{"job_id": "A"}]
published = tuple(draft)
draft.append({"job_id": "B"})
assert len(published) == 1
assert len(draft) == 2
assert published[0] is draft[0]
draft[0]["job_id"] = "A-revised"
assert published[0]["job_id"] == "A-revised"
```

The tuple captures the sequence of element references encountered during conversion. Appending another reference to the list afterward does not append to the tuple. Editing the dictionary already referenced by both containers remains visible through both.

```text
draft -----> list -- slot 0 --+
                             +--> job dictionary
published -> tuple - slot 0 --+
```

This is a snapshot of membership and order, not a recursively immutable snapshot of job data. The distinction follows directly from 2.1.2, and it should appear in the API's promise. A tuple containing dictionaries can be a valid result when shared record mutation is intentional. It is not enough when callers require job values never to change.

The reverse conversion `list(existing_tuple)` gives a mutable outer list but does not recursively clone its elements. `tuple(existing_tuple)` may return that tuple unchanged; using a constructor is not a universal request for a fresh identity. When the contents are already immutable, identity reuse can be entirely appropriate.

**Try it:** would replacing `published` with `tuple(draft.copy())` isolate the dictionaries?

**Answer:** no. Both operations make or reuse outer sequence storage while retaining the same dictionary references. Copying the list twice does not add a copy of each record. Define the required data ownership before choosing another outer-container operation.

## 2.1.3.5 Hashability depends on the contents too

A **hashable** value can participate in the hash/equality contract used by dictionary keys and set members. Lists are not hashable. Tuples can be hashable when all their elements are hashable. An immutable tuple containing a mutable list still fails that condition.

```python
lookup = {("tenant-A", 4): "cached"}
assert lookup[("tenant-A", 4)] == "cached"

nested = (["A"],)
try:
    hash(nested)
except TypeError:
    pass
else:
    raise AssertionError("tuple containing a list unexpectedly hashable")
nested[0].append("B")
assert nested == (["A", "B"],)
```

The same tuple both rejects hashing and permits mutation of the reachable list. Neither fact contradicts its fixed outer element references. “Tuple” is not a synonym for “deeply immutable” or “valid dictionary key.” The next study unit develops the full equality/hash rules; do not invent a key policy from container shape alone.

A tuple key also needs the right application fields. A hypothetical cache key containing only a job ID may omit tenant or revision identity even though it is perfectly hashable. Hashability establishes eligibility for a container operation, not authorization, freshness, or the correctness of the key's business meaning.

## 2.1.3.6 Publish an immutable batch under an explicit schema

We can make a stronger guarantee if the data schema permits it. Let an input batch be an ordinary list or tuple of two-item rows. Each row is a list or tuple containing a nonempty ordinary string label and an ordinary integer priority. Negative priorities and duplicate rows are permitted; Boolean priorities are rejected. The function preserves input order.

The output is a tuple of two-item tuples, with only immutable string/integer leaves. It is independent of later replacement, append, or removal operations on the input's outer sequence and row containers. The function does not promise to validate a real job's existence or permissions.

Build it one row at a time. Check the row container and length, unpack its two fields, then validate their types and values. Append a newly constructed pair to a local list. That list is convenient while the result grows; convert it to a tuple once construction finishes.

The final step is:

```text
published.append((label, priority))
...
return tuple(published)
```

This combines the two roles rather than declaring one container universally better. Construction benefits from list append. Publication fixes order and membership. Rebuilding each row and restricting its leaves supply the deeper guarantee that converting the outer list alone could not provide.

Here is the complete self-contained reference. Save it as `batch_snapshot.py` and run `python3 batch_snapshot.py`. The five tests check input independence, forbidden result mutation, supported boundaries, validation, and continued ordinary sequence use.

```python
import unittest


def publish_batch(rows):
    if type(rows) not in (list, tuple):
        raise TypeError("batch must be a list or tuple")
    published = []
    for row in rows:
        if type(row) not in (list, tuple):
            raise TypeError("rows must be lists or tuples")
        if len(row) != 2:
            raise ValueError("each row must have two fields")
        label, priority = row
        if type(label) is not str:
            raise TypeError("label must be a string")
        if not label:
            raise ValueError("label must not be empty")
        if type(priority) is not int:
            raise TypeError("priority must be an integer")
        published.append((label, priority))
    return tuple(published)


class BatchSnapshotTests(unittest.TestCase):
    def test_mutable_input_is_independent_after_publication(self):
        draft = [["A", 2], ["B", 1]]
        result = publish_batch(draft)
        self.assertEqual(result, (("A", 2), ("B", 1)))
        draft[0][0] = "changed"
        draft[1].append("extra")
        draft.append(["C", 3])
        self.assertEqual(result, (("A", 2), ("B", 1)))

    def test_outer_and_inner_result_slots_cannot_be_replaced(self):
        result = publish_batch([["A", 2]])
        with self.assertRaises(TypeError):
            result[0] = ("B", 3)
        with self.assertRaises(TypeError):
            result[0][0] = "B"
        self.assertEqual(result, (("A", 2),))

    def test_empty_tuple_input_duplicates_and_signed_priorities(self):
        self.assertEqual(publish_batch([]), ())
        self.assertEqual(publish_batch(()), ())
        rows = (("A", -2), ("A", -2))
        self.assertEqual(publish_batch(rows), rows)

    def test_validation_preserves_the_callers_rows(self):
        cases = [(None, TypeError), ([None], TypeError),
                 ([["A"]], ValueError), ([["A", 1, 2]], ValueError),
                 ([[1, 2]], TypeError), ([["", 2]], ValueError),
                 ([["A", True]], TypeError), ([["A", 1.0]], TypeError)]
        for rows, error in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(error):
                    publish_batch(rows)
        rows = [["valid", 1], ["bad", True]]
        with self.assertRaises(TypeError):
            publish_batch(rows)
        self.assertEqual(rows, [["valid", 1], ["bad", True]])

    def test_sequence_consumers_still_work(self):
        result = publish_batch([["A", 2], ["B", 1]])
        label, priority = result[0]
        self.assertEqual((label, priority), ("A", 2))
        self.assertEqual([name for name, score in result], ["A", "B"])
        ranked = sorted(result, key=lambda row: row[1])
        self.assertIs(type(ranked), list)
        self.assertEqual(ranked, [("B", 1), ("A", 2)])
        self.assertEqual(result, (("A", 2), ("B", 1)))


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports five tests and `OK`; timing and formatting may vary. A failed validation may leave a partially constructed *local* list that is discarded when the call raises. It does not mutate caller rows or return a partially accepted batch. Concurrent mutation of those rows is outside the stable-input assumption, so this is not an atomic publication protocol across threads or processes.

For n rows, validation and construction take O(n) field/entry work and create O(n) output references under bounded-cost field handling. Existing string and integer objects are reused intentionally. The result is immutable for this schema because every reachable field is immutable—not merely because the outer object is a tuple. Accepting arbitrary dictionaries as fields would require revisiting that argument.

## 2.1.3.7 Explain storage without claiming tuples are always faster

The language promises behavior, not a universal object layout. In the pinned CPython headers, a list has a reference to a separate element-pointer array and tracks allocated capacity in addition to current length. A tuple stores its fixed element slots in the variable-size tuple allocation. A pointer here is the implementation-level reference to an element object; neither representation embeds arbitrary payload objects directly into each slot.

```text
CPython list:
list header --> element-reference array --> element objects
                 capacity may exceed length

CPython tuple:
[tuple header | fixed reference slots] --> element objects
```

The shapes help explain why a list can reserve room for growth and why a fixed tuple does not need the same capacity bookkeeping. They do not establish one universal byte saving for every construction history or a speed ratio for all operations. Object headers, allocator behavior, architecture, length, and payload sharing affect measurements.

At the Python API level a tuple is immutable after construction. CPython's internal construction helpers can populate a tuple while it is being built and not yet exposed to callers. Finding an internal slot-writing macro in the source does not make replacing an existing tuple element a supported Python operation.

Both representations provide direct indexing under the usual CPython cost model. Iteration and membership search can inspect many elements; a tuple is not a faster-search index just because it is fixed. List append has amortized constant structural cost under the growth analysis in [1.1.2](QA-1.1-foundations.md#topic-1-1-2). Inserting at the front or deleting near the front can shift many references.

Repeatedly concatenating a growing tuple constructs new outer sequences and copies references. Building n entries with `result += (item,)` can therefore require quadratic total reference copying. Prefer a list during incremental construction, then convert once when fixed publication is useful. This is an algorithmic work argument, not a timing comparison between two tiny literals.

Sorting follows the same distinction. `list.sort()` mutates a list; `sorted(sequence)` returns a list even when given a tuple. If the consumer requires a tuple of sorted entries, make that final conversion explicitly. The [sorting-internals lesson](QA-1.6.5-sorting-internals.md#topic-1-6-5) explains the stability and temporary-storage behavior; changing the output container does not remove the sorting work.

## 2.1.3.8 Choose the guarantee before choosing the punctuation

| Requirement | Useful default | Remaining obligation |
| --- | --- | --- |
| Grow or edit an ordered collection | List | Define who may mutate shared data |
| Return a small fixed positional record | Tuple | State each position's meaning |
| Publish fixed membership/order | Tuple conversion | Decide whether descendants may remain shared |
| Publish fixed values under a schema | Immutable leaves and reconstructed fixed containers | Validate that schema and its assumptions |
| Need a dictionary key | A genuinely hashable key representation | Include all relevant identity fields |

These defaults express intent rather than rules about homogeneous versus heterogeneous data. A fixed batch of same-kind records can be a tuple; a working record builder can temporarily use a list. Type choice should make permitted operations and ownership easier for callers to understand.

A hypothetical GenAI pipeline might return a tuple of message dictionaries to stop callers from appending to its published sequence. That protects one boundary but still permits changing message contents. If immutability of the messages is required, define a suitable immutable representation or ownership policy too. A tuple does not enforce authorization or prove that a result remains current after the source changes.

**Try it:** add a metadata list as a third field to the published batch rows. Is the function's existing “immutable result” argument still valid if it simply puts that list into each output tuple?

**Answer:** no. The metadata list becomes a reachable mutable object. Either restrict metadata to an immutable representation, deliberately share it and weaken the contract, or construct a new representation matching the required ownership. A shallow new tuple around that same list cannot preserve the old guarantee.

For independent practice, extend `publish_batch` with a stable priority-order option. **Solution direction:** first validate and reconstruct rows as now, then use a stable sort on the local result by priority and publish a tuple. Preserve arrival order for equal priorities, preserve caller inputs, and test both ascending priorities and ties. Do not mutate the caller's list to produce the ordered output. This option is not implemented in the reference.

Lists and tuples share the sequence idea but expose different structural permissions. A tuple can fix the route to an object without freezing that object's contents. Choose the container and the reachable data together, and the API can promise exactly what its representation enforces.

## Sources

- Python Software Foundation, [Python 3.13: Built-in Types, Sequence Types](https://docs.python.org/3.13/library/stdtypes.html#typesseq), including Lists, Tuples, and immutable/mutable sequence operations. Supports construction syntax, shared operations, type-sensitive sequence equality, tuple reuse on conversion, conditional hashability, shallow elements, and immutable-concatenation costs.
- Python Software Foundation, [Python 3.13 Language Reference: Assignment statements](https://docs.python.org/3.13/reference/simple_stmts.html#assignment-statements), including augmented assignment. Supports unpacking targets, the starred target's list result, arity requirements, and the distinction between item changes and rebinding.
- CPython contributors, [v3.13.11 `Include/cpython/listobject.h`](https://github.com/python/cpython/blob/v3.13.11/Include/cpython/listobject.h). Primary layout evidence for a separate item-pointer array, current size, allocated capacity, and direct slot access. It is not a portable object-size measurement or a claim about every Python implementation.
- CPython contributors, [v3.13.11 `Include/cpython/tupleobject.h`](https://github.com/python/cpython/blob/v3.13.11/Include/cpython/tupleobject.h). Primary layout and construction evidence for fixed element slots in a variable-size tuple object and the restricted purpose of internal construction writes.

Verification: all five guided Python experiments were executed independently with assertions enabled on CPython 3.13.11 and passed. The batch-publication reference was extracted into a standalone program; all five unittest tests passed. Checks cover common sequence operations, list/tuple inequality, list mutation versus tuple rebinding, packing and starred unpacking, wrong-length unpacking, outer tuple publication with shared mutable records, conditional tuple hashability, reconstructed immutable batch rows, input independence, prohibited result-slot replacement, empty/duplicate/signed-priority cases, invalid inputs without caller mutation, and ordinary sequence consumers. All four official references were inspected and returned HTTP 200; documentation fragments were checked. Pinned raw CPython headers also returned HTTP 200 and were inspected for element storage, capacity, and construction restrictions. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty-six QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No timing or byte-size benchmark, sorted-publication option, concurrent snapshot, application service, or UI was implemented or tested; the text distinguishes language contracts, pinned layouts, and application ownership assumptions.

Verified on: 2026-12-09
