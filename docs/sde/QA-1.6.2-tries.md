<a id="topic-1-6-2"></a>

# 1.6.2 Tries

A command palette contains `car`, `cart`, `cat`, and `dog`. Checking whether `cart` is a command is easy with a set. But after a user types `ca`, the interface wants every matching command. Scanning the entire set for each keystroke repeats comparisons against words whose first character already rules them out.

The three matching words share work: they all begin with `c`, then `a`. We can store that common beginning once and branch only where the words differ. That changes a prefix query from a search across unrelated words into a walk to one relevant part of a structure.

**Scope:** only [study unit 1.6.2](README.md#topic-1-6-2): character-based tries, insertion, exact membership, prefix lookup, deterministic completion, and deletion with pruning. A runnable Python implementation and focused tests follow the guided construction. All command, document, and GenAI examples are hypothetical.

**Prerequisites:** [1.2.2 Hashing and set membership](QA-1.2.2-hashing.md#topic-1-2-2), [1.2.5 Tree traversal](QA-1.2.5-trees.md#topic-1-2-5), and [1.2.6 Graph discovery and traversal](QA-1.2.6-graphs.md#topic-1-2-6). Python strings, dictionaries, classes, stacks represented by lists, and `unittest` are assumed. New node fields and traversal states are explained before use.

**Setup:** CPython 3.13, standard library only. Partial fragments use `text` fences; the complete reference is self-contained, and the verification appendix uses its definitions. Calls are sequential with ordinary Python strings; subclasses and non-string inputs are rejected with `TypeError` before mutation. Callers do not modify private nodes. Resource exhaustion, concurrent updates, persistence, language-aware ordering, and normalization are outside this implementation's guarantees. Ordinary Python code and tests call the object directly; no application service or UI is changed.

## 1.6.2.1 Store a path for each distinct prefix

A **prefix** is an initial segment of a string. `ca` is a prefix of `cart`; `ar` is not. The empty string is a prefix of every string. A **trie**, also called a prefix tree, stores a string by following one edge for each successive character. Every node represents the prefix spelled by the path from the root to that node.

For our four commands, draw character-labeled edges as follows. An asterisk marks a node where a complete stored word ends:

```text
root
+-- c --> a
|         +-- r* --> t*
|         +-- t*
+-- d --> o --> g*

* = a complete word ends at this node
```

The `r` node represents `car`, and its child represents `cart`. The other child of `ca` represents `cat`. A node need not contain its whole prefix as a string: its position in the tree already encodes that information.

Each node needs two fields. `children` maps one-character strings to child nodes. `terminal` says whether a complete word ends here. A node can be terminal and still have children, as `car` does. Leaf status and word membership are different facts.

The partial node definition is:

```text
class _Node:
    def __init__(self):
        self.children = {}
        self.terminal = False
```

An empty trie still has a root, representing the empty prefix. If we insert the empty word, mark that root terminal; no special edge label or reserved character is necessary. The dictionary representation also allows arbitrary Python string characters, rather than assuming an alphabet of exactly twenty-six lowercase letters.

**Try it:** if only `cart` is stored, should exact lookup of `car` succeed?

**Answer:** no. The path for `car` exists, but its node is not terminal. It is a valid prefix of a stored word without itself being stored. Returning success whenever a path exists would confuse the two queries.

## 1.6.2.2 Choose set semantics and define the empty-prefix boundary

This trie stores a set of words, with no payloads or occurrence counts. Inserting the same word again does not increase its size. It also does not create another terminal marker. The API is:

| Operation | Result | Mutation |
| --- | --- | --- |
| `insert(word)` | `True` for a new word, `False` for a duplicate | Create missing nodes; mark endpoint |
| `contains(word)` | Whether the complete word is stored | None |
| `starts_with(prefix)` | Whether the prefix path exists | None |
| `words_with_prefix(prefix)` | Matching words in Python string order | None |
| `discard(word)` | `True` if a word was removed, otherwise `False` | Clear endpoint; prune unused nodes |
| `len(trie)` | Number of distinct stored words | None |

There is one deliberate convention: `starts_with("")` is true even when no words are stored, because the root path always exists. It is a structural prefix-path query, not literally “there exists at least one stored word with this prefix” at that empty boundary. Use `len(trie) > 0` or the enumeration result if that existence question matters. For a nonempty prefix, pruning will ensure an existing path always leads to some stored word.

Empty words are supported. Initially `contains("")` is false and `words_with_prefix("")` is empty. After inserting `""`, membership is true and enumeration includes it. Deleting it changes the root's terminal flag while preserving every nonempty word.

Characters are compared exactly as supplied. There is no trimming, case folding, or Unicode normalization. `Car` and `car` are different words, as are a precomposed accented character and a different code-point sequence that renders similarly. These are input-identity decisions, not incidental implementation details.

## 1.6.2.3 Walk without accidentally creating a prefix

A shared internal `_walk` helper follows a validated string from the root. If any child edge is absent, return `None`. Otherwise return the endpoint node:

```text
node = self._root
for char in text:
    node = node.children.get(char)
    if node is None:
        return None
return node
```

For `ca`, the current node moves from root to `c` to `ca`, then stops. For `cab`, the first two steps succeed; the `b` child is missing, so the walk stops with `None`. This lookup must not allocate that missing `b` node. A read that creates paths would make later prefix queries report data never inserted.

`contains` checks both successful traversal and the endpoint's terminal flag. `starts_with` checks traversal alone. Since `_walk("")` performs no steps, it returns the root, establishing the documented empty-prefix convention.

Insertion follows the same path but has a different missing-edge action. Construct a child only when necessary:

```text
if char not in node.children:
    node.children[char] = _Node()
node = node.children[char]
```

Start by inserting `car`. All three edges are missing, so create `c`, then `a`, then `r`; mark `r` terminal and set the word count to one. Inserting `cart` reuses those three nodes and creates only `t`, raising the count to two. Inserting `cat` reuses `c` and `a`, branches through a different `t`, and raises the count to three.

Insert `car` again. Every edge already exists and its endpoint is already terminal. Return false without changing the count. Merely counting calls to `insert`, or counting created nodes, would not measure distinct words.

**Try it:** after storing `cart`, insert `car`. How many new nodes are needed, and what changes?

**Answer:** no new nodes. The existing `car` node becomes terminal, so the word count increases by one. The distinction between stored paths and terminal endpoints is what makes this case possible.

## 1.6.2.4 Enumerate only the relevant subtree

For completion of `ca`, first walk to its node. If it is absent, return an empty list immediately. Otherwise traverse only its descendants, carrying the string represented by each visited node. We use an explicit depth-first stack, linking to the traversal mechanism taught in 1.2.5 rather than requiring recursion.

A stack frame contains `(node, word)`. `node` identifies the structure to inspect; `word` is the full string spelled by that path. When the node is terminal, append `word` to the output. Then push child frames.

Order needs a policy. Dictionary insertion order depends on the order words arrived, but we promise Python's lexical string order. Sort each node's child characters in reverse order before pushing them. The stack pops the last pushed frame, so the smallest child is visited first. Emit a terminal word before its extensions because a string sorts before its longer continuations.

For `car`, `cart`, and `cat`, the changing pending paths are:

```text
pop     output after pop    pending paths, top at right
ca      []                  cat, car
car     [car]               cat, cart
cart    [car, cart]          cat
cat     [car, cart, cat]     empty
```

The root's `d` subtree is never entered for this query. The full traversal loop is a partial method fragment:

```text
pending = [(node, prefix)]
while pending:
    node, word = pending.pop()
    if node.terminal:
        answer.append(word)
    for char in sorted(node.children, reverse=True):
        pending.append((node.children[char], word + char))
```

A node represents only one prefix, so the valid trie needs no visited set. Every child belongs to one parent, and the implementation creates neither shared child nodes nor cycles. The loop stops when all descendants have been processed.

This is lexical completion, not relevance ranking. It does not choose popular commands, tolerate spelling mistakes, or answer semantic similarity questions. Adding `[:10]` after collecting every result would restrict the displayed count without restricting the work already done. Bounded completion needs a deliberate traversal and stopping contract.

## 1.6.2.5 Delete an endpoint without destroying its neighbors

Begin with `car`, `cart`, and `cat` stored. To discard `car`, clear the `car` node's terminal flag and decrement the word count. Keep its node because `cart` still needs the `t` child. Clearing the entire `r` branch would delete a different stored word.

Now discard `cart`. Its `t` endpoint becomes nonterminal and has no children, so remove that edge from its parent. The `r` node is now nonterminal and childless too, so remove it from `ca`. Stop at `ca`, whose other `t` branch still leads to `cat`.

```text
before:  ca -- r* -- t*       ca -- t*

remove car:
         ca -- r  -- t*       ca -- t*

remove cart:
                             ca -- t*   remains
```

The diagram abbreviates the shared root-to-`ca` path; there is one `ca` node, not two. An asterisk retains its endpoint meaning from the first diagram.

To perform this bottom-up repair iteratively, record the traversed edges as `(parent, char, child)` triples. First verify that the entire word exists and its endpoint is terminal. Only then change state. Walk the recorded path backward:

```text
for parent, char, child in reversed(path):
    if child.terminal or child.children:
        break
    del parent.children[char]
```

Stop as soon as a child still serves a stored word or another branch. Every ancestor above it is still needed too. The root is never removed. Discarding an absent word returns false without clearing flags or pruning paths.

**Try it:** store `car` and `cart`, then discard `cart` while retaining `car`. Where does pruning stop?

**Answer:** remove only the final `t` child. The `car` node is terminal, so stop there. “No children” alone does not justify removing a node that still marks a stored word.

## 1.6.2.6 Run the complete implementation

Save this self-contained program as `trie.py` and run `python3 trie.py`. The `_check` boundary is shared by every public string operation; `_walk` assumes that check has already succeeded. The count tracks terminal endpoints, including the root when the empty word is present.

The tests distinguish full membership from prefix paths, exercise both deletion stopping conditions, check empty-string behavior and duplicate insertion, and compare completions after varying insertion order. The Unicode case deliberately verifies that normalization is an application policy rather than hidden trie behavior.

```python
import unittest
import unicodedata


class _Node:
    def __init__(self):
        self.children = {}
        self.terminal = False


class Trie:
    def __init__(self):
        self._root = _Node()
        self._count = 0

    def __len__(self):
        return self._count

    def _check(self, text):
        if type(text) is not str:
            raise TypeError("word or prefix must be a string")

    def _walk(self, text):
        node = self._root
        for char in text:
            node = node.children.get(char)
            if node is None:
                return None
        return node

    def insert(self, word):
        self._check(word)
        node = self._root
        for char in word:
            if char not in node.children:
                node.children[char] = _Node()
            node = node.children[char]
        if node.terminal:
            return False
        node.terminal = True
        self._count += 1
        return True

    def contains(self, word):
        self._check(word)
        node = self._walk(word)
        return node is not None and node.terminal

    def starts_with(self, prefix):
        self._check(prefix)
        return self._walk(prefix) is not None

    def words_with_prefix(self, prefix):
        self._check(prefix)
        node = self._walk(prefix)
        if node is None:
            return []
        answer = []
        pending = [(node, prefix)]
        while pending:
            node, word = pending.pop()
            if node.terminal:
                answer.append(word)
            for char in sorted(node.children, reverse=True):
                pending.append((node.children[char], word + char))
        return answer

    def discard(self, word):
        self._check(word)
        node = self._root
        path = []
        for char in word:
            child = node.children.get(char)
            if child is None:
                return False
            path.append((node, char, child))
            node = child
        if not node.terminal:
            return False
        node.terminal = False
        self._count -= 1
        for parent, char, child in reversed(path):
            if child.terminal or child.children:
                break
            del parent.children[char]
        return True


class TrieTests(unittest.TestCase):
    def test_membership_prefix_and_duplicate_insertion(self):
        trie = Trie()
        self.assertTrue(trie.insert("cart"))
        self.assertFalse(trie.contains("car"))
        self.assertTrue(trie.starts_with("car"))
        self.assertFalse(trie.starts_with("cab"))
        self.assertTrue(trie.insert("car"))
        self.assertFalse(trie.insert("car"))
        self.assertTrue(trie.contains("car"))
        self.assertEqual(len(trie), 2)

    def test_sorted_completion(self):
        for words in [("dog", "cat", "cart", "car"),
                      ("car", "cart", "cat", "dog")]:
            trie = Trie()
            for word in words:
                trie.insert(word)
            self.assertEqual(trie.words_with_prefix("ca"),
                             ["car", "cart", "cat"])
            self.assertEqual(trie.words_with_prefix("car"),
                             ["car", "cart"])
            self.assertEqual(trie.words_with_prefix("z"), [])

    def test_remove_prefix_preserves_extension_and_sibling(self):
        trie = Trie()
        for word in ("car", "cart", "cat"):
            trie.insert(word)
        self.assertTrue(trie.discard("car"))
        self.assertFalse(trie.contains("car"))
        self.assertTrue(trie.starts_with("car"))
        self.assertEqual(trie.words_with_prefix("ca"), ["cart", "cat"])
        self.assertTrue(trie.discard("cart"))
        self.assertFalse(trie.starts_with("car"))
        self.assertEqual(trie.words_with_prefix("ca"), ["cat"])
        self.assertTrue(trie.discard("cat"))
        self.assertEqual(trie._root.children, {})
        self.assertEqual(len(trie), 0)

    def test_remove_extension_stops_at_terminal(self):
        trie = Trie()
        trie.insert("car")
        trie.insert("cart")
        self.assertTrue(trie.discard("cart"))
        self.assertTrue(trie.contains("car"))
        self.assertFalse(trie.starts_with("cart"))
        self.assertFalse(trie.discard("ca"))
        self.assertFalse(trie.discard("missing"))
        self.assertFalse(trie.discard("cart"))
        self.assertEqual(trie.words_with_prefix(""), ["car"])

    def test_empty_word_and_empty_prefix(self):
        trie = Trie()
        self.assertTrue(trie.starts_with(""))
        self.assertFalse(trie.contains(""))
        self.assertEqual(trie.words_with_prefix(""), [])
        self.assertTrue(trie.insert(""))
        trie.insert("a")
        self.assertEqual(trie.words_with_prefix(""), ["", "a"])
        self.assertTrue(trie.discard(""))
        self.assertTrue(trie.contains("a"))
        self.assertFalse(trie.contains(""))
        self.assertEqual(len(trie), 1)

    def test_unicode_and_case_are_exact(self):
        trie = Trie()
        composed = "\u00e9"
        decomposed = "e\u0301"
        self.assertNotEqual(composed, decomposed)
        self.assertEqual(unicodedata.normalize("NFC", decomposed),
                         composed)
        for word in (composed, decomposed, "Car", "car", "\U0001f600"):
            self.assertTrue(trie.insert(word))
        self.assertEqual(len(trie), 5)
        self.assertEqual(trie.words_with_prefix("C"), ["Car"])
        self.assertEqual(trie.words_with_prefix("e"), [decomposed])
        self.assertEqual(trie.words_with_prefix(composed), [composed])

    def test_invalid_inputs_do_not_change_words(self):
        trie = Trie()
        trie.insert("kept")
        before = trie.words_with_prefix("")
        for method in (trie.insert, trie.contains, trie.starts_with,
                       trie.words_with_prefix, trie.discard):
            for bad in (None, 1, True, b"word", ["word"]):
                with self.subTest(method=method.__name__, value=bad):
                    with self.assertRaises(TypeError):
                        method(bad)
                    self.assertEqual(trie.words_with_prefix(""), before)
                    self.assertEqual(len(trie), 1)

    def test_long_word_and_independent_instances(self):
        trie = Trie()
        word = "a" * 2000
        trie.insert(word)
        self.assertTrue(trie.contains(word))
        self.assertEqual(trie.words_with_prefix("a"), [word])
        self.assertTrue(trie.discard(word))
        self.assertEqual(trie._root.children, {})
        self.assertEqual(Trie().words_with_prefix(""), [])


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`; elapsed time and formatting may vary. The long-word case exercises the iterative paths without recursive calls. It is not a throughput or memory benchmark.

## 1.6.2.7 Account for the strings the traversal creates

Let `L` be the input word or prefix length in Python string code points. With expected constant dictionary work for one-character keys, insertion, exact lookup, and prefix-path lookup take O(L) work. Discarding takes O(L) work and retains an O(L) path stack during the operation. The complete implementation intentionally avoids recursive depth limits for these paths.

If `P` is the number of distinct nonempty prefixes of stored words, the logical trie has `P + 1` nodes and `P` child edges. Each terminal flag identifies one stored word. Python dictionaries and objects add overhead; dictionaries may retain allocation capacity after deletions. Logical node count is therefore not a precise resident-byte bound. Sparse child maps avoid allocating an alphabet-sized array at every node, but do not guarantee less memory than a compact representation or a set.

Completion has a different cost. Let `S` be the number of nodes visited in the selected subtree. Walking to the prefix takes O(L), but returning every matching word also requires visiting descendants and constructing output strings. Child sorting adds work at branching nodes. More subtly, `word + char` copies a growing path string at every pushed edge.

Consider a trie holding only one word consisting of `d` repeated characters. Enumerating it from the empty prefix constructs paths of lengths one, two, and so on through `d`. Their aggregate character-copy work is `1 + 2 + ... + d`, or `d(d + 1) / 2`. There is only one returned word of length `d`, yet this simple completion routine can do quadratic copying along that chain. Do not label this implementation merely O(prefix length + output length).

A more precise accounting includes prefix traversal, visited nodes, sorting each visited node's children, and the sum of lengths of constructed path strings. The pending stack retains some of those strings, and the output retains all returned words. A mutable character buffer with explicit traversal frames can avoid repeatedly copying every intermediate prefix; it still must construct the returned strings and handle ordering. That optimization is outside this deliberately straightforward reference.

**Try it:** does converting `answer` to an iterator after the current method finishes make completion lazy?

**Answer:** no. The traversal and materialization already happened. Lazy completion must yield during traversal and define what happens if the trie changes while iteration is suspended. Changing only the returned wrapper changes neither earlier work nor ownership of the already-created strings.

## 1.6.2.8 Choose a trie for the question it answers

The representation invariant is that every root-to-node path spells one unique prefix, terminal nodes correspond exactly to stored words, and every non-root node lies on a path to at least one terminal node. The stored count equals the number of terminal nodes, including the root when appropriate.

Insertion extends one path and marks exactly one new endpoint if needed. Read traversal changes nothing. Enumeration visits all and only the selected node's descendants, emitting terminal endpoints in the promised order. Discard clears only the requested endpoint, then removes precisely the childless nonterminal suffix whose nodes no longer serve another word. Those transitions preserve the invariant and explain the pruning stopping conditions.

A hash set remains a good baseline when only exact membership matters. A sorted sequence plus a prefix-boundary search can be useful for mostly static data; its update costs and string-comparison work need accounting too. A **radix tree** compresses unbranched character paths into multi-character edge labels, trading fewer nodes for edge-splitting logic during updates. A ternary search trie instead organizes character alternatives with comparison links. These are different storage trade-offs, not synonyms for the sparse dictionary-child design implemented here.

Text identity deserves its own decision. Python strings are sequences of Unicode code points; a user-perceived character can involve more than one code point. Unicode normalization maps certain equivalent representations to a chosen normal form. If the application chooses NFC normalization, apply the same policy consistently to insertion, lookup, completion prefixes, and deletion. Case folding is another transformation with its own semantics. Keep the original display string separately if transformations must not replace what the user sees.

Normalizing the words but not the query gives inconsistent answers. Nor should normalization or a prefix match be mistaken for authorization. A hypothetical multi-tenant command or document index must filter or partition the visible vocabulary so completion does not reveal names belonging to another customer. The trie itself neither verifies a user's identity nor defines permission boundaries.

For a GenAI service, a character-prefix index can locate known tool names or document identifiers beginning with supplied text. It does not perform embedding similarity search, and its character edges are not automatically model-token boundaries. Semantic retrieval, popularity ranking, fuzzy matching, and permission-aware result selection need additional mechanisms and evaluation.

## 1.6.2.9 Practice a query with a different stopping rule

**Try it:** add `longest_stored_prefix(query)`. With `car` and `cart` stored, query `carton` should return `cart`; query `cat` should return no match. Explain why returning the deepest traversable path is incorrect.

**Answer:** a traversable path need not be terminal. Walk the query while retaining the latest position whose node is terminal. For `carton`, terminal positions occur after three and four characters; the missing `o` edge ends traversal, and the saved four-character endpoint returns `cart`. For `cat`, traversal reaches nonterminal `ca`, then fails, so there is no stored prefix. If the empty word is stored, initialize the best endpoint to zero; otherwise use an explicit no-match marker such as `None`. Save positions and slice once at the end rather than repeatedly copying candidate prefixes. This variation is not implemented above.

A second variation changes the stored object from a set to a multiset, meaning words can have occurrence counts. Predict what must happen if `car` is inserted twice and discarded once. Its path must remain, membership must stay true, and its count must fall from two to one. Replace the terminal Boolean with an occurrence count and define whether `len` means distinct words or total occurrences. Pruning remains legal only when the endpoint count is zero and no children remain; update the tests and contract together.

A trie shares the work common to many string beginnings. Its terminal markers distinguish complete answers from merely reachable prefixes, while pruning preserves the beginnings still needed by other words. Keep identity, ordering, and output construction explicit, and the structure's advantages and costs become predictable.

## Verification appendix: compare with a set and prefix oracle

Run this block after loading the complete reference definitions, with assertions enabled. It tests every three-operation history built from inserting or discarding four words, including the empty word: 512 histories and 1,536 updates. A Python set independently defines exact membership and `str.startswith` defines completions. A structural walk checks unique node ownership, useful non-root paths, terminal count, and the exact stored vocabulary after every update.

```python
from itertools import product


def check_trie(trie, expected):
    stack = [(trie._root, "")]
    seen = set()
    actual = set()
    while stack:
        node, prefix = stack.pop()
        assert id(node) not in seen
        seen.add(id(node))
        if node.terminal:
            actual.add(prefix)
        if node is not trie._root:
            assert node.terminal or node.children
        for char, child in node.children.items():
            assert type(char) is str and len(char) == 1
            stack.append((child, prefix + char))
    assert actual == expected
    assert len(trie) == len(expected)


words = ("", "a", "ab", "b")
operations = tuple(product(("insert", "discard"), words))
histories = updates = 0
for history in product(operations, repeat=3):
    histories += 1
    trie = Trie()
    expected = set()
    for kind, word in history:
        updates += 1
        if kind == "insert":
            changed = word not in expected
            expected.add(word)
        else:
            changed = word in expected
            expected.discard(word)
        assert getattr(trie, kind)(word) == changed
        check_trie(trie, expected)
        for query in ("", "a", "ab", "b", "ba", "missing"):
            matches = sorted(w for w in expected if w.startswith(query))
            assert trie.contains(query) == (query in expected)
            assert trie.starts_with(query) == (query == "" or bool(matches))
            assert trie.words_with_prefix(query) == matches

assert (histories, updates) == (512, 1536)
print(f"{histories} histories; {updates} updates passed")
```

The finite alphabet does not establish every Unicode or long-string case. The focused tests separately exercise normalization distinctions, case, long iterative paths, and invalid-input behavior. The complexity discussion is analytical, not inferred from these checks.

## Sources

- Robert Sedgewick and Kevin Wayne, [Algorithms, 4th Edition: 5.2 Tries](https://algs4.cs.princeton.edu/52trie/). Supports prefix-tree lookup, prefix enumeration, longest-prefix matching, and comparisons with alternative trie organizations. This lesson develops its own sparse-child Python set contract and cost accounting.
- Robert Sedgewick and Kevin Wayne, [TrieST.java](https://algs4.cs.princeton.edu/52trie/TrieST.java.html). Primary implementation evidence for distinguishing stored endpoints from paths, collecting prefix matches, and pruning only unused nodes on deletion. Its fixed-alphabet Java symbol table differs from the Unicode-character, Boolean-terminal Python implementation here; it was inspected, not executed.
- Python Software Foundation, [Python 3.13: Built-in Types, Text Sequence Type — `str`](https://docs.python.org/3.13/library/stdtypes.html#text-sequence-type-str), with string operations, comparisons, and dictionary behavior. Supports code-point-based strings, exact matching, prefix checks, and the mapping semantics used for children.
- Python Software Foundation, [Python 3.13: `unicodedata.normalize`](https://docs.python.org/3.13/library/unicodedata.html#unicodedata.normalize). Supports canonical normalization forms and the distinction between composed and decomposed text. NFC is demonstrated in a test; normalization is not implicitly applied by the trie.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all eight unittest tests passed. The appendix passed 512 three-operation histories and 1,536 updates against an independent set and string-prefix oracle, checking node ownership, useful paths, terminal vocabulary, counts, membership, prefix queries, and sorted completion after every update. Focused tests cover duplicate insertion, both pruning stopping conditions, absent words, empty words and prefixes, Unicode/case identity, normalization distinctions, invalid inputs without mutation, long iterative paths, and independent instances. All four primary sources were inspected and returned HTTP 200; Python documentation fragments were checked. Princeton pages were retrieved directly after the browser tool could not open them. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all twenty-nine QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. The Java source was inspected but not executed. No benchmark, lazy/bounded enumeration, longest-prefix variation, multiset variation, normalization policy, ranking system, concurrency, persistence, application service, or UI was implemented or tested; the text does not claim those guarantees.

Verified on: 2026-12-09
