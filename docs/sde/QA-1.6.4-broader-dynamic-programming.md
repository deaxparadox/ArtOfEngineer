<a id="topic-1-6-4"></a>

# 1.6.4 Broader DP: 2D problems and state transitions

A planner stores the cheapest route to each row of a grid. It discards the column, because both routes have progressed equally far downward. The next obstacle exposes the mistake: one route can continue cheaply while the other cannot continue at all. The saved answer compressed two different future problems into one number.

A dynamic-programming table needs as many coordinates as the remaining decisions require. Two-dimensional problems are useful practice because they make that requirement visible. The challenge is not allocating a rectangular array. It is explaining what one cell means, what can lead to it, and why its dependencies are already correct when it is computed.

**Scope:** only [study unit 1.6.4](README.md#topic-1-6-4): two-coordinate states, transition design, unreachable states, dependency order, witness reconstruction, and safe row compression. We develop a minimum-cost grid route and unit-cost edit distance, then examine when another state coordinate is necessary. The grid and document scenarios are hypothetical.

**Prerequisites:** [1.2.10 Introductory DP](QA-1.2.10-intro-dynamic-programming.md#topic-1-2-10), including memoization, knapsack's item-and-capacity state, and update-order reasoning; [1.2.5 Tree/recursive traversal](QA-1.2.5-trees.md#topic-1-2-5); and [1.6.3 Weighted paths and relaxation](QA-1.6.3-shortest-paths.md#topic-1-6-3). We extend the earlier state-sufficiency argument rather than repeating the entire DP introduction.

**Setup:** CPython 3.13, standard library only. Guided fragments use `text` fences. The complete reference runs independently; its verification appendix uses those definitions. Inputs remain unchanged during each call, calls are sequential, and ordinary invalid inputs are rejected before table computation. No application service, external model, or UI calls this lesson code. Resource exhaustion and concurrent mutation are outside the guarantees.

## 1.6.4.1 Let the next decision reveal the missing coordinate

Consider a rectangular grid. Start at its upper-left cell and reach its lower-right cell, moving only right or down. Each visited cell contributes its integer cost, including the start and destination. `None` marks a blocked cell, not a cell with cost zero.

Use this example:

```text
cell costs                 minimum reachable costs
1    2    9                1    3   12
4    X    1                5    X   13
1    1    1                6    7    8

X = blocked, represented by None
```

The route along the top and right edge costs fourteen. The route down the left edge and across the bottom costs eight. Choosing the cheaper next neighbor at the start takes cost two instead of four, committing to the more expensive complete route. A locally cheap step does not prove a globally cheap plan.

Enumerating every right/down route is a workable baseline. Branch whenever both moves are possible, discard routes hitting obstacles, and compare completed costs. But different routes can reach the same cell, after which their permitted continuations are identical. For minimum total cost, keep the cheapest arrival at each cell instead of exploring every arrival history again.

The cell coordinates matter. Reaching `(row=1, column=0)` and `(row=1, column=2)` does not leave the same continuation. A row-only state cannot safely combine them. Under our fixed costs and right/down moves, however, no additional history is needed once both coordinates are known.

Define `best[r][c]` as the minimum total cost of a legal route from the start through cell `(r,c)`, including that cell. `None` means no such route exists. Now each variable and each table entry identifies a concrete question.

**Try it:** would the same state remain sufficient if entering a cell cost more when you had already used a discount elsewhere?

**Answer:** no. Two arrivals at the same coordinates could have different remaining discounts and therefore different future costs. The state would need to distinguish that condition, or the planner would discard information that affects continuation.

## 1.6.4.2 Derive transitions from the last move

Any route arriving at `(r,c)` must have come from directly above or directly left. No other final move is legal. If at least one predecessor is reachable, choose its smaller cost and add the current cell's cost. If neither predecessor is reachable, leave the state unreachable.

The start is a separate base case. If it is not blocked, its value is its own cost. It requires no predecessor. On the first row only left predecessors exist; on the first column only above predecessors exist. A blocked cell remains `None` regardless of neighboring values.

Trace the bottom-right state in the example. The predecessor above costs thirteen, while the predecessor left costs seven. Adding the final cell's one gives eight. The parent is therefore `(2,1)`, the cell to the left. At `(2,1)`, the cell above is blocked, so only the cost-six left predecessor can contribute.

After that concrete trace, write the recurrence compactly. Let `g[r][c]` denote the input cell cost, and let `P(r,c)` contain the reachable legal predecessors of the cell. For an unblocked non-start cell with nonempty `P(r,c)`:

```text
best[r][c] = g[r][c] + min(best[p] for p in P(r,c))
```

Here p is a predecessor coordinate pair. Empty predecessor sets mean unreachable, not zero. The formula is shorthand for the decisions just traced; the code must still implement boundaries, blocked cells, and the start.

Zero initialization is wrong for this problem. In `[[1,None],[None,2]]`, the destination is unreachable. Treating missing predecessors as cost zero would manufacture a route into it. Likewise, truthiness is not a reachability test: a legitimate accumulated cost can be zero or negative. Use `is None` and `is not None` explicitly.

Fill rows from top to bottom and columns from left to right. At each cell, both possible dependencies have already been processed. Every move increases `r + c`, so the dependency graph is acyclic. Negative cell costs are safe under this movement model because a route cannot return to a previous cell and repeat a negative cycle. This is the acyclic-path distinction taught in 1.6.3.

**Try it:** is `[[0,0],[0,0]]` unreachable because its best costs are all false in Boolean tests?

**Answer:** no. It contains several valid routes, all costing zero. Reachability and numeric cost are separate facts; the `None` marker preserves that distinction.

## 1.6.4.3 Preserve a route as well as its score

When accepting a reachable predecessor, save its coordinates in a parent map. On equal predecessor costs, our implementation prefers above. That is a deterministic tie rule, not a claim that one optimum is uniquely correct.

For the example, reconstruct backward:

```text
(2,2) <- (2,1) <- (2,0) <- (1,0) <- (0,0)
```

Each arrow follows the saved parent toward the start. Reverse those coordinates to produce the forward route with cost eight. Every step reduces a coordinate, so reconstruction terminates. If the destination is unreachable, return `None` instead of a cost/path pair.

The result contract is `(cost, coordinate_list)` for success. Empty grids and rectangular zero-width grids return `None`. Ragged rows raise `ValueError`; unsupported grid/row types or cell types raise `TypeError`. Cells may be ordinary signed integers or `None`; Boolean costs are rejected. A blocked start or destination simply gives no route. These rules make failure and boundary behavior part of the solution rather than incidental indexing exceptions.

The code uses independent rows, as established in 1.2.10. Constructing a table by repeating one mutable row would make different logical states alias the same storage. The repeated `None` cells within a row are safe because `None` itself is immutable; the rows must still be separate lists.

## 1.6.4.4 A second sequence creates another axis

A document comparator now asks how many single-character edits turn one string into another. The permitted operations are insertion, deletion, and replacement, each costing one. Matching equal characters costs zero. This is unit-cost **edit distance**, also called Levenshtein distance under these operations. It does not include a single-operation swap of adjacent characters.

For source `ab` and target `acb`, inserting `c` between `a` and `b` gives cost one. Source position alone cannot identify the subproblem: after consuming `a`, matching target prefix `a` and matching target prefix `ac` are different obligations.

Define `D[i][j]` as the minimum edit cost converting the first i source characters into the first j target characters. Prefix lengths include zero, so the empty-prefix boundaries are real states rather than special cases hidden outside the table. If the source length is m and target length is n, the table has `(m + 1) * (n + 1)` cells.

A direct recursive baseline tries the possible final edit and recursively solves the remaining prefixes. It repeatedly reaches the same pair of prefix lengths. For example, following the deletion dependency and then the insertion dependency reaches the same smaller pair as following those dependencies in the opposite order:

```text
                 (i, j)
                /      \
          (i-1, j)    (i, j-1)
                \      /
               (i-1, j-1)
```

The arrows describe dependencies on smaller prefix subproblems, not edits being performed in chronological order. Saving one optimal answer for each pair avoids recomputing that shared question. This is the earlier DP principle with a product of two position spaces.

## 1.6.4.5 Explain all three incoming transitions

At a non-boundary state `(i,j)`, consider how an alignment could finish. An **alignment** pairs characters in source/target order, allowing a gap on either side. A character paired with a gap represents insertion or deletion. Pairing two different characters represents replacement.

The last column of an alignment has three possibilities:

| Last alignment column | Previous state | Added cost |
| --- | --- | --- |
| Source character against a gap | `D[i-1][j]` | One deletion |
| Gap against target character | `D[i][j-1]` | One insertion |
| Source and target characters together | `D[i-1][j-1]` | Zero if equal, otherwise one replacement |

Those possibilities exhaust the allowed operations. Each leaves a smaller valid prefix problem, so choosing the minimum covers every legal finishing choice. This alignment model is the standard way to organize unit insert/delete/replace edits without tracking every intermediate mutable string.

The base row is `D[0][j] = j`: creating j target characters from nothing requires j insertions. The base column is `D[i][0] = i`: removing i source characters requires i deletions. The interior update is:

```text
replace_cost = 0 if source[i-1] == target[j-1] else 1
D[i][j] = min(
    D[i-1][j] + 1,
    D[i][j-1] + 1,
    D[i-1][j-1] + replace_cost,
)
```

For `ab` into `acb`, the completed table is:

```text
source prefix      target prefix
                   empty   a   ac   acb
empty              0       1   2    3
a                  1       0   1    2
ab                 2       1   1    1
```

At `(1,2)`, converting `a` to `ac` costs one: insert `c` after the matching `a`. At `(2,3)`, the final `b` characters match, so the diagonal candidate copies that one-unit answer. The final result is one.

For `a` into `b`, the diagonal replacement costs one, while delete-plus-insert costs two. For `acb` into `ab`, removing `c` costs one. These small cases exercise the different transitions rather than treating every cell as an unexplained call to `min`.

**Try it:** what goes wrong if the entire edit table starts at zero and the first row is never initialized?

**Answer:** it claims every target prefix can be created from nothing for free. Interior states can inherit those false boundary answers. An otherwise correct recurrence cannot repair incorrect base meanings.

## 1.6.4.6 Reconstruct an alignment that explains the answer

Start at `(m,n)`. Choose a predecessor whose cost plus its operation equals the current cell. We prefer a diagonal step when possible, then deletion, then insertion. This resolves ties without promising the only optimal alignment.

For `ab` into `acb`, backtracking takes these steps:

```text
state     selected step             alignment column
(2,3)     diagonal: b matches b      (b, b)
(1,2)     left: insert c             (gap, c)
(1,1)     diagonal: a matches a      (a, a)
(0,0)     stop
```

Reverse the columns to get `(a,a), (gap,c), (b,b)`. Reading non-gap source characters gives `ab`; reading non-gap target characters gives `acb`. Counting unequal columns gives one, explaining the distance.

The API returns `(distance, alignment_list)`. A Python `None` denotes a gap; each actual character is a one-character string, so there is no collision with a legitimate input character. This alignment is a witness, not a sequence of mutable-string indexes to execute blindly. If an application needs executable edit commands, it must define how earlier insertions and deletions affect later positions.

A path through the table always decreases i, j, or both when followed backward. That guarantees termination and prevents consuming a source or target character twice. A focused test should check both reconstructed strings and the cost, rather than asserting one arbitrary tie outcome.

## 1.6.4.7 Compress storage only after naming the dependencies

The edit-value recurrence uses only the preceding row and the already-computed part of the current row. Retain two arrays if the caller needs only the distance. Immediately before computing column j:

```text
previous[j]      = old row, same target prefix
previous[j-1]    = old row, shorter target prefix
current[j-1]     = new row, shorter target prefix
```

Deletion reads `previous[j]`; insertion reads `current[j-1]`; matching or replacement reads `previous[j-1]`. Build the current row from left to right, beginning with its deletion-only boundary value i. Assign `previous = current` only after the row is complete.

For the unswapped `ab`/`acb` example:

```text
initial previous: [0, 1, 2, 3]
a row:            [1, 0, 1, 2]
b row:            [2, 1, 1, 1]
```

Contrast this with knapsack's descending capacity scan from 1.2.10. There we needed previous-item values and had to avoid reusing the current item. Here insertion explicitly depends on the current row to the left. Update direction follows the recurrence, not a universal “always scan backward” rule.

The two-row version retains no complete backtracking history, so it returns a distance only. Ordinary backward reconstruction cannot recover overwritten cells. Keeping one mutable parent pointer per reused cell would not restore the missing historical versions. The full-table version remains the simple reference when a witness is required.

## 1.6.4.8 Run the complete implementations and focused checks

Save this self-contained program as `broader_dp.py` and run `python3 broader_dp.py`. There are no third-party dependencies. The grid function validates its rectangular input, records reachable costs and parents, and reconstructs one legal route. The two string functions validate ordinary strings and implement full-table alignment and two-row value computation respectively.

```python
import unittest


def minimum_grid_path(grid):
    if type(grid) not in (list, tuple):
        raise TypeError("grid must be a list or tuple")
    if not grid:
        return None
    if any(type(row) not in (list, tuple) for row in grid):
        raise TypeError("rows must be lists or tuples")
    rows, columns = len(grid), len(grid[0])
    if any(len(row) != columns for row in grid):
        raise ValueError("grid must be rectangular")
    for row in grid:
        for cell in row:
            if cell is not None and type(cell) is not int:
                raise TypeError("cells must be integers or None")
    if not columns:
        return None
    best = [[None] * columns for _ in range(rows)]
    parent = {}
    for r in range(rows):
        for c in range(columns):
            cell = grid[r][c]
            if cell is None:
                continue
            if r == 0 and c == 0:
                best[r][c] = cell
                continue
            above = best[r - 1][c] if r > 0 else None
            left = best[r][c - 1] if c > 0 else None
            if above is not None and (left is None or above <= left):
                best[r][c] = above + cell
                parent[(r, c)] = (r - 1, c)
            elif left is not None:
                best[r][c] = left + cell
                parent[(r, c)] = (r, c - 1)
    if best[-1][-1] is None:
        return None
    path = [(rows - 1, columns - 1)]
    while path[-1] != (0, 0):
        path.append(parent[path[-1]])
    path.reverse()
    return best[-1][-1], path


def _check_text(source, target):
    if type(source) is not str or type(target) is not str:
        raise TypeError("source and target must be strings")


def edit_plan(source, target):
    _check_text(source, target)
    m, n = len(source), len(target)
    table = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        table[i][0] = i
    for j in range(n + 1):
        table[0][j] = j
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            change = 0 if source[i - 1] == target[j - 1] else 1
            table[i][j] = min(table[i - 1][j] + 1,
                              table[i][j - 1] + 1,
                              table[i - 1][j - 1] + change)
    alignment = []
    i, j = m, n
    while i or j:
        if i and j:
            change = 0 if source[i - 1] == target[j - 1] else 1
            if table[i][j] == table[i - 1][j - 1] + change:
                alignment.append((source[i - 1], target[j - 1]))
                i -= 1
                j -= 1
                continue
        if i and table[i][j] == table[i - 1][j] + 1:
            alignment.append((source[i - 1], None))
            i -= 1
        else:
            alignment.append((None, target[j - 1]))
            j -= 1
    alignment.reverse()
    return table[m][n], alignment


def edit_distance_rows(source, target):
    _check_text(source, target)
    previous = list(range(len(target) + 1))
    for i, source_char in enumerate(source, start=1):
        current = [i]
        for j, target_char in enumerate(target, start=1):
            change = 0 if source_char == target_char else 1
            current.append(min(previous[j] + 1,
                               current[j - 1] + 1,
                               previous[j - 1] + change))
        previous = current
    return previous[-1]


class BroaderDPTests(unittest.TestCase):
    def assert_alignment(self, source, target, result):
        cost, alignment = result
        self.assertEqual("".join(a for a, b in alignment if a is not None),
                         source)
        self.assertEqual("".join(b for a, b in alignment if b is not None),
                         target)
        self.assertTrue(all(a is not None or b is not None
                            for a, b in alignment))
        self.assertEqual(sum(a != b for a, b in alignment), cost)

    def test_worked_grid(self):
        grid = [[1, 2, 9], [4, None, 1], [1, 1, 1]]
        before = [row[:] for row in grid]
        self.assertEqual(minimum_grid_path(grid),
                         (8, [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]))
        self.assertEqual(grid, before)

    def test_blocked_and_empty_grids(self):
        for grid in ([], [[], []], [[None]], [[1, None]],
                     [[None, 2]], [[1, None], [None, 2]]):
            with self.subTest(grid=grid):
                self.assertIsNone(minimum_grid_path(grid))

    def test_signed_zero_and_thin_grids(self):
        self.assertEqual(minimum_grid_path([[-5]]), (-5, [(0, 0)]))
        self.assertEqual(minimum_grid_path([[2, -3, 1]])[0], 0)
        self.assertEqual(minimum_grid_path([[2], [-3], [1]])[0], 0)
        self.assertEqual(minimum_grid_path([[0, 0], [0, 0]])[0], 0)

    def test_worked_edit_alignment(self):
        result = edit_plan("ab", "acb")
        self.assertEqual(result, (1, [("a", "a"), (None, "c"), ("b", "b")]))
        self.assert_alignment("ab", "acb", result)
        self.assertEqual(edit_distance_rows("ab", "acb"), 1)

    def test_each_edit_operation_and_empty_strings(self):
        for source, target, expected in [("a", "b", 1), ("acb", "ab", 1),
                                         ("", "abc", 3), ("abc", "", 3),
                                         ("", "", 0)]:
            with self.subTest(source=source, target=target):
                result = edit_plan(source, target)
                self.assertEqual(result[0], expected)
                self.assert_alignment(source, target, result)
                self.assertEqual(edit_distance_rows(source, target), expected)

    def test_repeated_characters_and_tied_plans(self):
        for source, target, expected in [("aa", "a", 1), ("ab", "ba", 2),
                                         ("same", "same", 0)]:
            result = edit_plan(source, target)
            self.assertEqual(result[0], expected)
            self.assert_alignment(source, target, result)
            self.assertEqual(edit_distance_rows(source, target), expected)

    def test_invalid_inputs(self):
        for grid, error in [(None, TypeError), ([None], TypeError),
                            ([[1], [2, 3]], ValueError),
                            ([[True]], TypeError), ([[1.5]], TypeError)]:
            with self.assertRaises(error):
                minimum_grid_path(grid)
        for function in (edit_plan, edit_distance_rows):
            for source, target in [(None, "a"), ("a", b"a"), (1, "a")]:
                with self.assertRaises(TypeError):
                    function(source, target)

    def test_unicode_code_points_are_not_normalized(self):
        source, target = "\u00e9", "e\u0301"
        result = edit_plan(source, target)
        self.assertEqual(result[0], 2)
        self.assert_alignment(source, target, result)
        self.assertEqual(edit_distance_rows(source, target), 2)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports eight tests and `OK`; timing and formatting may vary. Strings are compared as supplied, one Python code point at a time, following the identity discussion in [1.6.2](QA-1.6.2-tries.md#topic-1-6-2). Neither normalization nor grapheme-aware editing is implicit. A user-perceived character may contain several code points.

## 1.6.4.9 Defend the state graph and its resource requirements

For the grid, every completed state considers exactly the legal final moves, whose prerequisites occur earlier in row-major order. Choosing the cheaper reachable predecessor is safe because any continuation from this cell adds the same fixed costs regardless of how the cell was reached. Induction over increasing row and column order proves optimal costs. Parents record one choice attaining each cost, so reconstructing them yields a legal route with that cost.

The edit proof has the same shape with different meanings. The base row and column solve empty-prefix conversions. Every nonempty alignment ends in one of three column types, and each type leaves the corresponding smaller prefix problem. Taking the cheapest combination is complete; no omitted finishing operation can beat it under this unit-cost model. Row-major order makes upper, left, and diagonal dependencies available first. Reconstruction follows an equality that explains the current optimum until both prefixes are empty.

For R rows and C columns with positive dimensions, the grid uses O(RC) work and table/parent storage, plus an O(R + C) route. Empty and zero-width validation also inspects supplied row structure. Edit planning uses O((m + 1)(n + 1)) time and table space and O(m + n) alignment output. Including the extra one keeps empty-input costs visible. The two-row version uses O(n + 1) working entries and O((m + 1)(n + 1)) time; n is the target length in this actual implementation.

Because unit-cost edit distance is symmetric, a value-only caller could place the shorter string on the column axis to reduce row width. Do not make that swap automatically when insertion and deletion costs differ: the direction of transformation then matters. Nor does linear-row storage automatically imply a linear-space alignment reconstruction; that needs another algorithm or deliberate recomputation.

These bounds count table entries and bounded-cost arithmetic. Large signed grid costs increase integer arithmetic costs, and Python object overhead matters when allocating large tables. A public backend should bound dimensions and total states before allocation according to its resource budget. Avoid assuming that many independent requests can each afford a full table just because one local example finishes.

The connection to 1.6.3 is useful but has a boundary. These grid and edit problems choose one predecessor at each step and can be interpreted as shortest paths in acyclic state graphs. Not every DP has that form: an interval problem that combines two independently solved subintervals uses two contributing subproblems, rather than choosing one incoming path. Two table coordinates do not determine what a transition means.

## 1.6.4.10 Add history only when future choices require it

Suppose the grid planner may cross at most one blocked cell by using a permit. Position alone no longer suffices. An arrival with its permit unused can continue through a later obstacle; an arrival that already spent it cannot. Keeping only the cheapest arrival per coordinate can discard a more expensive but necessary alternative.

A suitable state is `(r, c, used)`, where `used` is zero or one. Entering an ordinary cell preserves the flag. Entering a blocked cell changes zero to one under a defined crossing-cost policy; it is forbidden from one. Each flag state gets its own best cost and reconstruction choice. Merely treating every blocked cell as traversable whenever “some permit exists” would allow repeated use.

**Try it:** a cheap arrival at a cell has already used the permit; a more expensive arrival has not. Must the cheap arrival dominate the expensive one?

**Answer:** no. Their future legal continuations differ. You can compare and discard arrivals only after preserving all state that affects the remaining decisions, or after proving a valid dominance rule for that richer state.

A hypothetical GenAI prompt builder has the same modeling issue. An additive document score under a capacity budget fits the earlier knapsack model. If selecting one document changes another's usefulness, or a mandatory source category must appear, item index and budget alone may be insufficient. A computed optimum is conditional on the scoring and feasibility model; it is not evidence that an external model's answer quality is optimal.

For independent implementation practice, add a replacement cost of two to edit planning while leaving insertion/deletion at one. **Solution direction:** change the diagonal mismatch cost consistently in table filling and backtracking; update witness cost checks to weight unequal non-gap columns by two. On `a` into `b`, replacement and delete-plus-insert tie at two, so accept either optimal witness. The two-row version must use the same costs if it is still an oracle for the planner. This variation is not implemented in the reference.

A DP state is a promise that discarded history cannot change the remaining problem. Establish that promise before choosing transitions, and establish dependencies before choosing storage. A smaller table is an improvement only when its cells still answer the same questions.

## Verification appendix: independent route and edit oracles

Run this after loading the complete reference, with assertions enabled. The grid oracle enumerates legal routes directly without memoization or a cost table. It checks 1,461 grids over blocked, negative, and positive cells. A separate breadth-first search explores actual strings using one edit per edge, checking all 225 ordered pairs of binary strings of length at most three. Both witnesses are checked independently of tie choices.

```python
from collections import deque
from itertools import product


def route_costs(grid):
    rows, columns = len(grid), len(grid[0])
    found = []
    pending = [(0, 0, 0)]
    while pending:
        r, c, cost = pending.pop()
        if r >= rows or c >= columns or grid[r][c] is None:
            continue
        cost += grid[r][c]
        if (r, c) == (rows - 1, columns - 1):
            found.append(cost)
        else:
            pending.append((r + 1, c, cost))
            pending.append((r, c + 1, cost))
    return found


grid_cases = 0
for rows, columns in ((1, 1), (2, 3), (3, 2)):
    for cells in product((None, -1, 2), repeat=rows * columns):
        grid_cases += 1
        grid = [list(cells[r * columns:(r + 1) * columns])
                for r in range(rows)]
        costs = route_costs(grid)
        result = minimum_grid_path(grid)
        if not costs:
            assert result is None
            continue
        cost, path = result
        assert cost == min(costs)
        assert path[0] == (0, 0) and path[-1] == (rows - 1, columns - 1)
        assert all(0 <= r < rows and 0 <= c < columns
                   and grid[r][c] is not None for r, c in path)
        assert sum(grid[r][c] for r, c in path) == cost
        for (r, c), (next_r, next_c) in zip(path, path[1:]):
            assert (next_r - r, next_c - c) in ((1, 0), (0, 1))


def edit_neighbors(word):
    candidates = set()
    for i in range(len(word)):
        candidates.add(word[:i] + word[i + 1:])
        for char in "ab":
            candidates.add(word[:i] + char + word[i + 1:])
    if len(word) < 3:
        for i in range(len(word) + 1):
            for char in "ab":
                candidates.add(word[:i] + char + word[i:])
    return candidates


words = ["".join(chars) for length in range(4)
         for chars in product("ab", repeat=length)]
edit_cases = 0
for source in words:
    distance = {source: 0}
    pending = deque([source])
    while pending:
        word = pending.popleft()
        for candidate in edit_neighbors(word):
            if candidate not in distance:
                distance[candidate] = distance[word] + 1
                pending.append(candidate)
    for target in words:
        edit_cases += 1
        cost, alignment = edit_plan(source, target)
        assert cost == edit_distance_rows(source, target) == distance[target]
        assert "".join(a for a, b in alignment if a is not None) == source
        assert "".join(b for a, b in alignment if b is not None) == target
        assert all(a is not None or b is not None for a, b in alignment)
        assert sum(a != b for a, b in alignment) == cost

assert (grid_cases, edit_cases) == (1461, 225)
print(f"{grid_cases} grids; {edit_cases} edit pairs passed")
```

For this bounded binary domain, an optimal unit-cost transformation can delete unwanted characters before inserting missing ones and need not introduce a third character or exceed the longer input's length. The finite BFS domain is therefore sufficient for these pairs. It is not a general-purpose edit-distance implementation, a benchmark, or a proof over arbitrary strings.

## Sources

- Jeff Erickson, [Algorithms, Chapter 3: Dynamic Programming](https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf), first edition, June 2019. Supports deriving recurrences from subproblems, dependency-ordered evaluation, edit-distance alignment, and space-saving reasoning. The grid costs, traces, and state-augmentation scenarios are developed for this lesson.
- MIT OpenCourseWare, [6.006 Fall 2011, Lecture 21: Dynamic Programming III](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-fall-2011/3484e876d81aba07911a1109f5b5e81e_MIT6_006F11_lec21.pdf). Supports prefix/suffix product states, edit-operation transitions, acyclic dependencies, reconstruction, and the distinction between path-style transitions and transitions combining subintervals. The reference uses its explicitly stated unit insert/delete/replace policy.
- Python Software Foundation, [Python 3.13: Built-in Types, Common Sequence Operations](https://docs.python.org/3.13/library/stdtypes.html#common-sequence-operations). Supports independent versus aliased list rows and the sequence behavior used in table construction. Its text-sequence discussion supports code-point-based strings; normalization is not added by these functions.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all eight unittest tests passed. The appendix checked 1,461 grids against direct route enumeration and all 225 ordered pairs of binary strings of length at most three against independent breadth-first search over edited strings. It also checked reconstructed route legality and costs, reconstructed source/target strings, alignment costs, and agreement with the two-row value implementation. Focused tests cover the worked examples, unreachable and blocked cells, empty/zero-width inputs, signed and zero costs, thin grids, individual edit operations, repeated characters and ties, invalid inputs, Unicode code-point identity, and grid non-mutation. All three primary sources were inspected and returned HTTP 200; the Python documentation anchor was checked. The Erickson PDF was retrieved directly and its relevant text inspected after browser search within it failed. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all thirty-one QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No benchmark, weighted-edit variation, permit-state implementation, linear-space witness reconstruction, application service, external model, or UI was implemented or tested; those discussions identify boundaries rather than claiming such guarantees.

Verified on: 2026-12-09
