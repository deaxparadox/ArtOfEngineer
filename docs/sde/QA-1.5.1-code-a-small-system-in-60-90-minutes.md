<a id="topic-1-5-1"></a>

# 1.5.1 Code a small system in 60–90 minutes

Forty minutes into a coding exercise, you have a diagram, several base classes, and an unfinished command parser. You still cannot create a task, finish it, and show the result. The difficulty was not a missing design pattern. You postponed the first complete behavior until too many unfinished pieces depended on one another.

A small system becomes manageable when you make its promises explicit, build one observable path through it, and preserve that working path as you add behavior. Time pressure makes this discipline more valuable: every additional feature must have a reason to exist and a way to check it.

**Scope:** only [study unit 1.5.1](README.md#topic-1-5-1): scoping, designing, incrementally implementing, testing, and handing over a small system under a 60–90 minute practice constraint. We use a hypothetical in-memory task board. The parking-lot, Splitwise, and LRU-cache implementations remain separate later study units. The schedule below is an author-designed practice plan, not a claim about any employer's interview format.

**Prerequisites:** Python classes, instance methods, dictionaries, and tuples; [1.4.1 Clarifying requirements](QA-1.4.1-restate-and-clarify-requirements.md#topic-1-4-1), [1.4.3 Correctness and edge cases](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3), and [1.4.4 Coding and testing](QA-1.4.4-code-test-and-think-aloud.md#topic-1-4-4). We explain the data-class syntax and failure conventions as they appear.

**Setup:** CPython 3.13, standard library only. The partial fragments in `text` fences explain pieces of the implementation; they are not standalone programs. The complete Python reference later runs independently. Its callers are ordinary Python code and tests; no web interface, database, external service, model, or background worker is involved. Calls are sequential, and callers use the public methods without modifying private attributes or deliberately bypassing frozen-record protections. Resource exhaustion and process failure are outside the local guarantees.

## 1.5.1.1 Turn a broad request into a finishable contract

Start with this hypothetical request: “Build a task manager. Users should add tasks and mark them done.” It leaves several consequential choices open. Does a task have an owner? Can two tasks share a title? Does restarting the program lose the data? Is completing an already-completed task an error?

Each answer changes implementation or testing. Use the clarification method from 1.4.1 to agree on the smallest required behavior before deciding how many classes to write. For this lesson, the agreed contract is:

| Operation | Successful behavior | Rejection behavior |
| --- | --- | --- |
| `add(title)` | Trim surrounding whitespace; create an open task with the next ID | Non-string: `TypeError`; blank after trimming: `ValueError` |
| `get(task_id)` | Return the current task record | Non-integer: `TypeError`; nonpositive integer: `ValueError`; unknown positive ID: `KeyError` |
| `complete(task_id)` | Change an open task to done and return its new record | Same ID errors as `get`; already done: `ValueError` |
| `list_tasks(status=None)` | Return a tuple in creation order, optionally filtered by status | Non-string non-`None` filter: `TypeError`; string other than `open` or `done`: `ValueError` |

IDs begin at one and increase after each successful addition to this board. Two tasks may share a title; identity comes from the ID. Boolean values are rejected as IDs even though Python makes `bool` a subclass of `int`. Empty results are empty tuples. Normal validation and lookup failures leave the board unchanged.

There is one board with no users or permissions in the exercise. Each board instance has independent state. Data lives only in that process and is lost when the instance is discarded. Deletion, editing, reopening, persistence, command parsing, authentication, concurrent access, and remote retries are outside the agreed scope. Those are useful future requirements, but they cannot be silently treated as implemented.

An **acceptance example** is an observable interaction that the finished system must satisfy. Here is the first one, expressed without implementation details:

```text
add("  Draft proposal  ") -> task 1, open, trimmed title
get(1)                    -> task 1, open
complete(1)               -> task 1, done
list_tasks("open")        -> empty tuple
get(1)                    -> task 1, done
```

This example crosses creation, storage, lookup, transition, and filtering. It gives the design a destination. A class diagram alone cannot demonstrate these promises.

**Try it:** should `add("Draft proposal")` twice return one shared task or two different IDs?

**Answer:** two different IDs. Duplicate titles are permitted, and no duplicate-request identifier exists in this interface. Treating a repeated title as the same task would invent a rule that also prevents intentionally identical tasks.

## 1.5.1.2 Plan around working behavior

A **vertical slice** is a small behavior implemented through every component it needs. Our first slice is `add` followed by `get`, with a check of the returned record. It is thin in features but complete in observable behavior. A **horizontal layer** would be, for example, defining every proposed storage interface before any operation can run.

Horizontal work can be useful when requirements demand it. Here, however, a storage abstraction, factory, and event dispatcher have no agreed second implementation or event consumer. They add unfinished connections before the first acceptance example works. Begin with one record and one state-owning board; extract another responsibility when actual behavior requires it.

For a 75-minute practice session, one possible budget is:

| Elapsed minutes | Deliverable |
| --- | --- |
| 0–8 | Confirm operations, errors, exclusions, and one acceptance example |
| 8–15 | Trace state and choose the record and board interface |
| 15–30 | Run `add` and `get` with focused checks |
| 30–48 | Add completion and filtered listing; check each as it lands |
| 48–63 | Exercise failures, unchanged state, and independent boards |
| 63–75 | Rerun the complete suite; simplify and demonstrate the handoff |

These are suggested checkpoints, not measured completion times. Tests appear at every stage; the dedicated verification period explores interactions and gaps. For a shorter session, negotiate fewer required behaviors early. If a required operation remains unfinished, report it plainly rather than replacing it with a decorative interface. Extra time can fund a well-justified extension after the baseline still runs.

At each checkpoint ask: “What can a caller successfully do now, and what evidence shows it?” If the answer is only “several classes exist,” bring the next change closer to a runnable operation. When progress stops, use [1.4.5](QA-1.4.5-handle-being-stuck.md#topic-1-4-5) to identify the specific missing decision.

## 1.5.1.3 Trace the state before choosing the representation

A task needs three values: its ID, title, and status. The board needs to find tasks by ID and remember which ID to allocate next. A dictionary keyed by ID directly serves lookup; a separate list of IDs would duplicate ordering state without adding required behavior.

Python dictionaries preserve insertion order. Updating an existing key leaves its position unchanged. Because our board neither deletes nor reinserts tasks, dictionary value order is also task creation order. This is a documented language behavior in Python 3.13, not an accidental order observed in one run.

Trace two additions and one completion:

```text
operation          next_id before   stored after
add("Draft")       1                1 -> Draft, open
add("Review")      2                1 -> Draft, open
                                    2 -> Review, open
complete(1)        3                1 -> Draft, done
                                    2 -> Review, open
```

The completion changes a task's status without consuming an ID or moving task one behind task two. `next_id` remains three. Filtering for open tasks now returns only task two.

The permitted **state transition**, meaning a change from one allowed status to another, is deliberately small:

```text
add(title) --> open -- complete(id) --> done

complete(done task) --> error; stored state unchanged
get / list         --> read; stored state unchanged
```

A status field alone does not enforce this diagram. The board must reject an illegal transition before changing the stored record. Similarly, the diagram does not promise that completing a task sends a notification or performs external work. Its entire effect is the local state change shown.

From this trace we can state the conditions every successful operation must preserve: each stored key matches its record's ID; IDs are unique within the board; titles are trimmed and nonempty; status is open or done; and the next ID is greater than every allocated ID. These conditions are **invariants**, the always-valid relationships introduced in 1.4.3. They describe reachable board state under the stated calling assumptions, not arbitrary objects a caller constructs independently.

## 1.5.1.4 Build creation and lookup first

A caller receiving a record should not be able to write `task.status = "done"` and bypass the board's transition policy. We will use a frozen data class as a small record. A **data class** is a Python class for which `@dataclass` generates routine methods, including initialization, representation, and field-based equality. The `@` line applies that generation to the class immediately below it.

This is the record definition, shown as a partial fragment:

```text
@dataclass(frozen=True)
class Task:
    task_id: int
    title: str
    status: str
```

The annotations describe the intended field types; they do not validate values at runtime. `Task(1, "Draft", "open")` constructs a record. With `frozen=True`, ordinary field assignment raises `FrozenInstanceError`. This is an interface discipline, not a security boundary against hostile Python code. Frozen records also do not recursively freeze mutable fields, so this design intentionally uses only integer and string fields.

The board constructor creates an empty dictionary and sets `_next_id` to one. A leading underscore signals an internal implementation attribute; Python does not make it inaccessible. State belongs to each instance, preventing a second board from inheriting the first board's tasks.

Now construct `add`. Validate the title before using a string operation, then trim it before checking emptiness. Only after both checks should we allocate a record and store it. The following fragment is a method of `TaskBoard`:

```text
def add(self, title):
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    title = title.strip()
    if not title:
        raise ValueError("title must not be blank")
    task = Task(self._next_id, title, "open")
    self._tasks[task.task_id] = task
    self._next_id += 1
    return task
```

`strip()` removes surrounding whitespace; it does not rewrite the title's interior. `raise` exits the normal path with the specified exception. No board mutation has occurred at either validation failure. On success, the dictionary stores the new record before the counter advances.

For `add("  Draft  ")`, the local title becomes `"Draft"`, the new record receives ID one, the dictionary gains key one, and the next ID becomes two. A subsequent `add("   ")` raises `ValueError` before creating a record. The next valid addition still gets ID two. We make no crash-recovery or allocation-failure guarantee for the several operations inside this method.

Lookup validates its boundary and delegates missing-key behavior to the dictionary:

```text
def get(self, task_id):
    if type(task_id) is not int:
        raise TypeError("task_id must be an integer")
    if task_id <= 0:
        raise ValueError("task_id must be positive")
    return self._tasks[task_id]
```

The exact-type check implements our deliberate ordinary-integer-only ID policy and rejects `True`. A positive integer that has no entry produces `KeyError`. This distinguishes a malformed identifier from a well-formed identifier naming no task.

At this point, pause and run a small check once these pieces are assembled: add a padded title, retrieve its ID, and compare the record's fields. Then reject a blank title and confirm the next valid addition receives the expected ID. Those checks establish a working slice before we add another behavior.

## 1.5.1.5 Extend the working path without leaking mutable state

Completion starts by calling `get`, so it shares exactly the same ID checks and absence behavior. Next it checks the current status. Only a legal transition reaches the replacement assignment:

```text
def complete(self, task_id):
    task = self.get(task_id)
    if task.status != "open":
        raise ValueError("task is already done")
    updated = Task(task.task_id, task.title, "done")
    self._tasks[task_id] = updated
    return updated
```

We create a new record instead of mutating the old one. If a caller retained the original open record, that object remains a description of the earlier state. A fresh `get` returns the current done record. The board's current mapping is the authority; a previously returned value is not a live subscription to later updates.

```text
before complete(1):
caller old --> Task(1, "Draft", "open") <-- board[1]

after complete(1):
caller old --> Task(1, "Draft", "open")
board[1]   --> Task(1, "Draft", "done") <-- returned new
```

Why reject completion before assigning anything? If we altered a task first and then decided the command was invalid, the caller would receive an error after the state had changed. Here the old state is checked first, and the only store occurs on the successful path.

Listing also needs a boundary policy. `None` means no filter. A supplied string must exactly match an allowed status. Then collect matching records into a tuple:

```text
return tuple(
    task for task in self._tasks.values()
    if status is None or task.status == status
)
```

The expression inside `tuple(...)` yields each qualifying record; `tuple` consumes it immediately. The result is a snapshot of record references, not a live dictionary view. With our frozen records and replacement updates, subsequent board changes do not alter records already in that tuple. Returning the dictionary itself would expose insertion and deletion; returning mutable records would let callers change business state without validation.

**Try it:** save `before = board.list_tasks()` while task one is open, then complete task one. What should `before[0].status` and `board.get(1).status` contain?

**Answer:** `"open"` and `"done"`. The first expression reaches the old record. The second follows the board's replaced dictionary entry. A tuple alone would not provide this behavior if its records were mutable and updated in place.

## 1.5.1.6 Assemble and test the complete system

The implementation below gathers the pieces into one runnable file. It adds the explicit filter validation discussed above. Save it as `task_board.py`, then run `python3 task_board.py` from that directory. No packages need installation.

The tests use the `unittest.TestCase` methods introduced in 1.4.4. `assertRaises` checks a specific expected failure. `subTest` labels related inputs. The suite exercises complete public interactions without mocking the record or board. In particular, a rejection test checks both the exception and the remaining state; an exception by itself would not establish failure safety.

```python
from dataclasses import dataclass, FrozenInstanceError
import unittest


@dataclass(frozen=True)
class Task:
    task_id: int
    title: str
    status: str


class TaskBoard:
    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def add(self, title):
        if not isinstance(title, str):
            raise TypeError("title must be a string")
        title = title.strip()
        if not title:
            raise ValueError("title must not be blank")
        task = Task(self._next_id, title, "open")
        self._tasks[task.task_id] = task
        self._next_id += 1
        return task

    def get(self, task_id):
        if type(task_id) is not int:
            raise TypeError("task_id must be an integer")
        if task_id <= 0:
            raise ValueError("task_id must be positive")
        return self._tasks[task_id]

    def complete(self, task_id):
        task = self.get(task_id)
        if task.status != "open":
            raise ValueError("task is already done")
        updated = Task(task.task_id, task.title, "done")
        self._tasks[task_id] = updated
        return updated

    def list_tasks(self, status=None):
        if status is not None:
            if not isinstance(status, str):
                raise TypeError("status must be a string or None")
            if status not in ("open", "done"):
                raise ValueError("unknown status")
        return tuple(
            task for task in self._tasks.values()
            if status is None or task.status == status
        )


class TaskBoardTests(unittest.TestCase):
    def test_lifecycle_and_order(self):
        board = TaskBoard()
        self.assertEqual(board.list_tasks(), ())
        first = board.add("  Draft proposal  ")
        second = board.add("Review proposal")
        self.assertEqual(first, Task(1, "Draft proposal", "open"))
        self.assertEqual(board.get(1), first)
        done = board.complete(1)
        self.assertEqual(done, Task(1, "Draft proposal", "done"))
        self.assertEqual(board.get(1), done)
        self.assertEqual(board.list_tasks(), (done, second))
        self.assertEqual(board.list_tasks("open"), (second,))
        self.assertEqual(board.list_tasks("done"), (done,))
        board.complete(2)
        self.assertEqual(board.list_tasks("open"), ())

    def test_bad_titles_do_not_consume_ids(self):
        board = TaskBoard()
        for title, error in [(None, TypeError), (7, TypeError),
                             ("", ValueError), (" \t\n", ValueError)]:
            with self.subTest(title=title):
                with self.assertRaises(error):
                    board.add(title)
                self.assertEqual(board.list_tasks(), ())
        self.assertEqual(board.add("Valid").task_id, 1)
        with self.assertRaises(ValueError):
            board.add(" ")
        self.assertEqual(board.add("Valid").task_id, 2)

    def test_bad_ids_leave_state_unchanged(self):
        board = TaskBoard()
        board.add("Draft")
        before = board.list_tasks()
        cases = [(True, TypeError), (1.0, TypeError),
                 ("1", TypeError), (None, TypeError),
                 (0, ValueError), (-1, ValueError), (99, KeyError)]
        for operation in (board.get, board.complete):
            for task_id, error in cases:
                with self.subTest(method=operation.__name__, id=task_id):
                    with self.assertRaises(error):
                        operation(task_id)
                    self.assertEqual(board.list_tasks(), before)

    def test_duplicate_completion_is_rejected(self):
        board = TaskBoard()
        board.add("Draft")
        done = board.complete(1)
        with self.assertRaises(ValueError):
            board.complete(1)
        self.assertEqual(board.list_tasks(), (done,))
        self.assertEqual(board.add("Review").task_id, 2)

    def test_snapshots_and_independent_boards(self):
        board = TaskBoard()
        old = board.add("Draft")
        snapshot = board.list_tasks()
        board.complete(1)
        board.add("Review")
        self.assertEqual(snapshot, (old,))
        self.assertEqual(old.status, "open")
        with self.assertRaises(FrozenInstanceError):
            old.status = "done"
        other = TaskBoard()
        self.assertEqual(other.list_tasks(), ())
        self.assertEqual(other.add("Draft").task_id, 1)

    def test_filters_reject_invalid_values(self):
        board = TaskBoard()
        board.add("Draft")
        before = board.list_tasks()
        for status, error in [(True, TypeError), (1, TypeError),
                              ("", ValueError), ("OPEN", ValueError)]:
            with self.subTest(status=status):
                with self.assertRaises(error):
                    board.list_tasks(status)
                self.assertEqual(board.list_tasks(), before)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports six tests and `OK`; elapsed time and output formatting may vary. This is correctness evidence for these cases, not a throughput measurement or proof over every Python object. Normal title callers supply ordinary strings; custom subclasses overriding string behavior are outside this exercise's validation guarantees.

Notice what the lifecycle test catches: completing task one must not reorder it behind task two. The snapshot test catches a different mistake: replacing the frozen record with a mutable one and updating it in place would retroactively change the saved result. These are consequences of public promises, so the tests are useful even if internal names change.

## 1.5.1.7 Defend the design and its boundaries

The correctness argument follows the mutation points. An addition checks its input, constructs a valid open record with an unused ID, inserts it, and advances the counter. A completion first obtains an existing valid record, rejects an already-done record, then replaces only its status. Reads make no assignments to board state. Starting from the empty board, these operations preserve the invariants under the stated sequential, cooperative calling assumptions.

Use the complexity discipline from 1.4.3. Let `n` be the number of stored tasks, `k` the number returned by a listing, and `m` the input title length. In the ordinary hash-table cost model with bounded-size integer IDs, lookup and replacement take expected constant dictionary work; insertion has expected amortized constant dictionary work. Adding also handles the title, so it is not independent of title length: allow O(m) work for trimming. A listing inspects all `n` records and materializes `k` references, taking O(n) work and O(k) result space in this model. If `T` is the total length of stored title text, retained board storage is O(n + T) in the same bounded-ID model, excluding caller-retained old snapshots. These are analytical bounds, not measurements or adversarial worst-case hash guarantees.

A list of records with a linear search would also satisfy the functional contract. It trades simpler storage for a scan on each lookup and completion. Our dictionary avoids that repeated search while serving the required order without a second index. Adding an open-only index could reduce some filtered scans, but it introduces another structure that must stay consistent on every completion. No stated workload currently justifies that complication.

The implementation does not make a sequence of Python statements a transaction. Two concurrent additions could interfere with ID allocation; two concurrent completions could both observe open status before either stores done. A process restart loses everything. Moving this design behind a web endpoint would also require request validation, authorization, storage, and an explicit concurrent-update policy. Those guarantees need their own design and evidence.

For a hypothetical GenAI job dashboard, the same board could illustrate *displaying* queued work, but marking a local record done would not prove that a remote generation finished, that a billed request ran once, or that cancellation stopped provider work. Distinguish application state from external effects. A lock around this dictionary alone cannot supply an external provider's missing guarantees.

Even our repeated-completion rule is a choice, not a universal best practice. A retry-friendly contract might instead return the existing done record. That change can make the local state effect idempotent: repeating the same operation has the same intended effect. It still would not deduplicate remote side effects. Change the contract, implementation, and test together rather than silently treating an error as success.

**Try it:** a new requirement says completing a done task should return its current record without error. Identify the smallest code and test changes before editing.

**Answer:** after lookup, return `task` immediately if its status is done; otherwise construct and store the new done record as before. Replace the duplicate-completion rejection test with one checking repeated successful results, unchanged listing order, and unchanged next allocated ID. The other ID failure policies remain applicable. This extension needs no new class because it changes an existing transition policy.

## 1.5.1.8 Finish with evidence a reviewer can reproduce

A handoff should let someone else run the system and understand its boundaries without reconstructing your session. State the Python version, exact command, supported operations, failure conventions, and exclusions. Demonstrate the acceptance sequence, report the actual test result, and name any unfinished requirement.

For this exercise, a useful explanation is: “This board creates, reads, completes, and lists tasks in creation order. Invalid commands preserve state, returned records are snapshots, and the six public-behavior tests pass under the recorded runtime. Storage is local to an instance, and concurrent or persistent operation is not implemented.” Say the tests pass only after actually executing them.

During your own timed attempt, record when the first add-and-get interaction worked, the first failing boundary case you found, and the decision you would change with more time. These observations support the next practice session better than counting classes or treating elapsed time as mastery. Writing this lesson does not complete the roadmap study checkbox; independently implementing a variation and explaining its failures is separate work.

The first complete behavior is the anchor for a small system. Keep that behavior working while each new requirement earns its state, code, and test. A defensible finish is a runnable promise with visible boundaries.

## Sources

- Microsoft Careers, [Technical interviewing](https://careers.microsoft.com/v2/global/en/hiring-tips/technical-interviewing), Engineering lifecycle guidance checked on the verification date. Supports clarification, planning, executable code, and testing boundaries. The 60–90 minute exercise and 75-minute schedule here are author-designed, not Microsoft's interview duration or scoring rubric.
- Python Software Foundation, [Python 3.13: `dataclasses` — Data Classes](https://docs.python.org/3.13/library/dataclasses.html), including Frozen instances. Supports generated initialization/equality, annotations not enforcing field types, and the limitations and exception behavior of frozen records.
- Python Software Foundation, [Python 3.13: Built-in Types](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), mapping types and Boolean type. Supports dictionary insertion order, replacement preserving key order, absent-key lookup, and the Boolean/integer relationship. Complexity discussion uses the explicit hash-table model from 1.4.3 rather than claiming a language-level worst-case performance guarantee.
- Python Software Foundation, [Python 3.13: Errors and Exceptions](https://docs.python.org/3.13/tutorial/errors.html#raising-exceptions). Supports explicit exception raising and propagation; the task board's particular error policies are the contract chosen in this lesson.
- Python Software Foundation, [Python 3.13: `unittest` — Unit testing framework](https://docs.python.org/3.13/library/unittest.html), Basic example, `subTest`, and `assertRaises`. Supports test discovery in a `TestCase`, labeled subcases, and checking specific failures.

Verification: the complete reference was extracted into a standalone file and executed with CPython 3.13.11; all six unittest tests passed. These checks cover lifecycle and ordering, invalid titles and ID allocation, invalid and absent IDs, duplicate completion, snapshot behavior, independent boards, and invalid filters. All five primary sources were inspected, returned HTTP 200, and supplied URL fragments were checked. Relative links and anchors, roadmap numbering, ASCII diagram widths, whitespace, and README coverage of all twenty-four QA files passed checks. Existing lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No timed participant study, performance benchmark, persistence, concurrency, web-interface integration, or remote-provider experiment was performed; the lesson makes no claims of such evidence.

Verified on: 2026-12-09
