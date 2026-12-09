<a id="topic-2-1-6"></a>

# 2.1.6 Comprehensions

A document pipeline needs to remove surrounding whitespace, discard fragments that are too short, and preserve the surviving fragments in page order. A loop does the job. A shorter rewrite appears equivalent—until a set removes repeated fragments, a dictionary silently overwrites an entry, or a nested clause changes how often a source is read.

A comprehension is a compact description of constructing a collection from iteration. Its value is that the relationship between input, selection, and output can be visible in one expression. That advantage disappears if the reader cannot reconstruct the underlying loop.

**Scope:** [study unit 2.1.6](README.md#topic-2-1-6), list, set, and dictionary comprehensions; filtering versus conditional output; nested clauses; scope and shared references; generator expressions as an alternative to an intermediate collection; and limits of compact syntax. Prerequisites are ordinary loops and functions, [2.1.3 Lists and tuples](QA-2.1.3-list-vs-tuple.md#topic-2-1-3), [2.1.4 Dictionary key identity](QA-2.1.4-dict-key-hash-equality-and-collisions.md#topic-2-1-4), and [2.1.5 Generator execution](QA-2.1.5-iterators-and-generators.md#topic-2-1-5). Assignment expressions, closures, and asynchronous comprehensions are extensions rather than prerequisites for these examples.

**Setup:** Python 3.13, standard library only; checks use CPython 3.13.11. Each guided Python block is independent. The final reference assembles the normalization pipeline and its tests. Inputs are finite for eager collection building and are not structurally mutated during traversal. Examples use ordinary built-in values unless stated otherwise. Backend and document scenarios are hypothetical; no external service is called.

## 2.1.6.1 Discover the expression by writing the loop first

Start with three fragments: `" cover "`, `" "`, and `" body "`. The first operation should produce `["cover", "", "body"]`. The string method `strip()` returns text without surrounding whitespace; it does not remove whitespace from the middle or modify the original string.

```python
fragments = [" cover ", " ", " body "]
cleaned = []
for text in fragments:
    cleaned.append(text.strip())
assert cleaned == ["cover", "", "body"]
assert fragments == [" cover ", " ", " body "]

compact = [text.strip() for text in fragments]
assert compact == cleaned
```

The loop selects one input as `text`, computes `text.strip()`, and appends the result. The comprehension moves that output expression to the front: `[output for item in source]`. Its `for` still determines the order of evaluation. Python does not attempt to evaluate `text.strip()` before selecting the first `text` merely because it is written first.

Trace the result as it grows: initially `[]`, then `["cover"]`, then `["cover", ""]`, then `["cover", "", "body"]`. The comprehension completes its list before assigning it to `compact`. The ordinary loop instead binds `cleaned` to an empty list first, then mutates that list through successive appends. Both perform **eager** construction: they collect the outputs now, rather than offering elements on demand.

There is no arbitrary limit on the number of values a comprehension tries to collect. An unending input will not produce a completed list. A finite input may still be too large for the available memory.

## 2.1.6.2 Filtering and choosing an output solve different problems

Now remove the empty normalized fragment. A trailing `if` is a **filter**: it decides whether the current iteration contributes an output element.

```python
cleaned = ["cover", "", "body"]
nonempty = [text for text in cleaned if text != ""]
assert nonempty == ["cover", "body"]

labels = ["keep" if text != "" else "skip" for text in cleaned]
assert labels == ["keep", "skip", "keep"]
```

For `nonempty`, cover passes and is appended. The empty string fails and contributes nothing. Body passes, yielding two outputs. The second comprehension has no filter: every input contributes one output chosen by the conditional expression `first_value if condition else second_value`.

The positions of these two uses of `if` explain their different effects. After the `for`, a filter decides whether to reach the output expression. Before the `for`, a conditional expression supplies the output value. Python evaluates only the selected branch of that conditional expression.

Filters can also protect an output expression from invalid operations:

```python
values = [2, 0, 4]
reciprocals = [1 / value for value in values if value != 0]
assert reciprocals == [0.5, 0.25]
```

Zero is rejected before division is evaluated. Computing the reciprocal first and trying to filter its result afterward would be too late. This is an execution-order guarantee, not an instruction to hide malformed business inputs. If zero is forbidden by the input contract, explicitly rejecting it may be more appropriate than silently dropping it.

**Try it:** what does `[text or "missing" for text in ["A", "", "B"]]` produce, and does it discard any positions?

**Answer:** `["A", "missing", "B"]`. Here `or` chooses the fallback for the empty string because the empty string is false in a truth test. There is no trailing filter, so all three positions remain. A fallback intended only for `None` should use that exact condition; `or` also replaces other false-valued inputs.

## 2.1.6.3 Read nested clauses in the order of the loops

Documents usually have pages, and pages have fragments. Let `pages` contain a first page with A and B, an empty second page, and a final page with C. Flattening one level should yield A, B, C in that order.

```python
pages = [["A", "B"], [], ["C"]]
expanded = []
for page in pages:
    for text in page:
        expanded.append(text)

flat = [text for page in pages for text in page]
assert flat == expanded == ["A", "B", "C"]

grouped = [[text.lower() for text in page] for page in pages]
assert grouped == [["a", "b"], [], ["c"]]
```

Read `for page in pages` first, then `for text in page`. The second clause can use the page selected by the first. The empty page enters its inner loop zero times, so it contributes no flattened output. Reversing the clauses is not an alternative style: it changes which names exist and which source is traversed.

```text
pages
  page 0 -> A -> B
  page 1 -> no fragments
  page 2 -> C

flat output: A -> B -> C
```

The grouped expression makes a different decision. Its outer output expression is an entire inner list comprehension. That inner list is constructed once per page, so an empty page still contributes an empty list. One expression flattens a level; the other preserves the grouping while transforming its contents.

Clause placement also controls how much work happens. In `[text for page in pages if page for text in page]`, the page filter is checked once per page before its fragments are visited. In `[text for page in pages for text in page if text]`, the fragment filter is checked once per visited fragment. Both may be sensible, but they test different objects.

Two independent sources can create much more work than flattening pages. `[ (left, right) for left in lefts for right in rights ]` visits every pair if `rights` is replayable. For m left values and n right values, that is m times n pairs. If `rights` is a single-pass iterator, later outer iterations may instead find it exhausted. Reusing a cursor is not the same as obtaining a fresh traversal, as 2.1.5 established.

**Try it:** with `pages = [["A", ""], [], ["B"]]`, predict `[text for page in pages for text in page if text]` and `[[text for text in page if text] for page in pages]`.

**Answer:** the flat result is `["A", "B"]`; the grouped result is `[["A"], [], ["B"]]`. Filtering empty fragments does not remove an empty page from the outer grouped result.

## 2.1.6.4 Choose the collection's meaning before its punctuation

Square brackets construct a list. Braces without a key/value colon construct a set. Braces with `key: value` construct a dictionary. These containers answer different questions; substituting punctuation can discard information.

```python
fragments = ["alpha", "beta", "alpha"]
ordered = [text for text in fragments]
unique = {text for text in fragments}
assert ordered == ["alpha", "beta", "alpha"]
assert unique == {"alpha", "beta"}

rows = [("A", "old"), ("B", "body"), ("A", "new")]
by_id = {identifier: text for identifier, text in rows}
assert by_id == {"A": "new", "B": "body"}
assert list(by_id) == ["A", "B"]
```

The list keeps the repeated alpha at its original position. The set answers membership and uniqueness questions; it removes duplicate equal values and does not promise sequence or insertion order. The dictionary pairs an identifier with text. Tuple unpacking in the loop target binds `identifier` and `text` from each two-item row.

A is first inserted with old, B is inserted with body, and the final A replaces A's value with new. Updating A does not move its insertion position, so dictionary iteration still visits A before B. If duplicate IDs should be rejected, this comprehension implements the wrong contract even though its syntax and types are valid. An explicit loop with a duplicate check expresses that requirement better. If all versions should be retained, grouping values into lists is another distinct contract.

Sets require hashable elements; dictionaries require hashable keys. Their equality and collision rules are those taught in 2.1.4. A comprehension does not create a special form of key identity. In particular, `{True: "yes", 1: "one"}` still addresses one equal numeric key.

| Form | Result retained | Ordering and duplicates |
| --- | --- | --- |
| `[f(x) for x in source]` | List elements | Traversal order; duplicates kept |
| `{f(x) for x in source}` | Set elements | Unique equal elements; no sequence order |
| `{key(x): value(x) for x in source}` | Mapping entries | First insertion order; later equal key replaces value |
| `(f(x) for x in source)` | Generator execution | Single-pass production as requested |

The parentheses in the last row do not make a tuple comprehension. Python has no dedicated tuple-comprehension syntax; `tuple(generator_expression)` consumes the expression to construct a tuple. The generator itself remains an iterator.

In Python 3.13 dictionary comprehensions evaluate the key expression before its value expression for each included iteration. The following diagnostic makes that order observable without assuming that the layout on the page alone proves it:

```python
events = []

def mark(label, value):
    events.append(label)
    return value

result = {mark("key", "A"): mark("value", 7) for _ in [None]}
assert result == {"A": 7}
assert events == ["key", "value"]
```

Here `_` is simply a variable name conventionally used for an unneeded value. The instrumentation is a diagnostic, not a recommendation to put external writes inside collection expressions.

## 2.1.6.5 New outer containers do not imply independent inner objects

A comprehension's iteration target does not overwrite an equally named variable outside it. This isolation is about name binding, not deep copies or immutable data.

```python
text = "outside"
result = [text.upper() for text in ["a", "b"]]
assert result == ["A", "B"]
assert text == "outside"

payload = []
copied = [item for item in [payload]]
assert copied[0] is payload
payload.append("changed")
assert copied == [["changed"]]

independent = [[] for _ in range(3)]
independent[0].append("A")
assert independent == [["A"], [], []]
shared = [[]] * 3
shared[0].append("A")
assert shared == [["A"], ["A"], ["A"]]
```

The comprehension rebuilding the one-element outer list retains the same payload reference. It does not invoke the copying policies discussed in [2.1.2 Shallow copy and deepcopy](QA-2.1.2-shallow-copy-vs-deepcopy.md#topic-2-1-2).

For `independent`, the expression `[]` is evaluated three times, creating three separate inner lists. For `shared`, the one inner list is created first, and multiplication repeats its reference three times. The later append reaches that same list through every position. The difference follows from how often the output expression runs, not from the appearance of three outer positions.

Isolation of the iteration target also does not freeze every name an expression reads. A generator expression can observe later changes to an outside variable when its deferred computation eventually runs. Use explicit values or an intentional snapshot when that timing matters; do not infer snapshot semantics from the word “comprehension.”

## 2.1.6.6 Remove repeated work without retaining another full list

Return to the document pipeline. We want normalized fragments with at least two characters from `[[" alpha ", "x"], [], [" beta ", "alpha "]]`. The expected result is `["alpha", "beta", "alpha"]`. Repeated alpha must remain, and empty pages must not contribute output.

A direct comprehension might call `text.strip()` both in its filter and in its output expression. For included fragments that performs normalization twice. If a transformation were expensive or had side effects, the extra call could be much worse than a small inefficiency.

First write two visible stages: normalize, then filter. A generator expression lets the first stage supply normalized text without materializing another full list:

```python
pages = [[" alpha ", "x"], [], [" beta ", "alpha "]]
normalized = (text.strip() for page in pages for text in page)
selected = [text for text in normalized if len(text) >= 2]
assert selected == ["alpha", "beta", "alpha"]
assert list(normalized) == []
```

The consumer asks for normalized text. The generator strips alpha once and yields it; the list comprehension measures five characters and appends it. Next comes x, whose one-character result is rejected. The empty page contributes nothing. Beta passes, and the final alpha passes independently. The generator is exhausted when the output list completes.

This saves the intermediate full normalized collection, not the final selected list. The result still retains all surviving strings. Streaming the final stage too would change the function's return type and move errors into later consumption, so it is an API decision rather than a free optimization.

The timing rule has one important qualification: a generator expression immediately evaluates its leftmost iterable expression and obtains that cursor. The transformation, filters, and inner clauses are deferred. This independent experiment records the boundary:

```python
events = []

class Source:
    def __iter__(self):
        events.append("iter")
        return iter([2, 3])

def transform(value):
    events.append(("transform", value))
    return value * 10

stream = (transform(value) for value in Source())
assert events == ["iter"]
assert next(stream) == 20
assert events == ["iter", ("transform", 2)]
assert list(stream) == [30]
assert events[-1] == ("transform", 3)
```

Constructing `Source()` and calling its `__iter__` happen immediately. `transform(2)` waits for the first `next`. Lazy execution has specific boundaries; it does not mean that every part of the expression is deferred.

## 2.1.6.7 A complete normalization pipeline with explicit limits

The reference below adds input checks to the two-stage pipeline. `minimum_length` must be an ordinary positive integer, excluding Boolean values. The outer `pages` source can be an iterable, but each page must be an ordinary list or tuple of ordinary strings. Rejecting a string used as a page prevents accidentally treating each character as a separate fragment.

Two small functions separate validation from the collection logic. `checked_page` validates the page container and returns it unchanged. `clean_text` validates one fragment and returns stripped text. The nested generator visits page contents in order and invokes each transformation once. The final list comprehension selects by normalized length.

Save the complete reference as `fragment_comprehensions.py` and run `python3 fragment_comprehensions.py`. Each test addresses a contract that could be lost in an attractive but incorrect rewrite.

```python
import unittest


def checked_page(page):
    if type(page) not in (list, tuple):
        raise TypeError("each page must be a list or tuple")
    return page


def clean_text(text):
    if type(text) is not str:
        raise TypeError("each fragment must be a string")
    return text.strip()


def prepare_fragments(pages, minimum_length=1):
    if type(minimum_length) is not int:
        raise TypeError("minimum length must be an integer")
    if minimum_length < 1:
        raise ValueError("minimum length must be positive")
    normalized = (clean_text(text)
                  for page in pages
                  for text in checked_page(page))
    return [text for text in normalized if len(text) >= minimum_length]


class FragmentTests(unittest.TestCase):
    def test_normalizes_filters_and_preserves_duplicates(self):
        pages = [[" alpha ", "x"], [], [" beta ", "alpha "]]
        self.assertEqual(prepare_fragments(pages, 2),
                         ["alpha", "beta", "alpha"])
        self.assertEqual(pages[0], [" alpha ", "x"])

    def test_empty_pages_and_boundary_length(self):
        self.assertEqual(prepare_fragments([]), [])
        self.assertEqual(prepare_fragments([[], ()]), [])
        self.assertEqual(prepare_fragments([["  ab  ", "a", " "]], 2),
                         ["ab"])

    def test_accepts_single_pass_outer_input(self):
        pages = iter([[" A "], (" B ",)])
        self.assertEqual(prepare_fragments(pages), ["A", "B"])
        self.assertEqual(list(pages), [])

    def test_validates_length_before_reading_source(self):
        def source():
            raise AssertionError("source must not advance")
            yield []

        for value, error in [(True, TypeError), (1.5, TypeError),
                             (0, ValueError), (-1, ValueError)]:
            with self.subTest(value=value):
                with self.assertRaises(error):
                    prepare_fragments(source(), value)

    def test_rejects_bad_container_and_fragment_types(self):
        for pages in [42, ["abc"], [None], [["ok", 3]]]:
            with self.subTest(pages=pages):
                with self.assertRaises(TypeError):
                    prepare_fragments(pages)

    def test_source_failure_does_not_undo_consumption(self):
        events = []

        def failing():
            events.append("first page read")
            yield [" A "]
            raise ValueError("source failed")

        output = ["previous result"]
        with self.assertRaisesRegex(ValueError, "source failed"):
            output = prepare_fragments(failing())
        self.assertEqual(output, ["previous result"])
        self.assertEqual(events, ["first page read"])


if __name__ == "__main__":
    unittest.main()
```

The expected test summary reports six tests and `OK`, with environment-dependent timing. Exact built-in type checks are an intentional narrow schema, not a general requirement for all APIs. This function accepts a single-pass outer source, consumes it eagerly, and borrows rather than closes it. Resource ownership remains the caller's responsibility.

On failure, the function returns no partial result. The old `output` binding survives in the last test because the right-hand side raises before assignment. But the first page was already consumed and its event already recorded. Neither the comprehension nor assignment rolls back source advancement or external side effects. Calling a payment API inside a comprehension would be a sequence of effects, not a transaction.

The filter uses Python string length, not a model's token count or a user-perceived character count. A Unicode character with combining marks can occupy several code points. This example is a simple text-length policy, not an embedding token-budget check, Unicode normalization policy, permission check, or HTML sanitization mechanism.

For total input text length L, n fragments, and p pages, the normalization pipeline has O(p + n + L) work under ordinary built-in operations. The page term matters when many pages are empty. It retains the final output strings and list plus bounded pipeline bookkeeping and the current input references; source storage remains additional. There is no full intermediate normalized list. No timing or byte-level memory measurement is claimed.

## 2.1.6.8 Know when the loop should stay a loop

A short projection and filter often read well as a comprehension. Per-item exception recovery, duplicate rejection, multiple outputs with different destinations, and early stopping usually need statements and named intermediate state. A comprehension cannot contain an ordinary `break` or `try/except` statement in its clause body. Hiding all of that inside helper calls can make the expression short while leaving the algorithm harder to inspect.

Avoid creating a list solely to run side effects. `[send(item) for item in items]` retains a collection of return values even when those values are useless. An ordinary loop communicates the effect directly, gives a natural place for error policy, and avoids retaining that result list. A generator expression does not fix the intent: without consumption, the calls may never happen.

CPython has implementation optimizations for collection comprehensions. PEP 709 introduced inlining for list, set, and dictionary comprehensions in Python 3.12 while preserving isolation of their iteration variables; generator expressions were not included. Do not explain the behavior by asserting that every comprehension necessarily creates a separate Python function frame, and do not infer a universal speed advantage from the optimization. Measure the actual workload when performance matters; container semantics and asymptotic work still come first.

**Independent exercise:** incoming rows are `[("A", "old"), ("B", "body"), ("A", "new")]`, but duplicate IDs must raise an error rather than replace content. Write the algorithm in ordinary loop form before deciding whether a comprehension belongs anywhere in it. What happens to earlier source reads if the duplicate is rejected?

**Solution:** start an empty dictionary. For each `(identifier, text)`, check `identifier in result`; if true, raise an explicit duplicate-ID error, otherwise assign the value. A is stored, then B, and the second A triggers rejection. The routine can avoid returning a partial dictionary, but cannot undo source reads already performed. Replacing this loop with a plain dictionary comprehension would silently change rejection into replacement. If IDs need normalization, normalize before the duplicate check so it tests the same identity that insertion uses.

A comprehension should make the construction rule easier to see. If you can expand its clauses into loops and explain exactly what is retained, skipped, overwritten, and evaluated, the compact form has earned its place.

## Sources

- Python Software Foundation, [Python 3.13 Language Reference: Displays for lists, sets and dictionaries](https://docs.python.org/3.13/reference/expressions.html#displays-for-lists-sets-and-dictionaries), including the following generator-expression section. Supports clause order, iteration-target isolation, eager collection construction, key-before-value evaluation, conditional-expression behavior, and the immediate leftmost iterator in generator expressions.
- Python Software Foundation, [Python 3.13 Tutorial: List Comprehensions](https://docs.python.org/3.13/tutorial/datastructures.html#list-comprehensions), including nested comprehensions. Supports the loop-to-expression derivation, nested iteration, tuple output grouping, and the distinction between flattening and grouped construction.
- Python Software Foundation, [Python 3.13: Built-in Types](https://docs.python.org/3.13/library/stdtypes.html), especially set types, mapping types, sequences, and `str.strip`. Supports hashability constraints, duplicate and order semantics, repeated references in sequence repetition, whitespace stripping, and Unicode strings as sequences of code points.
- Carl Meyer, [PEP 709: Inlined comprehensions](https://peps.python.org/pep-0709/), created February 24, 2023; Python 3.12 change applicable to CPython 3.13. Supports inlined list/set/dictionary comprehension execution with iteration-variable isolation and exclusion of generator expressions from that optimization. No benchmark result from the PEP is presented as a measurement of this lesson's examples.

Verification performed on CPython 3.13.11: all nine independent guided Python examples executed successfully, and the complete normalization reference passed six unit tests. Checks covered loop equivalence, filtering versus conditional output, safe filter ordering, flat versus grouped traversal, list/set/dictionary semantics, key-before-value evaluation, isolated iteration targets, shared references, independent nested lists, deferred transformation, invalid inputs, single-pass consumption, and non-rollback of source effects. All four source URLs returned HTTP 200; documentation fragment anchors were checked. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 39 QA files; previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No remote integration, concurrency behavior, throughput benchmark, or byte-level memory measurement was tested.

Verified on: 2026-12-09
